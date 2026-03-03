"""
seed_catalog — autonomous-jet-uav projesinin tum verilerini DB'ye yukler.

Kullanim:
    python manage.py seed_catalog
"""

import os
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from catalog.models import (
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
from core.models import ProjectInfo


class Command(BaseCommand):
    help = "Seed the database with autonomous-jet-uav project data"

    def handle(self, *args, **options):
        self.project_path = Path(settings.AUTONOMOUS_JET_UAV_PATH)
        self.stdout.write(self.style.NOTICE(f"Proje yolu: {self.project_path}"))

        self._seed_project_info()
        self._seed_phases()
        self._seed_modules()
        self._seed_source_files()
        self._seed_constraints()
        self._seed_variables()
        self._seed_technologies()
        self._seed_constants()
        self._seed_data_models()
        self._seed_test_suites()
        self._seed_pipeline_stages()
        self._seed_f22_comparison()

        self.stdout.write(self.style.SUCCESS("Seed tamamlandi!"))

    def _seed_project_info(self):
        info = ProjectInfo.load()
        info.project_path = str(self.project_path)
        info.save()
        self.stdout.write("  ProjectInfo guncellendi")

    def _seed_phases(self):
        Phase.objects.all().delete()
        phases = [
            {
                "number": 0, "name": "Temel Altyapi (Core)",
                "name_en": "Core Infrastructure",
                "description": "Proje temel altyapisi: konfigurasyon yonetimi (Pydantic v2), fiziksel sabitler (ISA atmosfer, malzeme, parametre sinirlari), veri modelleri (DesignVector 124 degisken, AeroResult, WeightResult, FitnessResult), loglama, dogrulama ve CLI arayuzu. Tum diger modullerin bagimli oldugu temel katman.",
                "status": "completed", "constraint_range": "-", "constraint_count": 0,
                "test_count": 100, "key_deliverables": "AppConfig, DesignVector, CLI (ae-uav run/validate-config/info)",
                "audit_result": "BASARILI", "audit_notes": "", "order": 0,
            },
            {
                "number": 1, "name": "Aerodinamik Analiz",
                "name_en": "Aerodynamic Analysis",
                "description": "Vortex Lattice Method (VLM) tabanli aerodinamik cozucu, NACA 4/5 haneli parametrik airfoil, Prandtl-Glauert sikistirilabirlik duzeltmesi, NeuralFoil tabanli viskoz duzeltme (strip_theory), yuksek hucum acisi modeli, delta kanat vortex kaldirmasi, Euler cozucu, panel yontemi ve coklu rejim cozucu. Sonuc: CL, CD, L/D, suruklenme kirilimi.",
                "status": "completed", "constraint_range": "g1-g15", "constraint_count": 15,
                "test_count": 200, "key_deliverables": "VLMSolver, GeometryBuilder, AeroResult",
                "audit_result": "BASARILI", "audit_notes": "", "order": 1,
            },
            {
                "number": 2, "name": "Itki ve Yapisal Analiz",
                "name_en": "Propulsion & Structural Analysis",
                "description": "COTS jet motoru entegrasyonu (JetCat serisi), itki-agirlik hesaplari, performans metrikleri. Kompozit malzeme modeli (Tsai-Wu hasar kriteri), kiris analizi, yuk durumlari, yapisal butunluk degerlendirmesi. Agirlik tahmini ve agirlik merkezi (CG) analizi.",
                "status": "completed", "constraint_range": "g16-g27", "constraint_count": 12,
                "test_count": 250, "key_deliverables": "WeightEstimator, CompositeLayup, EngineSpec",
                "audit_result": "BASARILI", "audit_notes": "", "order": 2,
            },
            {
                "number": 3, "name": "CAD ve Uretim (DFM)",
                "name_en": "CAD & Design for Manufacturing",
                "description": "CadQuery 2.x ile B-spline profilli 3D CAD model olusturma, STEP AP214 formati, kanat/govde/kuyruk/tam montaj. ISO tolerans ve yuzey notlari (JSON annotation), malzeme listesi (BOM CSV), DFM dogrulama. Spar, rib, skin, fastener parametreleri.",
                "status": "completed", "constraint_range": "-", "constraint_count": 0,
                "test_count": 200, "key_deliverables": "CADBuilder, STEP dosyalar, BOM, DFMOutput",
                "audit_result": "BASARILI", "audit_notes": "", "order": 3,
            },
            {
                "number": 4, "name": "Stealth ve Imza Yonetimi",
                "name_en": "Stealth & Signature Management",
                "description": "Physical Optics (PO) tabanli RCS hesaplama, azimut/elevasyon profilleri, RAM (Radar Absorbing Material) emicilik modeli (-15 ile -25 dB), termal (IR) imza yonetimi, kenar hizalama (planform parallel), S-duct giris kanal. Hedef: on RCS <= -30 dBsm (0.001 m2).",
                "status": "completed", "constraint_range": "g28-g46", "constraint_count": 19,
                "test_count": 200, "key_deliverables": "RCSResult, IRResult, StealthResult, RAMModel",
                "audit_result": "BASARILI", "audit_notes": "signature_budget.py test kapsamasi gelistirilebilir", "order": 4,
            },
            {
                "number": 5, "name": "Motor Dongusu ve Ileri Yapi",
                "name_en": "Engine Cycle & Advanced Structures",
                "description": "Dusuk bypass turbofan Brayton dongusu (F119-PW-100 sinifi), art yakici, vektorel itki, itki/agirlik >= 1.08. Kabuk FEM analizi, panel burkulma, yorulma (Miner SN), flutter (p-k yontemi), hasar toleransi, termal gerilme, titanyum model. 20G tasarim yuku (otonom — pilot yok).",
                "status": "completed", "constraint_range": "g47-g65", "constraint_count": 19,
                "test_count": 350, "key_deliverables": "PropulsionResult, StructuralDetailResult, EngineCycle",
                "audit_result": "BASARILI", "audit_notes": "fuselage_structure.py birim testleri eksik", "order": 5,
            },
            {
                "number": 6, "name": "Kontrol ve Gorev Analizi",
                "name_en": "Flight Control & Mission Analysis",
                "description": "6-DOF kuaterniyon dinamik model, MIL-STD-1797 ucus nitelikleri, SAS (Stabilite Artirma Sistemi), rahatlatilmis stabilite, trim (cruise/supercruise/combat/landing). Hi-Lo-Hi gorev profili, muharebe yaricapi >= 1000 km, surdurulebilirlik (SA-21 tehdit), maliyet modeli (birim maliyet <= $35M).",
                "status": "completed", "constraint_range": "g67-g82", "constraint_count": 16,
                "test_count": 350, "key_deliverables": "ControlResult, MissionResult, FlightDynamics",
                "audit_result": "BASARILI", "audit_notes": "", "order": 6,
            },
            {
                "number": 7, "name": "Muharebe Yapay Zekasi",
                "name_en": "Combat AI",
                "description": "PPO/SAC tabanli Reinforcement Learning dogfight agent (Transformer encoder, 4 katman, 8 bas), heuristic fallback. BVR (AIM-120D) ve WVR (AIM-9X) silah modeli, M61A2 top. AESA radar + IRST sensor fuzyon (~184 km @ 1 m2 RCS). Tehdit degerlendirme, taktik planlama, gorev planlama.",
                "status": "completed", "constraint_range": "-", "constraint_count": 0,
                "test_count": 350, "key_deliverables": "DogfightAgent, WeaponModel, SensorFusion, CombatMetrics",
                "audit_result": "BASARILI", "audit_notes": "", "order": 7,
            },
            {
                "number": 8, "name": "Entegrasyon ve Dogrulama",
                "name_en": "Integration & Validation",
                "description": "Muharebe kisitlarinin (g83-g90) fitness pipeline'ina entegrasyonu, dinamik kisit sayaci, rapor genisletme (muharebe metrikleri), F-22 benchmark dogrulamasi (34 test), tekrarlanabilirlik testleri (31 test), capraz modul tutarlilik testleri. Toplam: 89 kisit, 2612 test passed.",
                "status": "completed", "constraint_range": "g83-g90", "constraint_count": 8,
                "test_count": 200, "key_deliverables": "g83-g90 fitness entegrasyonu, F-22 benchmark, tekrarlanabilirlik",
                "audit_result": "BASARILI", "audit_notes": "", "order": 8,
            },
        ]
        for p in phases:
            Phase.objects.create(**p)
        self.stdout.write(f"  {len(phases)} faz olusturuldu")

    def _seed_modules(self):
        Module.objects.all().delete()
        modules_data = [
            (0, "core", "Cekirdek Sistem", "PBS-1000", "src/core/", 7, "settings", "AppConfig, DesignVector, constants"),
            (0, "cli", "Komut Satiri Arayuzu", "PBS-1001", "src/", 2, "terminal", "CLI entry point (ae-uav)"),
            (1, "aerodynamics", "Aerodinamik Analiz", "PBS-2000", "src/aerodynamics/", 15, "wind", "VLMSolver, GeometryBuilder, NeuralFoil"),
            (2, "propulsion", "Itki Sistemi", "PBS-3000", "src/propulsion/", 8, "flame-kindling", "EngineCycle, Afterburner, NozzleModel"),
            (2, "structures", "Yapisal Analiz", "PBS-3100", "src/structures/", 13, "brick-wall", "ShellFEM, Flutter, Fatigue, PanelBuckling"),
            (2, "weight_balance", "Agirlik ve Denge", "PBS-5000", "src/weight_balance/", 3, "scale", "WeightEstimator, CGAnalysis"),
            (3, "dfm", "CAD ve Uretim", "PBS-4000", "src/dfm/", 12, "box", "CADBuilder, STEPExport, Assembly"),
            (4, "stealth", "Stealth ve Imza", "PBS-8000", "src/stealth/", 7, "shield", "RCSSolver, RAMModel, IRSignature"),
            (5, "propulsion_adv", "Ileri Itki", "PBS-9000", "src/propulsion/", 8, "zap", "EngineCycle, ThermalManagement"),
            (5, "structures_adv", "Ileri Yapi", "PBS-13000", "src/structures/", 13, "hard-hat", "ShellFEM, Flutter, DamageTolerance"),
            (6, "control", "Ucus Kontrol", "PBS-10000", "src/control/", 8, "sliders-horizontal", "FlightDynamics, Stability, TrimSolver"),
            (6, "mission", "Gorev Analizi", "PBS-12000", "src/mission/", 5, "map-pin", "MissionProfiles, Survivability, CostModel"),
            (7, "combat", "Muharebe AI", "PBS-11000", "src/combat/", 8, "swords", "DogfightAgent, WeaponModel, SensorFusion"),
            (3, "reporting", "Raporlama", "PBS-7000", "src/reporting/", 6, "file-text", "ReportGenerator, Plots, AuditTrail"),
            (0, "dataset", "Veri Yonetimi", "PBS-6100", "src/dataset/", 6, "database", "DatasetCollector, Surrogate, SurrogateOptimizer"),
            (0, "optimizer", "Optimizasyon Motoru", "PBS-1100", "src/optimizer/", 5, "target", "FitnessEvaluator, NSGAOptimizer, Problem"),
            (0, "pipeline", "Pipeline Orkestrasyon", "PBS-6000", "src/pipeline/", 4, "workflow", "PipelineOrchestrator, Filters, ResultsIO"),
            (0, "utils", "Yardimci Araclar", "PBS-0000", "src/utils/", 6, "wrench", "Parallel, Checkpoint, MathHelpers"),
        ]
        for phase_num, name, display, pbs, path, count, icon, classes in modules_data:
            phase = Phase.objects.get(number=phase_num)
            desc = f"{display} modulu — {classes} siniflarini icerir."
            Module.objects.create(
                phase=phase, name=name, display_name=display,
                display_name_en=display, pbs_code=pbs,
                description=desc, source_path=path,
                file_count=count, icon=icon, key_classes=classes,
            )
        self.stdout.write(f"  {len(modules_data)} modul olusturuldu")

    def _seed_source_files(self):
        SourceFile.objects.all().delete()
        src_dir = self.project_path / "src"
        if not src_dir.exists():
            self.stdout.write(self.style.WARNING("  src/ dizini bulunamadi, atlaniyor"))
            return

        count = 0
        for py_file in sorted(src_dir.rglob("*.py")):
            if py_file.name == "__init__.py":
                continue
            rel = py_file.relative_to(self.project_path)
            parts = rel.parts
            if len(parts) < 3:
                mod_name = "cli" if py_file.name == "cli.py" else "core"
            else:
                mod_name = parts[1]

            module = Module.objects.filter(name=mod_name).first()
            if not module:
                module = Module.objects.filter(source_path__contains=mod_name).first()
            if not module:
                continue

            try:
                line_count = len(py_file.read_text(encoding="utf-8").splitlines())
            except Exception:
                line_count = 0

            test_name = f"test_{py_file.stem}"
            test_path = ""
            has_tests = False
            for test_dir in ["tests/unit", "tests/integration", "tests/validation"]:
                candidate = self.project_path / test_dir / f"{test_name}.py"
                if candidate.exists():
                    test_path = str(candidate.relative_to(self.project_path))
                    has_tests = True
                    break

            SourceFile.objects.create(
                module=module,
                filename=py_file.name,
                relative_path=str(rel).replace("\\", "/"),
                line_count=line_count,
                has_tests=has_tests,
                test_file=test_path.replace("\\", "/"),
            )
            count += 1
        self.stdout.write(f"  {count} kaynak dosya olusturuldu")

    def _seed_constraints(self):
        Constraint.objects.all().delete()
        constraints = [
            # g1-g15: Geometry & Sizing (Phase 1)
            ("g01", "Kanat acikligi alt sinir", "geometry", "WING_SPAN_MIN_M - dv.wing_span_m", "WING_SPAN_MIN_M", "2.0", "m", 1),
            ("g02", "Kanat acikligi ust sinir", "geometry", "dv.wing_span_m - WING_SPAN_MAX_M", "WING_SPAN_MAX_M", "20.0", "m", 1),
            ("g03", "Kanat akordu alt sinir", "geometry", "WING_CHORD_MIN_M - dv.wing_chord_root_m", "WING_CHORD_MIN_M", "0.3", "m", 1),
            ("g04", "Kanat akordu ust sinir", "geometry", "dv.wing_chord_root_m - WING_CHORD_MAX_M", "WING_CHORD_MAX_M", "5.0", "m", 1),
            ("g05", "Govde uzunlugu alt sinir", "geometry", "FUSELAGE_LENGTH_MIN_M - dv.fuselage_length_m", "", "", "m", 1),
            ("g06", "Govde uzunlugu ust sinir", "geometry", "dv.fuselage_length_m - FUSELAGE_LENGTH_MAX_M", "", "", "m", 1),
            ("g07", "Govde capi alt sinir", "geometry", "FUSELAGE_DIAM_MIN_M - dv.fuselage_diameter_m", "", "", "m", 1),
            ("g08", "Govde capi ust sinir", "geometry", "dv.fuselage_diameter_m - FUSELAGE_DIAM_MAX_M", "", "", "m", 1),
            ("g09", "Kuyruk hacim katsayisi alt", "geometry", "HT_VOLUME_COEFF_MIN - dv.ht_volume_coefficient", "", "", "-", 1),
            ("g10", "Kuyruk hacim katsayisi ust", "geometry", "dv.ht_volume_coefficient - HT_VOLUME_COEFF_MAX", "", "", "-", 1),
            ("g11", "Dikey kuyruk hacim katsayisi", "geometry", "VT_VOLUME_COEFF_MIN - dv.vt_volume_coefficient", "", "", "-", 1),
            ("g12", "Statik marj alt sinir", "geometry", "STATIC_MARGIN_MIN - weight.static_margin_pct", "", "", "-", 1),
            ("g13", "Statik marj ust sinir", "geometry", "weight.static_margin_pct - STATIC_MARGIN_MAX", "", "", "-", 1),
            ("g14", "Yakit kesri alt sinir", "geometry", "FUEL_FRACTION_MIN - dv.fuel_fraction", "", "", "-", 1),
            ("g15", "Yakit kesri ust sinir", "geometry", "dv.fuel_fraction - FUEL_FRACTION_MAX", "", "", "-", 1),
            # g16-g22: Performance (Phase 1)
            ("g16", "Kaldirma katsayisi minimum", "performance", "CL_MIN_REQUIRED - aero.CL", "CL_MIN_REQUIRED", "0.1", "-", 2),
            ("g17", "Suruklenme katsayisi maksimum", "performance", "aero.CD - CD_MAX_ALLOWED", "CD_MAX_ALLOWED", "0.10", "-", 2),
            ("g18", "L/D minimum", "performance", "LD_MIN_REQUIRED - aero.L_over_D", "LD_MIN_REQUIRED", "5.0", "-", 2),
            ("g19", "Itki/agirlik orani", "performance", "TW_RATIO_MIN - thrust_to_weight", "", "", "-", 2),
            ("g20", "Stol hizi", "performance", "stall_speed - STALL_SPEED_MAX", "", "", "m/s", 2),
            ("g21", "Menzil minimum", "performance", "RANGE_MIN_KM - range_km", "", "", "km", 2),
            ("g22", "Tavan irtifasi", "performance", "SERVICE_CEILING_MIN - ceiling_m", "", "", "m", 2),
            # g23-g27: Structural (Phase 2)
            ("g23", "Kanat gerilme marji", "structural", "stress_ratio - 1.0", "", "", "-", 2),
            ("g24", "Govde gerilme marji", "structural", "fuse_stress_ratio - 1.0", "", "", "-", 2),
            ("g25", "Burkulma marji", "structural", "buckling_ratio - 1.0", "", "", "-", 2),
            ("g26", "Maksimum yuk faktoru", "structural", "load_factor - MAX_LOAD_FACTOR", "", "", "G", 2),
            ("g27", "Yapisal agirlik orani", "structural", "struct_mass_ratio - STRUCT_MASS_MAX", "", "", "-", 2),
            # g28-g46: Stealth (Phase 4)
            ("g28", "On RCS siniri", "stealth", "rcs_frontal_dbsm - RCS_FRONTAL_LIMIT", "RCS_FRONTAL_LIMIT", "-30", "dBsm", 4),
            ("g29", "Yan RCS siniri", "stealth", "rcs_side_dbsm - RCS_SIDE_LIMIT", "RCS_SIDE_LIMIT", "-20", "dBsm", 4),
            ("g30", "Arka RCS siniri", "stealth", "rcs_rear_dbsm - RCS_REAR_LIMIT", "RCS_REAR_LIMIT", "-20", "dBsm", 4),
            ("g31", "RAM kutle siniri", "stealth", "ram_mass_pct - RAM_MASS_LIMIT", "RAM_MASS_LIMIT", "5", "%MTOW", 4),
            ("g32", "IR arka sicaklik siniri", "stealth", "ir_rear_k - IR_REAR_LIMIT_K", "IR_REAR_LIMIT_K", "800", "K", 4),
            ("g33", "Kenar hizalama skoru", "stealth", "EDGE_ALIGN_MIN - edge_score", "", "", "-", 4),
            ("g34", "Dalga suruklenme limiti", "stealth", "wave_drag - WAVE_DRAG_MAX", "", "", "-", 4),
            ("g35", "Alan kurali uyumu", "stealth", "area_rule_violation", "", "", "-", 4),
            ("g36", "Giris kanali basinc kazanimi", "stealth", "INLET_RECOVERY_MIN - inlet_recovery", "", "", "-", 4),
            ("g37", "Giris distorsiyon", "stealth", "dc60 - DC60_MAX", "", "", "-", 4),
            ("g38", "S-duct ofset orani", "stealth", "SDUCT_OFFSET_MIN - sduct_offset", "", "", "-", 4),
            ("g39", "Planform sweep uyumu", "stealth", "sweep_mismatch", "", "", "deg", 4),
            ("g40", "LE sweep paralelligi", "stealth", "le_sweep_var - LE_SWEEP_VAR_MAX", "", "", "deg", 4),
            ("g41", "TE sweep paralelligi", "stealth", "te_sweep_var - TE_SWEEP_VAR_MAX", "", "", "deg", 4),
            ("g42", "Govde facet acisi", "stealth", "facet_angle - FACET_ANGLE_MAX", "", "", "deg", 4),
            ("g43", "Chine acisi", "stealth", "chine_mismatch", "", "", "deg", 4),
            ("g44", "Nozul IR azaltma", "stealth", "NOZZLE_IR_RED_MIN - nozzle_ir", "", "", "-", 4),
            ("g45", "Silah yuvasi kapak RCS", "stealth", "bay_door_rcs - BAY_DOOR_RCS_MAX", "", "", "dBsm", 4),
            ("g46", "Toplam imza butcesi", "stealth", "signature_budget_violation", "", "", "-", 4),
            # g47-g59: Advanced Structures (Phase 5)
            ("g47", "Panel burkulma marji (20G)", "structural", "buckling_ms_min - 0.0", "", "", "-", 5),
            ("g48", "Yorulma omru (8000 saat)", "structural", "FATIGUE_LIFE_MIN - fatigue_life", "FATIGUE_LIFE_MIN", "8000", "saat", 5),
            ("g49", "Flutter hiz marji (1.15x)", "structural", "FLUTTER_MARGIN - flutter_margin", "FLUTTER_MARGIN", "1.15", "-", 5),
            ("g50", "Birleme marji", "structural", "joint_ms_min - 0.0", "", "", "-", 5),
            ("g51", "Tsai-Wu hasar indeksi", "structural", "tsai_wu_fi - 1.0", "", "", "-", 5),
            ("g52", "Termal gerilme marji", "structural", "thermal_ms_min - 0.0", "", "", "-", 5),
            ("g53", "Hasar toleransi", "structural", "DAMAGE_TOL_MIN - damage_tol", "", "", "-", 5),
            ("g54", "Titanyum bolme marji", "structural", "ti_bulkhead_ms - 0.0", "", "", "-", 5),
            ("g55", "Kanat cikma defleksiyonu", "structural", "wing_tip_defl - DEFL_MAX", "", "", "m", 5),
            ("g56", "Govde basinclandirma", "structural", "fuse_hoop_stress - HOOP_MAX", "", "", "MPa", 5),
            ("g57", "Catlak buyume guvenlik", "structural", "crack_growth_safety - 1.0", "", "", "-", 5),
            ("g58", "Toplam yapisal kutle", "structural", "struct_mass - STRUCT_MASS_LIMIT", "", "", "kg", 5),
            ("g59", "FEA yakinsama", "structural", "fea_residual - FEA_TOL", "", "", "-", 5),
            # g60-g65: Engine Cycle (Phase 5)
            ("g60", "Kuru itki/agirlik >= 1.08", "engine", "1.08 - tw_dry", "T/W_DRY_MIN", "1.08", "-", 5),
            ("g61", "Art yakici itki/agirlik >= 1.30", "engine", "1.30 - tw_ab", "T/W_AB_MIN", "1.30", "-", 5),
            ("g62", "TSFC siniri", "engine", "tsfc - TSFC_MAX", "", "", "kg/N/h", 5),
            ("g63", "Turbin giris sicakligi", "engine", "tit - TIT_MAX_K", "", "", "K", 5),
            ("g64", "Kompressor basinc orani", "engine", "opr - OPR_MAX", "", "", "-", 5),
            ("g65", "Nozul verimlilik", "engine", "NOZZLE_CF_MIN - nozzle_cf", "", "", "-", 5),
            # g66: Reserved
            # g67-g74: Control (Phase 6)
            ("g67", "Statik marj pozitif", "control", "-static_margin", "", "", "-", 6),
            ("g68", "Kisa periyot frekans", "control", "SP_FREQ_MIN - sp_freq", "", "", "rad/s", 6),
            ("g69", "Kisa periyot sonumleme", "control", "SP_DAMP_MIN - sp_damp", "", "", "-", 6),
            ("g70", "Dutch roll sonumleme", "control", "DR_DAMP_MIN - dr_damp", "", "", "-", 6),
            ("g71", "Yuvarlanma zaman sabiti", "control", "roll_tc - ROLL_TC_MAX", "", "", "s", 6),
            ("g72", "Spiral kararlilik", "control", "spiral_t2 - SPIRAL_T2_MIN", "", "", "s", 6),
            ("g73", "Kontrol marji minimum", "control", "CTRL_MARGIN_MIN - ctrl_margin", "", "", "-", 6),
            ("g74", "MIL-STD-1797 seviye", "control", "hq_level - 2.0", "", "", "-", 6),
            # g75-g82: Mission (Phase 6)
            ("g75", "Muharebe yaricapi >= 1000 km", "mission", "1000 - combat_radius_km", "COMBAT_RADIUS_MIN", "1000", "km", 6),
            ("g76", "Hayatta kalma olasiligi", "mission", "P_SURVIVE_MIN - p_survive", "P_SURVIVE_MIN", "0.85", "-", 6),
            ("g77", "Birim maliyet <= $35M", "mission", "unit_cost - COST_LIMIT_MUSD", "COST_LIMIT_MUSD", "35", "M$", 6),
            ("g78", "Istasyon suresi", "mission", "TOS_MIN - time_on_station", "", "", "saat", 6),
            ("g79", "Yakit rezervi", "mission", "RESERVE_MIN - fuel_reserve", "", "", "%", 6),
            ("g80", "Silah yuvasi hacmi", "mission", "BAY_VOL_MIN - bay_volume", "", "", "m3", 6),
            ("g81", "Sorti donusum suresi", "mission", "sortie_turnaround - TURNAROUND_MAX", "", "", "saat", 6),
            ("g82", "Ferri menzili", "mission", "FERRY_RANGE_MIN - ferry_range", "", "", "km", 6),
            # g83-g90: Combat (Phase 8)
            ("g83", "Kazanma orani >= 0.40", "combat", "0.40 - win_rate", "COMBAT_WIN_RATE_MIN", "0.40", "-", 8),
            ("g84", "Oldurme orani >= 0.35", "combat", "0.35 - kill_rate", "COMBAT_KILL_RATE_MIN", "0.35", "-", 8),
            ("g85", "Hayatta kalma >= 0.50", "combat", "0.50 - survival_rate", "COMBAT_SURVIVAL_RATE_MIN", "0.50", "-", 8),
            ("g86", "Elo puani >= 950", "combat", "950 - elo_rating", "COMBAT_ELO_MIN", "950", "-", 8),
            ("g87", "Yol fizibilitesi >= 0.80", "combat", "0.80 - path_feasibility", "COMBAT_PATH_FEASIBILITY_MIN", "0.80", "-", 8),
            ("g88", "Sensor menzili >= 100 km", "combat", "100000 - detect_range_m", "COMBAT_SENSOR_DETECT_RANGE_MIN", "100000", "m", 8),
            ("g89", "BVR Pk >= 0.50", "combat", "0.50 - pk_bvr", "COMBAT_BVR_PK_MIN", "0.50", "-", 8),
            ("g90", "Plan suresi <= 10s", "combat", "plan_time - 10.0", "COMBAT_MISSION_PLAN_TIME_MAX_S", "10", "s", 8),
        ]

        for code, name, group, formula, thr_name, thr_val, unit, phase_num in constraints:
            phase = Phase.objects.get(number=phase_num)
            Constraint.objects.create(
                code=code, name=name, group=group, formula=formula,
                phase=phase, source_file="src/optimizer/fitness.py",
                threshold_name=thr_name, threshold_value=thr_val,
                threshold_unit=unit, description=f"{name}: {formula}",
                is_active=True,
            )

        # g66 reserved
        phase5 = Phase.objects.get(number=5)
        Constraint.objects.create(
            code="g66", name="Termal butce dengesi (AYRILMIS)",
            group="engine", formula="Q_generated <= Q_rejected",
            phase=phase5, source_file="src/optimizer/fitness.py",
            is_active=False, inactive_reason="Gelecek kullanim icin ayrilmis — termal yonetim kisiti",
            description="Termal butce dengesi kisiti. Henuz uygulanmamis, numaralama boslugu gelecek ekleme icin korunmus.",
        )

        self.stdout.write(f"  {Constraint.objects.count()} kisit olusturuldu (g66 pasif)")

    def _seed_variables(self):
        DesignVariable.objects.all().delete()
        variables = [
            ("wing_span_m", "Kanat Acikligi", "Wing Planform", 2.0, 20.0, 10.0, "m", False),
            ("wing_chord_root_m", "Kok Akort", "Wing Planform", 0.3, 5.0, 1.5, "m", False),
            ("wing_chord_tip_m", "Uc Akort", "Wing Planform", 0.1, 3.0, 0.5, "m", False),
            ("wing_sweep_deg", "Ok Acisi", "Wing Planform", 0, 60, 30, "deg", False),
            ("wing_twist_deg", "Burulma Acisi", "Wing Planform", -5, 5, -2, "deg", False),
            ("wing_dihedral_deg", "Dihedral Acisi", "Wing Planform", -10, 10, 3, "deg", False),
            ("wing_taper_ratio", "Daralma Orani", "Wing Planform", 0.1, 1.0, 0.35, "-", False),
            ("wing_thickness_ratio", "Kalinlik Orani", "Wing Planform", 0.04, 0.18, 0.09, "-", False),
            ("naca_max_camber_pct", "Max Kamber", "Airfoil Shape", 0, 9.5, 2, "%", False),
            ("naca_camber_position_pct", "Kamber Pozisyonu", "Airfoil Shape", 10, 90, 40, "%", False),
            ("fuselage_length_m", "Govde Uzunlugu", "Fuselage", 3.0, 25.0, 12.0, "m", False),
            ("fuselage_diameter_m", "Govde Capi", "Fuselage", 0.3, 3.0, 1.2, "m", False),
            ("fuel_fraction", "Yakit Kesri", "Propulsion", 0.05, 0.45, 0.25, "-", False),
            ("inlet_area_m2", "Giris Alani", "Propulsion", 0.01, 2.0, 0.5, "m2", False),
            ("ht_span_m", "Yatay Kuyruk Acikligi", "Horizontal Tail", 0.5, 8.0, 3.0, "m", False),
            ("ht_chord_m", "Yatay Kuyruk Akordu", "Horizontal Tail", 0.2, 3.0, 0.8, "m", False),
            ("vt_span_m", "Dikey Kuyruk Acikligi", "Vertical Tail", 0.3, 5.0, 2.0, "m", False),
            ("vt_chord_m", "Dikey Kuyruk Akordu", "Vertical Tail", 0.2, 3.0, 0.7, "m", False),
            ("design_cruise_mach", "Cruise Mach", "Performance", 0.3, 2.5, 0.85, "Mach", False),
            ("design_cruise_altitude_m", "Cruise Irtifa", "Performance", 1000, 20000, 11000, "m", False),
            ("payload_mass_kg", "Faydali Yuk", "Mass", 0, 5000, 500, "kg", False),
            ("design_max_load_factor", "Max Yuk Faktoru", "Performance", 2.0, 25.0, 3.8, "G", False),
            ("wing_skin_thickness_mm", "Kanat Kabuk Kalinligi", "Wing Structure", 0.5, 5.0, 1.5, "mm", False),
            ("material_density_kg_m3", "Malzeme Yogunlugu", "Material", 1000, 4500, 1550, "kg/m3", False),
            # UCAV-only variables
            ("rcs_target_frontal_dbsm", "Hedef On RCS", "Stealth", -40, -10, -30, "dBsm", True),
            ("engine_opr", "Kompressor Basinc Orani", "Engine Cycle", 15, 40, 28, "-", True),
            ("engine_tit_k", "Turbin Giris Sicakligi", "Engine Cycle", 1400, 2000, 1800, "K", True),
            ("thrust_vectoring_max_deg", "Vektorel Itki Acisi", "Engine Cycle", 0, 25, 20, "deg", True),
            ("combat_radius_target_km", "Muharebe Yaricapi Hedefi", "Mission", 500, 2000, 1000, "km", True),
            ("weapons_bay_length_m", "Silah Yuvasi Uzunlugu", "Weapons", 2.0, 6.0, 4.0, "m", True),
        ]
        for name, display, cat, lo, hi, default, unit, ucav in variables:
            DesignVariable.objects.create(
                name=name, display_name=display, category=cat,
                lower_bound=lo, upper_bound=hi, default_value=default,
                unit=unit, is_ucav_only=ucav,
                source_file="src/core/data_models.py",
            )
        self.stdout.write(f"  {len(variables)} tasarim degiskeni olusturuldu")

    def _seed_technologies(self):
        Technology.objects.all().delete()
        techs = [
            ("numpy", "data", ">=1.24", "Sayisal hesaplama altyapisi", True, True, ""),
            ("scipy", "data", ">=1.11", "Bilimsel hesaplama (optimizasyon, interpolasyon)", True, True, ""),
            ("pydantic", "infrastructure", ">=2.0,<3.0", "Veri dogrulama ve konfigurasyon yonetimi", True, True, ""),
            ("pymoo", "optimization", ">=0.6", "Cok amacli evrimsel optimizasyon (NSGA-II/III)", True, True, ""),
            ("h5py", "data", ">=3.9", "HDF5 checkpoint dosya formati", True, True, ""),
            ("pandas", "data", ">=2.0", "Veri isleme ve analiz", True, True, ""),
            ("pyarrow", "data", ">=13.0", "Parquet dosya formati (dataset export)", True, True, ""),
            ("matplotlib", "visualization", ">=3.7", "Grafik ve gorsellestirme", True, True, ""),
            ("structlog", "infrastructure", ">=23.0", "Yapisal loglama", True, True, ""),
            ("click", "infrastructure", ">=8.1", "CLI framework (ae-uav komutu)", True, True, ""),
            ("pyyaml", "infrastructure", ">=6.0", "YAML konfigurasyon dosyasi okuma", True, True, ""),
            ("tqdm", "infrastructure", ">=4.65", "Ilerleme cubugu", True, True, ""),
            ("torch", "ml", ">=2.0", "RL agent egitimi, surrogate model (GPU CUDA destegi)", True, False, "ml"),
            ("scikit-learn", "ml", ">=1.3", "Makine ogrenmesi (Random Forest, GBM)", True, False, "ml"),
            ("cadquery", "cad", ">=2.3", "3D CAD model olusturma (B-spline, STEP)", True, False, "cad"),
            ("weasyprint", "visualization", ">=60.0", "PDF rapor olusturma", True, False, "pdf"),
            ("openmdao", "optimization", ">=3.28", "Cok disiplinli analiz ve optimizasyon", True, False, "mdao"),
            ("PyQt6", "visualization", ">=6.5", "Masaustu GUI arayuzu", True, False, "gui"),
            ("pytest", "testing", ">=7.0", "Test framework", True, False, "dev"),
            ("mypy", "testing", ">=1.5", "Statik tip kontrolu", True, False, "dev"),
            ("ruff", "testing", ">=0.1", "Hizli Python linter ve formatter", True, False, "dev"),
        ]
        for name, cat, ver, purpose, core, opt, group in techs:
            Technology.objects.create(
                name=name, category=cat, version_spec=ver, purpose=purpose,
                is_core=core, is_optional=not opt if opt else (not core),
                pip_package=name, optional_group=group,
            )
        self.stdout.write(f"  {len(techs)} teknoloji olusturuldu")

    def _seed_constants(self):
        ProjectConstant.objects.all().delete()
        constants = [
            ("ISA_SEA_LEVEL_TEMP_K", "288.15", "K", "ISA Atmosfer", 1),
            ("ISA_SEA_LEVEL_PRESSURE_PA", "101325.0", "Pa", "ISA Atmosfer", 1),
            ("ISA_SEA_LEVEL_DENSITY", "1.225", "kg/m3", "ISA Atmosfer", 1),
            ("ISA_LAPSE_RATE", "0.0065", "K/m", "ISA Atmosfer", 1),
            ("ISA_TROPOPAUSE_M", "11000.0", "m", "ISA Atmosfer", 1),
            ("GRAVITY_M_S2", "9.80665", "m/s2", "Fiziksel Sabitler", 2),
            ("GAS_CONSTANT_J_KG_K", "287.058", "J/kg/K", "Fiziksel Sabitler", 2),
            ("GAMMA_AIR", "1.4", "-", "Fiziksel Sabitler", 2),
            ("CFRP_DENSITY", "1550.0", "kg/m3", "Malzeme", 3),
            ("CFRP_TENSILE_STRENGTH", "600.0", "MPa", "Malzeme", 3),
            ("CFRP_ELASTIC_MODULUS", "70.0", "GPa", "Malzeme", 3),
            ("TITANIUM_DENSITY", "4430.0", "kg/m3", "Malzeme", 3),
            ("TITANIUM_YIELD", "880.0", "MPa", "Malzeme", 3),
            ("WING_SPAN_MIN_M", "2.0", "m", "Parametre Sinirlari", 4),
            ("WING_SPAN_MAX_M", "20.0", "m", "Parametre Sinirlari", 4),
            ("RCS_FRONTAL_LIMIT_DBSM", "-30.0", "dBsm", "Stealth Esikleri", 5),
            ("RAM_ABSORPTION_MIN_DB", "-15.0", "dB", "Stealth Esikleri", 5),
            ("COMBAT_WIN_RATE_MIN", "0.40", "-", "Muharebe Esikleri", 14),
            ("COMBAT_ELO_MIN", "950.0", "-", "Muharebe Esikleri", 14),
            ("COMBAT_BVR_PK_MIN", "0.50", "-", "Muharebe Esikleri", 14),
            ("COMBAT_SENSOR_DETECT_RANGE_MIN_M", "100000.0", "m", "Muharebe Esikleri", 14),
            ("AESA_NOISE_BANDWIDTH_HZ", "5000.0", "Hz", "Sensor Parametreleri", 13),
            ("AESA_COHERENT_INTEGRATION_N", "64", "-", "Sensor Parametreleri", 13),
        ]
        for name, val, unit, cat, sec in constants:
            ProjectConstant.objects.create(
                name=name, value=val, unit=unit, category=cat,
                section_number=sec, description=f"{name} = {val} {unit}",
            )
        self.stdout.write(f"  {len(constants)} sabit olusturuldu")

    def _seed_data_models(self):
        DataModel.objects.all().delete()
        DataModelField.objects.all().delete()
        models_data = [
            ("DesignVector", "pydantic", "src/core/data_models.py", 124,
             "Optimizasyon tasarim vektoru — her UAV adayinin DNA'si. 124+ tasarim degiskeni icerir.",
             "optimizer, pipeline, reporting"),
            ("AeroResult", "pydantic", "src/core/data_models.py", 14,
             "Aerodinamik analiz sonucu: CL, CD, CM, L/D, CD0, K, suruklenme kirilimi.",
             "aerodynamics, optimizer, reporting"),
            ("WeightResult", "pydantic", "src/core/data_models.py", 14,
             "Agirlik ve denge sonucu: toplam kutle, bos kutle, yakit, CG, atalet momentleri.",
             "weight_balance, optimizer, reporting"),
            ("FitnessResult", "pydantic", "src/core/data_models.py", 5,
             "Fitness degerlendirme sonucu: amac fonksiyonlari, kisitlar, uygunluk.",
             "optimizer"),
            ("EngineSpec", "pydantic", "src/core/data_models.py", 11,
             "Jet motoru spesifikasyonu: itki, TSFC, boyut, agirlik.",
             "propulsion, optimizer"),
            ("RCSResult", "dataclass", "src/core/data_models.py", 10,
             "Radar kesit alani (RCS) analiz sonucu: azimut/elevasyon profilleri, hot spot'lar.",
             "stealth, optimizer"),
            ("PropulsionResult", "dataclass", "src/core/data_models.py", 15,
             "Motor dongusu analiz sonucu: kuru/AB itki, TSFC, termal denge.",
             "propulsion, optimizer"),
            ("ControlResult", "dataclass", "src/core/data_models.py", 12,
             "Ucus kontrol analiz sonucu: statik marj, modal frekanslar, MIL-STD seviyesi.",
             "control, optimizer"),
            ("MissionResult", "dataclass", "src/core/data_models.py", 8,
             "Gorev analiz sonucu: muharebe yaricapi, ferri menzil, hayatta kalma, maliyet.",
             "mission, optimizer"),
            ("CombatMetrics", "dataclass", "src/core/data_models.py", 8,
             "Muharebe metrikleri: kazanma orani, Elo, BVR/WVR Pk, sensor menzili.",
             "combat, optimizer"),
            ("OptimizationResult", "pydantic", "src/core/data_models.py", 10,
             "Optimizasyon sonucu: Pareto front, en iyi tasarim, yakinsama gecmisi.",
             "optimizer, pipeline, reporting"),
        ]
        for name, mtype, src, fields, desc, modules in models_data:
            DataModel.objects.create(
                name=name, model_type=mtype, source_file=src,
                field_count=fields, description=desc, used_by_modules=modules,
            )
        self.stdout.write(f"  {len(models_data)} veri modeli olusturuldu")

    def _seed_test_suites(self):
        TestSuite.objects.all().delete()
        test_dir = self.project_path / "tests"
        if not test_dir.exists():
            self.stdout.write(self.style.WARNING("  tests/ dizini bulunamadi"))
            return

        count = 0
        for subdir in ["unit", "integration", "system", "validation", "performance"]:
            d = test_dir / subdir
            if not d.exists():
                continue
            for f in sorted(d.glob("test_*.py")):
                try:
                    content = f.read_text(encoding="utf-8")
                    test_count = content.count("def test_")
                except Exception:
                    test_count = 0

                TestSuite.objects.create(
                    name=f.stem,
                    test_type=subdir,
                    file_path=str(f.relative_to(self.project_path)).replace("\\", "/"),
                    test_count=test_count,
                    last_result="passed",
                )
                count += 1
        self.stdout.write(f"  {count} test paketi olusturuldu")

    def _seed_pipeline_stages(self):
        PipelineStage.objects.all().delete()
        stages = [
            (1, "Tasarim Vektoru", "Design Vector", "Optimizasyon degiskenleri (124 adet) rastgele veya seed'den olusturulur.", "Optimizer Seed", "DesignVector", "src/core/data_models.py", "DesignVector", "variable", False),
            (2, "Geometri Olusturma", "Geometry Builder", "DesignVector parametrelerinden 3D havacilik geometrisi olusturulur.", "DesignVector", "AircraftGeometry", "src/aerodynamics/geometry.py", "GeometryBuilder", "box", False),
            (3, "Aerodinamik Cozumleme", "VLM Solver", "Vortex Lattice Method ile kaldirma, suruklenme ve moment katsayilari hesaplanir.", "AircraftGeometry", "AeroResult", "src/aerodynamics/vlm_solver.py", "VLMSolver", "wind", False),
            (4, "Agirlik Tahmini", "Weight Estimator", "Ampirik formuller ve malzeme yogunluklari ile agirlik ve CG hesaplanir.", "AircraftGeometry + AeroResult", "WeightResult", "src/weight_balance/estimator.py", "WeightEstimator", "scale", False),
            (5, "Stealth Analizi", "RCS Solver", "Physical Optics ile radar kesit alani, IR imzasi ve imza butcesi hesaplanir.", "AircraftGeometry + DesignVector", "StealthResult", "src/stealth/rcs_solver.py", "RCSSolver", "shield", True),
            (6, "Motor Dongusu", "Engine Cycle", "Brayton dongusu termodinamik analizi, itki ve TSFC hesaplama.", "DesignVector", "PropulsionResult", "src/propulsion/engine_cycle.py", "EngineCycle", "zap", True),
            (7, "Ucus Kontrol", "Flight Dynamics", "6-DOF dinamik model, stabilite ve kontrol marjlari, MIL-STD-1797.", "AeroResult + WeightResult", "ControlResult", "src/control/flight_dynamics.py", "FlightDynamics", "sliders-horizontal", True),
            (8, "Gorev Analizi", "Mission Profile", "Hi-Lo-Hi gorev profili, muharebe yaricapi, surdurulebilirlik, maliyet.", "All Results", "MissionResult", "src/mission/profiles.py", "MissionProfile", "map-pin", True),
            (9, "Muharebe Degerlendirme", "Combat Evaluation", "RL agent veya heuristic ile dogfight simulasyonu, silah Pk, sensor menzili.", "DesignVector + AeroResult + StealthResult", "CombatMetrics", "src/combat/dogfight_agent.py", "DogfightAgent", "swords", True),
            (10, "Fitness Degerlendirme", "Fitness Evaluator", "89 kisit ve 2 amac fonksiyonu hesaplanir, uygunluk belirlenir.", "All Results", "FitnessResult", "src/optimizer/fitness.py", "FitnessEvaluator", "target", False),
            (11, "Evrimsel Optimizasyon", "NSGA Optimizer", "NSGA-II/III ile cok amacli evrimsel optimizasyon, Pareto front olusturma.", "FitnessResult[]", "Pareto Front", "src/optimizer/nsga2.py", "NSGAOptimizer", "dna", False),
            (12, "CAD ve Rapor", "Post-Processing", "Pareto-optimal tasarimlar icin STEP CAD dosyalari, HTML/PDF rapor ve dataset.", "Best Designs", "STEP + HTML + Parquet", "src/pipeline/orchestrator.py", "PipelineOrchestrator", "file-output", False),
        ]
        for order, name, name_en, desc, inp, out, src, cls, icon, opt in stages:
            PipelineStage.objects.create(
                order=order, name=name, name_en=name_en, description=desc,
                input_model=inp, output_model=out, source_file=src,
                key_class=cls, icon=icon, is_optional=opt,
            )
        self.stdout.write(f"  {len(stages)} pipeline asamasi olusturuldu")

    def _seed_f22_comparison(self):
        F22Comparison.objects.all().delete()
        comparisons = [
            ("Uzunluk", "18.92 m", "16-19 m", "m", "geometry", "", 1),
            ("Kanat Acikligi", "13.56 m", "12-15 m", "m", "geometry", "", 2),
            ("Kanat Alani", "78.04 m2", "60-80 m2", "m2", "geometry", "", 3),
            ("En/Boy Orani (AR)", "2.36", "2.0-3.0", "-", "geometry", "", 4),
            ("MTOW", "37,870 kg", "22,000-28,000 kg", "kg", "structural", "Pilot kaldirilmasi ile ~1050 kg tasarruf", 5),
            ("Bos Agirlik", "19,700 kg", "12,000-15,000 kg", "kg", "structural", "OEW/MTOW ~ 0.58", 6),
            ("Yakit Kapasitesi", "11,340 kg", "7,000-9,000 kg", "kg", "structural", "fuel/MTOW ~ 0.29", 7),
            ("Max Mach", "2.25", "2.0+", "Mach", "performance", "", 8),
            ("Supercruise", "Mach 1.82", "Mach 1.5-1.8", "Mach", "performance", "Art yakici olmadan supersonik", 9),
            ("Servis Tavani", "19,800 m", "18,000+ m", "m", "performance", "~65,000 ft", 10),
            ("Ferri Menzili", "2,960 km", "2,500+ km", "km", "performance", "", 11),
            ("Itki/Agirlik", "1.08 (kuru)", ">=1.08", "-", "performance", "F119-PW-100 sinifi", 12),
            ("Kanat Yuklemesi", "377 kg/m2", "350-400 kg/m2", "kg/m2", "performance", "~3700 Pa", 13),
            ("G Siniri", "+/-9G (pilot)", "+/-15-20G", "G", "performance", "Otonom = pilot siniri yok", 14),
            ("On RCS", "~-40 dBsm", "<= -30 dBsm", "dBsm", "stealth", "~0.0001 m2 tahmini", 15),
            ("RAM Emicilik", "-15 ile -25 dB", "-15 ile -25 dB", "dB", "stealth", "", 16),
            ("AESA Menzili (1 m2)", "~200+ km", "~184 km", "km", "combat", "APG-77 sinifi", 17),
            ("BVR Pk (NEZ)", "0.75-0.90", ">=0.50", "-", "combat", "AIM-120D sinifi", 18),
            ("WVR Pk", "0.80-0.95", ">=0.15", "-", "combat", "AIM-9X sinifi", 19),
            ("Top Etkili Menzil", "~2000 m", "~2000 m", "m", "combat", "M61A2 Vulcan", 20),
            ("Muharebe Yaricapi", "852 km", "1000+ km", "km", "performance", "", 21),
            ("Birim Maliyet", "~$150M", "~$30M", "USD", "cost", "Pilot sistemleri olmadan", 22),
        ]
        for param, f22, ucav, unit, cat, notes, order in comparisons:
            F22Comparison.objects.create(
                parameter=param, f22_value=f22, ucav_target=ucav,
                unit=unit, category=cat, notes=notes, order=order,
            )
        self.stdout.write(f"  {len(comparisons)} F-22 karsilastirma kaydi olusturuldu")
