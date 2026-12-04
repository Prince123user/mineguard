from django.urls import reverse

from system.conf import amp

NAV = [
    # (url name, label, permission, icon key)
    ("dashboard", "Dashboard", "view_dashboard", "grid"),
    ("upload", "Upload Data", "upload_data", "upload"),
    ("predictions", "Predictions & Forecasts", "view_predictions", "chart"),
    ("alerts", "Alerts", "view_alerts", "bell"),
    ("reports", "Reports", "export_reports", "doc"),
]
ADMIN_NAV = [
    ("stations", "Stations", "manage_stations", "pin"),
    ("thresholds", "Regulatory Thresholds", "manage_thresholds", "ruler"),
    ("users", "Users and Roles", "manage_users", "users"),
    ("audit_log", "Audit Log", "view_audit_log", "list"),
    ("model_management", "Model Management", "manage_models", "cpu"),
    ("system_settings", "System Settings", "manage_settings", "gear"),
]


def navigation(request):
    ctx = {"AMP": amp()}
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return ctx
    from alerts.models import Alert

    from .permissions import PERMISSIONS

    ctx["can"] = {perm: user.can(perm) for perm in PERMISSIONS}

    def items(entries):
        out = []
        for name, label, perm, icon in entries:
            if user.can(perm):
                href = reverse(name)
                out.append({"name": name, "href": href, "label": label, "icon": icon,
                            "active": request.path == "/" if href == "/" else request.path.startswith(href)})  # fmt: skip
        return out

    nav, admin_nav = items(NAV), items(ADMIN_NAV)
    # The most specific match wins, e.g. /predictions/models/ is Model Management, not Predictions.
    active = [i for i in nav + admin_nav if i["active"]]
    best = max(active, key=lambda i: len(i["href"]), default=None)
    for i in nav + admin_nav:
        i["active"] = i is best
    ctx["nav_items"], ctx["admin_nav_items"] = nav, admin_nav
    ctx["page_label"] = best["label"] if best else ""
    if user.can("view_alerts"):
        ctx["open_alert_count"] = Alert.objects.filter(acknowledged_at__isnull=True).count()
    return ctx
