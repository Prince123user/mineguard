from django.conf import settings
from django.db import models

from monitoring.models import Parameter, Reading, Station


class Alert(models.Model):
    class Kind(models.TextChoices):
        EXCEEDANCE = "exceedance", "Exceedance"
        EARLY_WARNING = "early_warning", "Early warning"

    kind = models.CharField(max_length=16, choices=Kind.choices)
    station = models.ForeignKey(Station, on_delete=models.PROTECT)
    parameter = models.ForeignKey(Parameter, on_delete=models.PROTECT)
    reference_date = models.DateField(help_text="Sampling date (exceedance) or end of period t + h (early warning).")
    value = models.FloatField(null=True, blank=True, help_text="Reading, or forecast value if any.")
    reason = models.TextField()
    reading = models.ForeignKey(Reading, null=True, blank=True, on_delete=models.SET_NULL)
    prediction = models.ForeignKey("ml.Prediction", null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    emailed_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    opened_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    reminded_at = models.DateTimeField(null=True, blank=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True, db_index=True)
    acknowledged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    action_taken = models.TextField(blank=True)
    ack_notes = models.TextField("notes", blank=True)

    class Meta:
        ordering = ["acknowledged_at", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["kind", "station", "parameter", "reference_date"], name="one_alert_per_event")
        ]

    def __str__(self):
        return f"{self.get_kind_display()}: {self.parameter.name} at {self.station.code} ({self.reference_date})"

    @property
    def is_open(self):
        return self.acknowledged_at is None

    @property
    def risk_level(self):
        return "high"
