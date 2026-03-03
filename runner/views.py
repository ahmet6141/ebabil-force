"""Runner views — optimization run management, scenarios, training, datasets, progress."""

import logging

from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import WizardConfigForm
from .models import (
    DatasetRegistry,
    MissionScenario,
    OptimizationPreset,
    OptimizationRun,
    ProjectProgress,
    RunLog,
    RunMetric,
    ScenarioCategory,
    TrainingPlan,
    TrainingRun,
    UpdateLog,
)

logger = logging.getLogger(__name__)


# ── Configure (4-Step Wizard) ─────────────────────────────────


def configure(request):
    """GET: show 4-step wizard. POST: create run from wizard data."""
    categories = ScenarioCategory.objects.prefetch_related('scenarios').all()
    presets = OptimizationPreset.objects.filter(is_active=True)
    all_scenarios = MissionScenario.objects.filter(is_active=True).select_related('category')

    form = WizardConfigForm()

    if request.method == 'POST':
        form = WizardConfigForm(request.POST)
        if form.is_valid():
            scenario = form.cleaned_data['scenario']
            preset = form.cleaned_data['preset']

            # Use overrides if provided, else fall back to preset/scenario defaults
            algorithm = form.cleaned_data.get('algorithm') or preset.algorithm
            population_size = form.cleaned_data.get('population_size') or preset.population_size
            max_generations = form.cleaned_data.get('max_generations') or preset.max_generations
            n_workers = form.cleaned_data.get('n_workers')
            if n_workers is None:
                n_workers = preset.n_workers
            seed = form.cleaned_data.get('seed')
            if seed is None:
                seed = preset.seed
            panel_count_wing = form.cleaned_data.get('panel_count_wing') or scenario.panel_count_wing
            viscous_correction = form.cleaned_data.get('viscous_correction') or scenario.viscous_correction

            # Build module list from form toggles or scenario defaults
            modules = []
            module_fields = [
                'mod_stealth', 'mod_engine_cycle', 'mod_control',
                'mod_combat', 'mod_mission', 'mod_advanced_structures',
            ]
            has_module_override = any(
                form.cleaned_data.get(f) for f in module_fields
            )
            if has_module_override:
                for field in module_fields:
                    if form.cleaned_data.get(field):
                        modules.append(field.replace('mod_', ''))
            else:
                modules = scenario.enabled_modules

            run = OptimizationRun.objects.create(
                name=form.cleaned_data['name'],
                scenario=scenario,
                preset=preset,
                algorithm=algorithm,
                population_size=population_size,
                max_generations=max_generations,
                n_workers=n_workers,
                seed=seed,
                panel_count_wing=panel_count_wing,
                viscous_correction=viscous_correction,
                ucav_modules=modules,
                status='configuring',
            )

            RunLog.objects.create(
                run=run,
                level='INFO',
                message=(
                    f'Run configured: scenario="{scenario.name_tr}", '
                    f'preset=Tier {preset.tier}, algorithm={algorithm}, '
                    f'pop={population_size}, gen={max_generations}, '
                    f'modules={modules}'
                ),
                generation=0,
            )

            logger.info(
                "OptimizationRun %d created: %s (scenario=%s, preset=T%d)",
                run.pk, run.name, scenario.slug, preset.tier,
            )
            return redirect('runner:status', run_id=run.pk)
        else:
            logger.warning("WizardConfigForm validation failed: %s", form.errors)

    context = {
        'categories': categories,
        'presets': presets,
        'scenarios': all_scenarios,
        'form': form,
    }
    return render(request, 'runner/configure.html', context)


# ── Launch ────────────────────────────────────────────────────


