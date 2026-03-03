"""Global context processor — sidebar navigation data."""


def sidebar_context(request):
    """Provide sidebar navigation items to all templates."""
    nav_items = [
        {
            "section": "GENEL",
            "items": [
                {"url": "/", "icon": "layout-dashboard", "label": "Dashboard", "id": "dashboard"},
                {"url": "/catalog/overview/", "icon": "info", "label": "Proje Genel Bakis", "id": "overview"},
            ],
        },
        {
            "section": "KATALOG",
            "items": [
                {"url": "/catalog/phases/", "icon": "layers", "label": "Fazlar", "id": "phases"},
                {"url": "/catalog/modules/", "icon": "boxes", "label": "Moduller", "id": "modules"},
                {"url": "/catalog/constraints/", "icon": "shield-check", "label": "Kisitlar (g1-g90)", "id": "constraints"},
                {"url": "/catalog/variables/", "icon": "variable", "label": "Tasarim Degiskenleri", "id": "variables"},
                {"url": "/catalog/pipeline/", "icon": "workflow", "label": "Pipeline Akisi", "id": "pipeline"},
                {"url": "/catalog/architecture/", "icon": "network", "label": "Mimari", "id": "architecture"},
                {"url": "/catalog/tech/", "icon": "cpu", "label": "Teknoloji Yigini", "id": "tech"},
                {"url": "/catalog/constants/", "icon": "hash", "label": "Fiziksel Sabitler", "id": "constants"},
                {"url": "/catalog/data-models/", "icon": "database", "label": "Veri Modelleri", "id": "data-models"},
                {"url": "/catalog/f22/", "icon": "plane", "label": "F-22 Karsilastirma", "id": "f22"},
            ],
        },
        {
            "section": "OPERASYON",
            "items": [
                {"url": "/runner/configure/", "icon": "rocket", "label": "Optimizasyon Calistir", "id": "runner"},
                {"url": "/runner/scenarios/", "icon": "target", "label": "Gorev Senaryolari", "id": "scenarios"},
                {"url": "/runner/history/", "icon": "history", "label": "Calisma Gecmisi", "id": "history"},
                {"url": "/results/", "icon": "bar-chart-3", "label": "Sonuclar", "id": "results"},
                {"url": "/runner/training/", "icon": "brain", "label": "ML Egitim", "id": "training"},
                {"url": "/runner/datasets/", "icon": "database", "label": "Veri Setleri", "id": "datasets"},
                {"url": "/runner/progress/", "icon": "bar-chart-3", "label": "Proje Ilerleme", "id": "progress"},
            ],
        },
        {
            "section": "SISTEM",
            "items": [
                {"url": "/runner/updatelog/", "icon": "clock", "label": "Guncelleme Gunlugu", "id": "updatelog"},
                {"url": "/setup/check/", "icon": "settings", "label": "Ortam Kurulumu", "id": "setup"},
                {"url": "/setup/gpu/", "icon": "monitor", "label": "GPU Durumu", "id": "gpu"},
                {"url": "/setup/tests/", "icon": "test-tubes", "label": "Testler", "id": "tests"},
                {"url": "/docs/", "icon": "book-open", "label": "Dokumantasyon", "id": "docs"},
            ],
        },
    ]

    current_path = request.path
    active_id = None
    for section in nav_items:
        for item in section["items"]:
            if current_path == item["url"] or (
                item["url"] != "/" and current_path.startswith(item["url"])
            ):
                active_id = item["id"]

    if current_path == "/":
        active_id = "dashboard"

    return {"nav_sections": nav_items, "active_nav_id": active_id}
