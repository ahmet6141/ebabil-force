"""Runner Celery tasks — optimization execution & post-run automation."""

import logging
import os
import time
from pathlib import Path

from celery import shared_task

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════
#  MAIN CELERY TASK
# ═══════════════════════════════════════════════════════════════════


@shared_task(bind=True, name='runner.run_optimization')
def run_optimization(self, run_id):
    """Execute an optimization run.

    Pipeline: configure → run NSGA-II/III → finalize dataset → export CAD → update ML plans.
    Full integration requires the autonomous-jet-uav package to be on PYTHONPATH.
    """
    from django.utils import timezone
    from .models import OptimizationRun, RunLog

    try:
        run = OptimizationRun.objects.get(pk=run_id)
    except OptimizationRun.DoesNotExist:
        logger.error("OptimizationRun %s does not exist.", run_id)
        return

    run.status = 'running'
    run.started_at = timezone.now()
    run.celery_task_id = self.request.id or ''
    run.save()

    RunLog.objects.create(
        run=run,
        level='INFO',
        message=f'Task started for run "{run.name}" (id={run.pk})',
        generation=0,
    )

    # ── Try real pipeline execution ──
    pipeline_ok = False
    try:
        from ae_uav.pipeline.orchestrator import PipelineOrchestrator
        from ae_uav.core.config import load_config

        config = _build_pipeline_config(run)
        orchestrator = PipelineOrchestrator(
            config=config,
            on_generation=_make_generation_callback(run),
            enable_dataset=True,
        )
        history = orchestrator.run()
        pipeline_ok = True

        run.current_generation = run.max_generations
        run.status = 'completed'
        run.completed_at = timezone.now()
        run.save()

        RunLog.objects.create(
            run=run, level='INFO', generation=run.max_generations,
            message=(
                f'Pipeline completed: {history.total_evals:,} evaluations, '
                f'{history.total_elapsed_s:.1f}s elapsed, '
                f'{len(history.pareto_designs)} Pareto designs.'
            ),
        )
    except ImportError:
        logger.info(
            "autonomous-jet-uav not on PYTHONPATH — running in placeholder mode. "
            "Algorithm=%s, pop=%d, gen=%d.",
            run.algorithm, run.population_size, run.max_generations,
        )
        RunLog.objects.create(
            run=run, level='WARNING', generation=0,
            message=(
                'autonomous-jet-uav paketi PYTHONPATH uzerinde bulunamadi. '
                'Gercek optimizasyon calistirmak icin paketi kurun.'
            ),
        )
        run.status = 'completed'
        run.completed_at = timezone.now()
        run.save()
    except Exception as exc:
        logger.exception("Pipeline execution failed for run %d", run.pk)
        run.status = 'failed'
        run.error_message = str(exc)[:2000]
        run.completed_at = timezone.now()
        run.save()
        RunLog.objects.create(
            run=run, level='ERROR', generation=run.current_generation,
            message=f'Pipeline failed: {exc}',
        )
        return {'run_id': run.pk, 'status': 'failed', 'error': str(exc)[:500]}

    # ── Post-completion automation ──
    _post_optimization_pipeline(run, pipeline_ok=pipeline_ok)

    return {'run_id': run.pk, 'status': run.status}


# ═══════════════════════════════════════════════════════════════════
#  POST-OPTIMIZATION PIPELINE
# ═══════════════════════════════════════════════════════════════════


def _post_optimization_pipeline(run, *, pipeline_ok=False):
    """Orchestrate all post-optimization steps with full logging.

    Steps:
    1. Detect and introspect dataset files (Parquet/CSV)
    2. Compute quality metrics from real data
    3. Build dataset package (statistics, visualizations, manifest)
    4. Export STEP models for Pareto-optimal designs
    5. Register dataset in DatasetRegistry
    6. Update ML training plan sample counts
    """
    from .models import RunLog

    t0 = time.monotonic()

    RunLog.objects.create(
        run=run, level='INFO', generation=run.max_generations,
        message='Post-optimization pipeline started.',
    )

    output_dir = _resolve_output_dir(run)

    # Step 1 — Introspect dataset
    ds_info = _introspect_dataset(run, output_dir)

    # Step 2 — Quality metrics
    quality = _compute_quality_metrics(run, ds_info)

    # Step 3 — Dataset package
    package_info = _build_dataset_package(run, output_dir, ds_info)

    # Step 4 — STEP export for Pareto designs
    step_info = _export_pareto_step_models(run, output_dir)

    # Step 5 — Register in DatasetRegistry
    registry_entry = _register_dataset_entry(
        run, output_dir, ds_info, quality, package_info, step_info,
    )

    # Step 6 — Update ML training plans
    _update_training_plans(run, ds_info)

    elapsed = time.monotonic() - t0
    RunLog.objects.create(
        run=run, level='INFO', generation=run.max_generations,
        message=(
            f'Post-optimization pipeline completed in {elapsed:.1f}s. '
            f'Dataset: {ds_info["n_rows"]:,} rows x {ds_info["n_columns"]} cols, '
            f'{ds_info["file_size_display"]}. '
            f'Package: {package_info["files_created"]} files. '
            f'STEP exports: {step_info["exports_count"]}. '
            f'Registry ID: {registry_entry.pk if registry_entry else "N/A"}.'
        ),
    )

    logger.info(
        "Post-optimization pipeline complete for run %d in %.1fs",
        run.pk, elapsed,
    )


# ═══════════════════════════════════════════════════════════════════
#  STEP 1 — DATASET INTROSPECTION
# ═══════════════════════════════════════════════════════════════════


