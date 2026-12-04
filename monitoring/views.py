import csv
import io
from dataclasses import asdict

from django.conf import settings
from django.db.models import Count

from django.contrib import messages
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.permissions import require
from alerts.models import Alert
from audit.models import AuditLog
from ml.models import ModelRun
from ml.services import chart_series, current_predictions

from . import dashboard_stats as stats
from .forms import ManualEntryForm, ParameterForm, StationForm, ThresholdForm, UploadForm
from .models import Medium, Parameter, Reading, Station, UploadBatch
from .services import retrain_due, store_batch
from .validation import FileError, Validator, rows_as_json

REGULATED_MEDIA = [Medium.WATER, Medium.AIR, Medium.NOISE]


# ---------------------------------------------------------------- Dashboard
def setup_steps():
    """What still has to be done before the system gives useful predictions."""
    from accounts.models import Role, User

    regulated = [p for p in Parameter.objects.all() if p.is_regulated]
    verified = sum(1 for p in regulated if p.verified)
    stations_ready = Station.objects.filter(is_active=True, parameters__isnull=False).distinct().count()
    n_readings = Reading.objects.count()
    steps = [
        {"done": stations_ready > 0, "title": "Add AMP's monitoring stations",
         "text": f"{stations_ready} station(s) set up with parameters.", "url": "stations", "cta": "Stations"},
        {"done": bool(regulated) and verified == len(regulated), "title": "Verify the regulatory limits",
         "text": f"{verified} of {len(regulated)} limits checked against DAO 2016-08 and the ECC.",
         "url": "thresholds", "cta": "Thresholds"},
        {"done": User.objects.filter(is_active=True, role=Role.OFFICER).exists(), "title": "Create officer accounts",
         "text": "Officers upload data and acknowledge alerts.", "url": "users", "cta": "Users"},
        {"done": n_readings > 0, "title": "Upload historical monitoring data",
         "text": f"{n_readings:,} readings stored.", "url": "upload", "cta": "Upload"},
        {"done": ModelRun.active() is not None, "title": "Train the prediction models",
         "text": "Needs at least 12 monthly periods of history.", "url": "model_management", "cta": "Models"},
    ]  # fmt: skip
    return steps


@require("view_dashboard")
def dashboard(request):
    stations = list(Station.objects.filter(is_active=True, medium__in=REGULATED_MEDIA).prefetch_related("parameters"))
    params = [p for p in Parameter.objects.all() if p.is_regulated]
    station = next((s for s in stations if s.code == request.GET.get("station")), None)
    param = next((p for p in params if p.key == request.GET.get("parameter")), None)

    preds = {(pr.station_id, pr.parameter_id): pr for pr in current_predictions()}
    last_by_pair = {}
    for r in Reading.objects.filter(station__in=stations).order_by("station_id", "parameter_id", "-sampled_on").select_related("parameter"):
        last_by_pair.setdefault((r.station_id, r.parameter_id), r)

    table = []
    for s in stations:
        if station and s != station:
            continue
        for p in s.parameters.all():
            if not p.is_regulated or (param and p != param):
                continue
            table.append({"station": s, "parameter": p, "last": last_by_pair.get((s.pk, p.pk)), "pred": preds.get((s.pk, p.pk))})

    # Station × parameter matrix of predicted risk (always unfiltered: the overview).
    used_params = [p for p in params if any(p in s.parameters.all() for s in stations)]
    matrix = []
    for s in stations:
        mine = set(s.parameters.all())
        cells = []
        for p in used_params:
            pr = preds.get((s.pk, p.pk))
            cells.append({"param": p, "monitored": p in mine, "pred": pr,
                          "level": pr.predicted_level if pr else None})  # fmt: skip
        matrix.append({"station": s, "cells": cells})

    in_view = [r["pred"] for r in table if r["pred"]]
    tiles = {
        "high": sum(1 for pr in in_view if pr.predicted_level == "high"),
        "medium": sum(1 for pr in in_view if pr.predicted_level == "medium"),
        "low": sum(1 for pr in in_view if pr.predicted_level == "low"),
        "open_alerts": Alert.objects.filter(acknowledged_at__isnull=True).count(),
        "last_reading": Reading.objects.order_by("-sampled_on").first(),
        "n_series": len(table),
    }

    # Chart: the chosen pair, else the riskiest predicted pair, else the first with data.
    focus = None
    if station and param:
        focus = (station, param)
    else:
        ranked = sorted(
            (r for r in table if r["pred"]),
            key=lambda r: ({"high": 0, "medium": 1, "low": 2}[r["pred"].predicted_level], -(r["pred"].high_probability or 0)),
        )
        pick = ranked[0] if ranked else next((r for r in table if r["last"]), None)
        if pick:
            focus = (pick["station"], pick["parameter"])
    chart = chart_meta = None
    if focus:
        series = chart_series(*focus)
        if series:
            p, pr = focus[1], series["prediction"]
            chart = {
                "title": f"{p.name} at {focus[0].code}", "unit": p.unit, "labels": series["labels"],
                "values": series["values"], "lower": p.lower_limit, "upper": p.upper_limit,
                "warn_lower": p.warn_lower, "warn_upper": p.warn_upper, "decimals": p.decimals, "forecast": None,
            }  # fmt: skip
            if pr:
                chart["forecast"] = {"label": series["target_label"], "lstm": pr.forecast_value, "persistence": pr.persistence_value}
            chart_meta = {"station": focus[0], "parameter": p, "pred": pr}

    steps = setup_steps()
    show_setup = request.user.is_admin and not all(st["done"] for st in steps)
    retrain = retrain_due() if request.user.is_admin else None
    return render(
        request,
        "monitoring/dashboard.html",
        {
            "stations": stations, "params": params, "station": station, "param": param, "table": table,
            "matrix": matrix, "matrix_params": used_params, "tiles": tiles, "chart": chart, "chart_meta": chart_meta,
            "latest_alerts": Alert.objects.select_related("station", "parameter").order_by("acknowledged_at", "-created_at")[:6],
            "run": ModelRun.active(), "steps": steps, "show_setup": show_setup,
            "steps_done": sum(1 for st in steps if st["done"]),
            "compliance": stats.compliance(station, param),
            "monthly": stats.monthly_exceedances(station, param),
            "overdue": stats.overdue_sampling(station),
            "response": stats.alert_response() if request.user.can("view_alerts") else None,
            "retrain": retrain if retrain and retrain["due"] and retrain["last_run"] else None,
        },
    )  # fmt: skip


