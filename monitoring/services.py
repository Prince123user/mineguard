"""Store a validated upload, then check limits, predict t + h and raise alerts."""
from datetime import date

from django.conf import settings

from system.conf import amp
from django.db import transaction
from django.utils import timezone

from alerts.services import raise_early_warnings, raise_exceedance_alerts, send_alert_email
from audit.models import AuditLog
from ml.models import ModelRun
from ml.services import predict_current

from .models import Parameter, Reading, Station, UploadBatch
from .validation import Validator, valid_rows


CHUNK = 500  # keeps each INSERT well under MariaDB's 1 MB max_allowed_packet


def batch_valid_rows(batch):
    """Valid rows of a batch. CSV uploads are re-checked from the saved file,
    so anything changed since validation (e.g. a station deactivated) is caught."""
    if batch.source == UploadBatch.Source.CSV and batch.stored_file:
        path = settings.MEDIA_ROOT / batch.stored_file
        with open(path, "rb") as fh:
            result = Validator(batch.period_start, batch.period_end).validate_csv(fh)
        return valid_rows(result)
    return [r for r in batch.rows if r["status"] == "valid"]


def store_batch(batch, request):
    valid = batch_valid_rows(batch)
    stations = Station.objects.in_bulk({r["station_id"] for r in valid})
    params = Parameter.objects.in_bulk({r["parameter_id"] for r in valid})
    dates = {r["iso_date"] for r in valid}
    with transaction.atomic():
        existing = {
            (r.station_id, r.parameter_id, r.sampled_on.isoformat()): r
            for r in Reading.objects.filter(sampled_on__in=dates)
        }
        new, changed = [], []
        now = timezone.now()
        for r in valid:
            key = (r["station_id"], r["parameter_id"], r["iso_date"])
            if key in existing:
                obj = existing[key]
                obj.value, obj.batch, obj.note, obj.updated_at = r["value"], batch, r["message"][:160], now
                changed.append(obj)
            else:
                new.append(
                    Reading(
                        station=stations[r["station_id"]], parameter=params[r["parameter_id"]],
                        sampled_on=date.fromisoformat(r["iso_date"]), value=r["value"], batch=batch,
                        note=r["message"][:160],
                    )
                )  # fmt: skip
        Reading.objects.bulk_create(new, batch_size=CHUNK)
        Reading.objects.bulk_update(changed, ["value", "batch", "note", "updated_at"], batch_size=CHUNK)
        batch.status = UploadBatch.Status.STORED
        batch.stored_at = now
        batch.stored_count = len(valid)
        batch.save()
        AuditLog.record(
            request, "upload.stored", batch,
            details={"new": len(new), "replaced": len(changed), "missing": batch.missing_rows, "rejected": batch.rejected_rows},
        )  # fmt: skip
    stored = list(Reading.objects.filter(batch=batch).select_related("station", "parameter"))

    outcome = {"stored": len(stored), "exceedances": [], "warnings": [], "predicted": 0, "model": None}
    outcome["exceedances"] = raise_exceedance_alerts(stored, request)
    run = ModelRun.active()
    if run:
        preds = predict_current(run)
        outcome["predicted"] = len(preds)
        outcome["model"] = run
        AuditLog.record(request, "model.predicted", run, details={"predictions": len(preds), "upload": batch.pk})
        outcome["warnings"] = raise_early_warnings(preds, request)
    new_alerts = outcome["exceedances"] + outcome["warnings"]
    if new_alerts:
        send_alert_email(new_alerts, base_url=request.build_absolute_uri("/").rstrip("/"))
    return outcome


def retrain_due():
    run = ModelRun.objects.filter(status=ModelRun.Status.SUCCEEDED).first()
    since = run.created_at if run else None
    qs = Reading.objects.all() if since is None else Reading.objects.filter(updated_at__gt=since)
    n = qs.count()
    limit = amp()["RETRAIN_MIN_NEW_RECORDS"]
    return {"new_records": n, "threshold": limit, "due": n >= limit, "last_run": run}