def _resolve_output_dir(run):
    """Determine the output directory for a run."""
    output_dir = run.output_dir
    if not output_dir:
        output_dir = f'outputs/run_{run.pk}'
    return Path(output_dir)


def _introspect_dataset(run, output_dir):
    """Detect and read dataset files, returning real metadata.

    Searches for:
    1. dataset/run_*.parquet  (DatasetCollector output)
    2. results.parquet        (legacy path)
    3. dataset/run_*.csv      (CSV fallback)

    Returns a dict with real counts if readable, estimated otherwise.
    """
    from .models import RunLog

    info = {
        'file_path': '',
        'file_format': 'unknown',
        'file_size_bytes': 0,
        'file_size_display': '0 B',
        'n_rows': 0,
        'n_columns': 0,
        'columns': [],
        'n_valid_rows': 0,
        'n_feasible_rows': 0,
        'generation_range': [0, 0],
        'schema_version': '2.0',
        'real_data': False,
    }

    # Search order for dataset files
    search_paths = [
        output_dir / 'dataset' / f'run_{run.pk}.parquet',
        output_dir / 'dataset' / '*.parquet',
        output_dir / 'results.parquet',
        output_dir / 'dataset' / f'run_{run.pk}.csv',
        output_dir / 'dataset' / '*.csv',
    ]

    dataset_path = None
    for pattern in search_paths:
        if '*' in str(pattern):
            matches = sorted(pattern.parent.glob(pattern.name)) if pattern.parent.exists() else []
            if matches:
                dataset_path = matches[-1]  # most recent
                break
        elif pattern.exists():
            dataset_path = pattern
            break

    if not dataset_path:
        # No file found — use estimates
        info.update(_estimate_dataset_info(run))
        RunLog.objects.create(
            run=run, level='WARNING', generation=run.max_generations,
            message=(
                f'Dataset file not found in {output_dir}. '
                f'Using estimated values: {info["n_rows"]:,} rows x {info["n_columns"]} cols.'
            ),
        )
        return info

    # File found — read real metadata
    info['file_path'] = str(dataset_path)
    info['file_size_bytes'] = dataset_path.stat().st_size
    info['file_size_display'] = _format_file_size(info['file_size_bytes'])

    if dataset_path.suffix == '.parquet':
        info['file_format'] = 'parquet'
        info.update(_read_parquet_metadata(dataset_path, run))
    elif dataset_path.suffix == '.csv':
        info['file_format'] = 'csv'
        info.update(_read_csv_metadata(dataset_path, run))

    RunLog.objects.create(
        run=run, level='INFO', generation=run.max_generations,
        message=(
            f'Dataset introspected: {dataset_path.name} — '
            f'{info["n_rows"]:,} rows x {info["n_columns"]} cols, '
            f'{info["file_size_display"]}, '
            f'{info["n_valid_rows"]:,} valid, {info["n_feasible_rows"]:,} feasible.'
        ),
    )

    return info


def _read_parquet_metadata(path, run):
    """Read real metadata from a Parquet file without loading full data."""
    result = {'real_data': True}

    try:
        import pyarrow.parquet as pq

        pf = pq.ParquetFile(path)
        schema = pf.schema_arrow
        metadata = pf.metadata

        result['n_rows'] = metadata.num_rows
        result['n_columns'] = metadata.num_columns
        result['columns'] = [schema.field(i).name for i in range(len(schema))]

        # Read generation range from row group statistics if possible
        min_gen, max_gen = 0, 0
        gen_idx = None
        for i in range(len(schema)):
            if schema.field(i).name == 'generation':
                gen_idx = i
                break

        if gen_idx is not None and metadata.num_row_groups > 0:
            all_min, all_max = [], []
            for rg in range(metadata.num_row_groups):
                col_stat = metadata.row_group(rg).column(gen_idx)
                if col_stat.statistics and col_stat.statistics.has_min_max:
                    all_min.append(col_stat.statistics.min)
                    all_max.append(col_stat.statistics.max)
            if all_min:
                min_gen = min(all_min)
                max_gen = max(all_max)

        result['generation_range'] = [min_gen, max_gen]

        # Count valid and feasible rows (sampling for large files)
        result.update(_count_valid_feasible_parquet(path, result['n_rows']))

    except ImportError:
        logger.warning("pyarrow not installed — falling back to pandas for parquet read.")
        result.update(_read_parquet_pandas_fallback(path))
    except Exception as exc:
        logger.warning("Failed to read parquet metadata: %s", exc)
        result.update(_estimate_dataset_info(run))

    return result


