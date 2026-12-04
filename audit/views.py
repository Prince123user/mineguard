from django.core.paginator import Paginator
from django.shortcuts import render

from accounts.permissions import require

from .models import AuditLog


@require("view_audit_log")
def audit_log(request):
    qs = AuditLog.objects.select_related("user")
    action = request.GET.get("action", "")
    who = request.GET.get("user", "").strip()
    date_from, date_to = request.GET.get("from", ""), request.GET.get("to", "")
    if action:
        qs = qs.filter(action__startswith=action)
    if who:
        qs = qs.filter(user_label__icontains=who)
    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(created_at__date__lte=date_to)
    page = Paginator(qs, 50).get_page(request.GET.get("page"))
    groups = ["auth", "upload", "alert", "threshold", "user", "model", "report", "station"]
    return render(
        request,
        "audit/audit_log.html",
        {"page": page, "groups": groups, "f": {"action": action, "user": who, "from": date_from, "to": date_to}},
    )
