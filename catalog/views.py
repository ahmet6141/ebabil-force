"""Catalog views — project documentation pages."""

from collections import OrderedDict

from django.db.models import Q, Sum
from django.shortcuts import render, get_object_or_404

from .models import (
    Phase,
    Module,
    SourceFile,
    Constraint,
    DesignVariable,
    Technology,
    ProjectConstant,
    DataModel,
    DataModelField,
    TestSuite,
    PipelineStage,
    F22Comparison,
)


def overview(request):
    """Project overview dashboard with key metrics."""
    context = {
        "phase_count": Phase.objects.count(),
        "module_count": Module.objects.count(),
        "constraint_count": Constraint.objects.filter(is_active=True).count(),
        "variable_count": DesignVariable.objects.count(),
        "test_count": TestSuite.objects.aggregate(total=Sum("test_count"))["total"] or 0,
        "tech_count": Technology.objects.count(),
        "total_loc": Module.objects.aggregate(total=Sum("total_loc"))["total"] or 0,
        "pipeline_stages": PipelineStage.objects.all()[:6],
        "modules": Module.objects.select_related("phase").all()[:6],
        "f22_highlights": F22Comparison.objects.filter(category="performance")[:4],
    }
    return render(request, "catalog/overview.html", context)


def phase_list(request):
    """All 9 development phases."""
    phases = Phase.objects.all()
    return render(request, "catalog/phases.html", {"phases": phases})


def phase_detail(request, number):
    """Single phase with modules, constraints, and tests."""
    phase = get_object_or_404(Phase, number=number)
    modules = phase.modules.all()
    constraints = phase.constraints.all()
    tests = TestSuite.objects.filter(module__phase=phase)
    return render(
        request,
        "catalog/phase_detail.html",
        {
            "phase": phase,
            "modules": modules,
            "constraints": constraints,
            "tests": tests,
        },
    )


def module_list(request):
    """All project modules."""
    modules = Module.objects.select_related("phase").all()
    return render(request, "catalog/modules.html", {"modules": modules})


def module_detail(request, pk):
    """Single module with its source files."""
    module = get_object_or_404(Module.objects.select_related("phase"), pk=pk)
    source_files = module.files.all()
    tests = module.tests.all()
    return render(
        request,
        "catalog/module_detail.html",
        {
            "module": module,
            "source_files": source_files,
            "tests": tests,
        },
    )


def constraint_list(request):
    """All constraints with search and group filter."""
    constraints = Constraint.objects.select_related("phase").all()

    search_query = request.GET.get("q", "").strip()
    group_filter = request.GET.get("group", "").strip()

    if search_query:
        constraints = constraints.filter(
            Q(code__icontains=search_query)
            | Q(name__icontains=search_query)
            | Q(description__icontains=search_query)
        )

    if group_filter:
        constraints = constraints.filter(group=group_filter)

    groups = Constraint.CONSTRAINT_GROUPS

    return render(
        request,
        "catalog/constraints.html",
        {
            "constraints": constraints,
            "groups": groups,
            "search_query": search_query,
            "group_filter": group_filter,
        },
    )


def constraint_map(request):
    """Visual grid of g01-g90 constraint blocks."""
    constraints = Constraint.objects.all()
    constraint_dict = {c.code: c for c in constraints}

    grid = []
    for i in range(1, 91):
        code = f"g{i:02d}"
        constraint = constraint_dict.get(code)
        if constraint:
            grid.append(
                {
                    "code": code,
                    "name": constraint.name,
                    "group": constraint.group,
                    "is_active": constraint.is_active,
                    "exists": True,
                }
            )
        else:
            grid.append(
                {
                    "code": code,
                    "name": "",
                    "group": "reserved",
                    "is_active": False,
                    "exists": False,
                }
            )

    return render(request, "catalog/constraint_map.html", {"grid": grid})


def variable_list(request):
    """All design variables grouped by category."""
    variables = DesignVariable.objects.all()

    grouped = OrderedDict()
    for var in variables:
        cat = var.category
        if cat not in grouped:
            grouped[cat] = []
        grouped[cat].append(var)

    categories = [
        {"name": cat, "count": len(vars_list), "variables": vars_list}
        for cat, vars_list in grouped.items()
    ]

    return render(
        request,
        "catalog/variables.html",
        {
            "categories": categories,
            "total_count": variables.count(),
        },
    )


def tech_stack(request):
    """All technologies grouped by category."""
    technologies = Technology.objects.all()

    grouped = OrderedDict()
    for tech in technologies:
        cat_display = tech.get_category_display()
        if cat_display not in grouped:
            grouped[cat_display] = []
        grouped[cat_display].append(tech)

    tech_categories = [
        {"name": cat, "count": len(techs), "technologies": techs}
        for cat, techs in grouped.items()
    ]

    return render(
        request,
        "catalog/tech_stack.html",
        {
            "tech_categories": tech_categories,
            "total_count": technologies.count(),
        },
    )


def constants_list(request):
    """All physical constants grouped by category."""
    constants = ProjectConstant.objects.all()

    grouped = OrderedDict()
    for const in constants:
        cat = const.category
        if cat not in grouped:
            grouped[cat] = []
        grouped[cat].append(const)

    constant_categories = [
        {"name": cat, "count": len(consts), "constants": consts}
        for cat, consts in grouped.items()
    ]

    return render(
        request,
        "catalog/constants.html",
        {
            "constant_categories": constant_categories,
            "total_count": constants.count(),
        },
    )


def data_models(request):
    """All data models with their fields."""
    models_list = DataModel.objects.prefetch_related("fields_list").all()
    return render(
        request,
        "catalog/data_models.html",
        {"data_models": models_list},
    )


def pipeline_flow(request):
    """Pipeline stages in order."""
    stages = PipelineStage.objects.all()
    return render(request, "catalog/pipeline.html", {"stages": stages})


def architecture(request):
    """Module dependency diagram."""
    modules = Module.objects.select_related("phase").all()
    return render(request, "catalog/architecture.html", {"modules": modules})


def f22_comparison(request):
    """F-22 vs UCAV comparison table."""
    comparisons = F22Comparison.objects.all()

    grouped = OrderedDict()
    for comp in comparisons:
        cat_display = comp.get_category_display()
        if cat_display not in grouped:
            grouped[cat_display] = []
        grouped[cat_display].append(comp)

    comparison_categories = [
        {"name": cat, "comparisons": comps}
        for cat, comps in grouped.items()
    ]

    return render(
        request,
        "catalog/f22_comparison.html",
        {
            "comparison_categories": comparison_categories,
            "total_count": comparisons.count(),
        },
    )