def _count_valid_feasible_parquet(path, total_rows):
    """Count valid and feasible rows from Parquet, with sampling for large files."""
    result = {'n_valid_rows': 0, 'n_feasible_rows': 0}

    try:
        import pyarrow.parquet as pq

        # For files > 1M rows, read only is_valid and constraint columns
        columns_to_read = []
        pf = pq.ParquetFile(path)
        schema = pf.schema_arrow
        col_names = [schema.field(i).name for i in range(len(schema))]

        if 'is_valid' in col_names:
            columns_to_read.append('is_valid')

        # Constraint columns: g1, g2, ..., gN
        constraint_cols = [c for c in col_names if c.startswith('g') and c[1:].isdigit()]
        columns_to_read.extend(constraint_cols)

        if not columns_to_read:
            # No validity/constraint columns — estimate
            result['n_valid_rows'] = int(total_rows * 0.95)
            result['n_feasible_rows'] = int(total_rows * 0.15)
            return result

        # Read only needed columns
        table = pq.read_table(path, columns=columns_to_read)
        df = table.to_pandas()

        # Valid count
        if 'is_valid' in df.columns:
            result['n_valid_rows'] = int(df['is_valid'].sum())
        else:
            result['n_valid_rows'] = len(df)

        # Feasible = all constraint values <= 0
        if constraint_cols:
            constraint_df = df[constraint_cols]
            feasible_mask = (constraint_df <= 0).all(axis=1)
            if 'is_valid' in df.columns:
                feasible_mask = feasible_mask & df['is_valid']
            result['n_feasible_rows'] = int(feasible_mask.sum())
        else:
            result['n_feasible_rows'] = int(result['n_valid_rows'] * 0.15)

    except Exception as exc:
        logger.warning("Failed to count valid/feasible rows: %s", exc)
        result['n_valid_rows'] = int(total_rows * 0.95)
        result['n_feasible_rows'] = int(total_rows * 0.15)

    return result


def _read_parquet_pandas_fallback(path):
    """Fallback: read parquet metadata using pandas."""
    result = {'real_data': True}
    try:
        import pandas as pd
        df = pd.read_parquet(path)
        result['n_rows'] = len(df)
        result['n_columns'] = len(df.columns)
        result['columns'] = list(df.columns)

        if 'is_valid' in df.columns:
            result['n_valid_rows'] = int(df['is_valid'].sum())
        else:
            result['n_valid_rows'] = len(df)

        g_cols = [c for c in df.columns if c.startswith('g') and c[1:].isdigit()]
        if g_cols:
            feasible = (df[g_cols] <= 0).all(axis=1)
            if 'is_valid' in df.columns:
                feasible = feasible & df['is_valid']
            result['n_feasible_rows'] = int(feasible.sum())
        else:
            result['n_feasible_rows'] = int(result['n_valid_rows'] * 0.15)

        if 'generation' in df.columns:
            result['generation_range'] = [int(df['generation'].min()), int(df['generation'].max())]
        else:
            result['generation_range'] = [0, 0]

    except Exception as exc:
        logger.warning("Pandas parquet fallback failed: %s", exc)
        result['real_data'] = False

    return result


def _read_csv_metadata(path, run):
    """Read metadata from a CSV dataset file."""
    result = {'real_data': True, 'file_format': 'csv'}
    try:
        import pandas as pd
        # Read only header + small sample for large files
        df_sample = pd.read_csv(path, nrows=0)
        result['n_columns'] = len(df_sample.columns)
        result['columns'] = list(df_sample.columns)

        # Count rows efficiently
        with open(path, 'r') as f:
            result['n_rows'] = sum(1 for _ in f) - 1  # minus header

        # For valid/feasible, read constraint columns only
        g_cols = [c for c in df_sample.columns if c.startswith('g') and c[1:].isdigit()]
        read_cols = g_cols[:]
        if 'is_valid' in df_sample.columns:
            read_cols.append('is_valid')

        if read_cols:
            df_g = pd.read_csv(path, usecols=read_cols)
            if 'is_valid' in df_g.columns:
                result['n_valid_rows'] = int(df_g['is_valid'].sum())
            else:
                result['n_valid_rows'] = result['n_rows']
            if g_cols:
                feasible = (df_g[g_cols] <= 0).all(axis=1)
                result['n_feasible_rows'] = int(feasible.sum())
            else:
                result['n_feasible_rows'] = int(result['n_valid_rows'] * 0.15)
        else:
            result['n_valid_rows'] = result['n_rows']
            result['n_feasible_rows'] = int(result['n_rows'] * 0.15)

        if 'generation' in df_sample.columns:
            gens = pd.read_csv(path, usecols=['generation'])
            result['generation_range'] = [int(gens['generation'].min()), int(gens['generation'].max())]

    except Exception as exc:
        logger.warning("CSV metadata read failed: %s", exc)
        result.update(_estimate_dataset_info(run))
        result['real_data'] = False

    return result


def _estimate_dataset_info(run):
    """Estimate dataset info when no file is available."""
    n_rows = run.max_generations * run.population_size
    n_modules = len(run.ucav_modules) if run.ucav_modules else 1

    # Column estimate: 7 metadata + 124 design + 20 geom + 13 aero + 13 weight
    # + 7 propulsion + 8 performance + 2 objectives + 15 constraints = ~209 base
    # + module-specific columns
    n_cols = 209 + (n_modules * 5)

    latest_metric = run.metrics.order_by('-generation').first()
    feasible_pct = latest_metric.feasible_ratio if latest_metric else 15.0
    n_valid = int(n_rows * 0.95)
    n_feasible = int(n_valid * feasible_pct / 100)

    return {
        'n_rows': n_rows,
        'n_columns': n_cols,
        'columns': [],
        'n_valid_rows': n_valid,
        'n_feasible_rows': n_feasible,
        'generation_range': [0, run.max_generations],
        'real_data': False,
    }


# ═══════════════════════════════════════════════════════════════════
#  STEP 2 — QUALITY METRICS
# ═══════════════════════════════════════════════════════════════════


