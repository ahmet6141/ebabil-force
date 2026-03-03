"""EBABIL FORCE — Root URL configuration."""

from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "EBABIL FORCE Admin"
admin.site.site_title = "EBABIL FORCE"
admin.site.index_title = "Kontrol Merkezi"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("catalog/", include("catalog.urls")),
    path("runner/", include("runner.urls")),
    path("results/", include("results.urls")),
    path("setup/", include("setup_env.urls")),
    path("docs/", include("docs_viewer.urls")),
]