@require_POST
def launch(request):
    """Queue a run for execution and dispatch Celery task."""
    run_id = request.POST.get('run_id')
    run = get_object_or_404(OptimizationRun, pk=run_id)

    # Only allow launch from valid states
    launchable_states = ('configuring', 'failed', 'cancelled')
    if run.status not in launchable_states:
        RunLog.objects.create(
            run=run,
            level='WARNING',
            message=f'Launch rejected: run is in "{run.get_status_display()}" state.',
            generation=run.current_generation,
        )
        return redirect('runner:status', run_id=run.pk)

    # Reset error state for re-launch
    if run.status in ('failed', 'cancelled'):
        run.error_message = ''
        run.current_generation = 0

    run.status = 'queued'
    run.started_at = timezone.now()
    run.completed_at = None
    run.save()

    RunLog.objects.create(
        run=run,
        level='INFO',
        message=(
            f'Run queued for execution. '
            f'Algorithm={run.algorithm}, pop={run.population_size}, gen={run.max_generations}.'
        ),
        generation=0,
    )

    # Dispatch Celery task
    try:
        from .tasks import run_optimization
        result = run_optimization.delay(run.pk)
        run.celery_task_id = result.id
        run.save(update_fields=['celery_task_id'])

        RunLog.objects.create(
            run=run,
            level='INFO',
            message=f'Celery task dispatched: {result.id}',
            generation=0,
        )
        logger.info("Celery task %s dispatched for run %d", result.id, run.pk)
    except Exception as exc:
        # Celery broker might not be running — log but don't fail
        logger.warning("Celery dispatch failed for run %d: %s", run.pk, exc)
        RunLog.objects.create(
            run=run,
            level='WARNING',
            message=f'Celery dispatch failed: {exc}. Task will need manual execution.',
            generation=0,
        )

    return redirect('runner:status', run_id=run.pk)


# ── Status ────────────────────────────────────────────────────


def status(request, run_id):
    """Show the HUD panel for a specific optimization run."""
    run = get_object_or_404(
        OptimizationRun.objects.select_related('scenario', 'preset'),
        pk=run_id,
    )
    logs = run.logs.order_by('-timestamp')[:50]
    latest_metric = run.metrics.order_by('-generation').first()

    # ── Real constraint group data ──
    constraint_groups = _build_constraint_groups(run, latest_metric)

    # ── Elapsed time calculation ──
    elapsed_seconds = 0
    if run.started_at:
        end = run.completed_at or timezone.now()
        elapsed_seconds = (end - run.started_at).total_seconds()

    elapsed_str = _format_hms(elapsed_seconds)

    # ── ETA calculation with smoothing ──
    eta_str = _compute_eta(run, elapsed_seconds)

    # ── Evals/sec throughput ──
    evals_done = run.current_generation * run.population_size
    evals_per_sec = round(evals_done / elapsed_seconds, 1) if elapsed_seconds > 1 else 0

    status_css_map = {
        'configuring': 'pending',
        'queued': 'pending',
        'running': 'running',
        'completed': 'completed',
        'failed': 'failed',
        'cancelled': 'failed',
    }

    context = {
        'run': run,
        'logs': logs,
        'latest_metric': latest_metric,
        'constraint_groups': constraint_groups,
        'elapsed_str': elapsed_str,
        'eta_str': eta_str,
        'evals_done': evals_done,
        'evals_per_sec': evals_per_sec,
        'status_css': status_css_map.get(run.status, 'pending'),
    }
    return render(request, 'runner/status.html', context)


