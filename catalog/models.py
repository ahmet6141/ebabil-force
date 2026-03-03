"""Catalog models — phases, modules, constraints, variables, technologies."""

from django.db import models


class Phase(models.Model):
    """Projenin 9 gelistirme fazindan biri (Faz 0-8)."""

    PHASE_STATUS = [
        ("completed", "Tamamlandi"),
        ("in_progress", "Devam Ediyor"),
        ("planned", "Planli"),
    ]

    number = models.IntegerField(unique=True)
    name = models.CharField(max_length=200)
    name_en = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=PHASE_STATUS, default="completed")
    constraint_range = models.CharField(max_length=50, blank=True)
    constraint_count = models.IntegerField(default=0)
    test_count = models.IntegerField(default=0)
    key_deliverables = models.TextField(blank=True)
    audit_result = models.CharField(max_length=20, default="BASARILI")
    audit_notes = models.TextField(blank=True)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ["number"]
        verbose_name = "Faz"
        verbose_name_plural = "Fazlar"

    def __str__(self):
        return f"Faz {self.number}: {self.name}"


class Module(models.Model):
    """Proje icerisindeki bir kaynak modulu."""

    phase = models.ForeignKey(Phase, on_delete=models.CASCADE, related_name="modules")
    name = models.CharField(max_length=100)
    display_name = models.CharField(max_length=200)
    display_name_en = models.CharField(max_length=200, blank=True)
    pbs_code = models.CharField(max_length=20, blank=True)
    description = models.TextField()
    description_en = models.TextField(blank=True)
    source_path = models.CharField(max_length=300)
    file_count = models.IntegerField(default=0)
    total_loc = models.IntegerField(default=0)
    key_classes = models.TextField(blank=True)
    dependencies = models.TextField(blank=True)
    icon = models.CharField(max_length=50, default="box")

    class Meta:
        ordering = ["phase__number", "name"]
        verbose_name = "Modul"
        verbose_name_plural = "Moduller"

    def __str__(self):
        return f"[{self.pbs_code}] {self.display_name}"


class SourceFile(models.Model):
    """Bir kaynak dosyasi ve aciklamasi."""

    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name="files")
    filename = models.CharField(max_length=200)
    relative_path = models.CharField(max_length=500)
    description = models.TextField(blank=True)
    line_count = models.IntegerField(default=0)
    key_classes = models.CharField(max_length=500, blank=True)
    key_functions = models.CharField(max_length=500, blank=True)
    has_tests = models.BooleanField(default=False)
    test_file = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["module__name", "filename"]
        verbose_name = "Kaynak Dosya"
        verbose_name_plural = "Kaynak Dosyalar"

    def __str__(self):
        return self.relative_path


class Constraint(models.Model):
    """Optimizasyon kisiti (g01-g90)."""

    CONSTRAINT_GROUPS = [
        ("geometry", "Geometri"),
        ("performance", "Performans"),
        ("structural", "Yapisal"),
        ("stealth", "Stealth"),
        ("engine", "Motor"),
        ("control", "Kontrol"),
        ("mission", "Gorev"),
        ("combat", "Muharebe"),
    ]

    code = models.CharField(max_length=5, unique=True)
    name = models.CharField(max_length=200)
    name_en = models.CharField(max_length=200, blank=True)
    description = models.TextField()
    formula = models.CharField(max_length=500)
    formula_display = models.CharField(max_length=500, blank=True)
    group = models.CharField(max_length=20, choices=CONSTRAINT_GROUPS)
    phase = models.ForeignKey(
        Phase, on_delete=models.CASCADE, related_name="constraints"
    )
    source_file = models.CharField(max_length=300, default="src/optimizer/fitness.py")
    source_line = models.IntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    inactive_reason = models.CharField(max_length=300, blank=True)
    threshold_name = models.CharField(max_length=200, blank=True)
    threshold_value = models.CharField(max_length=100, blank=True)
    threshold_unit = models.CharField(max_length=50, blank=True)
    enabling_condition = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["code"]
        verbose_name = "Kisit"
        verbose_name_plural = "Kisitlar"

    def __str__(self):
        status = "" if self.is_active else " [PASIF]"
        return f"{self.code}: {self.name}{status}"


class DesignVariable(models.Model):
    """Tasarim degiskeni (124+ adet)."""

    name = models.CharField(max_length=200)
    display_name = models.CharField(max_length=200)
    display_name_en = models.CharField(max_length=200, blank=True)
    category = models.CharField(max_length=100)
    subcategory = models.CharField(max_length=100, blank=True)
    lower_bound = models.FloatField(null=True, blank=True)
    upper_bound = models.FloatField(null=True, blank=True)
    default_value = models.FloatField(null=True, blank=True)
    unit = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    is_ucav_only = models.BooleanField(default=False)
    group_letter = models.CharField(max_length=5, blank=True)
    source_file = models.CharField(
        max_length=300, default="src/core/data_models.py"
    )
    source_line = models.IntegerField(null=True, blank=True)
    related_constraint_codes = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["category", "name"]
        verbose_name = "Tasarim Degiskeni"
        verbose_name_plural = "Tasarim Degiskenleri"

    def __str__(self):
        return f"{self.name} [{self.unit}]" if self.unit else self.name


