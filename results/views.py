"""Results views — optimization output browsing."""

from django.shortcuts import get_object_or_404, render

from .models import RunResult


def result_list(request):
    """List all RunResult entries with summary data."""
    results = RunResult.objects.select_related('run').order_by('-created_at')
    return render(request, 'results/list.html', {'results': results})


def result_detail(request, pk):
    """Show details of a single result: Pareto size, times, best values, files."""
    result = get_object_or_404(
        RunResult.objects.select_related('run'),
        pk=pk,
    )
    pareto_designs = result.pareto_designs.order_by('rank')[:50]
    output_files = result.output_files.all()

    context = {
        'result': result,
        'pareto_designs': pareto_designs,
        'output_files': output_files,
    }
    return render(request, 'results/detail.html', context)