def _build_constraint_groups(run, latest_metric):
    """Build real constraint satisfaction data from scenario and metrics.

    Uses the scenario's module configuration to determine which constraint
    groups are active, and the latest RunMetric to estimate satisfaction.
    """
    # Base constraint groups with expected totals per module
    groups = [
        {'name': 'Geometri', 'key': 'geometry', 'total': 14, 'always': True},
        {'name': 'Yapisal', 'key': 'structural', 'total': 13, 'always': True},
        {'name': 'Stealth', 'key': 'stealth', 'total': 19, 'module': 'stealth'},
        {'name': 'Motor', 'key': 'engine', 'total': 6, 'module': 'engine_cycle'},
        {'name': 'Kontrol', 'key': 'control', 'total': 8, 'module': 'control'},
        {'name': 'Gorev', 'key': 'mission', 'total': 8, 'module': 'mission'},
        {'name': 'Muharebe', 'key': 'combat', 'total': 8, 'module': 'combat'},
    ]

    active_modules = set(run.ucav_modules or [])
    result = []

    for g in groups:
        if not g.get('always') and g.get('module') not in active_modules:
            continue

        total = g['total']

        # Compute satisfied count from latest metric data
        if latest_metric:
            feasible = latest_metric.feasible_ratio / 100.0
            violations = latest_metric.constraint_violations
            # Proportional estimate per group
            satisfied = max(0, int(total * feasible))
            if violations > 0:
                satisfied = max(0, total - max(1, violations // max(1, len(result) + 1)))
        else:
            satisfied = 0

        pct = round(satisfied / total * 100) if total > 0 else 0
        css = 'ok' if pct >= 80 else 'partial' if pct >= 50 else 'critical'

        result.append({
            'name': g['name'],
            'satisfied': satisfied,
            'total': total,
            'pct': pct,
            'css': css,
        })

    return result


def _format_hms(seconds):
    """Format seconds as HH:MM:SS string."""
    s = int(seconds)
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def _compute_eta(run, elapsed_seconds):
    """Compute ETA using weighted average of recent generation speeds."""
    if run.progress_pct <= 0 or elapsed_seconds <= 0:
        return '--:--:--'

    # Try to compute from last 10 metric intervals for better accuracy
    recent_metrics = list(
        run.metrics.order_by('-generation').values_list('elapsed_seconds', flat=True)[:10]
    )

    if len(recent_metrics) >= 2:
        # Use recent generation speed for extrapolation
        intervals = [
            recent_metrics[i] - recent_metrics[i + 1]
            for i in range(len(recent_metrics) - 1)
            if recent_metrics[i] > recent_metrics[i + 1]
        ]
        if intervals:
            avg_gen_time = sum(intervals) / len(intervals)
            remaining_gens = run.max_generations - run.current_generation
            eta_seconds = remaining_gens * avg_gen_time
            return _format_hms(eta_seconds)

    # Fallback: linear extrapolation
    eta_seconds = elapsed_seconds / run.progress_pct * (100 - run.progress_pct)
    return _format_hms(eta_seconds)


# ── Cancel ────────────────────────────────────────────────────


@require_POST
def cancel(request, run_id):
    """Cancel a running or queued optimization with Celery task revocation."""
    run = get_object_or_404(OptimizationRun, pk=run_id)

    if run.status not in ('queued', 'running'):
        return redirect('runner:status', run_id=run.pk)

    old_status = run.status
    run.status = 'cancelled'
    run.completed_at = timezone.now()
    run.save()

    RunLog.objects.create(
        run=run,
        level='WARNING',
        message=f'Run cancelled (was: {old_status}). Generation: {run.current_generation}/{run.max_generations}.',
        generation=run.current_generation,
    )

    # Revoke Celery task if running
    if run.celery_task_id:
        try:
            from celery import current_app
            current_app.control.revoke(run.celery_task_id, terminate=True, signal='SIGTERM')
            RunLog.objects.create(
                run=run,
                level='INFO',
                message=f'Celery task {run.celery_task_id} revoked.',
                generation=run.current_generation,
            )
            logger.info("Celery task %s revoked for run %d", run.celery_task_id, run.pk)
        except Exception as exc:
            logger.warning("Celery revoke failed for run %d: %s", run.pk, exc)
            RunLog.objects.create(
                run=run,
                level='WARNING',
                message=f'Celery revoke failed: {exc}',
                generation=run.current_generation,
            )

    return redirect('runner:status', run_id=run.pk)


# ── History ───────────────────────────────────────────────────


def history(request):
    """List past optimization runs with filtering, stats, and pagination."""
    qs = OptimizationRun.objects.select_related('scenario', 'preset').order_by('-created_at')

    # ── Filters ──
    status_filter = request.GET.get('status', '')
    algorithm_filter = request.GET.get('algorithm', '')
    scenario_filter = request.GET.get('scenario', '')
    search = request.GET.get('q', '').strip()

    if status_filter:
        qs = qs.filter(status=status_filter)
    if algorithm_filter:
        qs = qs.filter(algorithm=algorithm_filter)
    if scenario_filter:
        qs = qs.filter(scenario__slug=scenario_filter)
    if search:
        qs = qs.filter(Q(name__icontains=search) | Q(scenario__name_tr__icontains=search))

    # ── Aggregate stats ──
    all_runs = OptimizationRun.objects.all()
    stats = {
        'total': all_runs.count(),
        'completed': all_runs.filter(status='completed').count(),
        'failed': all_runs.filter(status='failed').count(),
        'running': all_runs.filter(status='running').count(),
        'queued': all_runs.filter(status='queued').count(),
    }
    stats['success_rate'] = (
        round(stats['completed'] / stats['total'] * 100, 1) if stats['total'] > 0 else 0
    )

    # ── Pagination ──
    paginator = Paginator(qs, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    # ── Filter option lists ──
    scenario_options = (
        MissionScenario.objects.filter(is_active=True)
        .values_list('slug', 'name_tr')
        .order_by('name_tr')
    )

    context = {
        'runs': page_obj,
        'page_obj': page_obj,
        'stats': stats,
        'filter_status': status_filter,
        'filter_algorithm': algorithm_filter,
        'filter_scenario': scenario_filter,
        'filter_search': search,
        'status_choices': OptimizationRun.RUN_STATUS,
        'algorithm_choices': [('nsga2', 'NSGA-II'), ('nsga3', 'NSGA-III')],
        'scenario_options': scenario_options,
    }
    return render(request, 'runner/history.html', context)


# ── Scenarios ─────────────────────────────────────────────────


def scenarios(request):
    """Browse all mission scenarios by category."""
    categories = ScenarioCategory.objects.prefetch_related('scenarios').all()
    all_scenarios = MissionScenario.objects.filter(is_active=True).select_related('category')

    # Filters
    category_slug = request.GET.get('category', '')
    difficulty = request.GET.get('difficulty', '')
    search = request.GET.get('q', '').strip()

    filtered = all_scenarios
    if category_slug:
        filtered = filtered.filter(category__slug=category_slug)
    if difficulty:
        try:
            filtered = filtered.filter(difficulty=int(difficulty))
        except (ValueError, TypeError):
            pass
    if search:
        filtered = filtered.filter(
            Q(name_tr__icontains=search) | Q(description_tr__icontains=search)
        )

    # Usage statistics per scenario
    scenario_usage = dict(
        OptimizationRun.objects.filter(scenario__isnull=False)
        .values_list('scenario')
        .annotate(count=Count('pk'))
        .values_list('scenario', 'count')
    )

    context = {
        'categories': categories,
        'scenarios': filtered,
        'scenario_usage': scenario_usage,
        'filter_category': category_slug,
        'filter_difficulty': difficulty,
        'filter_search': search,
    }
    return render(request, 'runner/scenarios.html', context)


# ── Training ──────────────────────────────────────────────────


def training(request):
    """ML training dashboard — plans + runs."""
    plans = TrainingPlan.objects.all()
    recent_runs = TrainingRun.objects.select_related('plan').order_by('-started_at')[:20]

    # Group plans by status for kanban display
    status_groups = {
        'planned': plans.filter(status='planned'),
        'collecting': plans.filter(status='collecting'),
        'ready': plans.filter(status='ready'),
        'training': plans.filter(status='training'),
        'completed': plans.filter(status='completed'),
        'failed': plans.filter(status='failed'),
    }

    # Summary metrics
    total_plans = plans.count()
    total_samples = plans.aggregate(total=Sum('current_sample_count'))['total'] or 0
    ready_count = plans.filter(status='ready').count()
    best_r2 = plans.exclude(best_r2_score=None).order_by('-best_r2_score').first()

    context = {
        'plans': plans,
        'recent_runs': recent_runs,
        'status_groups': status_groups,
        'total_plans': total_plans,
        'total_samples': total_samples,
        'ready_count': ready_count,
        'best_r2': best_r2,
    }
    return render(request, 'runner/training.html', context)


# ── Datasets ──────────────────────────────────────────────────


def datasets(request):
    """Dataset registry — browse and filter saved datasets."""
    qs = DatasetRegistry.objects.select_related('optimization_run', 'scenario').all()

    dataset_type = request.GET.get('type', '')
    search = request.GET.get('q', '').strip()

    if dataset_type:
        qs = qs.filter(dataset_type=dataset_type)
    if search:
        qs = qs.filter(name__icontains=search)

    total_rows = qs.aggregate(total=Sum('n_rows'))['total'] or 0
    total_size = qs.aggregate(total=Sum('file_size_bytes'))['total'] or 0
    total_feasible = qs.aggregate(total=Sum('n_feasible_rows'))['total'] or 0

    context = {
        'datasets': qs,
        'filter_type': dataset_type,
        'filter_search': search,
        'total_rows': total_rows,
        'total_feasible': total_feasible,
        'total_size_mb': round(total_size / (1024 * 1024), 1) if total_size else 0,
        'dataset_count': qs.count(),
        'type_choices': DatasetRegistry.DATASET_TYPES,
    }
    return render(request, 'runner/datasets.html', context)


# ── Progress ──────────────────────────────────────────────────


def progress(request):
    """Project progress dashboard — module completion tracking."""
    modules = ProjectProgress.objects.all()

    agg = modules.aggregate(
        total=Sum('total_features'),
        completed=Sum('completed_features'),
        in_progress=Sum('in_progress_features'),
    )
    total_features = agg['total'] or 0
    completed_features = agg['completed'] or 0
    in_progress_features = agg['in_progress'] or 0

    overall_pct = round(completed_features / total_features * 100, 1) if total_features > 0 else 0

    # Health breakdown
    high_modules = modules.filter(completion_pct__gte=80).count()
    mid_modules = modules.filter(completion_pct__gte=40, completion_pct__lt=80).count()
    low_modules = modules.filter(completion_pct__lt=40).count()

    context = {
        'modules': modules,
        'total_features': total_features,
        'completed_features': completed_features,
        'in_progress_features': in_progress_features,
        'overall_pct': overall_pct,
        'high_modules': high_modules,
        'mid_modules': mid_modules,
        'low_modules': low_modules,
    }
    return render(request, 'runner/progress.html', context)


# ── Update Log ────────────────────────────────────────────────


def updatelog(request):
    """Guncelleme gunlugu — proje degisiklik takibi."""
    logs = UpdateLog.objects.filter(is_published=True)

    category = request.GET.get('category', '')
    if category:
        logs = logs.filter(category=category)

    search = request.GET.get('q', '').strip()
    if search:
        logs = logs.filter(
            Q(title_tr__icontains=search) | Q(description_tr__icontains=search)
        )

    paginator = Paginator(logs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    # Summary stats
    all_logs = UpdateLog.objects.filter(is_published=True)
    total_updates = all_logs.count()
    latest_version = all_logs.first()

    context = {
        'logs': page_obj,
        'page_obj': page_obj,
        'total_updates': total_updates,
        'latest_version': latest_version.version if latest_version else '-',
        'filter_category': category,
        'filter_search': search,
        'category_choices': UpdateLog.CATEGORY_CHOICES,
    }
    return render(request, 'runner/updatelog.html', context)


# ═══════════════════════════════════════════════════════════════
#  JSON APIs
# ═══════════════════════════════════════════════════════════════


def api_metrics(request, run_id):
    """Return JSON of RunMetric data for Chart.js convergence plots."""
    run = get_object_or_404(OptimizationRun, pk=run_id)

    # Optional generation range filter for large datasets
    gen_from = request.GET.get('from')
    gen_to = request.GET.get('to')

    metrics = run.metrics.order_by('generation')
    if gen_from:
        try:
            metrics = metrics.filter(generation__gte=int(gen_from))
        except (ValueError, TypeError):
            pass
    if gen_to:
        try:
            metrics = metrics.filter(generation__lte=int(gen_to))
        except (ValueError, TypeError):
            pass

    values = metrics.values(
        'generation', 'best_objective_1', 'best_objective_2',
        'avg_objective_1', 'feasible_ratio', 'hypervolume',
        'constraint_violations', 'elapsed_seconds',
    )

    data = {
        'run_id': run.pk,
        'run_name': run.name,
        'status': run.status,
        'total_generations': run.max_generations,
        'current_generation': run.current_generation,
        'generations': [],
        'best_ld': [],
        'best_mass': [],
        'avg_ld': [],
        'feasible_ratio': [],
        'hypervolume': [],
        'constraint_violations': [],
        'elapsed': [],
    }
    for m in values:
        data['generations'].append(m['generation'])
        data['best_ld'].append(m['best_objective_1'])
        data['best_mass'].append(m['best_objective_2'])
        data['avg_ld'].append(m['avg_objective_1'])
        data['feasible_ratio'].append(m['feasible_ratio'])
        data['hypervolume'].append(m['hypervolume'])
        data['constraint_violations'].append(m['constraint_violations'])
        data['elapsed'].append(m['elapsed_seconds'])

    return JsonResponse(data)


def api_scenarios(request):
    """Return JSON list of all active scenarios."""
    scenarios_qs = MissionScenario.objects.filter(is_active=True).select_related('category')
    data = []
    for s in scenarios_qs:
        data.append({
            'id': s.pk,
            'name_tr': s.name_tr,
            'name_en': s.name_en,
            'slug': s.slug,
            'category': s.category.name_tr,
            'category_slug': s.category.slug,
            'category_icon': s.category.icon,
            'category_color': s.category.color,
            'difficulty': s.difficulty,
            'mission_profile': s.mission_profile,
            'mach_number': s.mach_number,
            'cruise_altitude_m': s.cruise_altitude_m,
            'icon': s.icon,
            'enabled_modules': s.enabled_modules,
            'enabled_module_count': s.enabled_module_count,
            'total_constraints': s.total_constraints,
            'recommended_algorithm': s.recommended_algorithm,
            'recommended_population': s.recommended_population,
            'recommended_generations': s.recommended_generations,
        })
    return JsonResponse({'scenarios': data})


def api_scenario_detail(request, scenario_id):
    """Return full scenario detail as JSON (for wizard step 3)."""
    s = get_object_or_404(MissionScenario, pk=scenario_id)
    data = {
        'id': s.pk,
        'name_tr': s.name_tr,
        'name_en': s.name_en,
        'slug': s.slug,
        'category': s.category.name_tr,
        'description_tr': s.description_tr,
        'difficulty': s.difficulty,
        'mission_profile': s.get_mission_profile_display(),
        'mission_profile_key': s.mission_profile,
        'parameter_bounds_preset': s.get_parameter_bounds_preset_display(),
        'engine_preset': s.get_engine_preset_display(),
        'threat_model': s.get_threat_model_display(),
        'mach_number': s.mach_number,
        'cruise_altitude_m': s.cruise_altitude_m,
        'panel_count_wing': s.panel_count_wing,
        'viscous_correction': s.viscous_correction,
        'enabled_modules': s.enabled_modules,
        'total_constraints': s.total_constraints,
        'recommended_algorithm': s.recommended_algorithm,
        'recommended_population': s.recommended_population,
        'recommended_generations': s.recommended_generations,
        'variable_overrides': s.variable_overrides,
        'frozen_variables': s.frozen_variables,
        'priority_constraints': s.priority_constraints,
        'mission_parameters': s.mission_parameters,
        'expected_outputs': s.expected_outputs,
        'mod_stealth': s.mod_stealth,
        'mod_engine_cycle': s.mod_engine_cycle,
        'mod_control': s.mod_control,
        'mod_combat': s.mod_combat,
        'mod_mission': s.mod_mission,
        'mod_advanced_structures': s.mod_advanced_structures,
    }
    return JsonResponse(data)


def api_presets(request):
    """Return JSON list of all active presets."""
    presets_qs = OptimizationPreset.objects.filter(is_active=True)
    data = []
    for p in presets_qs:
        data.append({
            'id': p.pk,
            'name_tr': p.name_tr,
            'name_en': p.name_en,
            'slug': p.slug,
            'tier': p.tier,
            'icon': p.icon,
            'color': p.color,
            'description_tr': p.description_tr,
            'algorithm': p.algorithm,
            'population_size': p.population_size,
            'max_generations': p.max_generations,
            'n_workers': p.n_workers,
            'seed': p.seed,
            'crossover_eta': p.crossover_eta,
            'crossover_prob': p.crossover_prob,
            'mutation_eta': p.mutation_eta,
            'estimated_time_display': p.estimated_time_display,
            'estimated_evaluations': p.estimated_evaluations,
        })
    return JsonResponse({'presets': data})