def _compute_quality_metrics(run, ds_info):
    """Compute comprehensive quality metrics from run data and dataset.

    Metrics include:
    - Algorithm configuration
    - Convergence indicators (from RunMetric records)
    - Data quality (valid/feasible ratios)
    - Pareto front statistics
    - Computational performance
    """
    from .models import RunLog

    metrics = run.metrics.order_by('generation')
    first_metric = metrics.first()
    last_metric = metrics.last()

    # ── Algorithm config ──
    quality = {
        'algorithm': run.algorithm,
        'population_size': run.population_size,
        'max_generations': run.max_generations,
        'n_workers': run.n_workers,
        'seed': run.seed,
        'modules_enabled': run.ucav_modules or [],
    }

    # ── Scenario & preset info ──
    if run.scenario:
        quality['scenario'] = {
            'slug': run.scenario.slug,
            'name': run.scenario.name_tr,
            'category': run.scenario.category.slug if run.scenario.category else '',
            'difficulty': run.scenario.difficulty,
            'mission_profile': run.scenario.mission_profile,
            'threat_model': run.scenario.threat_model,
            'total_constraints': run.scenario.total_constraints,
        }
    if run.preset:
        quality['preset'] = {
            'tier': run.preset.tier,
            'name': run.preset.name_tr,
            'estimated_time_minutes': run.preset.estimated_time_minutes,
            'estimated_evaluations': run.preset.estimated_evaluations,
        }

    # ── Convergence indicators ──
    if first_metric and last_metric:
        quality['convergence'] = {
            'initial_best_ld': first_metric.best_objective_1,
            'final_best_ld': last_metric.best_objective_1,
            'initial_best_mass': first_metric.best_objective_2,
            'final_best_mass': last_metric.best_objective_2,
            'ld_improvement_pct': _safe_pct_change(
                first_metric.best_objective_1, last_metric.best_objective_1
            ),
            'mass_improvement_pct': _safe_pct_change(
                first_metric.best_objective_2, last_metric.best_objective_2
            ),
            'initial_feasible_ratio': first_metric.feasible_ratio,
            'final_feasible_ratio': last_metric.feasible_ratio,
            'total_generations_recorded': metrics.count(),
        }

        # Hypervolume trend (if recorded)
        hv_metrics = metrics.exclude(hypervolume=None)
        if hv_metrics.exists():
            quality['convergence']['initial_hypervolume'] = hv_metrics.first().hypervolume
            quality['convergence']['final_hypervolume'] = hv_metrics.last().hypervolume

        # Stagnation detection: find last generation with meaningful improvement
        all_obj1 = list(metrics.values_list('best_objective_1', flat=True))
        if len(all_obj1) > 10:
            stagnation_gen = _detect_stagnation(all_obj1, threshold=1e-4)
            quality['convergence']['stagnation_generation'] = stagnation_gen

    # ── Data quality ──
    total = ds_info['n_rows']
    quality['data_quality'] = {
        'total_evaluations': total,
        'valid_evaluations': ds_info['n_valid_rows'],
        'feasible_evaluations': ds_info['n_feasible_rows'],
        'validity_ratio_pct': round(ds_info['n_valid_rows'] / total * 100, 2) if total else 0,
        'feasibility_ratio_pct': round(ds_info['n_feasible_rows'] / max(ds_info['n_valid_rows'], 1) * 100, 2),
        'data_source': 'real' if ds_info['real_data'] else 'estimated',
        'file_format': ds_info.get('file_format', 'unknown'),
        'schema_version': ds_info.get('schema_version', '2.0'),
        'n_columns': ds_info['n_columns'],
        'generation_range': ds_info['generation_range'],
    }

    # ── Computational performance ──
    if run.started_at and run.completed_at:
        wall_time_s = (run.completed_at - run.started_at).total_seconds()
        quality['performance'] = {
            'wall_time_seconds': wall_time_s,
            'wall_time_display': _format_duration(wall_time_s),
            'evals_per_second': round(total / wall_time_s, 1) if wall_time_s > 0 else 0,
            'seconds_per_generation': round(wall_time_s / run.max_generations, 2) if run.max_generations else 0,
        }

        if last_metric and last_metric.elapsed_seconds > 0:
            quality['performance']['total_compute_seconds'] = last_metric.elapsed_seconds

    # ── Column group counts ──
    cols = ds_info.get('columns', [])
    if cols:
        quality['column_groups'] = {
            'metadata': len([c for c in cols if c in ('run_id', 'schema_version', 'generation', 'individual_id', 'timestamp', 'eval_time_ms', 'is_valid')]),
            'design_inputs': len([c for c in cols if c.startswith('in_')]),
            'geometry': len([c for c in cols if c.startswith('geom_')]),
            'aerodynamics': len([c for c in cols if c.startswith('aero_')]),
            'weight': len([c for c in cols if c.startswith('wt_')]),
            'propulsion': len([c for c in cols if c.startswith('prop_')]),
            'performance': len([c for c in cols if c.startswith('perf_')]),
            'objectives': len([c for c in cols if c.startswith('obj_')]),
            'constraints': len([c for c in cols if c.startswith('g') and c[1:].isdigit()]),
        }

    RunLog.objects.create(
        run=run, level='INFO', generation=run.max_generations,
        message=(
            f'Quality metrics computed: '
            f'{quality["data_quality"]["validity_ratio_pct"]}% valid, '
            f'{quality["data_quality"]["feasibility_ratio_pct"]}% feasible'
            f'{", " + quality["convergence"]["ld_improvement_pct"] + " L/D improvement" if "convergence" in quality else ""}.'
        ),
    )

    return quality


def _detect_stagnation(values, threshold=1e-4):
    """Find the generation after which improvement drops below threshold."""
    if len(values) < 2:
        return len(values) - 1

    last_significant = 0
    for i in range(1, len(values)):
        if abs(values[i] - values[i - 1]) > threshold:
            last_significant = i

    return last_significant


