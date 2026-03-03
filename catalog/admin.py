from django.contrib import admin

from .models import (
    Constraint,
    DataModel,
    DataModelField,
    DesignVariable,
    F22Comparison,
    Module,
    Phase,
    PipelineStage,
    ProjectConstant,
    SourceFile,
    Technology,
    TestSuite,
)


@admin.register(Phase)
class PhaseAdmin(admin.ModelAdmin):
    list_display = ["number", "name", "status", "constraint_range", "constraint_count"]
    list_filter = ["status"]


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ["pbs_code", "display_name", "phase", "file_count"]
    list_filter = ["phase"]


@admin.register(SourceFile)
class SourceFileAdmin(admin.ModelAdmin):
    list_display = ["filename", "module", "line_count", "has_tests"]
    list_filter = ["has_tests", "module"]


@admin.register(Constraint)
class ConstraintAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "group", "is_active", "phase"]
    list_filter = ["group", "is_active", "phase"]
    search_fields = ["code", "name"]


@admin.register(DesignVariable)
class DesignVariableAdmin(admin.ModelAdmin):
    list_display = ["name", "display_name", "category", "lower_bound", "upper_bound", "unit"]
    list_filter = ["category", "is_ucav_only"]
    search_fields = ["name", "display_name"]


@admin.register(Technology)
class TechnologyAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "version_spec", "is_core", "is_optional"]
    list_filter = ["category", "is_core"]


@admin.register(ProjectConstant)
class ProjectConstantAdmin(admin.ModelAdmin):
    list_display = ["name", "value", "unit", "category"]
    list_filter = ["category"]
    search_fields = ["name"]


@admin.register(DataModel)
class DataModelAdmin(admin.ModelAdmin):
    list_display = ["name", "model_type", "field_count"]


admin.site.register(DataModelField)
admin.site.register(TestSuite)
admin.site.register(PipelineStage)
admin.site.register(F22Comparison)
