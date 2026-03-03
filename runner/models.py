"""Runner models — optimization run tracking, scenarios, presets, training."""

from django.db import models


# ── Scenario & Preset ──────────────────────────────────────────


class ScenarioCategory(models.Model):
    """Senaryo kategorisi (Hava Ustunlugu, Taarruz, ISR, vb.)."""

    name_tr = models.CharField(max_length=100)
    name_en = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    icon = models.CharField(max_length=50, default="target")
    color = models.CharField(max_length=30, default="accent-cyan")
    description_tr = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    sort_order = models.IntegerField(default=0)

    class Meta:
        ordering = ["sort_order"]
        verbose_name = "Senaryo Kategorisi"
        verbose_name_plural = "Senaryo Kategorileri"

    def __str__(self):
        return self.name_tr


class MissionScenario(models.Model):
    """Onceden yapilandirilmis gorev senaryosu."""

    MISSION_PROFILES = [
        ("hi_lo_hi", "Hi-Lo-Hi"),
        ("lo_lo_lo", "Lo-Lo-Lo"),
        ("cap", "CAP (Combat Air Patrol)"),
        ("dca", "DCA (Defensive Counter Air)"),
        ("oca", "OCA (Offensive Counter Air)"),
        ("escort", "Escort"),
        ("sead", "SEAD"),
    ]
    BOUNDS_PRESETS = [
        ("subsonic", "Subsonic (M 0.3-0.75)"),
        ("transonic", "Transonic (M 0.75-1.2)"),
        ("custom", "Ozel Tanimli"),
    ]
    ENGINE_PRESETS = [
        ("jetcat_p550", "JetCat P550-PRO (550N)"),
        ("jetcat_p400", "JetCat P400-PRO (400N)"),
        ("kingtech_k180g", "KingTech K-180G (180N)"),
        ("swiwin_sw200b", "Swiwin SW200B (200N)"),
    ]
    THREAT_MODELS = [
        ("sa_21", "S-400 / SA-21 Growler"),
        ("sa_22", "Pantsir / SA-22 Greyhound"),
        ("sa_17", "Buk / SA-17 Grizzly"),
        ("generic", "Genel Tehdit Modeli"),
        ("none", "Tehdit Yok"),
    ]

    # Identity
    name_tr = models.CharField(max_length=200)
    name_en = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    category = models.ForeignKey(
        ScenarioCategory, on_delete=models.CASCADE, related_name="scenarios"
    )
    description_tr = models.TextField()
    description_en = models.TextField(blank=True)
    difficulty = models.IntegerField(default=3)
    icon = models.CharField(max_length=50, default="target")

    # Mission configuration
    mission_profile = models.CharField(max_length=20, choices=MISSION_PROFILES, default="hi_lo_hi")
    parameter_bounds_preset = models.CharField(max_length=20, choices=BOUNDS_PRESETS, default="subsonic")
    engine_preset = models.CharField(max_length=20, choices=ENGINE_PRESETS, default="jetcat_p550")
    threat_model = models.CharField(max_length=20, choices=THREAT_MODELS, default="generic")

    # Module toggles
    mod_stealth = models.BooleanField(default=False)
    mod_engine_cycle = models.BooleanField(default=False)
    mod_control = models.BooleanField(default=False)
    mod_combat = models.BooleanField(default=False)
    mod_mission = models.BooleanField(default=True)
    mod_advanced_structures = models.BooleanField(default=False)

    # Recommended algorithm settings
    recommended_algorithm = models.CharField(max_length=20, default="nsga2")
    recommended_population = models.IntegerField(default=150)
    recommended_generations = models.IntegerField(default=500)

    # Aerodynamics
    mach_number = models.FloatField(default=0.3)
    cruise_altitude_m = models.FloatField(default=3000.0)
    panel_count_wing = models.IntegerField(default=40)
    viscous_correction = models.CharField(max_length=50, default="flat_plate")

    # JSON config fields
    variable_overrides = models.JSONField(default=dict, blank=True)
    frozen_variables = models.JSONField(default=list, blank=True)
    priority_constraints = models.JSONField(default=list, blank=True)
    mission_parameters = models.JSONField(default=dict, blank=True)
    expected_outputs = models.JSONField(default=dict, blank=True)

    is_active = models.BooleanField(default=True)
    sort_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category__sort_order", "sort_order"]
        verbose_name = "Gorev Senaryosu"
        verbose_name_plural = "Gorev Senaryolari"

    def __str__(self):
        return f"[{self.category.name_tr}] {self.name_tr}"

    @property
    def enabled_modules(self):
        mods = []
        if self.mod_stealth:
            mods.append("stealth")
        if self.mod_engine_cycle:
            mods.append("engine_cycle")
        if self.mod_control:
            mods.append("control")
        if self.mod_combat:
            mods.append("combat")
        if self.mod_mission:
            mods.append("mission")
        if self.mod_advanced_structures:
            mods.append("advanced_structures")
        return mods

    @property
    def total_constraints(self):
        n = 27
        if self.mod_stealth:
            n += 19
        if self.mod_advanced_structures:
            n += 13
        if self.mod_engine_cycle:
            n += 6
        if self.mod_control:
            n += 8
        if self.mod_mission:
            n += 8
        if self.mod_combat:
            n += 8
        return n

    @property
    def enabled_module_count(self):
        return len(self.enabled_modules)


