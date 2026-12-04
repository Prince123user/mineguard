from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Configuration(models.Model):
    """Settings an administrator can change in the app. There is one row."""

    company = models.CharField("company", max_length=160, default="CTP Construction and Mining Corporation")
    site_name = models.CharField("project / site", max_length=160, default="Adlay Mining Project (AMP)")
    location = models.CharField(max_length=200, default="Barangay Adlay, Carrascal, Surigao del Sur")
    test_copy = models.BooleanField(
        "test-copy mode",
        default=False,
        help_text="Shows “Not an official compliance notice” on every screen, alert, email and report. "
        "Keep on while the system is being evaluated.",
    )
    alert_lookback_days = models.PositiveSmallIntegerField(
        "exceedance alert window (days)",
        default=90,
        validators=[MinValueValidator(1), MaxValueValidator(3650)],
        help_text="Exceedance alerts are raised only for readings sampled within this many days. "
        "Older exceedances still appear in reports.",
    )
    alert_reminder_hours = models.PositiveSmallIntegerField(
        "reminder after (hours)",
        default=24,
        validators=[MinValueValidator(1), MaxValueValidator(720)],
        help_text="A reminder email is sent for alerts nobody has opened within this time.",
    )
    retrain_min_new_records = models.PositiveIntegerField(
        "suggest retraining after (new records)",
        default=200,
        validators=[MinValueValidator(1)],
    )
    login_max_attempts = models.PositiveSmallIntegerField(
        "failed sign-ins before lockout", default=5, validators=[MinValueValidator(3), MaxValueValidator(20)]
    )
    login_lockout_minutes = models.PositiveSmallIntegerField(
        "lockout length (minutes)", default=15, validators=[MinValueValidator(1), MaxValueValidator(1440)]
    )
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        verbose_name = "system configuration"

    def __str__(self):
        return "System configuration"

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