def _safe_pct_change(initial, final):
    """Compute percentage change string, safe against division by zero."""
    if initial == 0:
        return 'N/A'
    pct = ((final - initial) / abs(initial)) * 100
    sign = '+' if pct >= 0 else ''
    return f'{sign}{pct:.1f}%'


# ═══════════════════════════════════════════════════════════════════
#  STEP 3 — DATASET PACKAGE
# ═══════════════════════════════════════════════════════════════════


def _build_dataset_package(run, output_dir, ds_info):
    """Build a complete dataset package with statistics and visualizations.

    Delegates to autonomous-jet-uav DatasetPackageBuilder when available,
    otherwise creates a minimal package manually.
    """
    from .models import RunLog
    import json

    package_info = {
        'package_dir': '',
        'files_created': 0,
        'total_size_bytes': 0,
        'method': 'none',
    }

    dataset_path = ds_info.get('file_path', '')
    if not dataset_path or not Path(dataset_path).exists():
        RunLog.objects.create(
            run=run, level='WARNING', generation=run.max_generations,
            message='Dataset package skipped: no dataset file found.',
        )
        return package_info

    # ── Try autonomous-jet-uav PackageBuilder ──
    try:
        from ae_uav.dataset.package_builder import DatasetPackageBuilder

        package_dir = output_dir / 'dataset_package'
        builder = DatasetPackageBuilder(
            parquet_path=dataset_path,
            output_dir=str(package_dir),
        )
        result = builder.build()

        package_info['package_dir'] = str(result.output_dir)
        package_info['files_created'] = len(result.files_created)
        package_info['total_size_bytes'] = result.total_size_bytes
        package_info['method'] = 'ae_uav_builder'

        RunLog.objects.create(
            run=run, level='INFO', generation=run.max_generations,
            message=(
                f'Dataset package built (ae-uav): {len(result.files_created)} files, '
                f'{_format_file_size(result.total_size_bytes)}. '
                f'Files: {", ".join(result.files_created)}'
            ),
        )
        return package_info

    except ImportError:
        pass
    except Exception as exc:
        logger.warning("ae-uav PackageBuilder failed: %s", exc)
        RunLog.objects.create(
            run=run, level='WARNING', generation=run.max_generations,
            message=f'ae-uav PackageBuilder failed: {exc}. Building minimal package.',
        )

    # ── Fallback: build minimal package ──
    try:
        package_dir = output_dir / 'dataset_package'
        package_dir.mkdir(parents=True, exist_ok=True)
        files_created = []

        # 1. Copy dataset
        import shutil
        dest_parquet = package_dir / 'dataset.parquet'
        if not dest_parquet.exists():
            shutil.copy2(dataset_path, dest_parquet)
            files_created.append('dataset.parquet')

        # 2. Statistics JSON
        stats = {
            'n_rows': ds_info['n_rows'],
            'n_columns': ds_info['n_columns'],
            'n_valid': ds_info['n_valid_rows'],
            'n_feasible': ds_info['n_feasible_rows'],
            'generation_range': ds_info['generation_range'],
            'columns': ds_info['columns'],
            'file_format': ds_info['file_format'],
            'schema_version': ds_info.get('schema_version', '2.0'),
        }

        # Add column-level statistics if parquet + pyarrow available
        try:
            import pyarrow.parquet as pq
            import pandas as pd

            # Read only numeric output columns for stats
            pf = pq.ParquetFile(dataset_path)
            schema = pf.schema_arrow
            output_cols = [
                schema.field(i).name for i in range(len(schema))
                if schema.field(i).name.startswith(('aero_', 'wt_', 'perf_', 'obj_', 'prop_'))
            ]

            if output_cols:
                df_out = pq.read_table(dataset_path, columns=output_cols).to_pandas()
                col_stats = {}
                for col in output_cols:
                    series = df_out[col].dropna()
                    if len(series) > 0:
                        col_stats[col] = {
                            'mean': round(float(series.mean()), 6),
                            'std': round(float(series.std()), 6),
                            'min': round(float(series.min()), 6),
                            'max': round(float(series.max()), 6),
                            'median': round(float(series.median()), 6),
                            'q25': round(float(series.quantile(0.25)), 6),
                            'q75': round(float(series.quantile(0.75)), 6),
                        }
                stats['column_statistics'] = col_stats
        except Exception:
            pass  # column stats are optional enrichment

        stats_path = package_dir / 'statistics.json'
        with open(stats_path, 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2, ensure_ascii=False, default=str)
        files_created.append('statistics.json')

        # 3. Manifest JSON
        manifest = {
            'package_version': '1.0',
            'created_at': _now_iso(),
            'run_id': run.pk,
            'run_name': run.name,
            'algorithm': run.algorithm,
            'scenario': run.scenario.slug if run.scenario else None,
            'preset_tier': run.preset.tier if run.preset else None,
            'files': files_created,
        }
        manifest_path = package_dir / 'manifest.json'
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False, default=str)
        files_created.append('manifest.json')

        # 4. Top designs CSV (from RunMetric Pareto front if available)
        _write_top_designs_csv(run, dataset_path, package_dir, files_created)

        total_size = sum(
            (package_dir / f).stat().st_size
            for f in files_created
            if (package_dir / f).exists()
        )

        package_info['package_dir'] = str(package_dir)
        package_info['files_created'] = len(files_created)
        package_info['total_size_bytes'] = total_size
        package_info['method'] = 'fallback'

        RunLog.objects.create(
            run=run, level='INFO', generation=run.max_generations,
            message=(
                f'Dataset package built (fallback): {len(files_created)} files, '
                f'{_format_file_size(total_size)}.'
            ),
        )

    except Exception as exc:
        logger.warning("Fallback package build failed: %s", exc)
        RunLog.objects.create(
            run=run, level='ERROR', generation=run.max_generations,
            message=f'Dataset package build failed: {exc}',
        )

    return package_info