class Technology(models.Model):
    """Projede kullanilan bir teknoloji veya kutuphane."""

    TECH_CATEGORIES = [
        ("optimization", "Optimizasyon"),
        ("aerodynamics", "Aerodinamik"),
        ("structures", "Yapisal Analiz"),
        ("ml", "Makine Ogrenmesi"),
        ("cad", "CAD / Uretim"),
        ("data", "Veri Isleme"),
        ("visualization", "Gorsellestirme"),
        ("infrastructure", "Altyapi"),
        ("testing", "Test"),
        ("deployment", "Dagitim"),
    ]

    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=TECH_CATEGORIES)
    version_spec = models.CharField(max_length=50, blank=True)
    purpose = models.TextField()
    purpose_en = models.TextField(blank=True)
    is_optional = models.BooleanField(default=False)
    is_core = models.BooleanField(default=True)
    pip_package = models.CharField(max_length=100, blank=True)
    optional_group = models.CharField(max_length=50, blank=True)
    used_in_modules = models.CharField(max_length=500, blank=True)
    doc_url = models.URLField(blank=True)

    class Meta:
        ordering = ["category", "name"]
        verbose_name = "Teknoloji"
        verbose_name_plural = "Teknolojiler"

    def __str__(self):
        return f"{self.name} ({self.version_spec})"


class ProjectConstant(models.Model):
    """Fiziksel sabit veya parametre siniri."""

    name = models.CharField(max_length=200)
    value = models.CharField(max_length=200)
    unit = models.CharField(max_length=50, blank=True)
    category = models.CharField(max_length=100)
    section_number = models.IntegerField(default=0)
    description = models.TextField(blank=True)
    source_line = models.IntegerField(null=True, blank=True)

    class Meta:
        ordering = ["section_number", "name"]
        verbose_name = "Sabit"
        verbose_name_plural = "Sabitler"

    def __str__(self):
        return f"{self.name} = {self.value} {self.unit}"


class DataModel(models.Model):
    """Veri modeli (DesignVector, AeroResult, vb.)."""

    MODEL_TYPES = [
        ("pydantic", "Pydantic BaseModel"),
        ("dataclass", "Dataclass"),
        ("enum", "Enum"),
    ]

    name = models.CharField(max_length=100)
    model_type = models.CharField(max_length=20, choices=MODEL_TYPES)
    source_file = models.CharField(max_length=300)
    source_line = models.IntegerField(null=True, blank=True)
    field_count = models.IntegerField(default=0)
    description = models.TextField()
    purpose = models.TextField(blank=True)
    used_by_modules = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Veri Modeli"
        verbose_name_plural = "Veri Modelleri"

    def __str__(self):
        return f"{self.name} ({self.model_type})"


class DataModelField(models.Model):
    """Bir veri modelinin tek bir alani."""

    model = models.ForeignKey(
        DataModel, on_delete=models.CASCADE, related_name="fields_list"
    )
    name = models.CharField(max_length=200)
    field_type = models.CharField(max_length=100)
    default_value = models.CharField(max_length=200, blank=True)
    description = models.CharField(max_length=500, blank=True)
    is_optional = models.BooleanField(default=False)

    class Meta:
        ordering = ["model__name", "name"]

    def __str__(self):
        return f"{self.model.name}.{self.name}: {self.field_type}"


class TestSuite(models.Model):
    """Test dosyasi ve sonuclari."""

    TEST_TYPES = [
        ("unit", "Birim"),
        ("integration", "Entegrasyon"),
        ("system", "Sistem"),
        ("validation", "Dogrulama"),
        ("performance", "Performans"),
    ]

    name = models.CharField(max_length=200)
    test_type = models.CharField(max_length=20, choices=TEST_TYPES)
    file_path = models.CharField(max_length=500)
    test_count = models.IntegerField(default=0)
    module = models.ForeignKey(
        Module, on_delete=models.SET_NULL, null=True, blank=True, related_name="tests"
    )
    description = models.CharField(max_length=500, blank=True)
    last_result = models.CharField(max_length=20, default="unknown")
    last_run_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["test_type", "name"]
        verbose_name = "Test Paketi"
        verbose_name_plural = "Test Paketleri"

    def __str__(self):
        return f"[{self.test_type}] {self.name}"


class PipelineStage(models.Model):
    """Pipeline asamasi (DesignVector -> ... -> STEP Output)."""

    order = models.IntegerField()
    name = models.CharField(max_length=200)
    name_en = models.CharField(max_length=200, blank=True)
    description = models.TextField()
    input_model = models.CharField(max_length=200)
    output_model = models.CharField(max_length=200)
    source_file = models.CharField(max_length=300)
    key_class = models.CharField(max_length=200, blank=True)
    icon = models.CharField(max_length=50, default="arrow-right")
    is_optional = models.BooleanField(default=False)

    class Meta:
        ordering = ["order"]
        verbose_name = "Pipeline Asamasi"
        verbose_name_plural = "Pipeline Asamalari"

    def __str__(self):
        return f"{self.order}. {self.name}"


class F22Comparison(models.Model):
    """F-22 Raptor ile UCAV karsilastirma verisi."""

    COMPARISON_CATEGORIES = [
        ("geometry", "Geometri"),
        ("performance", "Performans"),
        ("stealth", "Stealth"),
        ("structural", "Yapisal"),
        ("combat", "Muharebe"),
        ("cost", "Maliyet"),
    ]

    parameter = models.CharField(max_length=200)
    f22_value = models.CharField(max_length=100)
    ucav_target = models.CharField(max_length=100)
    unit = models.CharField(max_length=50, blank=True)
    category = models.CharField(max_length=20, choices=COMPARISON_CATEGORIES)
    notes = models.CharField(max_length=500, blank=True)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ["category", "order"]
        verbose_name = "F-22 Karsilastirma"
        verbose_name_plural = "F-22 Karsilastirmalar"

    def __str__(self):
        return f"{self.parameter}: F-22={self.f22_value} vs UCAV={self.ucav_target}"