# ---------------------------------------------------------------- Upload
def _save_batch(request, result, source, file_name="", data_source="", start=None, end=None, raw=None):
    c = result.counts()
    batch = UploadBatch.objects.create(
        uploaded_by=request.user, source=source, file_name=file_name, data_source=data_source,
        period_start=start, period_end=end, total_rows=len(result.rows),
        valid_rows=c["valid"], missing_rows=c["missing"], rejected_rows=c["rejected"],
        rows=rows_as_json(result) if raw is not None else [asdict(r) for r in result.rows],
        file_warnings=result.warnings,
    )  # fmt: skip
    if raw is not None:
        settings.MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
        batch.stored_file = f"batch_{batch.pk}.csv"
        (settings.MEDIA_ROOT / batch.stored_file).write_bytes(raw)
        batch.save(update_fields=["stored_file"])
    AuditLog.record(
        request, "upload.validated", batch, details={"file": file_name, **c, "source": data_source}
    )
    return batch


@require("upload_data")
def upload(request):
    form = UploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        raw = d["file"].read()
        try:
            result = Validator(d["period_start"], d["period_end"]).validate_csv(io.BytesIO(raw))
        except FileError as exc:
            AuditLog.record(request, "upload.file_rejected", details={"file": d["file"].name, "reason": str(exc)})
            form.add_error("file", str(exc))
        else:
            batch = _save_batch(
                request, result, UploadBatch.Source.CSV, d["file"].name, d["data_source"],
                d["period_start"], d["period_end"], raw=raw,
            )  # fmt: skip
            return redirect("upload_review", pk=batch.pk)
    recent = UploadBatch.objects.select_related("uploaded_by")[:5]
    return render(request, "monitoring/upload.html", {"form": form, "recent": recent, "params": Parameter.objects.all(), "stations": Station.objects.filter(is_active=True)})


@require("upload_data")
def manual_entry(request):
    station = Station.objects.filter(pk=request.GET.get("station") or request.POST.get("station")).first()
    form = ManualEntryForm(request.POST or None, station=station, initial={"station": station})
    if request.method == "POST" and station and "save" in request.POST and form.is_valid():
        d = form.cleaned_data
        result = Validator().validate_manual(d["station"], d["sampled_on"], form.values())
        batch = _save_batch(request, result, UploadBatch.Source.MANUAL, data_source=d["data_source"])
        return redirect("upload_review", pk=batch.pk)
    return render(request, "monitoring/manual_entry.html", {"form": form, "station": station})


@require("upload_data")
def upload_review(request, pk):
    batch = get_object_or_404(UploadBatch, pk=pk)
    show = request.GET.get("show", "problems" if batch.missing_rows + batch.rejected_rows else "all")
    rows = batch.rows if show == "all" else [r for r in batch.rows if r["status"] != "valid"]
    step = 3 if batch.status == UploadBatch.Status.STORED else 2
    return render(
        request, "monitoring/upload_review.html",
        {"batch": batch, "rows": rows[:1000], "n_rows": len(rows), "show": show, "step": step},
    )  # fmt: skip