class OptimizationPreset(models.Model):
    """Optimizasyon kalite/performans seviyesi (5 tier)."""

    name_tr = models.CharField(max_length=100)
    name_en = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    tier = models.IntegerField(unique=True)
    icon = models.CharField(max_length=50, default="gauge")
    color = models.CharField(max_length=30, default="accent-cyan")
    description_tr = models.TextField()
    description_en = models.TextField(blank=True)

    algorithm = models.CharField(max_length=20, default="nsga2")
    population_size = models.IntegerField(default=100)
    max_generations = models.IntegerField(default=500)
    n_workers = models.IntegerField(default=0)
    seed = models.IntegerField(default=42)

    crossover_eta = models.FloatField(default=15.0)
    crossover_prob = models.FloatField(default=0.9)
    mutation_eta = models.FloatField(default=20.0)
    convergence_threshold = models.FloatField(default=1e-6)
    stagnation_generations = models.IntegerField(default=50)
    checkpoint_interval = models.IntegerField(default=100)

    estimated_time_minutes = models.IntegerField(default=30)
    estimated_evaluations = models.IntegerField(default=50000)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["tier"]
        verbose_name = "Optimizasyon On Ayari"
        verbose_name_plural = "Optimizasyon On Ayarlari"

    def __str__(self):
        return f"Tier {self.tier}: {self.name_tr}"

    @property
    def estimated_time_display(self):
        m = self.estimated_time_minutes
        if m < 60:
            return f"~{m} dk"
        h = m / 60
        if h < 24:
            return f"~{h:.0f} sa"
        return f"~{h / 24:.0f}+ gun"


# ── Training & Dataset ─────────────────────────────────────────


class TrainingPlan(models.Model):
    """ML egitim plani — hedef degisken icin model egitimi."""

    PLAN_STATUS = [
        ("planned", "Planlanmis"),
        ("collecting", "Veri Toplaniyor"),
        ("ready", "Verisi Hazir"),
        ("training", "Egitim Yapiliyor"),
        ("completed", "Tamamlandi"),
        ("failed", "Basarisiz"),
    ]
    MODEL_TYPES = [
        ("random_forest", "Random Forest"),
        ("gradient_boosting", "Gradient Boosting"),
        ("neural_network", "Neural Network"),
        ("ensemble", "Ensemble (Hepsi)"),
    ]

    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    target_variable = models.CharField(max_length=100)
    model_type = models.CharField(max_length=50, choices=MODEL_TYPES, default="random_forest")
    status = models.CharField(max_length=20, choices=PLAN_STATUS, default="planned")

    min_samples_required = models.IntegerField(default=5000)
    current_sample_count = models.IntegerField(default=0)

    best_r2_score = models.FloatField(null=True, blank=True)
    best_mae = models.FloatField(null=True, blank=True)
    best_model_path = models.CharField(max_length=500, blank=True)

    priority = models.IntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["priority", "status"]
        verbose_name = "Egitim Plani"
        verbose_name_plural = "Egitim Planlari"

    def __str__(self):
        return f"{self.name} [{self.get_status_display()}]"

    @property
    def data_readiness_pct(self):
        if self.min_samples_required == 0:
            return 100
        return min(100, round(self.current_sample_count / self.min_samples_required * 100, 1))


