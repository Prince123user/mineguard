import logging
from datetime import timedelta

from django.conf import settings

from system.conf import amp
from django.core.mail import send_mail
from django.db.models import Q
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from accounts.models import Role, User
from audit.models import AuditLog
from monitoring.models import RiskLevel

from .models import Alert

log = logging.getLogger("amp")


def _upsert(request, kind, station, parameter, ref_date, **fields):
    alert, created = Alert.objects.get_or_create(
        kind=kind, station=station, parameter=parameter, reference_date=ref_date, defaults=fields
    )
    if created:
        AuditLog.record(request, "alert.raised", alert, details={"kind": kind, "reason": fields["reason"]})
        return alert
    if alert.is_open:  # newer data for the same event: refresh the details
        for k, v in fields.items():
            setattr(alert, k, v)
        alert.save()
    return None


def raise_exceedance_alerts(readings, request=None):
    """Readings already outside the DENR/ECC limit."""
    new = []
    since = timezone.localdate() - timedelta(days=amp()["ALERT_LOOKBACK_DAYS"])
    for r in readings:
        p = r.parameter
        if r.sampled_on < since or p.risk_level(r.value) != RiskLevel.HIGH:
            continue
        reason = (
            f"{p.name} reading of {p.fmt(r.value)} {p.unit} at {r.station.code} on {r.sampled_on:%d %b %Y} "
            f"is outside the limit ({p.limit_text()}{', ' + p.limit_basis if p.limit_basis else ''})."
        )
        a = _upsert(request, Alert.Kind.EXCEEDANCE, r.station, p, r.sampled_on, value=r.value, reason=reason, reading=r)
        if a:
            new.append(a)
    return new


def raise_early_warnings(predictions, request=None):
    """Predicted high risk, or a forecast outside the limit, at t + h."""
    new = []
    today = timezone.localdate()
    for pr in predictions:
        p = pr.parameter
        if pr.target_period < today:  # that period is already over: no longer an early warning
            continue
        reasons = []
        if pr.predicted_level == RiskLevel.HIGH:
            prob = pr.high_probability
            reasons.append(
                f"the {pr.run.get_active_classifier_display().lower()} predicts HIGH risk"
                + (f" (probability {prob:.0%})" if prob is not None else "")
            )
        if pr.forecast_value is not None and pr.forecast_level == RiskLevel.HIGH:
            reasons.append(f"the LSTM forecasts {p.fmt(pr.forecast_value)} {p.unit}, outside the limit")
        if not reasons:
            continue
        reason = (
            f"For {p.name} at {pr.station.code}, period ending {pr.target_period:%d %b %Y}: "
            + " and ".join(reasons)
            + f". Limit: {p.limit_text()}. Last period mean: {p.fmt(pr.last_value)} {p.unit}."
        )
        a = _upsert(
            request, Alert.Kind.EARLY_WARNING, pr.station, p, pr.target_period,
            value=pr.forecast_value, reason=reason, prediction=pr,
        )  # fmt: skip
        if a:
            new.append(a)
    return new


def recipients():
    return list(
        User.objects.filter(
            is_active=True, receives_alert_email=True, role__in=[Role.OFFICER, Role.ADMIN]
        ).exclude(email="").values_list("email", flat=True)
    )


def send_alert_email(alerts, reminder=False, base_url="http://localhost:8000"):
    if not alerts:
        return 0
    to = recipients()
    if not to:
        return 0
    prefix = "[TEST COPY – Not an official compliance notice] " if amp()["TEST_COPY"] else ""
    subject = f"{prefix}{'Reminder: ' if reminder else ''}{len(alerts)} AMP compliance alert(s)"
    body = render_to_string(
        "alerts/email.txt",
        {
            "alerts": alerts,
            "reminder": reminder,
            "AMP": amp(),
            "links": {a.pk: base_url + reverse("alert_detail", args=[a.pk]) for a in alerts},
        },
    )
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, to)
    except Exception:
        log.exception("Alert email failed")
        return 0
    now = timezone.now()
    field = "reminded_at" if reminder else "emailed_at"
    Alert.objects.filter(pk__in=[a.pk for a in alerts]).update(**{field: now})
    return len(to)


def send_reminders(request=None):
    """Remind recipients about alerts nobody has opened in time."""
    cutoff = timezone.now() - timedelta(hours=amp()["ALERT_REMINDER_HOURS"])
    due = list(
        Alert.objects.filter(
            Q(opened_at__isnull=True), acknowledged_at__isnull=True, reminded_at__isnull=True, created_at__lte=cutoff
        ).select_related("station", "parameter")
    )
    if due and send_alert_email(due, reminder=True):
        for a in due:
            AuditLog.record(request, "alert.reminder_sent", a)
    return due
