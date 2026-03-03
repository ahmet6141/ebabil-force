"""Results models — optimization outputs and Pareto designs."""

from django.db import models


class RunResult(models.Model):
    """Tamamlanmis bir calismanin sonuclari."""

    run = models.OneToOneField(
        "runner.OptimizationRun", on_delete=models.CASCADE, related_name="result"
    )
    total_generations = models.IntegerField(default=0)
    total_evaluations = models.IntegerField(default=0)
    elapsed_seconds = models.FloatField(default=0)
    pareto_size = models.IntegerField(default=0)
    best_l_over_d = models.FloatField(null=True, blank=True)
    best_mass_kg = models.FloatField(null=True, blank=True)
    best_rcs_dbsm = models.FloatField(null=True, blank=True)
    constraints_satisfied = models.IntegerField(default=0)
    constraints_total = models.IntegerField(default=0)
    report_html_path = models.CharField(max_length=500, blank=True)
    report_pdf_path = models.CharField(max_length=500, blank=True)
    checkpoint_path = models.CharField(max_length=500, blank=True)
    dataset_path = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Calisma Sonucu"
        verbose_name_plural = "Calisma Sonuclari"

    def __str__(self):
        return f"Sonuc: {self.run.name} — {self.pareto_size} Pareto tasarim"

    @property
    def elapsed_formatted(self):
        h = int(self.elapsed_seconds // 3600)
        m = int((self.elapsed_seconds % 3600) // 60)
        s = int(self.elapsed_seconds % 60)
        return f"{h:02d}:{m:02d}:{s:02d}"


class ParetoDesign(models.Model):
    """Pareto-optimal bir tasarim."""

    result = models.ForeignKey(
        RunResult, on_delete=models.CASCADE, related_name="pareto_designs"
    )
    rank = models.IntegerField(default=0)
    objective_mass = models.FloatField(default=0)
    objective_l_over_d = models.FloatField(default=0)
    design_vector_json = models.JSONField(default=dict)
    aero_result_json = models.JSONField(default=dict)
    weight_result_json = models.JSONField(default=dict)
    constraints_satisfied = models.IntegerField(default=0)
    constraints_total = models.IntegerField(default=0)
    is_feasible = models.BooleanField(default=True)

    class Meta:
        ordering = ["rank"]

    def __str__(self):
        return f"Pareto #{self.rank}: mass={self.objective_mass:.0f}kg, L/D={self.objective_l_over_d:.2f}"


class OutputFile(models.Model):
    """Cikti dosyasi (rapor, STEP, dataset vb.)."""

    FILE_TYPES = [
        ("report_html", "HTML Rapor"),
        ("report_pdf", "PDF Rapor"),
        ("step_wing", "STEP Kanat"),
        ("step_fuselage", "STEP Govde"),
        ("step_assembly", "STEP Montaj"),
        ("parquet", "Dataset (Parquet)"),
        ("checkpoint", "Checkpoint (HDF5)"),
        ("bom", "Malzeme Listesi (CSV)"),
        ("plot", "Grafik"),
    ]

    result = models.ForeignKey(
        RunResult, on_delete=models.CASCADE, related_name="output_files"
    )
    file_type = models.CharField(max_length=20, choices=FILE_TYPES)
    filename = models.CharField(max_length=300)
    file_path = models.CharField(max_length=500)
    file_size_bytes = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["file_type"]

    def __str__(self):
        return f"{self.get_file_type_display()}: {self.filename}"

    @property
    def file_size_display(self):
        size = self.file_size_bytes
        for suffix in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {suffix}"
            size /= 1024
        return f"{size:.1f} TB"
