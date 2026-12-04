from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.permissions import require
from audit.models import AuditLog
from ml.models import ModelRun
from monitoring.models import Station

from .forms import AcknowledgeForm
from .models import Alert


@require("view_alerts")
def alert_list(request):
    qs = Alert.objects.select_related("station", "parameter", "acknowledged_by")
    status = request.GET.get("status", "open")
    kind = request.GET.get("kind", "")
    station = request.GET.get("station", "")
    if status == "open":
        qs = qs.filter(acknowledged_at__isnull=True)
    elif status == "acknowledged":
        qs = qs.filter(acknowledged_at__isnull=False)
    if kind:
        qs = qs.filter(kind=kind)
    if station:
        qs = qs.filter(station__code=station)
    page = Paginator(qs, 25).get_page(request.GET.get("page"))
    base = Alert.objects.all()
    if kind:
        base = base.filter(kind=kind)
    if station:
        base = base.filter(station__code=station)
    counts = {
        "open": base.filter(acknowledged_at__isnull=True).count(),
        "acknowledged": base.filter(acknowledged_at__isnull=False).count(),
        "all": base.count(),
    }
    return render(
        request,
        "alerts/alert_list.html",
        {
            "counts": counts,
            "status_tabs": [("open", "To acknowledge"), ("acknowledged", "Acknowledged"), ("all", "All")],
            "page": page,
            "kinds": Alert.Kind.choices,
            "stations": Station.objects.filter(is_active=True),
            "f": {"status": status, "kind": kind, "station": station},
        },
    )


@require("view_alerts")
def alert_detail(request, pk):
    alert = get_object_or_404(Alert.objects.select_related("station", "parameter", "prediction__run"), pk=pk)
    if alert.opened_at is None:
        alert.opened_at, alert.opened_by = timezone.now(), request.user
        alert.save(update_fields=["opened_at", "opened_by"])
        AuditLog.record(request, "alert.opened", alert)

    form = AcknowledgeForm(request.POST or None)
    if request.method == "POST":
        if not request.user.can("acknowledge_alerts"):
            return redirect("alert_detail", pk=pk)
        if not alert.is_open:
            messages.info(request, "This alert was already acknowledged.")
            return redirect("alert_detail", pk=pk)
        if form.is_valid():
            alert.acknowledged_at = timezone.now()
            alert.acknowledged_by = request.user
            alert.action_taken = form.cleaned_data["action_taken"]
            alert.ack_notes = form.cleaned_data["notes"]
            alert.save()
            AuditLog.record(
                request, "alert.acknowledged", alert,
                details={"action_taken": alert.action_taken, "notes": alert.ack_notes},
            )  # fmt: skip
            messages.success(request, "Alert acknowledged and logged.")
            return redirect("alerts")

    run = alert.prediction.run if alert.prediction else ModelRun.active()
    importance = []
    if run and run.metrics:
        clf = run.active_classifier or "rf"
        importance = [i for i in run.metrics["classifiers"][clf]["importance"] if i["mean"] > 0][:5]
    history = alert.parameter.readings.filter(station=alert.station).order_by("-sampled_on")[:6]
    return render(
        request,
        "alerts/alert_detail.html",
        {"alert": alert, "form": form, "run": run, "importance": importance, "history": history},
    )
