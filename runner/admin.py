"""Runner admin — optimization management panel."""

from django.contrib import admin
from django.utils.html import format_html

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


# ── Optimization Run ──────────────────────────────────────────


@admin.register(OptimizationRun)
class OptimizationRunAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'status_badge', 'scenario', 'preset_tier',
        'algorithm', 'population_size', 'progress_display',
        'created_at',
    ]
    list_filter = ['status', 'algorithm', 'scenario__category', 'preset__tier']
    search_fields = ['name', 'scenario__name_tr']
    readonly_fields = [
        'celery_task_id', 'started_at', 'completed_at',
        'created_at', 'current_generation',
    ]
    date_hierarchy = 'created_at'
    list_per_page = 25

    fieldsets = (
        ('Genel', {
            'fields': ('name', 'status', 'scenario', 'preset'),
        }),
        ('Algoritma Ayarlari', {
            'fields': (
                'algorithm', 'population_size', 'max_generations',
                'n_workers', 'seed',
            ),
        }),
        ('Aerodinamik', {
            'fields': ('panel_count_wing', 'viscous_correction'),
        }),
        ('Moduller', {
            'fields': ('ucav_modules',),
        }),
        ('Calisma Durumu', {
            'fields': (
                'current_generation', 'celery_task_id',
                'started_at', 'completed_at',
                'output_dir', 'error_message',
            ),
            'classes': ('collapse',),
        }),
    )

    @admin.display(description='Durum', ordering='status')
    def status_badge(self, obj):
        colors = {
            'completed': '#a6e3a1',
            'running': '#89b4fa',
            'queued': '#f9e2af',
            'failed': '#f38ba8',
            'cancelled': '#f38ba8',
            'configuring': '#6c7086',
        }
        color = colors.get(obj.status, '#6c7086')
        return format_html(
            '<span style="color:{};font-weight:600;">{}</span>',
            color, obj.get_status_display(),
        )

    @admin.display(description='Preset')
    def preset_tier(self, obj):
        return f'T{obj.preset.tier}' if obj.preset else '-'

    @admin.display(description='Ilerleme')
    def progress_display(self, obj):
        return f'{obj.current_generation}/{obj.max_generations}'


# ── Scenarios & Presets ───────────────────────────────────────


@admin.register(ScenarioCategory)
class ScenarioCategoryAdmin(admin.ModelAdmin):
    list_display = ['name_tr', 'name_en', 'slug', 'scenario_count', 'sort_order']
    prepopulated_fields = {'slug': ('name_en',)}
    list_editable = ['sort_order']

    @admin.display(description='Senaryo Sayisi')
    def scenario_count(self, obj):
        return obj.scenarios.count()


@admin.register(MissionScenario)
class MissionScenarioAdmin(admin.ModelAdmin):
    list_display = [
        'name_tr', 'category', 'mission_profile', 'difficulty_stars',
        'mach_number', 'module_count', 'total_constraints', 'is_active',
    ]
    list_filter = ['category', 'mission_profile', 'difficulty', 'is_active']
    search_fields = ['name_tr', 'name_en', 'slug']
    prepopulated_fields = {'slug': ('name_en',)}
    list_editable = ['is_active']

    fieldsets = (
        ('Kimlik', {
            'fields': ('name_tr', 'name_en', 'slug', 'category', 'description_tr', 'description_en', 'difficulty', 'icon'),
        }),
        ('Gorev Yapilandirmasi', {
            'fields': ('mission_profile', 'parameter_bounds_preset', 'engine_preset', 'threat_model'),
        }),
        ('Modul Tokenleri', {
            'fields': (
                'mod_stealth', 'mod_engine_cycle', 'mod_control',
                'mod_combat', 'mod_mission', 'mod_advanced_structures',
            ),
        }),
        ('Onerilen Algoritma', {
            'fields': ('recommended_algorithm', 'recommended_population', 'recommended_generations'),
        }),
        ('Aerodinamik', {
            'fields': ('mach_number', 'cruise_altitude_m', 'panel_count_wing', 'viscous_correction'),
        }),
        ('JSON Yapilandirma', {
            'fields': (
                'variable_overrides', 'frozen_variables',
                'priority_constraints', 'mission_parameters', 'expected_outputs',
            ),
            'classes': ('collapse',),
        }),
    )

    @admin.display(description='Zorluk')
    def difficulty_stars(self, obj):
        return format_html(
            '<span style="color:#f9e2af;">{}</span><span style="color:#45475a;">{}</span>',
            '*' * obj.difficulty, '*' * (5 - obj.difficulty),
        )

    @admin.display(description='Modul')
    def module_count(self, obj):
        return f'{obj.enabled_module_count}/6'


@admin.register(OptimizationPreset)
class OptimizationPresetAdmin(admin.ModelAdmin):
    list_display = [
        'tier', 'name_tr', 'algorithm', 'population_size',
        'max_generations', 'estimated_time_display', 'estimated_evaluations', 'is_active',
    ]
    list_filter = ['algorithm', 'is_active']
    list_editable = ['is_active']


# ── Training & Datasets ──────────────────────────────────────


