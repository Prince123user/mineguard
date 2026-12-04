import threading

from django.contrib import messages
from django.db import close_old_connections
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.permissions import require
from alerts.services import raise_early_warnings, send_alert_email
from audit.models import AuditLog
from monitoring.models import Station
from monitoring.services import retrain_due

from .models import CLASSIFIERS, ModelRun
from .services import current_predictions, predict_current
from .training import run_training


@require("view_predictions")
def predictions(request):
    station = Station.objects.filter(code=request.GET.get("station")).first()
    preds = current_predictions(station)
    return render(
        request,
        "ml/predictions.html",
        {
            "preds": preds,
            "run": ModelRun.active(),
            "stations": Station.objects.filter(is_active=True),
            "station": station,
            "classifiers": CLASSIFIERS,
        },
    )


def _train_in_background(user_id, base_url):
    close_old_connections()
    try:
        from accounts.models import User

        user = User.objects.get(pk=user_id)
        run = run_training(user)
        AuditLog.record(None, f"model.retrain_{run.status}", run, user=user, details={"error": run.error} if run.error else {})
        if run.status == ModelRun.Status.SUCCEEDED:
            preds = predict_current(run)
            new = raise_early_warnings(preds)
            send_alert_email(new, base_url=base_url)
    finally:
        close_old_connections()


@require("manage_models")
def model_management(request):
    runs = ModelRun.objects.select_related("started_by")[:20]
    selected = get_object_or_404(ModelRun, pk=request.GET["run"]) if request.GET.get("run") else ModelRun.active()
    return render(
        request,
        "ml/model_management.html",
        {
            "runs": runs,
            "run": selected,
            "running": ModelRun.objects.filter(status=ModelRun.Status.RUNNING).exists(),
            "retrain": retrain_due(),
            "classifiers": CLASSIFIERS,
        },
    )


@require("manage_models")
@require_POST
def retrain(request):
    if ModelRun.objects.filter(status=ModelRun.Status.RUNNING).exists():
        messages.info(request, "A training run is already in progress.")
        return redirect("model_management")
    AuditLog.record(request, "model.retrain_started")
    threading.Thread(
        target=_train_in_background,
        args=(request.user.pk, request.build_absolute_uri("/").rstrip("/")),
        daemon=True,
    ).start()
    messages.success(request, "Training started. This page refreshes until it finishes (usually 1–3 minutes).")
    return redirect("model_management")


@require("manage_models")
@require_POST
def activate(request, pk):
    run = get_object_or_404(ModelRun, pk=pk, status=ModelRun.Status.SUCCEEDED)
    clf = request.POST.get("classifier") or run.active_classifier
    if clf not in CLASSIFIERS:
        clf = run.active_classifier
    ModelRun.objects.exclude(pk=run.pk).update(is_active=False)
    run.is_active, run.active_classifier = True, clf
    run.save(update_fields=["is_active", "active_classifier"])
    AuditLog.record(request, "model.activated", run, details={"classifier": clf})
    preds = predict_current(run)
    new = raise_early_warnings(preds, request)
    send_alert_email(new, base_url=request.build_absolute_uri("/").rstrip("/"))
    messages.success(request, f"{run} is active, using the {CLASSIFIERS[clf].lower()}. Predictions refreshed.")
    return redirect(f"{reverse('model_management')}?run={run.pk}")