class TrainingRun(models.Model):
    """Tek bir ML egitim calismasi."""

    RUN_STATUS = [
        ("running", "Calisiyor"),
        ("completed", "Tamamlandi"),
        ("failed", "Basarisiz"),
    ]

    plan = models.ForeignKey(TrainingPlan, on_delete=models.CASCADE, related_name="training_runs")
    model_type = models.CharField(max_length=50)
    status = models.CharField(max_length=20, choices=RUN_STATUS, default="running")

    dataset_path = models.CharField(max_length=500, blank=True)
    n_samples_train = models.IntegerField(default=0)
    n_samples_test = models.IntegerField(default=0)
    n_features = models.IntegerField(default=0)

    r2_score = models.FloatField(null=True, blank=True)
    mae = models.FloatField(null=True, blank=True)
    rmse = models.FloatField(null=True, blank=True)
    training_time_s = models.FloatField(null=True, blank=True)
    model_size_mb = models.FloatField(null=True, blank=True)
    epochs_trained = models.IntegerField(default=0)
    device = models.CharField(max_length=20, default="cpu")
    model_path = models.CharField(max_length=500, blank=True)

    feature_importance = models.JSONField(default=dict, blank=True)
    hyperparameters = models.JSONField(default=dict, blank=True)

    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]
        verbose_name = "Egitim Calismasi"
        verbose_name_plural = "Egitim Calismalari"

    def __str__(self):
        return f"{self.plan.name} / {self.model_type} [{self.get_status_display()}]"


class DatasetRegistry(models.Model):
    """Kaydedilmis dataset takibi."""

    DATASET_TYPES = [
        ("optimization", "Optimizasyon Calismasi"),
        ("exploration", "Tasarim Uzayi Taramasi"),
        ("validation", "Dogrulama"),
        ("benchmark", "Benchmark"),
    ]

    name = models.CharField(max_length=200)
    dataset_type = models.CharField(max_length=20, choices=DATASET_TYPES, default="optimization")
    file_path = models.CharField(max_length=500)
    file_size_bytes = models.BigIntegerField(default=0)

    optimization_run = models.ForeignKey(
        "OptimizationRun", on_delete=models.SET_NULL, null=True, blank=True, related_name="datasets"
    )
    scenario = models.ForeignKey(
        MissionScenario, on_delete=models.SET_NULL, null=True, blank=True
    )

    n_rows = models.IntegerField(default=0)
    n_columns = models.IntegerField(default=0)
    n_valid_rows = models.IntegerField(default=0)
    n_feasible_rows = models.IntegerField(default=0)
    schema_version = models.CharField(max_length=10, default="2.0")

    quality_metrics = models.JSONField(default=dict, blank=True)
    columns_present = models.JSONField(default=list, blank=True)
    tags = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Dataset Kaydi"
        verbose_name_plural = "Dataset Kayitlari"

    def __str__(self):
        return f"{self.name} ({self.n_rows} satir)"

    @property
    def feasibility_ratio(self):
        if self.n_valid_rows == 0:
            return 0
        return round(self.n_feasible_rows / self.n_valid_rows * 100, 1)

    @property
    def file_size_display(self):
        size = self.file_size_bytes
        for suffix in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {suffix}"
            size /= 1024
        return f"{size:.1f} TB"


class UpdateLog(models.Model):
    """Guncelleme gunlugu — proje degisiklik takibi."""

    CATEGORY_CHOICES = [
        ("bug_fix", "Hata Duzeltme"),
        ("feature", "Yeni Ozellik"),
        ("improvement", "Iyilestirme"),
        ("sota", "SOTA Teknoloji"),
        ("performance", "Performans"),
    ]

    version = models.CharField(max_length=20)
    title_tr = models.CharField(max_length=200)
    description_tr = models.TextField()
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default="feature")
    affected_modules = models.JSONField(default=list, blank=True)
    completion_before = models.FloatField(default=0)
    completion_after = models.FloatField(default=0)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Guncelleme Kaydi"
        verbose_name_plural = "Guncelleme Kayitlari"

    def __str__(self):
        return f"[{self.version}] {self.title_tr}"

    @property
    def improvement_pct(self):
        if self.completion_before == 0:
            return 0
        return round(self.completion_after - self.completion_before, 1)

    @property
    def category_color(self):
        colors = {
            "bug_fix": "#f38ba8",
            "feature": "#89b4fa",
            "improvement": "#a6e3a1",
            "sota": "#cba6f7",
            "performance": "#f9e2af",
        }
        return colors.get(self.category, "#cdd6f4")


