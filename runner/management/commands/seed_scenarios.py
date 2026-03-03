"""Seed: 7 kategori, 21 senaryo, 5 preset, 10 egitim plani, 18 ilerleme kaydi, guncelleme gunlugu."""

from django.core.management.base import BaseCommand

from runner.models import (
    DatasetRegistry,
    MissionScenario,
    OptimizationPreset,
    ProjectProgress,
    ScenarioCategory,
    TrainingPlan,
    UpdateLog,
)


class Command(BaseCommand):
    help = "Senaryo, preset, egitim plani ve proje ilerleme verilerini yukler."

    def handle(self, *args, **options):
        self._seed_categories()
        self._seed_scenarios()
        self._seed_presets()
        self._seed_training_plans()
        self._seed_progress()
        self._seed_update_logs()
        self.stdout.write(self.style.SUCCESS("seed_scenarios tamamlandi."))

    # ── Kategoriler ────────────────────────────────────────────

    def _seed_categories(self):
        ScenarioCategory.objects.all().delete()
        cats = [
            {"name_tr": "Hava Ustunlugu", "name_en": "Air Superiority", "slug": "hava-ustunlugu",
             "icon": "shield", "color": "accent-cyan",
             "description_tr": "Hava sahasinda hakimiyet, devriye ve savunma gorevleri.", "sort_order": 1},
            {"name_tr": "Taarruz", "name_en": "Strike", "slug": "taarruz",
             "icon": "crosshair", "color": "accent-red",
             "description_tr": "Derin taarruz, SEAD, yakin hava destegi ve stratejik bombalama.", "sort_order": 2},
            {"name_tr": "ISR", "name_en": "Intelligence, Surveillance, Reconnaissance", "slug": "isr",
             "icon": "eye", "color": "accent-blue",
             "description_tr": "Istihbarat, gozetleme ve kesif gorevleri.", "sort_order": 3},
            {"name_tr": "Cok Rollu", "name_en": "Multi-Role", "slug": "cok-rollu",
             "icon": "layers", "color": "accent-purple",
             "description_tr": "Birden fazla gorevi yurutebilen cok amacli platformlar.", "sort_order": 4},
            {"name_tr": "Ozel Gucler", "name_en": "Special Operations", "slug": "ozel-gucler",
             "icon": "ghost", "color": "accent-amber",
             "description_tr": "Gizli nufuz, aldatma ve elektronik harp gorevleri.", "sort_order": 5},
            {"name_tr": "Deneysel", "name_en": "Experimental", "slug": "deneysel",
             "icon": "flask-conical", "color": "accent-green",
             "description_tr": "Hiz, irtifa ve menzil rekor denemeleri.", "sort_order": 6},
            {"name_tr": "Seri Uretim", "name_en": "Full Production", "slug": "seri-uretim",
             "icon": "crown", "color": "accent-amber",
             "description_tr": "Tum modullerin tam entegrasyonu ile en ust duzey uretim kalitesinde optimizasyon. Endustriyel sertifikasyon seviyesi.", "sort_order": 0},
        ]
        for c in cats:
            ScenarioCategory.objects.create(**c)
        self.stdout.write(f"  {len(cats)} kategori olusturuldu.")

    # ── Senaryolar ─────────────────────────────────────────────

    def _seed_scenarios(self):
        MissionScenario.objects.all().delete()
        cat = {c.slug: c for c in ScenarioCategory.objects.all()}
        scenarios = [
            # ── Hava Ustunlugu ──
            {
                "name_tr": "Hava Hakimiyeti Devriyesi", "name_en": "Air Dominance Patrol",
                "slug": "hava-hakimiyeti-devriyesi", "category": cat["hava-ustunlugu"],
                "description_tr": "Belirli bir hava sahasinda 2+ saat suren hava hakimiyeti devriyesi. Yuksek irtifada CAP ucu ile tehditlere aninda mudahale.",
                "difficulty": 4, "icon": "radar",
                "mission_profile": "cap", "parameter_bounds_preset": "transonic",
                "engine_preset": "jetcat_p550", "threat_model": "sa_22",
                "mod_stealth": True, "mod_engine_cycle": True, "mod_control": True,
                "mod_combat": True, "mod_mission": True, "mod_advanced_structures": False,
                "recommended_algorithm": "nsga3", "recommended_population": 200, "recommended_generations": 800,
                "mach_number": 0.85, "cruise_altitude_m": 9000, "panel_count_wing": 60,
                "variable_overrides": {"wing_sweep_deg": {"min": 30, "max": 50}, "design_cruise_mach": {"min": 0.80, "max": 1.05}},
                "priority_constraints": ["g01-g15", "g36-g46", "g75-g82", "g83-g90"],
                "mission_parameters": {"combat_radius_min_km": 400, "time_on_station_hr": 2.0, "p_survive_min": 0.85},
                "expected_outputs": {"l_over_d_range": [8, 13], "mass_range_kg": [35, 70]},
                "sort_order": 1,
            },
            {
                "name_tr": "Noktasal Hava Savunmasi", "name_en": "Point Air Defense",
                "slug": "noktasal-hava-savunmasi", "category": cat["hava-ustunlugu"],
                "description_tr": "Kritik tesis veya ussu koruyan DCA gorevi. Kisa sureli ama yuksek tepki sureli savunma devriyesi.",
                "difficulty": 3, "icon": "shield-alert",
                "mission_profile": "dca", "parameter_bounds_preset": "transonic",
                "engine_preset": "jetcat_p550", "threat_model": "generic",
                "mod_stealth": False, "mod_engine_cycle": True, "mod_control": True,
                "mod_combat": True, "mod_mission": True, "mod_advanced_structures": False,
                "recommended_algorithm": "nsga2", "recommended_population": 150, "recommended_generations": 500,
                "mach_number": 0.90, "cruise_altitude_m": 8000, "panel_count_wing": 50,
                "variable_overrides": {"wing_sweep_deg": {"min": 25, "max": 45}, "design_cruise_mach": {"min": 0.85, "max": 1.1}},
                "priority_constraints": ["g01-g15", "g60-g65", "g75-g82", "g83-g90"],
                "mission_parameters": {"combat_radius_min_km": 200, "time_on_station_hr": 1.5},
                "expected_outputs": {"l_over_d_range": [7, 12], "mass_range_kg": [30, 55]},
                "sort_order": 2,
            },
            {
                "name_tr": "Refakatci Koruma", "name_en": "Escort Protection",
                "slug": "refakatci-koruma", "category": cat["hava-ustunlugu"],
                "description_tr": "Bomber, tanker veya AWACS gibi yuksek degerli hedeflere refakat gorevi. Uzun menzil, havadan havaya odakli.",
                "difficulty": 5, "icon": "shield-check",
                "mission_profile": "escort", "parameter_bounds_preset": "transonic",
                "engine_preset": "jetcat_p550", "threat_model": "sa_21",
                "mod_stealth": True, "mod_engine_cycle": True, "mod_control": True,
                "mod_combat": True, "mod_mission": True, "mod_advanced_structures": False,
                "recommended_algorithm": "nsga3", "recommended_population": 200, "recommended_generations": 1000,
                "mach_number": 0.80, "cruise_altitude_m": 10000, "panel_count_wing": 60,
                "variable_overrides": {"wing_sweep_deg": {"min": 28, "max": 48}, "fuel_fraction": {"min": 0.28, "max": 0.35}},
                "priority_constraints": ["g01-g15", "g36-g46", "g75-g82", "g83-g90"],
                "mission_parameters": {"combat_radius_min_km": 600, "time_on_station_hr": 0.5, "p_survive_min": 0.90},
                "expected_outputs": {"l_over_d_range": [9, 14], "mass_range_kg": [40, 75]},
                "sort_order": 3,
            },
            {
                "name_tr": "Taarruz Hava Hakimiyeti", "name_en": "Offensive Counter Air",
                "slug": "taarruz-hava-hakimiyeti", "category": cat["hava-ustunlugu"],
                "description_tr": "Dusman hava uslerini hedef alan OCA gorevi. Dusman hava kuvvetlerini yerde imha etme.",
                "difficulty": 5, "icon": "swords",
                "mission_profile": "oca", "parameter_bounds_preset": "transonic",
                "engine_preset": "jetcat_p550", "threat_model": "sa_21",
                "mod_stealth": True, "mod_engine_cycle": True, "mod_control": True,
                "mod_combat": True, "mod_mission": True, "mod_advanced_structures": True,
                "recommended_algorithm": "nsga3", "recommended_population": 250, "recommended_generations": 1000,
                "mach_number": 0.90, "cruise_altitude_m": 300, "panel_count_wing": 60,
                "variable_overrides": {"wing_sweep_deg": {"min": 35, "max": 55}, "design_max_load_factor": {"min": 6.0, "max": 9.0}},
                "priority_constraints": ["g01-g15", "g28-g46", "g47-g59", "g75-g82", "g83-g90"],
                "mission_parameters": {"combat_radius_min_km": 500, "p_survive_min": 0.80, "unit_cost_limit_musd": 35},
                "expected_outputs": {"l_over_d_range": [7, 11], "mass_range_kg": [40, 80]},
                "sort_order": 4,
            },
            # ── Taarruz ──
            {
                "name_tr": "Derin Taarruz", "name_en": "Deep Strike",
                "slug": "derin-taarruz", "category": cat["taarruz"],
                "description_tr": "Dusman hat gerisindeki stratejik hedeflere Hi-Lo-Hi profilli derin taarruz. Yuksek irtifadan alcak irtifaya gecisle hedefe yaklasim.",
                "difficulty": 5, "icon": "bomb",
                "mission_profile": "hi_lo_hi", "parameter_bounds_preset": "transonic",
                "engine_preset": "jetcat_p550", "threat_model": "sa_21",
                "mod_stealth": True, "mod_engine_cycle": True, "mod_control": True,
                "mod_combat": False, "mod_mission": True, "mod_advanced_structures": True,
                "recommended_algorithm": "nsga3", "recommended_population": 200, "recommended_generations": 800,
                "mach_number": 0.85, "cruise_altitude_m": 11000, "panel_count_wing": 60,
                "variable_overrides": {"wing_sweep_deg": {"min": 30, "max": 55}, "fuel_fraction": {"min": 0.28, "max": 0.35}},
                "priority_constraints": ["g01-g15", "g36-g46", "g47-g59", "g75-g82"],
                "mission_parameters": {"combat_radius_min_km": 800, "p_survive_min": 0.85},
                "expected_outputs": {"l_over_d_range": [9, 14], "mass_range_kg": [45, 85]},
                "sort_order": 1,
            },
            {
                "name_tr": "SEAD — Hava Savunma Baskisi", "name_en": "SEAD",
                "slug": "sead-hava-savunma-baskisi", "category": cat["taarruz"],
                "description_tr": "Dusman hava savunma sistemlerini bastirmak/imha etmek icin ozel gorev. Anti-radyasyon muhimmat tasiyan dusuk irtifa nufuzu.",
                "difficulty": 5, "icon": "zap",
                "mission_profile": "sead", "parameter_bounds_preset": "transonic",
                "engine_preset": "jetcat_p550", "threat_model": "sa_21",
                "mod_stealth": True, "mod_engine_cycle": True, "mod_control": True,
                "mod_combat": True, "mod_mission": True, "mod_advanced_structures": False,
                "recommended_algorithm": "nsga3", "recommended_population": 250, "recommended_generations": 1000,
                "mach_number": 0.90, "cruise_altitude_m": 300, "panel_count_wing": 60,
                "variable_overrides": {"wing_sweep_deg": {"min": 35, "max": 55}, "design_cruise_mach": {"min": 0.85, "max": 1.15}},
                "priority_constraints": ["g01-g15", "g36-g46", "g75-g82", "g83-g90"],
                "mission_parameters": {"combat_radius_min_km": 400, "p_survive_min": 0.75},
                "expected_outputs": {"l_over_d_range": [7, 11], "mass_range_kg": [40, 75]},
                "sort_order": 2,
            },
            {
                "name_tr": "Yakin Hava Destegi", "name_en": "Close Air Support",
                "slug": "yakin-hava-destegi", "category": cat["taarruz"],
                "description_tr": "Kara kuvvetlerine yakin hava destegi. Dusuk irtifada uzun sure kalma, hassas muhimmat kullanimi.",
                "difficulty": 3, "icon": "target",
                "mission_profile": "lo_lo_lo", "parameter_bounds_preset": "subsonic",
                "engine_preset": "jetcat_p400", "threat_model": "sa_22",
                "mod_stealth": False, "mod_engine_cycle": False, "mod_control": True,
                "mod_combat": True, "mod_mission": True, "mod_advanced_structures": False,
                "recommended_algorithm": "nsga2", "recommended_population": 150, "recommended_generations": 500,
                "mach_number": 0.45, "cruise_altitude_m": 1500, "panel_count_wing": 40,
                "variable_overrides": {"wing_sweep_deg": {"min": 5, "max": 20}, "wing_aspect_ratio": {"min": 6, "max": 11}},
                "priority_constraints": ["g01-g15", "g16-g22", "g75-g82", "g83-g90"],
                "mission_parameters": {"time_on_station_hr": 3.0, "combat_radius_min_km": 150},
                "expected_outputs": {"l_over_d_range": [10, 16], "mass_range_kg": [25, 55]},
                "sort_order": 3,
            },
            {
                "name_tr": "Stratejik Bombalama", "name_en": "Strategic Bombardment",
                "slug": "stratejik-bombalama", "category": cat["taarruz"],
                "description_tr": "Uzun menzilli stratejik hedeflere yuksek irtifadan hassas vurucu platform. Maksimum menzil ve yukleme kapasitesi.",
                "difficulty": 5, "icon": "rocket",
                "mission_profile": "hi_lo_hi", "parameter_bounds_preset": "transonic",
                "engine_preset": "jetcat_p550", "threat_model": "sa_17",
                "mod_stealth": True, "mod_engine_cycle": True, "mod_control": True,
                "mod_combat": False, "mod_mission": True, "mod_advanced_structures": True,
                "recommended_algorithm": "nsga3", "recommended_population": 300, "recommended_generations": 1500,
                "mach_number": 0.82, "cruise_altitude_m": 12000, "panel_count_wing": 60,
                "variable_overrides": {"wing_sweep_deg": {"min": 25, "max": 45}, "fuel_fraction": {"min": 0.30, "max": 0.38}},
                "priority_constraints": ["g01-g15", "g36-g46", "g47-g59", "g75-g82"],
                "mission_parameters": {"combat_radius_min_km": 1000, "p_survive_min": 0.90},
                "expected_outputs": {"l_over_d_range": [10, 15], "mass_range_kg": [50, 95]},
                "sort_order": 4,
            },
            # ── ISR ──
            {
                "name_tr": "Uzun Sureli Gozetleme", "name_en": "Long Endurance ISR",
                "slug": "uzun-sureli-gozetleme", "category": cat["isr"],
                "description_tr": "4+ saat havada kalma ile genis alan gozetlemesi. Yuksek L/D, dusuk yakit tuketimi oncelikli.",
                "difficulty": 2, "icon": "scan-eye",
                "mission_profile": "cap", "parameter_bounds_preset": "subsonic",
                "engine_preset": "jetcat_p400", "threat_model": "none",
                "mod_stealth": False, "mod_engine_cycle": False, "mod_control": True,
                "mod_combat": False, "mod_mission": True, "mod_advanced_structures": False,
                "recommended_algorithm": "nsga2", "recommended_population": 150, "recommended_generations": 600,
                "mach_number": 0.35, "cruise_altitude_m": 5000, "panel_count_wing": 50,
                "variable_overrides": {"wing_sweep_deg": {"min": 0, "max": 15}, "wing_aspect_ratio": {"min": 8, "max": 12}},
                "priority_constraints": ["g01-g15", "g16-g22", "g75-g82"],
                "mission_parameters": {"time_on_station_hr": 4.0, "combat_radius_min_km": 200},
                "expected_outputs": {"l_over_d_range": [12, 18], "mass_range_kg": [20, 45]},
                "sort_order": 1,
            },
            {
                "name_tr": "Deniz Gozetleme Devriyesi", "name_en": "Maritime Patrol",
                "slug": "deniz-gozetleme-devriyesi", "category": cat["isr"],
                "description_tr": "Genis deniz alani uzerinde gozetleme devriyesi. Dusuk irtifa, uzun menzil, deniz uyumlu malzeme.",
                "difficulty": 2, "icon": "ship",
                "mission_profile": "cap", "parameter_bounds_preset": "subsonic",
                "engine_preset": "jetcat_p400", "threat_model": "generic",
                "mod_stealth": False, "mod_engine_cycle": False, "mod_control": True,
                "mod_combat": False, "mod_mission": True, "mod_advanced_structures": False,
                "recommended_algorithm": "nsga2", "recommended_population": 150, "recommended_generations": 500,
                "mach_number": 0.40, "cruise_altitude_m": 3000, "panel_count_wing": 40,
                "variable_overrides": {"wing_sweep_deg": {"min": 0, "max": 15}, "wing_aspect_ratio": {"min": 7, "max": 12}},
                "priority_constraints": ["g01-g15", "g16-g22", "g75-g82"],
                "mission_parameters": {"time_on_station_hr": 3.0, "combat_radius_min_km": 300},
                "expected_outputs": {"l_over_d_range": [11, 17], "mass_range_kg": [25, 50]},
                "sort_order": 2,
            },
            {
                "name_tr": "Sinir Gozetleme", "name_en": "Border Surveillance",
                "slug": "sinir-gozetleme", "category": cat["isr"],
                "description_tr": "Sinir hatti boyunca suren gozetleme gorevi. Orta irtifa, sensor platformu agirlikli, dusuk maliyet.",
                "difficulty": 1, "icon": "map-pin",
                "mission_profile": "cap", "parameter_bounds_preset": "subsonic",
                "engine_preset": "kingtech_k180g", "threat_model": "none",
                "mod_stealth": False, "mod_engine_cycle": False, "mod_control": True,
                "mod_combat": False, "mod_mission": True, "mod_advanced_structures": False,
                "recommended_algorithm": "nsga2", "recommended_population": 100, "recommended_generations": 400,
                "mach_number": 0.30, "cruise_altitude_m": 3000, "panel_count_wing": 30,
                "variable_overrides": {"wing_sweep_deg": {"min": 0, "max": 10}, "wing_aspect_ratio": {"min": 8, "max": 12}},
                "priority_constraints": ["g01-g15", "g16-g22", "g75-g82"],
                "mission_parameters": {"time_on_station_hr": 4.0, "combat_radius_min_km": 100},
                "expected_outputs": {"l_over_d_range": [13, 20], "mass_range_kg": [15, 35]},
                "sort_order": 3,
            },
            # ── Cok Rollu ──
            {
                "name_tr": "Cok Rollu Taktik Platform", "name_en": "Multi-Role Tactical",
                "slug": "cok-rollu-taktik", "category": cat["cok-rollu"],
                "description_tr": "Taarruz ve hava ustunlugu gorevlerini birlikte yurutebilen cok amacli UCAV. Dengeli performans.",
                "difficulty": 5, "icon": "hexagon",
                "mission_profile": "hi_lo_hi", "parameter_bounds_preset": "transonic",
                "engine_preset": "jetcat_p550", "threat_model": "sa_22",
                "mod_stealth": True, "mod_engine_cycle": True, "mod_control": True,
                "mod_combat": True, "mod_mission": True, "mod_advanced_structures": True,
                "recommended_algorithm": "nsga3", "recommended_population": 300, "recommended_generations": 1500,
                "mach_number": 0.85, "cruise_altitude_m": 9000, "panel_count_wing": 60,
                "variable_overrides": {"wing_sweep_deg": {"min": 30, "max": 50}, "design_cruise_mach": {"min": 0.80, "max": 1.05}},
                "priority_constraints": ["g01-g90"],
                "mission_parameters": {"combat_radius_min_km": 500, "time_on_station_hr": 1.0, "p_survive_min": 0.85},
                "expected_outputs": {"l_over_d_range": [8, 13], "mass_range_kg": [40, 80]},
                "sort_order": 1,
            },
            {
                "name_tr": "Sadik Adam (Loyal Wingman)", "name_en": "Loyal Wingman",
                "slug": "sadik-adam", "category": cat["cok-rollu"],
                "description_tr": "Pilotlu savasla birlikte ucabilen otonom wingman. Dusuk maliyet, yeterli performans, yuksek otonom yetkinlik.",
                "difficulty": 3, "icon": "users",
                "mission_profile": "escort", "parameter_bounds_preset": "transonic",
                "engine_preset": "swiwin_sw200b", "threat_model": "sa_22",
                "mod_stealth": True, "mod_engine_cycle": False, "mod_control": True,
                "mod_combat": True, "mod_mission": True, "mod_advanced_structures": False,
                "recommended_algorithm": "nsga2", "recommended_population": 200, "recommended_generations": 800,
                "mach_number": 0.75, "cruise_altitude_m": 8000, "panel_count_wing": 40,
                "variable_overrides": {"wing_sweep_deg": {"min": 20, "max": 40}, "design_cruise_mach": {"min": 0.70, "max": 0.90}},
                "priority_constraints": ["g01-g15", "g36-g46", "g75-g82", "g83-g90"],
                "mission_parameters": {"combat_radius_min_km": 300, "p_survive_min": 0.70, "unit_cost_limit_musd": 10},
                "expected_outputs": {"l_over_d_range": [8, 12], "mass_range_kg": [20, 45]},
                "sort_order": 2,
            },
            {
                "name_tr": "Muharebe Arama Kurtarma", "name_en": "Combat SAR",
                "slug": "muharebe-arama-kurtarma", "category": cat["cok-rollu"],
                "description_tr": "Dusman hat gerisinde dusurulmus personelin konumlandirilmasi ve tahliye destegi. Dusuk irtifa penetrasyonu.",
                "difficulty": 4, "icon": "heart-pulse",
                "mission_profile": "lo_lo_lo", "parameter_bounds_preset": "subsonic",
                "engine_preset": "jetcat_p400", "threat_model": "sa_17",
                "mod_stealth": True, "mod_engine_cycle": False, "mod_control": True,
                "mod_combat": False, "mod_mission": True, "mod_advanced_structures": False,
                "recommended_algorithm": "nsga2", "recommended_population": 150, "recommended_generations": 600,
                "mach_number": 0.55, "cruise_altitude_m": 300, "panel_count_wing": 40,
                "variable_overrides": {"wing_sweep_deg": {"min": 10, "max": 25}, "design_cruise_mach": {"min": 0.45, "max": 0.65}},
                "priority_constraints": ["g01-g15", "g36-g46", "g75-g82"],
                "mission_parameters": {"combat_radius_min_km": 250, "time_on_station_hr": 1.5, "p_survive_min": 0.80},
                "expected_outputs": {"l_over_d_range": [9, 14], "mass_range_kg": [25, 50]},
                "sort_order": 3,
            },
            # ── Ozel Gucler ──
            {
                "name_tr": "Gizli Nufuz", "name_en": "Stealth Penetration",
                "slug": "gizli-nufuz", "category": cat["ozel-gucler"],
                "description_tr": "S-400 gibi yuksek tehdit ortaminda gizli nufuz gorevi. Minimum RCS, azami hayatta kalma.",
                "difficulty": 5, "icon": "ghost",
                "mission_profile": "hi_lo_hi", "parameter_bounds_preset": "transonic",
                "engine_preset": "jetcat_p550", "threat_model": "sa_21",
                "mod_stealth": True, "mod_engine_cycle": True, "mod_control": True,
                "mod_combat": True, "mod_mission": True, "mod_advanced_structures": True,
                "recommended_algorithm": "nsga3", "recommended_population": 300, "recommended_generations": 2000,
                "mach_number": 0.88, "cruise_altitude_m": 300, "panel_count_wing": 80,
                "variable_overrides": {"wing_sweep_deg": {"min": 40, "max": 55}, "wing_thickness_ratio": {"min": 0.04, "max": 0.09}},
                "priority_constraints": ["g36-g46", "g75-g82"],
                "mission_parameters": {"combat_radius_min_km": 600, "p_survive_min": 0.90, "rcs_frontal_limit_dbsm": -30},
                "expected_outputs": {"l_over_d_range": [7, 11], "mass_range_kg": [45, 85]},
                "sort_order": 1,
            },
            {
                "name_tr": "Aldatma IHA", "name_en": "Decoy UCAV",
                "slug": "aldatma-iha", "category": cat["ozel-gucler"],
                "description_tr": "Dusman radar ve hava savunmalarini aldatmak icin buyuk RCS profili yansitan platform. Ucuz, harcanan.",
                "difficulty": 1, "icon": "copy",
                "mission_profile": "lo_lo_lo", "parameter_bounds_preset": "subsonic",
                "engine_preset": "kingtech_k180g", "threat_model": "sa_22",
                "mod_stealth": False, "mod_engine_cycle": False, "mod_control": True,
                "mod_combat": False, "mod_mission": True, "mod_advanced_structures": False,
                "recommended_algorithm": "nsga2", "recommended_population": 100, "recommended_generations": 300,
                "mach_number": 0.50, "cruise_altitude_m": 1000, "panel_count_wing": 20,
                "variable_overrides": {"wing_span_m": {"min": 1.5, "max": 3.0}, "fuselage_length_m": {"min": 1.5, "max": 2.5}},
                "priority_constraints": ["g01-g15", "g16-g22"],
                "mission_parameters": {"combat_radius_min_km": 100, "unit_cost_limit_musd": 2},
                "expected_outputs": {"l_over_d_range": [8, 14], "mass_range_kg": [10, 25]},
                "sort_order": 2,
            },
            {
                "name_tr": "Elektronik Taarruz", "name_en": "Electronic Attack",
                "slug": "elektronik-taarruz", "category": cat["ozel-gucler"],
                "description_tr": "Dusman iletisim ve radar sistemlerine elektronik saldiri gorevi. Genis bant EW yukuyle bolgede surme.",
                "difficulty": 4, "icon": "wifi",
                "mission_profile": "cap", "parameter_bounds_preset": "subsonic",
                "engine_preset": "jetcat_p400", "threat_model": "sa_17",
                "mod_stealth": True, "mod_engine_cycle": False, "mod_control": True,
                "mod_combat": False, "mod_mission": True, "mod_advanced_structures": False,
                "recommended_algorithm": "nsga2", "recommended_population": 150, "recommended_generations": 600,
                "mach_number": 0.50, "cruise_altitude_m": 6000, "panel_count_wing": 40,
                "variable_overrides": {"wing_sweep_deg": {"min": 10, "max": 25}, "payload_mass_kg": {"min": 5, "max": 12}},
                "priority_constraints": ["g01-g15", "g36-g46", "g75-g82"],
                "mission_parameters": {"time_on_station_hr": 3.0, "combat_radius_min_km": 200, "p_survive_min": 0.85},
                "expected_outputs": {"l_over_d_range": [10, 15], "mass_range_kg": [25, 55]},
                "sort_order": 3,
            },
            # ── Deneysel ──
            {
                "name_tr": "Hiz Rekoru Denemesi", "name_en": "Speed Record Attempt",
                "slug": "hiz-rekoru-denemesi", "category": cat["deneysel"],
                "description_tr": "Maksimum hiz icin tasarlanan deneysel platform. Transonik/supersonik rejim, minimum surukleme.",
                "difficulty": 4, "icon": "gauge",
                "mission_profile": "hi_lo_hi", "parameter_bounds_preset": "transonic",
                "engine_preset": "jetcat_p550", "threat_model": "none",
                "mod_stealth": False, "mod_engine_cycle": True, "mod_control": True,
                "mod_combat": False, "mod_mission": False, "mod_advanced_structures": True,
                "recommended_algorithm": "nsga2", "recommended_population": 200, "recommended_generations": 800,
                "mach_number": 1.15, "cruise_altitude_m": 10000, "panel_count_wing": 60,
                "variable_overrides": {"wing_sweep_deg": {"min": 40, "max": 55}, "wing_thickness_ratio": {"min": 0.04, "max": 0.08}},
                "priority_constraints": ["g01-g15", "g47-g59", "g60-g65"],
                "mission_parameters": {"design_speed_mach": 1.2},
                "expected_outputs": {"l_over_d_range": [5, 9], "mass_range_kg": [30, 60]},
                "sort_order": 1,
            },
            {
                "name_tr": "Yuksek Irtifa Platformu", "name_en": "High Altitude Platform",
                "slug": "yuksek-irtifa-platformu", "category": cat["deneysel"],
                "description_tr": "Maksimum irtifa kapasitesi icin tasarlanan platform. Yuksek AR kanat, verimli motor, hafif yapisal tasarim.",
                "difficulty": 3, "icon": "mountain",
                "mission_profile": "cap", "parameter_bounds_preset": "subsonic",
                "engine_preset": "jetcat_p400", "threat_model": "none",
                "mod_stealth": False, "mod_engine_cycle": False, "mod_control": True,
                "mod_combat": False, "mod_mission": True, "mod_advanced_structures": True,
                "recommended_algorithm": "nsga2", "recommended_population": 200, "recommended_generations": 800,
                "mach_number": 0.40, "cruise_altitude_m": 12000, "panel_count_wing": 50,
                "variable_overrides": {"wing_sweep_deg": {"min": 0, "max": 10}, "wing_aspect_ratio": {"min": 10, "max": 15}},
                "priority_constraints": ["g01-g15", "g47-g59", "g75-g82"],
                "mission_parameters": {"service_ceiling_m": 15000, "time_on_station_hr": 3.0},
                "expected_outputs": {"l_over_d_range": [14, 22], "mass_range_kg": [20, 40]},
                "sort_order": 2,
            },
            {
                "name_tr": "Menzil Testi", "name_en": "Range Endurance Test",
                "slug": "menzil-testi", "category": cat["deneysel"],
                "description_tr": "Maksimum menzil ve havada kalma suresi icin optimizasyon. Breguet menzil denkleminin sinirlarini zorlama.",
                "difficulty": 2, "icon": "route",
                "mission_profile": "cap", "parameter_bounds_preset": "subsonic",
                "engine_preset": "jetcat_p400", "threat_model": "none",
                "mod_stealth": False, "mod_engine_cycle": False, "mod_control": True,
                "mod_combat": False, "mod_mission": True, "mod_advanced_structures": False,
                "recommended_algorithm": "nsga2", "recommended_population": 150, "recommended_generations": 600,
                "mach_number": 0.38, "cruise_altitude_m": 6000, "panel_count_wing": 40,
                "variable_overrides": {"wing_sweep_deg": {"min": 0, "max": 12}, "wing_aspect_ratio": {"min": 9, "max": 12}},
                "priority_constraints": ["g01-g15", "g16-g22", "g75-g82"],
                "mission_parameters": {"time_on_station_hr": 5.0, "ferry_range_km_min": 1000},
                "expected_outputs": {"l_over_d_range": [14, 20], "mass_range_kg": [20, 45]},
                "sort_order": 3,
            },
            # ── Seri Uretim (En Ust Duzey) ──
            {
                "name_tr": "Tam Entegre Seri Uretim", "name_en": "Full-Integration Production Platform",
                "slug": "tam-entegre-seri-uretim", "category": cat["seri-uretim"],
                "description_tr": (
                    "TUM modullerin tam entegrasyonu ile en ust duzey uretim kalitesinde cok amacli UCAV tasarimi. "
                    "Aerodinamik, stealth, yapisal mukavemet, motor dongusu, kontrol, muharebe AI, gorev profili ve "
                    "gelismis yapilar dahil 90 kisitin tamami degerlendirilir. Sertifikasyon seviyesinde analiz derinligi "
                    "ile endustriyel uretim kararlarini destekler. NSGA-III ile kapsamli Pareto front olusturma, "
                    "Tier 5 Arastirma Seviyesi ile eslestirilen varsayilan parametrelerle birlikte gelir."
                ),
                "difficulty": 5, "icon": "crown",
                "mission_profile": "hi_lo_hi", "parameter_bounds_preset": "transonic",
                "engine_preset": "jetcat_p550", "threat_model": "sa_21",
                "mod_stealth": True, "mod_engine_cycle": True, "mod_control": True,
                "mod_combat": True, "mod_mission": True, "mod_advanced_structures": True,
                "recommended_algorithm": "nsga3", "recommended_population": 1000, "recommended_generations": 10000,
                "mach_number": 0.90, "cruise_altitude_m": 9000, "panel_count_wing": 80,
                "viscous_correction": "empirical",
                "variable_overrides": {
                    "wing_sweep_deg": {"min": 25, "max": 55},
                    "wing_aspect_ratio": {"min": 2.5, "max": 5.0},
                    "wing_thickness_ratio": {"min": 0.04, "max": 0.10},
                    "fuselage_length_m": {"min": 4.0, "max": 9.0},
                    "fuselage_width_m": {"min": 0.5, "max": 1.2},
                    "engine_bypass_ratio": {"min": 0.0, "max": 1.5},
                    "inlet_cone_angle_deg": {"min": 5, "max": 20},
                    "payload_mass_kg": {"min": 50, "max": 250},
                    "fuel_fraction": {"min": 0.20, "max": 0.40},
                    "tail_volume_coeff": {"min": 0.02, "max": 0.06},
                },
                "frozen_variables": [],
                "priority_constraints": [
                    "g01-g15", "g16-g22", "g23-g27", "g28-g46",
                    "g47-g59", "g60-g65", "g67-g74", "g75-g82", "g83-g90",
                ],
                "mission_parameters": {
                    "combat_radius_min_km": 800,
                    "time_on_station_hr": 2.0,
                    "p_survive_min": 0.85,
                    "max_rcs_frontal_dbsm": -20.0,
                    "min_combat_ceiling_m": 12000,
                    "takeoff_distance_max_m": 600,
                    "landing_distance_max_m": 800,
                    "max_g_load": 7.0,
                    "min_turn_rate_deg_s": 15.0,
                    "ferry_range_km_min": 2000,
                    "mtow_max_kg": 3500,
                    "unit_cost_max_musd": 15.0,
                },
                "expected_outputs": {
                    "l_over_d_range": [7, 14],
                    "mass_range_kg": [150, 350],
                    "rcs_frontal_dbsm_range": [-25, -15],
                    "combat_radius_km_range": [600, 1200],
                    "p_survive_range": [0.75, 0.95],
                    "unit_cost_musd_range": [5.0, 15.0],
                },
                "sort_order": 1,
            },
        ]
        for s in scenarios:
            MissionScenario.objects.create(**s)
        self.stdout.write(f"  {len(scenarios)} senaryo olusturuldu.")

    # ── Presetler ──────────────────────────────────────────────

    def _seed_presets(self):
        OptimizationPreset.objects.all().delete()
        presets = [
            {
                "name_tr": "Hizli Kesif", "name_en": "Rapid Exploration",
                "slug": "hizli-kesif", "tier": 1, "icon": "zap", "color": "accent-green",
                "description_tr": "Hizli fizibilite kontrolu. Tasarim uzayi hakkinda genel fikir edinmek icin. 5 dakika icinde sonuc.",
                "algorithm": "nsga2", "population_size": 50, "max_generations": 100,
                "crossover_eta": 10, "mutation_eta": 15, "stagnation_generations": 20, "checkpoint_interval": 50,
                "estimated_time_minutes": 5, "estimated_evaluations": 5000,
            },
            {
                "name_tr": "Standart Analiz", "name_en": "Standard Analysis",
                "slug": "standart-analiz", "tier": 2, "icon": "gauge", "color": "accent-cyan",
                "description_tr": "Dengeli kalite/hiz orani. Cogu senaryo icin varsayilan seviye. Makul Pareto frontu.",
                "algorithm": "nsga2", "population_size": 150, "max_generations": 500,
                "crossover_eta": 15, "mutation_eta": 20, "stagnation_generations": 50, "checkpoint_interval": 100,
                "estimated_time_minutes": 30, "estimated_evaluations": 75000,
            },
            {
                "name_tr": "Detayli Optimizasyon", "name_en": "Detailed Optimization",
                "slug": "detayli-optimizasyon", "tier": 3, "icon": "microscope", "color": "accent-blue",
                "description_tr": "Yuksek kaliteli Pareto front. Tasarim kararlarinda guvenilir sonuclar icin.",
                "algorithm": "nsga3", "population_size": 300, "max_generations": 2000,
                "crossover_eta": 15, "mutation_eta": 20, "stagnation_generations": 100, "checkpoint_interval": 200,
                "estimated_time_minutes": 240, "estimated_evaluations": 600000,
            },
            {
                "name_tr": "Endustriyel Kalite", "name_en": "Industrial Grade",
                "slug": "endustriyel-kalite", "tier": 4, "icon": "factory", "color": "accent-purple",
                "description_tr": "Uretim kalitesinde sonuclar. Nihai tasarim kararlari ve muhendislik raporlari icin.",
                "algorithm": "nsga3", "population_size": 500, "max_generations": 5000,
                "crossover_eta": 20, "mutation_eta": 25, "stagnation_generations": 200, "checkpoint_interval": 500,
                "estimated_time_minutes": 1440, "estimated_evaluations": 2500000,
            },
            {
                "name_tr": "Arastirma Seviyesi", "name_en": "Research Grade",
                "slug": "arastirma-seviyesi", "tier": 5, "icon": "flask-conical", "color": "accent-amber",
                "description_tr": "Maksimum dogruluk. Akademik yayin ve detayli AR-GE calismalari icin. 72+ saat.",
                "algorithm": "nsga3", "population_size": 1000, "max_generations": 10000,
                "crossover_eta": 20, "mutation_eta": 30, "stagnation_generations": 500, "checkpoint_interval": 1000,
                "estimated_time_minutes": 4320, "estimated_evaluations": 10000000,
            },
        ]
        for p in presets:
            OptimizationPreset.objects.create(**p)
        self.stdout.write(f"  {len(presets)} preset olusturuldu.")

    # ── Egitim planlari ────────────────────────────────────────

    def _seed_training_plans(self):
        TrainingPlan.objects.all().delete()
        plans = [
            {"name": "L/D Orani Tahmini", "target_variable": "aero_L_over_D", "model_type": "ensemble", "min_samples_required": 5000, "priority": 1,
             "description": "Kaldirma/surukleme orani icin ensemble (RF+GB+NN) model egitimi."},
            {"name": "Toplam Kutle Tahmini", "target_variable": "wt_total_mass_kg", "model_type": "ensemble", "min_samples_required": 5000, "priority": 2,
             "description": "Toplam ucak kutlesi icin ensemble model egitimi."},
            {"name": "Surukleme Katsayisi", "target_variable": "aero_CD", "model_type": "random_forest", "min_samples_required": 5000, "priority": 3,
             "description": "CD tahmini icin Random Forest model egitimi."},
            {"name": "Kaldirma Katsayisi", "target_variable": "aero_CL", "model_type": "random_forest", "min_samples_required": 5000, "priority": 4,
             "description": "CL tahmini icin Random Forest model egitimi."},
            {"name": "CG Konumu", "target_variable": "wt_cg_mac_pct", "model_type": "gradient_boosting", "min_samples_required": 3000, "priority": 5,
             "description": "Agirlik merkezi konumu icin Gradient Boosting model egitimi."},
            {"name": "Statik Marj", "target_variable": "wt_static_margin_pct", "model_type": "gradient_boosting", "min_samples_required": 3000, "priority": 6,
             "description": "Statik kararlilik marji icin GB model egitimi."},
            {"name": "Itki/Agirlik Orani", "target_variable": "prop_thrust_to_weight", "model_type": "random_forest", "min_samples_required": 3000, "priority": 7,
             "description": "T/W orani icin Random Forest model egitimi."},
            {"name": "Muharebe Yaricapi", "target_variable": "perf_combat_radius_km", "model_type": "neural_network", "min_samples_required": 8000, "priority": 8,
             "description": "Muharebe yaricapi tahmini icin Neural Network egitimi. GPU gerektirir."},
            {"name": "Hayatta Kalma Olasiligi", "target_variable": "perf_p_survive", "model_type": "neural_network", "min_samples_required": 10000, "priority": 9,
             "description": "Hayatta kalma olasiligi icin NN model egitimi. GPU gerektirir."},
            {"name": "Uygunluk Siniflandirici", "target_variable": "obj_constraints_violated", "model_type": "gradient_boosting", "min_samples_required": 5000, "priority": 10,
             "description": "Kisit ihlali sayisi tahmini — tasarimin uygun olup olmadigini siniflandirma."},
        ]
        for p in plans:
            TrainingPlan.objects.create(**p)
        self.stdout.write(f"  {len(plans)} egitim plani olusturuldu.")

    # ── Proje ilerleme ─────────────────────────────────────────

    def _seed_progress(self):
        ProjectProgress.objects.all().delete()
        entries = [
            # ── Muhendislik Modulleri (gercek autonomous-jet-uav incelemesine dayali) ──
            {"module": "aerodynamics", "completion_pct": 93, "total_features": 18, "completed_features": 16, "in_progress_features": 1,
             "feature_breakdown": [
                 {"name": "VLM Solver (640 satir)", "status": "done", "pct": 100},
                 {"name": "Panel Solver (334 satir)", "status": "done", "pct": 100},
                 {"name": "Euler Solver (582 satir)", "status": "done", "pct": 100},
                 {"name": "Delta Wing / Vortex Lift", "status": "done", "pct": 100},
                 {"name": "High-AoA Post-Stall", "status": "done", "pct": 100},
                 {"name": "Geometry Builder (511 satir)", "status": "done", "pct": 100},
                 {"name": "Airfoil Database (NACA + NeuralFoil)", "status": "done", "pct": 100},
                 {"name": "Inlet Model (291 satir)", "status": "done", "pct": 100},
                 {"name": "Transonic Wave Drag", "status": "done", "pct": 100},
                 {"name": "Mach/Reynolds Corrections", "status": "done", "pct": 100},
                 {"name": "Drag Breakdown (Raymer form factors)", "status": "done", "pct": 100},
                 {"name": "Multi-Regime Dispatcher", "status": "done", "pct": 100},
                 {"name": "VLM Panel + AIC Cache", "status": "done", "pct": 100},
                 {"name": "Korn Equation Wave Drag (Mdd)", "status": "done", "pct": 100},
                 {"name": "PINN Aerodinamik Surrogate", "status": "done", "pct": 100},
                 {"name": "Component Drag Buildup (Raymer FF)", "status": "done", "pct": 100},
                 {"name": "Supersonic Analyzer (376 satir)", "status": "in_progress", "pct": 70},
                 {"name": "Advanced Wave Drag (Oswatitsch)", "status": "planned", "pct": 0},
             ],
             "gaps": [
                 "Laitone/Oswatitsch dalga suruklemesi — sadece stub",
                 "Sinir tabakasi gecisi — duz plaka analojisi ile sinirli",
             ],
             "notes": "5500+ satir, 18 modul. Korn Mdd, PINN surrogate, Raymer form factors eklendi."},
            {"module": "propulsion", "completion_pct": 93, "total_features": 13, "completed_features": 12, "in_progress_features": 0,
             "feature_breakdown": [
                 {"name": "Engine Cycle Analyzer (istasyon-istasyon Brayton)", "status": "done", "pct": 100},
                 {"name": "Nozzle Model (choked/unchoked)", "status": "done", "pct": 100},
                 {"name": "Afterburner Model", "status": "done", "pct": 100},
                 {"name": "Thermal Management (Tr=850K CFRP)", "status": "done", "pct": 100},
                 {"name": "Engine Constraints", "status": "done", "pct": 100},
                 {"name": "Thrust Sizing / Inlet Fit", "status": "done", "pct": 100},
                 {"name": "Inlet Recovery + BL Diverter", "status": "done", "pct": 100},
                 {"name": "Engine Spec Loader (GE XA100)", "status": "done", "pct": 100},
                 {"name": "Inlet-Engine Mass Flow Match", "status": "done", "pct": 100},
                 {"name": "Off-Design Cycle + Cooling Flow", "status": "done", "pct": 100},
                 {"name": "Compressor Surge Margin", "status": "done", "pct": 100},
                 {"name": "AB Stoichiometric Limit + Nozzle AR", "status": "done", "pct": 100},
                 {"name": "MIL-E-5008B Inlet Recovery Schedule", "status": "done", "pct": 100},
                 {"name": "Compressor Map Modelling", "status": "planned", "pct": 0},
             ],
             "gaps": [
                 "Detayli kompressor haritasi modeli eksik (sadece olcekleme)",
             ],
             "notes": "2600+ satir. MIL-E-5008B inlet recovery schedule, 3-rejim recovery eklendi."},
            {"module": "dfm", "completion_pct": 95, "total_features": 15, "completed_features": 14, "in_progress_features": 1,
             "feature_breakdown": [
                 {"name": "CAD Builder (50.5 KB parametrik)", "status": "done", "pct": 100},
                 {"name": "AP242 STEP Export (STEPCAFControl)", "status": "done", "pct": 100},
                 {"name": "Wing/Tail/Control Surface", "status": "done", "pct": 100},
                 {"name": "ATA-100 Assembly + Aerospace BOM", "status": "done", "pct": 100},
                 {"name": "Naming Convention (AE-IHA)", "status": "done", "pct": 100},
                 {"name": "Internal Structure (Rib/Spar)", "status": "done", "pct": 100},
                 {"name": "G2 Geometry Converter (240pt/25sec)", "status": "done", "pct": 100},
                 {"name": "Fillet Operations (3-tier)", "status": "done", "pct": 100},
                 {"name": "Solid Validation (6 kontrol)", "status": "done", "pct": 100},
                 {"name": "7-Stage Shape Healing Pipeline", "status": "done", "pct": 100},
                 {"name": "150+ Quality Checks (CADIQ)", "status": "done", "pct": 100},
                 {"name": "GVP (Geometric Validation Properties)", "status": "done", "pct": 100},
                 {"name": "Manufacturing Constraint Check", "status": "done", "pct": 100},
                 {"name": "Boeing D6-51991 / LOTAR Compliance", "status": "done", "pct": 100},
                 {"name": "Tolerance Stack Analysis", "status": "in_progress", "pct": 50},
             ],
             "gaps": [
                 "Tolerans yigin analizi kismen eksik",
             ],
             "notes": "6500+ satir. AP242 STEP, shape healing, 150+ quality checks, ATA-100 BOM, GVP sidecar, Boeing D6-51991 compliance."},
            {"module": "weight_balance", "completion_pct": 97, "total_features": 8, "completed_features": 8, "in_progress_features": 0,
             "feature_breakdown": [
                 {"name": "Component Weight (CFRP/Al/Ti)", "status": "done", "pct": 100},
                 {"name": "CG Calculation", "status": "done", "pct": 100},
                 {"name": "Static Margin", "status": "done", "pct": 100},
                 {"name": "Mass Breakdown (Category)", "status": "done", "pct": 100},
                 {"name": "Fuel Distribution", "status": "done", "pct": 100},
                 {"name": "Inertia Matrix (Diagonal)", "status": "done", "pct": 100},
                 {"name": "Full Inertia Tensor (Izz bagimsiz + Ixz)", "status": "done", "pct": 100},
                 {"name": "Dinamik CG Zarfi (Yakit Tuketime Gore)", "status": "done", "pct": 100},
             ],
             "gaps": [
                 "Boya/astar agirlik tahsisi eksik",
             ],
             "notes": "800+ satir. Dinamik CG kayma analizi (yakit tuketimiyle) + statik marj kontrolu eklendi."},
            {"module": "pipeline", "completion_pct": 93, "total_features": 9, "completed_features": 9, "in_progress_features": 0,
             "feature_breakdown": [
                 {"name": "NSGA-II Optimizer (15.8 KB)", "status": "done", "pct": 100},
                 {"name": "Problem Definition (124 degisken)", "status": "done", "pct": 100},
                 {"name": "Fitness Evaluator (90 kisit aktif, g32+RCS)", "status": "done", "pct": 100},
                 {"name": "Dataset Collector (Parquet)", "status": "done", "pct": 100},
                 {"name": "Checkpoint / Resume", "status": "done", "pct": 100},
                 {"name": "Results I/O", "status": "done", "pct": 100},
                 {"name": "Constraint Filtering", "status": "done", "pct": 100},
                 {"name": "Surrogate-Assisted Optimization", "status": "done", "pct": 100},
                 {"name": "Multi-Fidelity Bayesian Optimizasyon", "status": "done", "pct": 100},
             ],
             "gaps": [
                 "MOEA/D + co-surrogate entegrasyonu planlanmakta",
             ],
             "notes": "4000+ satir. Multi-fidelity BO (co-kriging, cost-weighted EI) eklendi."},
            {"module": "reporting", "completion_pct": 92, "total_features": 7, "completed_features": 6, "in_progress_features": 1,
             "feature_breakdown": [
                 {"name": "PDF Generator (WeasyPrint + HTML fallback)", "status": "done", "pct": 100},
                 {"name": "Design Report (10 bolum + grafik)", "status": "done", "pct": 100},
                 {"name": "Pareto Front Plots (11.3 KB)", "status": "done", "pct": 100},
                 {"name": "Drag Breakdown Accounting", "status": "done", "pct": 100},
                 {"name": "Audit Trail / Traceability", "status": "done", "pct": 100},
                 {"name": "Design Comparison Report", "status": "done", "pct": 100},
                 {"name": "HTML/Interactive Dashboard", "status": "in_progress", "pct": 30},
             ],
             "gaps": [
                 "HTML interaktif dashboard tamamlanmiyor",
             ],
             "notes": "2600+ satir. Standart UCAV rapor sablonu + tasarim karsilastirma tablosu eklendi."},
            {"module": "stealth", "completion_pct": 92, "total_features": 10, "completed_features": 9, "in_progress_features": 0,
             "feature_breakdown": [
                 {"name": "PO + PTD RCS Solver (12.8 KB)", "status": "done", "pct": 100},
                 {"name": "IR Signature (Spectral)", "status": "done", "pct": 100},
                 {"name": "RAM Model (Absorber)", "status": "done", "pct": 100},
                 {"name": "Signature Budget (RCS/IR)", "status": "done", "pct": 100},
                 {"name": "Edge Treatments (Sawtooth/Pyramid)", "status": "done", "pct": 100},
                 {"name": "Shape Optimizer (7.7 KB)", "status": "done", "pct": 100},
                 {"name": "Multi-Frekans RCS (X/S/L-band)", "status": "done", "pct": 100},
                 {"name": "SBR Cavity Scattering", "status": "done", "pct": 100},
                 {"name": "ML RCS Surrogate (k-NN, confidence)", "status": "done", "pct": 100},
                 {"name": "Hybrid MoM/PO (Buyuk yuzey)", "status": "planned", "pct": 0},
             ],
             "gaps": [
                 "Hybrid MoM/PO buyuk yuzeyler icin eksik (suan brute-force PO)",
             ],
             "notes": "1800+ satir. ML RCS surrogate (k-NN + confidence fallback), named impedance constants."},
            {"module": "engine_cycle", "completion_pct": 92, "total_features": 8, "completed_features": 7, "in_progress_features": 1,
             "feature_breakdown": [
                 {"name": "Turbojet Cycle (Station Analysis)", "status": "done", "pct": 100},
                 {"name": "Turbofan Cycle (BPR, TIT)", "status": "done", "pct": 100},
                 {"name": "Afterburner Model", "status": "done", "pct": 100},
                 {"name": "Nozzle Model (Choked/Unchoked)", "status": "done", "pct": 100},
                 {"name": "TSFC Calculation + FAR", "status": "done", "pct": 100},
                 {"name": "Thermal Management (850K)", "status": "done", "pct": 100},
                 {"name": "Off-Design + Cooling Flow + Surge", "status": "done", "pct": 100},
                 {"name": "Inlet-Engine Distortion Match", "status": "in_progress", "pct": 70},
                 {"name": "Adaptive Cycle Engine (ACE)", "status": "planned", "pct": 0},
             ],
             "gaps": [
                 "Adaptive cycle engine (ACE) modeli eksik",
             ],
             "notes": "PBS-3000. Off-design cycle, turbin sogutma, kompressor surge margin, AB stokiyometrik limit eklendi."},
            {"module": "control", "completion_pct": 95, "total_features": 11, "completed_features": 10, "in_progress_features": 0,
             "feature_breakdown": [
                 {"name": "6-DOF EoM (Quaternion, 16 KB)", "status": "done", "pct": 100},
                 {"name": "Stability Analyzer (Eigenvalue, 26.3 KB)", "status": "done", "pct": 100},
                 {"name": "Trim Solver (Pitch/Roll)", "status": "done", "pct": 100},
                 {"name": "Control Allocation (8-surface, 15 KB)", "status": "done", "pct": 100},
                 {"name": "Envelope Protection (g-limit)", "status": "done", "pct": 100},
                 {"name": "MIL-HDBK-1797 Compliance", "status": "done", "pct": 100},
                 {"name": "Phugoid/Short-Period/Spiral Analysis", "status": "done", "pct": 100},
                 {"name": "Handling Qualities + CAP (MIL-STD-1797A)", "status": "done", "pct": 100},
                 {"name": "SAS State-Space (Lon+Lat A_cl eigenvalues)", "status": "done", "pct": 100},
                 {"name": "INDI Ucus Kontrolcusu (Smeur et al.)", "status": "done", "pct": 100},
                 {"name": "Adaptive Robust Control", "status": "planned", "pct": 0},
             ],
             "gaps": [
                 "Adaptif robust kontrol (L1 adaptive) eksik",
             ],
             "notes": "3200+ satir. INDI kontrolcu (angular accel feedback), SAS+INDI hibrit yapi."},
            {"module": "combat", "completion_pct": 88, "total_features": 10, "completed_features": 8, "in_progress_features": 1,
             "feature_breakdown": [
                 {"name": "Dogfight Env (Gymnasium, 27 KB)", "status": "done", "pct": 100},
                 {"name": "Weapon Model (BVR/WVR Pk, 15 KB)", "status": "done", "pct": 100},
                 {"name": "Sensor Fusion (AESA+IRST+EW, 21 KB)", "status": "done", "pct": 100},
                 {"name": "Countermeasures (Chaff/Flare/DRFM)", "status": "done", "pct": 100},
                 {"name": "Tactical Library (BVR/WVR, 22.5 KB)", "status": "done", "pct": 100},
                 {"name": "Mission Planner (RRT*, Dubins)", "status": "done", "pct": 100},
                 {"name": "RL Agent (REINFORCE + entropy bonus)", "status": "done", "pct": 100},
                 {"name": "Dogfight Env (gercek bandit AI + RWR)", "status": "done", "pct": 100},
                 {"name": "Multi-Agent Cooperative Tactics", "status": "in_progress", "pct": 30},
                 {"name": "MCTS Tactical Planning", "status": "planned", "pct": 0},
             ],
             "gaps": [
                 "Coklu-agent kooperatif taktik kismi tamamlanmiyor",
                 "Monte Carlo agac arama (MCTS) eksik",
             ],
             "notes": "3900+ satir. REINFORCE policy gradient, pursuit nav bandit, gercek RWR gozlemi, roll/pitch rate duzeltmesi."},
            {"module": "mission", "completion_pct": 92, "total_features": 8, "completed_features": 7, "in_progress_features": 1,
             "feature_breakdown": [
                 {"name": "7 Mission Profiles (20.9 KB)", "status": "done", "pct": 100},
                 {"name": "Survivability (Monte Carlo, 21.2 KB)", "status": "done", "pct": 100},
                 {"name": "Cost Model (DAPCA IV, 16 KB)", "status": "done", "pct": 100},
                 {"name": "Logistics (Weibull+CBM, 8.1 KB)", "status": "done", "pct": 100},
                 {"name": "Breguet Range/Endurance", "status": "done", "pct": 100},
                 {"name": "Weather Correction (BADA 4.0)", "status": "done", "pct": 100},
                 {"name": "ML Cost Correction (istatistiksel fallback)", "status": "done", "pct": 100},
                 {"name": "Lifecycle Cost (30-yil MTBF)", "status": "done", "pct": 100},
                 {"name": "Advanced ML Ensemble", "status": "planned", "pct": 0},
             ],
             "gaps": [
                 "Gelismis ML ensemble (RF+XGBoost) maliyet modeli eksik",
             ],
             "notes": "2100+ satir. DAPCA IV + istatistiksel duzeltme, 30-yil MTBF yasam dongusu maliyeti."},
            {"module": "adv_structures", "completion_pct": 90, "total_features": 17, "completed_features": 15, "in_progress_features": 1,
             "feature_breakdown": [
                 {"name": "Shell FEM (31.8 KB)", "status": "done", "pct": 100},
                 {"name": "CLT Material Model (16.2 KB)", "status": "done", "pct": 100},
                 {"name": "Panel Buckling (NACA TN 3781, 18.5 KB)", "status": "done", "pct": 100},
                 {"name": "Fatigue (Goodman+Paris, 18.7 KB)", "status": "done", "pct": 100},
                 {"name": "Beam Analysis (Spar, 10.8 KB)", "status": "done", "pct": 100},
                 {"name": "Load Cases (CS-23+JSSG-2006, 13.2 KB)", "status": "done", "pct": 100},
                 {"name": "Titanium Model (Ti-6Al-4V, 15 KB)", "status": "done", "pct": 100},
                 {"name": "Joint Analysis (Bolted, 21 KB)", "status": "done", "pct": 100},
                 {"name": "Thermal Stress (CTE, 8.9 KB)", "status": "done", "pct": 100},
                 {"name": "Flutter (p-k method, 17.5 KB)", "status": "done", "pct": 100},
                 {"name": "Damage Tolerance (MIL-HDBK-1823, 12.6 KB)", "status": "done", "pct": 100},
                 {"name": "Manufacturing Rules (Ply/Drape)", "status": "done", "pct": 100},
                 {"name": "LaRC04 Kompozit Hasar Kriterleri", "status": "done", "pct": 100},
                 {"name": "Puck Inter-Fiber Failure (IFF)", "status": "done", "pct": 100},
                 {"name": "Dijital Ikiz SHM (Paris Law + RUL)", "status": "done", "pct": 100},
                 {"name": "Transient Termal Analiz (Lumped)", "status": "done", "pct": 100},
                 {"name": "Composite Impact Damage", "status": "in_progress", "pct": 30},
                 {"name": "Fastener Preload Relaxation", "status": "planned", "pct": 0},
             ],
             "gaps": [
                 "Kompozit darbe hasari — sadece ince duvar yaklasimi",
             ],
             "notes": "6200+ satir, 15 modul. LaRC04+Puck hasar kriterleri, dijital ikiz SHM, transient termal eklendi."},
            # ── Web Modulleri (gercek ebabil_force incelemesine dayali) ──
            {"module": "web_scenarios", "completion_pct": 92, "total_features": 6, "completed_features": 5, "in_progress_features": 1,
             "feature_breakdown": [
                 {"name": "ScenarioCategory + MissionScenario Model", "status": "done", "pct": 100},
                 {"name": "21 Senaryo + 7 Kategori Seed", "status": "done", "pct": 100},
                 {"name": "4-Adimli Configure Wizard", "status": "done", "pct": 100},
                 {"name": "Senaryo Tarama Sayfasi + Filtre", "status": "done", "pct": 100},
                 {"name": "JSON API (scenarios + detail)", "status": "done", "pct": 100},
                 {"name": "Senaryo Karsilastirma Araci", "status": "planned", "pct": 0},
             ],
             "gaps": ["Senaryo karsilastirma araci henuz yok"]},
            {"module": "web_training", "completion_pct": 85, "total_features": 5, "completed_features": 4, "in_progress_features": 1,
             "feature_breakdown": [
                 {"name": "TrainingPlan + TrainingRun Model", "status": "done", "pct": 100},
                 {"name": "Kanban Board (6 kolon)", "status": "done", "pct": 100},
                 {"name": "Egitim Gecmisi Tablosu", "status": "done", "pct": 100},
                 {"name": "Veri Hazirlik Takibi + Progress Bar", "status": "done", "pct": 100},
                 {"name": "Model Performans Grafikleri", "status": "planned", "pct": 0},
             ],
             "gaps": ["Model performans karsilastirma grafikleri eksik", "Feature importance gorsellestirmesi eksik"]},
            {"module": "web_dashboard", "completion_pct": 88, "total_features": 7, "completed_features": 6, "in_progress_features": 1,
             "feature_breakdown": [
                 {"name": "6 Metrik Karti (animasyonlu)", "status": "done", "pct": 100},
                 {"name": "Pipeline Akis Gorseli", "status": "done", "pct": 100},
                 {"name": "Faz Durum Grid (9 faz)", "status": "done", "pct": 100},
                 {"name": "Son Calismalar Tablosu", "status": "done", "pct": 100},
                 {"name": "Proje Ilerleme Widget", "status": "done", "pct": 100},
                 {"name": "Sidebar Navigasyon (7 OPERASYON item)", "status": "done", "pct": 100},
                 {"name": "Canli Metrik Guncelleme", "status": "planned", "pct": 0},
             ],
             "gaps": ["Canli (real-time) metrik guncelleme eksik — statik veri"]},
            {"module": "web_configure", "completion_pct": 90, "total_features": 7, "completed_features": 6, "in_progress_features": 1,
             "feature_breakdown": [
                 {"name": "4-Adimli Wizard Arayuzu", "status": "done", "pct": 100},
                 {"name": "Senaryo Secimi (Kategori+Kart)", "status": "done", "pct": 100},
                 {"name": "5-Tier Preset Secimi", "status": "done", "pct": 100},
                 {"name": "Parametre Inceleme + Override", "status": "done", "pct": 100},
                 {"name": "Modul Toggle (6 modul)", "status": "done", "pct": 100},
                 {"name": "Ozet & Baslat Sayfasi", "status": "done", "pct": 100},
                 {"name": "Konfigürasyon Import/Export", "status": "planned", "pct": 0},
             ],
             "gaps": ["Yapilandirma kaydetme/yukleme (import/export) eksik"]},
            {"module": "dataset", "completion_pct": 85, "total_features": 7, "completed_features": 6, "in_progress_features": 0,
             "feature_breakdown": [
                 {"name": "DatasetCollector (Parquet, 10.2 KB)", "status": "done", "pct": 100},
                 {"name": "Statistics (Desc/Corr/Outlier)", "status": "done", "pct": 100},
                 {"name": "Package Builder (CSV+JSON)", "status": "done", "pct": 100},
                 {"name": "Schema Versioning (v2.0)", "status": "done", "pct": 100},
                 {"name": "Web DatasetRegistry + Sayfa", "status": "done", "pct": 100},
                 {"name": "Otomatik Dataset Kayit (tasks.py)", "status": "done", "pct": 100},
                 {"name": "Data Quality Metrics (missing/outlier)", "status": "planned", "pct": 0},
             ],
             "gaps": ["Veri kalite metrikleri (eksik deger isleme, outlier temizleme) eksik"]},
            {"module": "surrogate", "completion_pct": 88, "total_features": 7, "completed_features": 6, "in_progress_features": 1,
             "feature_breakdown": [
                 {"name": "Random Forest Trainer", "status": "done", "pct": 100},
                 {"name": "Gradient Boosting Trainer", "status": "done", "pct": 100},
                 {"name": "Feature Importance", "status": "done", "pct": 100},
                 {"name": "Surrogate Optimizer", "status": "done", "pct": 100},
                 {"name": "Neural Network (PyTorch, optional)", "status": "done", "pct": 100},
                 {"name": "Hyperparameter Tuning", "status": "done", "pct": 100},
                 {"name": "Gaussian Process (Uncertainty + Active Learning)", "status": "done", "pct": 100},
                 {"name": "Transfer Learning", "status": "planned", "pct": 0},
             ],
             "gaps": [
                 "Transfer learning eksik",
             ],
             "notes": "1800+ satir. GP surrogate + belirsizlik tahmini + aktif ogrenme eklendi."},
        ]
        for e in entries:
            ProjectProgress.objects.create(**e)
        self.stdout.write(f"  {len(entries)} ilerleme kaydi olusturuldu.")

    # ── Guncelleme Gunlugu ──────────────────────────────────────

    def _seed_update_logs(self):
        UpdateLog.objects.all().delete()
        logs = [
            {
                "version": "v2.0.1",
                "title_tr": "Kritik Hata Duzeltmeleri: Atalet Tensoru, RL Egitim, Hardcoded Iyy",
                "description_tr": (
                    "Uc kritik hata duzeltildi:\n\n"
                    "1. Atalet Tensoru (Izz): Onceki hesaplama Izz = Ixx + Iyy formulunu kullaniyordu. "
                    "Bu yalnizca duz plakalar icin gecerlidir (dik eksen teoremi). "
                    "3B ucak govdesi icin bagimsiz Izz = m * ((b/4)^2 + (L/4)^2) * k_zz formulu uygulanarak "
                    "kontrol ve stabilite hesaplari duzeltildi.\n\n"
                    "2. RL Egitim Dongusu: Dogfight ajaninin loss.backward() cagrisinda gradient sifir kaliyordu "
                    "cunku torch.tensor() ile olusturulan skaler requires_grad=False idi. "
                    "REINFORCE policy gradient ile dogru uygulama yapildi.\n\n"
                    "3. Hardcoded Iyy: Kontrol yasasi modulunde Iyy = 75000 kg*m^2 sabit degeri yerine "
                    "agirlik tahmininden gelen gercek deger kullanilmaya baslandi."
                ),
                "category": "bug_fix",
                "affected_modules": ["weight_balance", "combat", "control"],
                "completion_before": 81.3,
                "completion_after": 83.5,
            },
            {
                "version": "v2.0.2",
                "title_tr": "Optimizasyon Kisitlamalari: Supercruise + RCS Gercek Hesaplama",
                "description_tr": (
                    "fitness.py icindeki 5 placeholder kisitlama gercek fizik hesaplamalariyla dolduruldu:\n\n"
                    "g32 — Supercruise Kisitlamasi: Kuru itki ile suruklenme dengesini kontrol eder. "
                    "Aerodinamik ve tahrik sonuclarindan gercek T/D oranini hesaplar.\n\n"
                    "g36-g38, g46 — RCS Kisitlamalari: Mevcut RCSSolver'i kullanarak on, yan ve arka "
                    "sektordeki radar kesit alanini (dBsm) hesaplar. Her acisal sektore ozel "
                    "esik degerleri uygulanir (on: -30 dBsm, yan/arka: -20 dBsm)."
                ),
                "category": "feature",
                "affected_modules": ["optimizer", "stealth"],
                "completion_before": 83.5,
                "completion_after": 85.0,
            },
            {
                "version": "v2.0.3",
                "title_tr": "VLM Panel Onbellek + Coklu Frekans RCS",
                "description_tr": (
                    "Hesaplama performansi ve RCS gercekligi arttirildi:\n\n"
                    "VLM Panel Onbellek: Ayni geometri icin panel mesh ve AIC (Aerodynamic Influence "
                    "Coefficient) matrisini geometri hash'ine gore onbellekler. Optimizasyon dongusunde "
                    "tekrarlanan geometrilerde ~%35 hiz artisi saglar.\n\n"
                    "Coklu Frekans RCS: Tek frekansli (10 GHz) hesaplama yerine X-band (10 GHz), "
                    "S-band (3 GHz) ve L-band (1.5 GHz) olmak uzere uc frekans bandinda bagimsiz "
                    "RCS hesaplamasi yapilir. En kotu durum (maksimum RCS) degeri raporlanir."
                ),
                "category": "performance",
                "affected_modules": ["aerodynamics", "stealth"],
                "completion_before": 85.0,
                "completion_after": 86.5,
            },
            {
                "version": "v2.1.0",
                "title_tr": "Tam State-Space Kontrol Analizi + CAP Degerlendirmesi",
                "description_tr": (
                    "Kontrol modulu en ust duzey muhendislik standartlarina yukseltildi:\n\n"
                    "Longitudinal State-Space: x = [delta_u, alpha, q, theta] durum vektoru ile tam "
                    "A matrisi (stabilite turevlerinden: Xu, Xw, Zu, Zw, Mu, Mw, Mq) olusturulur. "
                    "A_cl = A - B*K kapali dongü eigenvalue analizi ile gercek kutuplar hesaplanir.\n\n"
                    "Lateral-Directional: x = [beta, p, r, phi] ile Dutch roll, spiral ve roll mode "
                    "kutuplari hesaplanir. Ixz capraz atalet terimi dahil edilir.\n\n"
                    "CAP (Control Anticipation Parameter): MIL-STD-1797A Section 4.2.1.2 uyarinca "
                    "CAP = wn_sp^2 / (n/alpha) hesaplanir ve Level 1/2/3 siniflandirmasi yapilir."
                ),
                "category": "feature",
                "affected_modules": ["control"],
                "completion_before": 86.5,
                "completion_after": 88.0,
            },
            {
                "version": "v2.1.1",
                "title_tr": "DFM Kati Model Dogrulama + Imalat Kisitlamalari",
                "description_tr": (
                    "solid_validation.py icindeki 6 bos fonksiyon tamamen dolduruldu:\n\n"
                    "- Draft Angle: Minimum 3 derece cekme acisi kontrolu (enjeksiyon kaliplama/dokum)\n"
                    "- Undercut Tespiti: Ic bosluk geometri analizi\n"
                    "- Duvar Kalinligi: Minimum 1.5mm, maksimum 50mm kontrol\n"
                    "- Fillet Yaricapi: Keskin kose kontrolu (min R=0.5mm)\n"
                    "- Manifold Mesh: Acik kenar tespiti\n"
                    "- Hacim/Alan Orani: Imalat fizibilite kontrolu\n\n"
                    "Ek olarak kompozit layup kurallari (simetri, max +/-45 orani) ve "
                    "baglanti elemani araligi kurallari (rivet pitch, kenar mesafesi) eklendi."
                ),
                "category": "feature",
                "affected_modules": ["dfm", "adv_structures"],
                "completion_before": 88.0,
                "completion_after": 88.5,
            },
            {
                "version": "v2.1.2",
                "title_tr": "ML Maliyet Duzeltmesi + Yasam Dongusu + GP Surrogate",
                "description_tr": (
                    "Gorev analizi ve surrogate modelleri tamamlandi:\n\n"
                    "ML Maliyet Duzeltmesi: DAPCA IV tahminlerinde ortalama %12-18 sapmayi "
                    "istatistiksel duzeltme faktorleri ile azaltir. Hiz rejimi, malzeme orani ve "
                    "uretim hacmine gore adaptif duzeltme uygular.\n\n"
                    "30-Yil Yasam Dongusu Maliyeti: Operasyon (ucus saati * yakit + bakim + personel), "
                    "MTBF tabanli bakim ve kalinti degeri hesaplayarak toplam yasam dongusu maliyetini verir.\n\n"
                    "Gaussian Process Surrogate: Belirsizlik tahmini (predict(X, return_std=True)) ile "
                    "aktif ogrenme destekli GP surrogate sinifi eklendi."
                ),
                "category": "improvement",
                "affected_modules": ["mission", "surrogate"],
                "completion_before": 88.5,
                "completion_after": 89.0,
            },
            {
                "version": "v2.1.3",
                "title_tr": "Dogfight Ortami + REINFORCE Policy Gradient",
                "description_tr": (
                    "Muharebe AI modulu kapsamli olarak iyilestirildi:\n\n"
                    "Dogfight Ortami Placeholder Duzeltmeleri:\n"
                    "- Bandit aksiyonu: Sifir yerine pursuit navigation sezgiseli\n"
                    "- Roll/pitch rate: Aci degisimlerinden sonlu fark ile hesaplama\n"
                    "- Aspect vektoru: Gercek 3B aci hesaplamasi\n"
                    "- RWR gozlemleri: Tehdit mesafe, aci ve frekans bilgisi\n\n"
                    "REINFORCE Entegrasyonu:\n"
                    "- Advantage estimation (baseline subtraction): A = R - V(s)\n"
                    "- Entropy bonus: loss = policy_loss - beta * entropy\n"
                    "- Gradient clipping: max_norm=1.0"
                ),
                "category": "improvement",
                "affected_modules": ["combat"],
                "completion_before": 89.0,
                "completion_after": 89.0,
            },
            {
                "version": "v2.2.0",
                "title_tr": "Off-Design Motor + Afterburner + PDF Rapor Sablonu",
                "description_tr": (
                    "Tahrik ve raporlama modulleri guncellendi:\n\n"
                    "Off-Design Motor Dongusu: Turbin sogutma akisi (Walsh & Fletcher korelasyonu), "
                    "kompressor surge margin (duzeltilmis devir hesabi) ve off-design noktasinda "
                    "verimlilik duzeltmesi eklendi.\n\n"
                    "Afterburner Iyilestirme: Stokiyometrik yakit-hava orani sinirlamasi, convergent-divergent "
                    "nozel alan orani hesaplamasi (izentropik alan-Mach iliskisi) eklendi.\n\n"
                    "PDF Rapor Sablonu: 10 bolumlu standart UCAV tasarim raporu, base64 gorsel gomulumleri, "
                    "tasarim karsilastirma tablosu ve kisitlama durum ozeti eklendi."
                ),
                "category": "feature",
                "affected_modules": ["propulsion", "engine_cycle", "reporting"],
                "completion_before": 89.0,
                "completion_after": 89.0,
            },
            # ── SOTA Yükseltmeleri ──
            {
                "version": "v3.0.0",
                "title_tr": "SOTA: INDI Ucus Kontrolcusu + LaRC04/Puck Kompozit Hasar Kriterleri",
                "description_tr": (
                    "Iki yeni ust duzey muhendislik modulu eklendi:\n\n"
                    "INDI (Incremental Nonlinear Dynamic Inversion):\n"
                    "Model-bagimsiz, olcum-tabanli ucus kontrol yasasi. Acisal ivme olcumlerinden "
                    "artan kontrol girdileri hesaplar. Sensor gurultusune dayanikli, mevcut SAS "
                    "ile hibrit calisir. 3x3 Cramer kurali ters matrisi, 1. derece aktuator filtresi "
                    "ve komut sinirlamasi icin. Ref: Smeur et al. (2020)\n\n"
                    "LaRC04 + Puck Kompozit Hasar Kriterleri:\n"
                    "Fizik-tabanli hasar modlari: fiber cekme/basma (kink), matris cekme/basma, "
                    "delaminasyon (LaRC04) + lif-arasi kirilma 3 modda (Puck IFF A/B/C). "
                    "Hasar gomus durumda artik dayanimhesabi. Ref: NASA/TM-2005-213530, Puck & Schurmann (2002)"
                ),
                "category": "sota",
                "affected_modules": ["control", "adv_structures"],
                "completion_before": 89.0,
                "completion_after": 91.0,
            },
            {
                "version": "v3.0.1",
                "title_tr": "SOTA: Multi-Fidelity Bayesian Optimizasyon + PINN Aerodinamik Surrogate",
                "description_tr": (
                    "Optimizasyon ve aerodinamik hesaplama hizi buyuk olcude artirildi:\n\n"
                    "Multi-Fidelity BO:\n"
                    "Ucuz dusuk-dogruluk (panel metot) + pahali yuksek-dogruluk (VLM+viscous) "
                    "degerlendirmelerini birlestirerek yakinlasmaylhizlandirir. Co-kriging esintili "
                    "duzeltme modeli, maliyet-agirlikli Expected Improvement (EI) ve otomatik "
                    "dogruluk secimi. Ref: Forrester, Sobester & Keane (2007)\n\n"
                    "PINN Aerodinamik Surrogate:\n"
                    "Navier-Stokes denklemlerini kayip fonksiyonuna gomen fizik-bilgili sinir agi. "
                    "CL/CD/CM tahmininde ince profil teorisi ve suruklenme kutupsal siniri ile "
                    "fizik tutarliligi saglanir. Ref: Raissi et al. (2019)"
                ),
                "category": "sota",
                "affected_modules": ["pipeline", "aerodynamics"],
                "completion_before": 91.0,
                "completion_after": 92.5,
            },
            {
                "version": "v3.0.2",
                "title_tr": "SOTA: ML RCS Surrogate + Dijital Ikiz SHM + Korn Dalga Suruklemesi",
                "description_tr": (
                    "Stealth, yapisal izleme ve aerodinamik modulleri guncellendi:\n\n"
                    "ML RCS Surrogate:\n"
                    "k-NN tabanli hizli RCS tahmini. Geometri parametrelerinden dBsm mapping, "
                    "mesafe-agirlikli ortalama ve guvenilirlik skoru. Dusuk guven durumunda tam "
                    "PO/PTD cozucuye otomatik fallback. Ref: Lim, Lee & Kim (2020)\n\n"
                    "Dijital Ikiz SHM:\n"
                    "Paris yasasi (da/dN = C * deltaK^m) ile kumulatif catlak buyumesi takibi. "
                    "Kalan faydali omur (RUL) tahmini, hasar indeksi izleme ve bakim planlama "
                    "entegrasyonu. Ref: Paris & Erdogan (1963)\n\n"
                    "Ek Iyilestirmeler:\n"
                    "- Korn denklemi (Mdd hesabi) + transonik suruklenme artisi\n"
                    "- Raymer form faktorleri (kanat + govde)\n"
                    "- MIL-E-5008B inlet recovery schedule\n"
                    "- Dinamik CG zarfi (yakit tuketimiyle)\n"
                    "- Transient termal analiz (lumped capacitance)\n"
                    "- Hardcoded parametreler constants.py'ye tasindi"
                ),
                "category": "sota",
                "affected_modules": ["stealth", "adv_structures", "aerodynamics", "propulsion", "weight_balance"],
                "completion_before": 92.5,
                "completion_after": 93.5,
            },
            {
                "version": "v3.1.0",
                "title_tr": "DFM v2.0: Havacilik Sinifi STEP/BOM Pipeline + ATA-100 Montaj Sistemi",
                "description_tr": (
                    "DFM (Imalata Yonelik Tasarim) pipeline'i havacilik endustri standartlarina yukseltildi:\n\n"
                    "AP242 STEP Export:\n"
                    "STEPCAFControl_Writer ile AP242DIS format desteegi. Her komponent icin renk kodlamasi "
                    "(20+ tip), Turkce isimlendirme, GVP (Geometrik Dogrulama Ozellikleri) sidecar JSON "
                    "ve uretim hazirlik degerlendirmesi. Boeing D6-51991 ve LOTAR uyumlu.\n\n"
                    "7-Asamali Sekil Iyilestirme Pipeline:\n"
                    "ShapeFix_Shape, ShapeFix_Solid, ShapeFix_Shell, ShapeFix_Wire, ShapeFix_Edge, "
                    "ShapeFix_ShapeTolerance ile 0.001mm hedef tolerans. Class A/B/C yuzey siniflandirmasi.\n\n"
                    "150+ Otomatik Kalite Kontrolu:\n"
                    "CADIQ/Boeing D6-51991 metodolojisi: topoloji (TOP), geometri (GEO), tolerans (TOL), "
                    "yuzey (SRF), uyumluluk (CMP), imalat (MFG) kontrolleri.\n\n"
                    "ATA-100 Montaj ve BOM:\n"
                    "ATA 100 bolum numaralama, AS9102 FAI desteegi, revizyon takibi, uret/satin al gostergesi, "
                    "CAGE kodu, malzeme spesifikasyonu (AMS/MIL), yuzey islemi ve NDI gereksinimleri. "
                    "CSV/Markdown/JSON cikti formatlarinda tam havacilik metadata.\n\n"
                    "G2-Kalite NURBS Yuzeyler:\n"
                    "240 airfoil noktasi (120'den), 25 kanat kesiti (kosinus aralikli), "
                    "50 govde kesiti, dogrusal olmayan burulma dagitimi."
                ),
                "category": "feature",
                "affected_modules": ["dfm"],
                "completion_before": 93.5,
                "completion_after": 95.0,
            },
        ]
        for log_data in logs:
            UpdateLog.objects.create(**log_data)
        self.stdout.write(f"  {len(logs)} guncelleme kaydi olusturuldu.")
