from django.conf import settings
from django.db import models

from monitoring.models import Parameter, RiskLevel, Station

CLASSIFIERS = {
    "rf": "Random forest",
    "dt": "Decision tree",
    "lr": "Multinomial logistic regression",
}


class ModelRun(models.Model):
    """One training run of the three classifiers and the LSTM."""

    class Status(models.TextChoices):
        RUNNING = "running", "Running"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"

    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    started_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.RUNNING)
    period = models.CharField(max_length=2)
    horizon = models.PositiveSmallIntegerField()
    lookback = models.PositiveSmallIntegerField()
    n_readings = models.PositiveIntegerField(default=0)
    train_end = models.CharField(max_length=20, blank=True, help_text="Last target period in the training set.")
    val_end = models.CharField(max_length=20, blank=True, help_text="Last target period in the validation set.")
    metrics = models.JSONField(default=dict, blank=True)
    active_classifier = models.CharField(max_length=4, choices=CLASSIFIERS.items(), blank=True)
    lstm_available = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False, help_text="The run used for live predictions.")
    error = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "model run"

    def __str__(self):
        return f"Model run #{self.pk} ({self.created_at:%Y-%m-%d %H:%M})"

    @property
    def artifact_dir(self):
        return settings.AMP["MODEL_DIR"] / f"run_{self.pk}"

    @classmethod
    def active(cls):
        return cls.objects.filter(is_active=True, status=cls.Status.SUCCEEDED).first()


class Prediction(models.Model):
    """Prediction for one station and parameter at t + h, from one model run."""

    run = models.ForeignKey(ModelRun, on_delete=models.CASCADE, related_name="predictions")
    created_at = models.DateTimeField(auto_now_add=True)
    station = models.ForeignKey(Station, on_delete=models.CASCADE)
    parameter = models.ForeignKey(Parameter, on_delete=models.CASCADE)
    base_period = models.DateField(help_text="Last day of period t (latest data used).")
    target_period = models.DateField(help_text="Last day of period t + h (the period predicted).")
    last_value = models.FloatField(help_text="Period mean at t.")
    rf_level = models.CharField(max_length=8, choices=RiskLevel.choices)
    dt_level = models.CharField(max_length=8, choices=RiskLevel.choices)
    lr_level = models.CharField(max_length=8, choices=RiskLevel.choices)
    probabilities = models.JSONField(default=dict, help_text="{classifier: [p_low, p_medium, p_high]}")
    forecast_value = models.FloatField(null=True, blank=True, help_text="LSTM forecast at t + h.")
    persistence_value = models.FloatField(help_text="Baseline: value at t carried forward.")
    seasonal_value = models.FloatField(null=True, blank=True, help_text="Baseline: same period one season earlier.")
    is_current = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["station__sort_order", "parameter__sort_order"]

    def __str__(self):
        return f"{self.station.code} {self.parameter.key} → {self.target_period}"

    def level_for(self, clf):
        return getattr(self, f"{clf}_level")

    @property
    def predicted_level(self):
        """Risk level from the run's active classifier."""
        return self.level_for(self.run.active_classifier or "rf")

    @property
    def forecast_level(self):
        return self.parameter.risk_level(self.forecast_value)

    @property
    def high_probability(self):
        p = self.probabilities.get(self.run.active_classifier or "rf")
        return p[2] if p else None
