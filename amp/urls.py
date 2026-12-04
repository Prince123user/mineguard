from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("", include("monitoring.urls")),
    path("", include("accounts.urls")),
    path("predictions/", include("ml.urls")),
    path("alerts/", include("alerts.urls")),
    path("reports/", include("reports.urls")),
    path("audit/", include("audit.urls")),
    path("settings/", include("system.urls")),
    path("django-admin/", admin.site.urls),
]

handler403 = "accounts.views.forbidden"
handler404 = "accounts.views.not_found"
handler500 = "accounts.views.server_error"
