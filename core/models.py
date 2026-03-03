"""Core models — project-level singleton info."""

from django.db import models


class ProjectInfo(models.Model):
    """Proje genel bilgileri (tek kayit — singleton)."""

    name = models.CharField(max_length=200, default="Autonomous Jet UAV")
    version = models.CharField(max_length=50, default="1.0.0")
    codename = models.CharField(max_length=100, default="EBABIL FORCE")
    description = models.TextField(
        default="Otonom Jet UCAV Tasarim ve Uretim Sistemi"
    )
    total_source_files = models.IntegerField(default=115)
    total_test_files = models.IntegerField(default=114)
    total_tests = models.IntegerField(default=2619)
    total_loc = models.IntegerField(default=74517)
    total_constraints = models.IntegerField(default=89)
    total_design_vars = models.IntegerField(default=124)
    total_phases = models.IntegerField(default=9)
    total_modules = models.IntegerField(default=16)
    project_path = models.CharField(max_length=500, blank=True)
    last_test_result = models.CharField(
        max_length=200, default="2612 passed, 0 failed, 68 skipped"
    )
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Proje Bilgisi"
        verbose_name_plural = "Proje Bilgileri"

    def __str__(self):
        return f"{self.codename} v{self.version}"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