class ProjectProgress(models.Model):
    """Proje ilerleme takibi — modul bazinda."""

    MODULE_CHOICES = [
        ("aerodynamics", "Aerodinamik (PBS-2000)"),
        ("propulsion", "Tahrik (PBS-3000)"),
        ("dfm", "DFM / CAD (PBS-4000)"),
        ("weight_balance", "Agirlik & Denge (PBS-5000)"),
        ("pipeline", "Pipeline (PBS-6000)"),
        ("reporting", "Raporlama (PBS-7000)"),
        ("stealth", "Stealth (PBS-8000)"),
        ("engine_cycle", "Motor Dongusu (PBS-9000)"),
        ("control", "Kontrol (PBS-10000)"),
        ("combat", "Muharebe AI (PBS-11000)"),
        ("mission", "Gorev Analizi (PBS-12000)"),
        ("adv_structures", "Gelismis Yapilar (PBS-13000)"),
        ("web_scenarios", "Web: Senaryo Sistemi"),
        ("web_training", "Web: ML Egitim Yonetimi"),
        ("web_dashboard", "Web: Proje Panosu"),
        ("web_configure", "Web: Yapilandirma Sayfasi"),
        ("dataset", "Veri Seti Yonetimi"),
        ("surrogate", "Surrogate Modeller"),
    ]

    module = models.CharField(max_length=50, choices=MODULE_CHOICES, unique=True)
    completion_pct = models.FloatField(default=0)
    total_features = models.IntegerField(default=0)
    completed_features = models.IntegerField(default=0)
    in_progress_features = models.IntegerField(default=0)
    feature_breakdown = models.JSONField(default=list, blank=True)
    gaps = models.JSONField(default=list, blank=True)
    notes = models.TextField(blank=True)
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["module"]
        verbose_name = "Proje Ilerleme"
        verbose_name_plural = "Proje Ilerlemeleri"

    def __str__(self):
        return f"{self.get_module_display()}: %{self.completion_pct}"


# ── Optimization Run ───────────────────────────────────────────


class OptimizationRun(models.Model):
    """Bir optimizasyon calismasi."""

    RUN_STATUS = [
        ("configuring", "Yapilandiriliyor"),
        ("queued", "Sirada"),
        ("running", "Calisiyor"),
        ("completed", "Tamamlandi"),
        ("failed", "Basarisiz"),
        ("cancelled", "Iptal Edildi"),
    ]

    name = models.CharField(max_length=200)
    status = models.CharField(max_length=20, choices=RUN_STATUS, default="configuring")
    scenario = models.ForeignKey(
        MissionScenario, on_delete=models.SET_NULL, null=True, blank=True, related_name="optimization_runs"
    )
    preset = models.ForeignKey(
        OptimizationPreset, on_delete=models.SET_NULL, null=True, blank=True, related_name="optimization_runs"
    )
    config_yaml = models.TextField(blank=True)
    algorithm = models.CharField(max_length=20, default="nsga2")
    population_size = models.IntegerField(default=100)
    max_generations = models.IntegerField(default=500)
    current_generation = models.IntegerField(default=0)
    n_workers = models.IntegerField(default=0)
    seed = models.IntegerField(default=42)
    ucav_modules = models.JSONField(default=list)
    panel_count_wing = models.IntegerField(default=40)
    viscous_correction = models.CharField(max_length=50, default="flat_plate")
    celery_task_id = models.CharField(max_length=255, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    output_dir = models.CharField(max_length=500, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Optimizasyon Calismasi"
        verbose_name_plural = "Optimizasyon Calismalari"

    def __str__(self):
        return f"{self.name} [{self.get_status_display()}]"

    @property
    def progress_pct(self):
        if self.max_generations == 0:
            return 0
        return round(self.current_generation / self.max_generations * 100, 1)


class RunLog(models.Model):
    """Calisma log kaydi."""

    run = models.ForeignKey(
        OptimizationRun, on_delete=models.CASCADE, related_name="logs"
    )
    timestamp = models.DateTimeField(auto_now_add=True)
    level = models.CharField(max_length=10, default="INFO")
    message = models.TextField()
    generation = models.IntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        return f"[{self.level}] {self.message[:80]}"


class RunMetric(models.Model):
    """Her nesildeki performans metrikleri (canli grafik icin)."""

    run = models.ForeignKey(
        OptimizationRun, on_delete=models.CASCADE, related_name="metrics"
    )
    generation = models.IntegerField()
    best_objective_1 = models.FloatField(default=0)
    best_objective_2 = models.FloatField(default=0)
    avg_objective_1 = models.FloatField(default=0)
    feasible_ratio = models.FloatField(default=0)
    hypervolume = models.FloatField(null=True, blank=True)
    constraint_violations = models.IntegerField(default=0)
    elapsed_seconds = models.FloatField(default=0)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["generation"]
        unique_together = ["run", "generation"]

    def __str__(self):
        return f"Run {self.run_id} Gen {self.generation}"