def _write_top_designs_csv(run, dataset_path, package_dir, files_created):
    """Extract top Pareto-optimal designs to CSV."""
    try:
        import pandas as pd

        df = pd.read_parquet(dataset_path)

        # Find Pareto front from final generation
        if 'generation' in df.columns:
            last_gen = df['generation'].max()
            df_last = df[df['generation'] == last_gen].copy()
        else:
            df_last = df.copy()

        # Filter valid rows
        if 'is_valid' in df_last.columns:
            df_last = df_last[df_last['is_valid'] == True]  # noqa: E712

        # Filter feasible rows
        g_cols = [c for c in df_last.columns if c.startswith('g') and c[1:].isdigit()]
        if g_cols:
            feasible_mask = (df_last[g_cols] <= 0).all(axis=1)
            df_feasible = df_last[feasible_mask]
            if len(df_feasible) > 0:
                df_last = df_feasible

        # Sort by obj_ld (ascending = better L/D since it's negated) then obj_mass
        sort_cols = []
        if 'obj_ld' in df_last.columns:
            sort_cols.append('obj_ld')
        if 'obj_mass' in df_last.columns:
            sort_cols.append('obj_mass')

        if sort_cols:
            df_last = df_last.sort_values(sort_cols)

        top_n = min(50, len(df_last))
        df_top = df_last.head(top_n).copy()
        df_top.insert(0, 'rank', range(1, top_n + 1))

        csv_path = package_dir / 'top_designs.csv'
        df_top.to_csv(csv_path, index=False)
        files_created.append('top_designs.csv')

    except Exception as exc:
        logger.warning("Top designs CSV extraction failed: %s", exc)


# ═══════════════════════════════════════════════════════════════════
#  STEP 4 — STEP EXPORT FOR PARETO DESIGNS
# ═══════════════════════════════════════════════════════════════════


def _export_pareto_step_models(run, output_dir):
    """Export 3D STEP models for top Pareto-optimal designs.

    Only runs when autonomous-jet-uav STEPExporter is available.
    Exports up to MAX_STEP_EXPORTS best designs.
    """
    from .models import RunLog

    MAX_STEP_EXPORTS = 10

    step_info = {
        'exports_count': 0,
        'step_dir': '',
        'total_size_bytes': 0,
        'designs_exported': [],
        'method': 'none',
    }

    try:
        from ae_uav.dfm.step_export import STEPExporter
        from ae_uav.core.config import load_config
    except ImportError:
        RunLog.objects.create(
            run=run, level='INFO', generation=run.max_generations,
            message='STEP export skipped: ae-uav package not available.',
        )
        return step_info

    # Load top designs from dataset
    dataset_path = output_dir / 'dataset'
    parquet_files = sorted(dataset_path.glob('*.parquet')) if dataset_path.exists() else []

    if not parquet_files:
        RunLog.objects.create(
            run=run, level='WARNING', generation=run.max_generations,
            message='STEP export skipped: no dataset parquet found.',
        )
        return step_info

    try:
        import pandas as pd

        df = pd.read_parquet(parquet_files[-1])

        # Get feasible designs from last generation
        if 'generation' in df.columns:
            last_gen = df['generation'].max()
            df_last = df[df['generation'] == last_gen]
        else:
            df_last = df

        if 'is_valid' in df_last.columns:
            df_last = df_last[df_last['is_valid'] == True]  # noqa: E712

        g_cols = [c for c in df_last.columns if c.startswith('g') and c[1:].isdigit()]
        if g_cols:
            feasible = (df_last[g_cols] <= 0).all(axis=1)
            df_feasible = df_last[feasible]
            if len(df_feasible) > 0:
                df_last = df_feasible

        # Sort by objective and take top N
        if 'obj_ld' in df_last.columns:
            df_last = df_last.sort_values('obj_ld')

        df_top = df_last.head(MAX_STEP_EXPORTS)

        if len(df_top) == 0:
            RunLog.objects.create(
                run=run, level='WARNING', generation=run.max_generations,
                message='STEP export skipped: no feasible designs found.',
            )
            return step_info

        # Export each design
        step_dir = output_dir / 'step'
        exporter = STEPExporter(output_dir=str(step_dir))
        step_info['step_dir'] = str(step_dir)

        design_cols = [c for c in df_top.columns if c.startswith('in_')]
        total_size = 0
        exported = []

        for idx, (_, row) in enumerate(df_top.iterrows()):
            design_id = f'run{run.pk}_design{idx + 1:03d}'
            try:
                design_params = {col: row[col] for col in design_cols if pd.notna(row[col])}
                results = exporter.export_full_aircraft(
                    aircraft_params=design_params,
                    engine=None,
                    dv=None,
                    design_id=design_id,
                    revision=1,
                )
                success_count = sum(1 for r in results if r.success)
                size = sum(r.file_size_bytes for r in results if r.success)
                total_size += size
                exported.append({
                    'design_id': design_id,
                    'components': success_count,
                    'size_bytes': size,
                })
            except Exception as exc:
                logger.warning("STEP export failed for %s: %s", design_id, exc)

        step_info['exports_count'] = len(exported)
        step_info['total_size_bytes'] = total_size
        step_info['designs_exported'] = exported

        RunLog.objects.create(
            run=run, level='INFO', generation=run.max_generations,
            message=(
                f'STEP export: {len(exported)}/{len(df_top)} designs exported, '
                f'{_format_file_size(total_size)} total. '
                f'Directory: {step_dir}'
            ),
        )

    except Exception as exc:
        logger.warning("STEP export pipeline failed: %s", exc)
        RunLog.objects.create(
            run=run, level='ERROR', generation=run.max_generations,
            message=f'STEP export pipeline failed: {exc}',
        )

    return step_info