@require("upload_data")
@require_POST
def upload_store(request, pk):
    batch = get_object_or_404(UploadBatch, pk=pk, status=UploadBatch.Status.VALIDATED)
    if not batch.valid_rows:
        messages.error(request, "There are no valid rows to store. Fix the file and upload it again.")
        return redirect("upload_review", pk=pk)
    out = store_batch(batch, request)
    msg = f"Stored {out['stored']} readings. {len(out['exceedances'])} exceedance alert(s)"
    if out["model"]:
        msg += f", {out['predicted']} predictions at t + h, {len(out['warnings'])} early warning(s)."
    else:
        msg += ". No trained model yet, so no predictions were made — an administrator can train one in Model Management."
    messages.success(request, msg)
    return redirect("dashboard")


@require("upload_data")
@require_POST
def upload_discard(request, pk):
    batch = get_object_or_404(UploadBatch, pk=pk, status=UploadBatch.Status.VALIDATED)
    batch.status = UploadBatch.Status.DISCARDED
    batch.save(update_fields=["status"])
    AuditLog.record(request, "upload.discarded", batch)
    messages.info(request, "Upload discarded. Nothing was stored.")
    return redirect("upload")


@require("upload_data")
def upload_history(request):
    page = Paginator(UploadBatch.objects.select_related("uploaded_by"), 25).get_page(request.GET.get("page"))
    return render(request, "monitoring/upload_history.html", {"page": page})


@require("upload_data")
def upload_template(request):
    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = 'attachment; filename="amp_upload_template.csv"'
    w = csv.writer(resp)
    params = list(Parameter.objects.all())
    w.writerow(["station", "date"] + [f"{p.key} [{p.unit}]" for p in params])
    for s in Station.objects.filter(is_active=True):
        w.writerow([s.code, "2026-01-15"] + ["" for _ in params])
    return resp


# ---------------------------------------------------------------- Thresholds
@require("manage_thresholds")
def thresholds(request):
    params = Parameter.objects.prefetch_related("stations")
    return render(request, "monitoring/thresholds.html", {"params": params, "retrain": retrain_due()})


@require("manage_thresholds")
def threshold_edit(request, key):
    p = get_object_or_404(Parameter, key=key)
    fields = ThresholdForm.Meta.fields
    before = {f: getattr(p, f) for f in fields}
    form = ThresholdForm(request.POST or None, instance=p)
    if request.method == "POST" and form.is_valid():
        p = form.save(commit=False)
        p.updated_by = request.user
        p.save()
        changes = {f: [before[f], getattr(p, f)] for f in fields if before[f] != getattr(p, f)}
        AuditLog.record(request, "threshold.updated", p, details={"changes": changes})
        messages.success(
            request,
            f"Saved limits for {p.name}. Retrain the models so labels use the new limits.",
        )
        return redirect("thresholds")
    return render(request, "monitoring/threshold_form.html", {"form": form, "param": p})


@require("manage_thresholds")
def parameter_create(request):
    form = ParameterForm(request.POST or None, initial={"decimals": 2})
    if request.method == "POST" and form.is_valid():
        p = form.save(commit=False)
        p.updated_by = request.user
        p.sort_order = Parameter.objects.count()
        p.save()
        AuditLog.record(request, "threshold.parameter_added", p, details={"key": p.key, "limits": p.limit_text()})
        messages.success(request, f"Added {p.name}. Assign it to stations on the Stations page.")
        return redirect("thresholds")
    return render(request, "monitoring/parameter_form.html", {"form": form})


# ---------------------------------------------------------------- Stations
@require("manage_stations")
def stations(request):
    qs = Station.objects.prefetch_related("parameters").annotate(n_readings=Count("readings"))
    return render(request, "monitoring/stations.html", {"stations": qs})


STATION_FIELDS = ["code", "name", "medium", "description", "is_active", "sort_order"]


@require("manage_stations")
def station_edit(request, pk=None):
    station = get_object_or_404(Station, pk=pk) if pk else None
    before = None
    if station:
        before = {f: getattr(station, f) for f in STATION_FIELDS}
        before["parameters"] = sorted(station.parameters.values_list("key", flat=True))
    form = StationForm(request.POST or None, instance=station)
    if request.method == "POST" and form.is_valid():
        st = form.save()
        after = {f: getattr(st, f) for f in STATION_FIELDS}
        after["parameters"] = sorted(st.parameters.values_list("key", flat=True))
        if before:
            changes = {k: [before[k], after[k]] for k in after if before[k] != after[k]}
            AuditLog.record(request, "station.updated", st, details={"changes": changes})
        else:
            AuditLog.record(request, "station.created", st, details=after)
        messages.success(request, f"Saved station {st.code}.")
        return redirect("stations")
    return render(request, "monitoring/station_form.html", {"form": form, "station": station})
