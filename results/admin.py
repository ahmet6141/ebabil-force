from django.contrib import admin

from .models import OutputFile, ParetoDesign, RunResult

@admin.register(RunResult)
class RunResultAdmin(admin.ModelAdmin):
    list_display = ["run", "pareto_size", "elapsed_formatted", "best_l_over_d"]

admin.site.register(ParetoDesign)
admin.site.register(OutputFile)