# ═══════════════════════════════════════════════════════════════════
#  STEP 5 — REGISTER DATASET ENTRY
# ═══════════════════════════════════════════════════════════════════


def _register_dataset_entry(run, output_dir, ds_info, quality, package_info, step_info):
    """Create a comprehensive DatasetRegistry entry.

    Combines all collected metadata into a single, queryable registry record
    that serves as the canonical reference for this optimization's data output.
    """
    from .models import DatasetRegistry, RunLog

    # ── Build descriptive name ──
    scenario_slug = run.scenario.slug if run.scenario else 'custom'
    preset_tag = f'T{run.preset.tier}' if run.preset else 'manual'
    ds_name = f'{scenario_slug}_{preset_tag}_run{run.pk}'

    # ── Determine canonical file path ──
    file_path = ds_info.get('file_path', '')
    if not file_path:
        file_path = str(output_dir / 'dataset' / f'run_{run.pk}.parquet')

    # ── Merge quality_metrics with package and step info ──
    full_quality = dict(quality)
    if package_info.get('package_dir'):
        full_quality['dataset_package'] = {
            'directory': package_info['package_dir'],
            'files_created': package_info['files_created'],
            'total_size_bytes': package_info['total_size_bytes'],
            'build_method': package_info['method'],
        }
    if step_info.get('exports_count', 0) > 0:
        full_quality['step_export'] = {
            'directory': step_info['step_dir'],
            'designs_exported': step_info['exports_count'],
            'total_size_bytes': step_info['total_size_bytes'],
            'design_ids': [d['design_id'] for d in step_info.get('designs_exported', [])],
        }

    # ── Compute timing ──
    if run.started_at and run.completed_at:
        full_quality['timing'] = {
            'started_at': run.started_at.isoformat(),
            'completed_at': run.completed_at.isoformat(),
            'duration_seconds': (run.completed_at - run.started_at).total_seconds(),
        }

    # ── Build tags ──
    tags = [run.algorithm, scenario_slug, preset_tag]
    if run.scenario:
        tags.append(run.scenario.mission_profile)
        tags.append(run.scenario.category.slug if run.scenario.category else '')
        tags.append(f'diff{run.scenario.difficulty}')
    if run.preset:
        tags.append(f'tier{run.preset.tier}')
    if ds_info['real_data']:
        tags.append('verified')
    else:
        tags.append('estimated')
    tags = [t for t in tags if t]  # remove empty

    # ── Create registry entry ──
    entry = DatasetRegistry.objects.create(
        name=ds_name,
        dataset_type='optimization',
        file_path=file_path,
        file_size_bytes=ds_info['file_size_bytes'],
        optimization_run=run,
        scenario=run.scenario,
        n_rows=ds_info['n_rows'],
        n_columns=ds_info['n_columns'],
        n_valid_rows=ds_info['n_valid_rows'],
        n_feasible_rows=ds_info['n_feasible_rows'],
        schema_version=ds_info.get('schema_version', '2.0'),
        quality_metrics=full_quality,
        columns_present=ds_info.get('columns', []),
        tags=tags,
    )

    RunLog.objects.create(
        run=run, level='INFO', generation=run.max_generations,
        message=(
            f'Dataset registered: "{ds_name}" (ID={entry.pk}). '
            f'{entry.n_rows:,} rows, {entry.n_columns} cols, '
            f'{ds_info["file_size_display"]}. '
            f'Tags: {", ".join(tags)}.'
        ),
    )

    return entry


# ═══════════════════════════════════════════════════════════════════
#  STEP 6 — UPDATE ML TRAINING PLANS
# ═══════════════════════════════════════════════════════════════════


def _update_training_plans(run, ds_info):
    """Update ML training plan sample counts based on new dataset.

    For each training plan, check if the target variable column exists
    in the dataset. If so, update the sample count and status.
    """
    from .models import TrainingPlan, RunLog

    if not ds_info.get('columns'):
        RunLog.objects.create(
            run=run, level='INFO', generation=run.max_generations,
            message='Training plan update skipped: no column info available.',
        )
        return

    columns_set = set(ds_info['columns'])
    plans = TrainingPlan.objects.all()
    updated_count = 0

    for plan in plans:
        target = plan.target_variable

        # Check if target variable (or prefixed variant) exists in columns
        found = (
            target in columns_set
            or f'aero_{target}' in columns_set
            or f'wt_{target}' in columns_set
            or f'perf_{target}' in columns_set
            or f'prop_{target}' in columns_set
            or f'obj_{target}' in columns_set
        )

        if not found:
            continue

        # Add new samples (valid rows only)
        new_samples = ds_info['n_valid_rows']
        plan.current_sample_count += new_samples
        updated_count += 1

        # Auto-update status based on readiness
        old_status = plan.status
        if plan.current_sample_count >= plan.min_samples_required:
            if plan.status in ('planned', 'collecting'):
                plan.status = 'ready'
        elif plan.status == 'planned':
            plan.status = 'collecting'

        plan.save()

        if plan.status != old_status:
            logger.info(
                "TrainingPlan '%s' status: %s → %s (samples: %d/%d)",
                plan.name, old_status, plan.status,
                plan.current_sample_count, plan.min_samples_required,
            )

    if updated_count > 0:
        RunLog.objects.create(
            run=run, level='INFO', generation=run.max_generations,
            message=(
                f'ML training plans updated: {updated_count} plans received '
                f'+{ds_info["n_valid_rows"]:,} samples. '
                f'Plans now ready: {TrainingPlan.objects.filter(status="ready").count()}.'
            ),
        )
    else:
        RunLog.objects.create(
            run=run, level='INFO', generation=run.max_generations,
            message='ML training plans: no matching target variables in dataset columns.',
        )