@admin.register(TrainingPlan)
class TrainingPlanAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'target_variable', 'model_type', 'status',
        'priority', 'readiness_bar', 'best_r2_score',
    ]
    list_filter = ['status', 'model_type', 'priority']
    list_editable = ['priority', 'status']

    @admin.display(description='Veri Hazirlik')
    def readiness_bar(self, obj):
        pct = obj.data_readiness_pct
        color = '#a6e3a1' if pct >= 100 else '#f9e2af' if pct >= 50 else '#f38ba8'
        return format_html(
            '<div style="width:80px;background:#313244;border-radius:3px;">'
            '<div style="width:{}%;height:8px;background:{};border-radius:3px;"></div>'
            '</div> <small>{}%</small>',
            min(pct, 100), color, pct,
        )


@admin.register(TrainingRun)
class TrainingRunAdmin(admin.ModelAdmin):
    list_display = [
        'plan', 'model_type', 'status', 'r2_score', 'mae', 'rmse',
        'n_samples_train', 'training_time_s', 'device', 'started_at',
    ]
    list_filter = ['status', 'model_type', 'device']
    readonly_fields = ['started_at', 'completed_at']
    date_hierarchy = 'started_at'


@admin.register(DatasetRegistry)
class DatasetRegistryAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'dataset_type', 'n_rows_display', 'n_columns',
        'feasibility_display', 'file_size_display', 'scenario', 'created_at',
    ]
    list_filter = ['dataset_type', 'scenario__category']
    search_fields = ['name', 'tags']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'

    @admin.display(description='Satir', ordering='n_rows')
    def n_rows_display(self, obj):
        return f'{obj.n_rows:,}'

    @admin.display(description='Feasibility')
    def feasibility_display(self, obj):
        ratio = obj.feasibility_ratio
        color = '#a6e3a1' if ratio >= 30 else '#f9e2af' if ratio >= 10 else '#f38ba8'
        return format_html(
            '<span style="color:{};">%{}</span>', color, ratio,
        )


# ── Update Log ────────────────────────────────────────────────


@admin.register(UpdateLog)
class UpdateLogAdmin(admin.ModelAdmin):
    list_display = [
        'version', 'title_tr', 'category_badge', 'module_count',
        'completion_after', 'is_published', 'created_at',
    ]
    list_filter = ['category', 'is_published', 'created_at']
    search_fields = ['title_tr', 'description_tr', 'version']
    list_editable = ['is_published']
    date_hierarchy = 'created_at'
    list_per_page = 25

    @admin.display(description='Kategori', ordering='category')
    def category_badge(self, obj):
        return format_html(
            '<span style="color:{};font-weight:600;">{}</span>',
            obj.category_color, obj.get_category_display(),
        )

    @admin.display(description='Modul')
    def module_count(self, obj):
        modules = obj.affected_modules or []
        return f'{len(modules)} modul'


# ── Progress ──────────────────────────────────────────────────


@admin.register(ProjectProgress)
class ProjectProgressAdmin(admin.ModelAdmin):
    list_display = [
        'module', 'completion_bar', 'total_features',
        'completed_features', 'in_progress_features', 'gap_count', 'last_updated',
    ]
    list_filter = ['module']
    readonly_fields = ['last_updated']

    @admin.display(description='Tamamlanma')
    def completion_bar(self, obj):
        pct = obj.completion_pct
        color = '#a6e3a1' if pct >= 80 else '#f9e2af' if pct >= 40 else '#f38ba8'
        return format_html(
            '<div style="width:100px;background:#313244;border-radius:3px;">'
            '<div style="width:{}%;height:10px;background:{};border-radius:3px;"></div>'
            '</div> <small>%{}</small>',
            min(pct, 100), color, int(pct),
        )

    @admin.display(description='Eksik')
    def gap_count(self, obj):
        gaps = obj.gaps or []
        if not gaps:
            return '-'
        return format_html(
            '<span style="color:#f38ba8;">{}</span>', len(gaps),
        )


# ── Logs & Metrics ────────────────────────────────────────────


@admin.register(RunLog)
class RunLogAdmin(admin.ModelAdmin):
    list_display = ['run', 'level_badge', 'message_short', 'generation', 'timestamp']
    list_filter = ['level', 'run__status']
    search_fields = ['message']
    readonly_fields = ['run', 'timestamp', 'level', 'message', 'generation']
    date_hierarchy = 'timestamp'
    list_per_page = 50

    @admin.display(description='Seviye')
    def level_badge(self, obj):
        colors = {
            'INFO': '#89b4fa',
            'WARNING': '#f9e2af',
            'ERROR': '#f38ba8',
            'DEBUG': '#6c7086',
        }
        color = colors.get(obj.level, '#cdd6f4')
        return format_html(
            '<span style="color:{};font-weight:600;">{}</span>',
            color, obj.level,
        )

    @admin.display(description='Mesaj')
    def message_short(self, obj):
        return obj.message[:120] + ('...' if len(obj.message) > 120 else '')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(RunMetric)
class RunMetricAdmin(admin.ModelAdmin):
    list_display = [
        'run', 'generation', 'best_objective_1', 'best_objective_2',
        'feasible_ratio', 'hypervolume', 'constraint_violations', 'elapsed_seconds',
    ]
    list_filter = ['run__status']
    readonly_fields = [
        'run', 'generation', 'best_objective_1', 'best_objective_2',
        'avg_objective_1', 'feasible_ratio', 'hypervolume',
        'constraint_violations', 'elapsed_seconds', 'timestamp',
    ]
    list_per_page = 50

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
