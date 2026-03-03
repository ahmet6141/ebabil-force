"""Core views — main dashboard."""

from django.db.models import Avg, Count, Q, Sum
from django.shortcuts import render

from catalog.models import Constraint, DesignVariable, Module, Phase, Technology, TestSuite
from core.models import ProjectInfo
from runner.models import DatasetRegistry, OptimizationRun, ProjectProgress, TrainingPlan


def dashboard(request):
    """Main project dashboard with real-time stats and recent activity."""
    info = ProjectInfo.load()
    phases = Phase.objects.all()

    # ── Recent runs (properly ordered, with relations) ──
    recent_runs = (
        OptimizationRun.objects
        .select_related('scenario', 'preset')
        .order_by('-created_at')[:5]
    )

    # ── Static project stats ──
    stats = {
        'source_files': info.total_source_files,
        'tests': info.total_tests,
        'constraints': info.total_constraints,
        'design_vars': info.total_design_vars,
        'loc': info.total_loc,
        'phases': info.total_phases,
        'modules': Module.objects.count(),
        'technologies': Technology.objects.count(),
    }

    # ── Dynamic run stats ──
    all_runs = OptimizationRun.objects.all()
    run_stats = {
        'total': all_runs.count(),
        'completed': all_runs.filter(status='completed').count(),
        'running': all_runs.filter(status='running').count(),
        'failed': all_runs.filter(status='failed').count(),
    }
    run_stats['success_rate'] = (
        round(run_stats['completed'] / run_stats['total'] * 100, 1)
        if run_stats['total'] > 0 else 0
    )

    # ── Dataset summary ──
    ds_agg = DatasetRegistry.objects.aggregate(
        total_rows=Sum('n_rows'),
        total_size=Sum('file_size_bytes'),
        count=Count('pk'),
    )

    # ── ML training readiness ──
    training_ready = TrainingPlan.objects.filter(status='ready').count()
    training_total = TrainingPlan.objects.count()

    # ── Project progress summary ──
    progress_modules = ProjectProgress.objects.all()[:6]
    progress_total = ProjectProgress.objects.aggregate(
        total=Sum('total_features'),
        completed=Sum('completed_features'),
    )
    total_f = progress_total['total'] or 0
    completed_f = progress_total['completed'] or 0
    progress_pct = round(completed_f / total_f * 100, 1) if total_f > 0 else 0

    return render(request, 'core/dashboard.html', {
        'info': info,
        'phases': phases,
        'recent_runs': recent_runs,
        'stats': stats,
        'run_stats': run_stats,
        'ds_count': ds_agg['count'] or 0,
        'ds_total_rows': ds_agg['total_rows'] or 0,
        'ds_total_size_mb': round((ds_agg['total_size'] or 0) / (1024 * 1024), 1),
        'training_ready': training_ready,
        'training_total': training_total,
        'progress_modules': progress_modules,
        'progress_pct': progress_pct,
    })