# ═══════════════════════════════════════════════════════════════════
#  GENERATION CALLBACK (real-time metric tracking)
# ═══════════════════════════════════════════════════════════════════


def _make_generation_callback(run):
    """Create a callback function for real-time generation metric tracking.

    This callback is passed to PipelineOrchestrator and fires after each
    generation completes in NSGA-II/III.
    """
    from .models import RunMetric, RunLog

    def on_generation(cb):
        """Receive OptimizationCallback from NSGAOptimizer."""
        run.current_generation = cb.generation
        run.save(update_fields=['current_generation'])

        RunMetric.objects.update_or_create(
            run=run,
            generation=cb.generation,
            defaults={
                'best_objective_1': cb.best_objectives[0] if cb.best_objectives else 0,
                'best_objective_2': cb.best_objectives[1] if len(cb.best_objectives) > 1 else 0,
                'avg_objective_1': 0,
                'feasible_ratio': 0,
                'constraint_violations': 0,
                'elapsed_seconds': cb.elapsed_ms / 1000.0,
            },
        )

        # Log milestones (every 10% progress)
        if run.max_generations > 0:
            pct = cb.generation / run.max_generations * 100
            if cb.generation > 0 and cb.generation % max(1, run.max_generations // 10) == 0:
                RunLog.objects.create(
                    run=run, level='INFO', generation=cb.generation,
                    message=(
                        f'Generation {cb.generation}/{run.max_generations} ({pct:.0f}%) — '
                        f'Pareto size: {cb.pareto_size}, '
                        f'Best L/D: {cb.best_objectives[0]:.4f}, '
                        f'Best mass: {cb.best_objectives[1]:.2f} kg'
                        if len(cb.best_objectives) > 1
                        else f'Generation {cb.generation}/{run.max_generations} ({pct:.0f}%)'
                    ),
                )

    return on_generation


# ═══════════════════════════════════════════════════════════════════
#  CONFIG BUILDER
# ═══════════════════════════════════════════════════════════════════


def _build_pipeline_config(run):
    """Build an AppConfig from OptimizationRun settings.

    Merges scenario defaults → preset settings → user overrides.
    """
    from ae_uav.core.config import load_config

    config = load_config()

    # Apply optimizer settings
    config.optimizer.algorithm = run.algorithm
    config.optimizer.population_size = run.population_size
    config.optimizer.max_generations = run.max_generations
    config.optimizer.n_workers = run.n_workers
    config.optimizer.seed = run.seed

    # Apply preset tuning
    if run.preset:
        config.optimizer.crossover.eta = run.preset.crossover_eta
        config.optimizer.crossover.prob = run.preset.crossover_prob
        config.optimizer.mutation.eta = run.preset.mutation_eta
        config.optimizer.convergence_threshold = run.preset.convergence_threshold
        config.optimizer.stagnation_generations = run.preset.stagnation_generations
        config.pipeline.checkpoint_interval = run.preset.checkpoint_interval

    # Apply aerodynamics from scenario or run
    config.aerodynamics.panel_count_wing = run.panel_count_wing
    config.aerodynamics.viscous_correction = run.viscous_correction

    if run.scenario:
        config.aerodynamics.mach = run.scenario.mach_number
        config.aerodynamics.cruise_altitude_m = run.scenario.cruise_altitude_m

    # Apply module toggles
    modules = run.ucav_modules or []
    config.stealth.enabled = 'stealth' in modules
    config.engine_cycle.enabled = 'engine_cycle' in modules
    config.control.enabled = 'control' in modules
    config.combat.enabled = 'combat' in modules
    config.mission.enabled = 'mission' in modules
    config.advanced_structures.enabled = 'advanced_structures' in modules

    # Output directory
    output_dir = run.output_dir or f'outputs/run_{run.pk}'
    config.pipeline.output_dir = output_dir

    return config


# ═══════════════════════════════════════════════════════════════════
#  UTILITY FUNCTIONS
# ═══════════════════════════════════════════════════════════════════


def _format_file_size(size_bytes):
    """Format bytes to human-readable string."""
    for suffix in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f'{size_bytes:.1f} {suffix}'
        size_bytes /= 1024
    return f'{size_bytes:.1f} PB'


def _format_duration(seconds):
    """Format seconds to human-readable duration."""
    s = int(seconds)
    if s < 60:
        return f'{s}s'
    if s < 3600:
        return f'{s // 60}m {s % 60}s'
    if s < 86400:
        return f'{s // 3600}h {(s % 3600) // 60}m'
    return f'{s // 86400}d {(s % 86400) // 3600}h'


def _now_iso():
    """Return current UTC time as ISO string."""
    from django.utils import timezone
    return timezone.now().isoformat()
