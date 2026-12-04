from django.conf import settings
from django.db import models


class Medium(models.TextChoices):
    WATER = "water", "Water"
    AIR = "air", "Air"
    NOISE = "noise", "Noise"
    WEATHER = "weather", "Rainfall / weather"
    OPERATIONAL = "operational", "Operational"


class RiskLevel(models.TextChoices):
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"


RISK_ORDER = {RiskLevel.LOW: 0, RiskLevel.MEDIUM: 1, RiskLevel.HIGH: 2}
RISK_FROM_INT = {v: k for k, v in RISK_ORDER.items()}


class Station(models.Model):
    code = models.CharField(max_length=20, unique=True, help_text="Code used in uploaded CSV files, e.g. SW-1.")
    name = models.CharField(max_length=120)
    medium = models.CharField(max_length=16, choices=Medium.choices)
    description = models.CharField(max_length=255, blank=True)
    parameters = models.ManyToManyField("Parameter", related_name="stations", blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "code"]

    def __str__(self):
        return f"{self.code} · {self.name}"


class Parameter(models.Model):
    """A monitored parameter and its regulatory limits.

    Limits come from DENR DAO 2016-08 and the AMP ECC. A parameter with no
    limit (rainfall, operational data) is used only as a model input.
    The warn_* values are the expert-validated medium-risk cutoffs.
    """

    key = models.SlugField(max_length=40, unique=True, help_text="Column name used in CSV files, e.g. tss.")
    name = models.CharField(max_length=120)
    unit = models.CharField(max_length=32)
    unit_aliases = models.CharField(
        max_length=255, blank=True, help_text="Other spellings of the unit accepted in uploads, comma-separated."
    )
    medium = models.CharField(max_length=16, choices=Medium.choices)
    lower_limit = models.FloatField(null=True, blank=True, help_text="Value below this is outside the limit.")
    upper_limit = models.FloatField(null=True, blank=True, help_text="Value above this is outside the limit.")
    warn_lower = models.FloatField(
        "medium-risk cutoff (lower)", null=True, blank=True, help_text="Below this, but within the limit, is medium risk."
    )
    warn_upper = models.FloatField(
        "medium-risk cutoff (upper)", null=True, blank=True, help_text="Above this, but within the limit, is medium risk."
    )
    limit_basis = models.CharField(
        max_length=160, blank=True, help_text="Source of the limit, e.g. DAO 2016-08 Class C, or ECC condition no."
    )
    averaging = models.CharField(max_length=40, blank=True, help_text="Averaging time or sample type, e.g. 24-h.")
    verified = models.BooleanField(
        default=False, help_text="Tick only after the limit and cutoff were checked against DAO 2016-08 / the ECC."
    )
    valid_min = models.FloatField(help_text="Lowest physically plausible value; lower uploads are rejected.")
    valid_max = models.FloatField(help_text="Highest physically plausible value; higher uploads are rejected.")
    decimals = models.PositiveSmallIntegerField(default=2)
    sort_order = models.PositiveSmallIntegerField(default=0)
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["sort_order", "key"]

    def __str__(self):
        return f"{self.name} ({self.unit})"

    # ----------------------------------------------------------------------
    @property
    def is_regulated(self):
        return self.lower_limit is not None or self.upper_limit is not None

    def limit_text(self):
        if self.lower_limit is not None and self.upper_limit is not None:
            return f"{self.fmt(self.lower_limit)}–{self.fmt(self.upper_limit)} {self.unit}"
        if self.upper_limit is not None:
            return f"≤ {self.fmt(self.upper_limit)} {self.unit}"
        if self.lower_limit is not None:
            return f"≥ {self.fmt(self.lower_limit)} {self.unit}"
        return "No limit (model input)"

    def fmt(self, value):
        if value is None:
            return "—"
        return f"{value:,.{self.decimals}f}"

    def risk_level(self, value):
        """Risk level of a single value, using the label rule from the concept."""
        if value is None or not self.is_regulated:
            return None
        if (self.lower_limit is not None and value < self.lower_limit) or (
            self.upper_limit is not None and value > self.upper_limit
        ):
            return RiskLevel.HIGH
        if (self.warn_lower is not None and value < self.warn_lower) or (
            self.warn_upper is not None and value > self.warn_upper
        ):
            return RiskLevel.MEDIUM
        return RiskLevel.LOW

    def margin(self, value):
        """Signed distance to the nearest limit, scaled so parameters are comparable.

        Positive = inside the limit, negative = outside. Used as a model feature.
        """
        if value is None or not self.is_regulated:
            return None
        lo, hi = self.lower_limit, self.upper_limit
        scale = (hi - lo) if (lo is not None and hi is not None) else abs(hi if hi is not None else lo) or 1.0
        parts = []
        if lo is not None:
            parts.append((value - lo) / scale)
        if hi is not None:
            parts.append((hi - value) / scale)
        return min(parts)

    def accepts_unit(self, unit):
        wanted = {normalize_unit(self.unit)} | {normalize_unit(u) for u in self.unit_aliases.split(",") if u.strip()}
        return normalize_unit(unit) in wanted


def normalize_unit(unit):
    u = (unit or "").strip().lower().replace(" ", "")
    for a, b in (("µ", "u"), ("μ", "u"), ("³", "3"), ("²", "2"), ("(a)", "a"), ("per", "/")):
        u = u.replace(a, b)
    return u


class UploadBatch(models.Model):
    class Source(models.TextChoices):
        CSV = "csv", "CSV file"
        MANUAL = "manual", "Manual entry"

    class Status(models.TextChoices):
        VALIDATED = "validated", "Validated, not yet stored"
        STORED = "stored", "Stored"
        DISCARDED = "discarded", "Discarded"

    created_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="uploads")
    source = models.CharField(max_length=10, choices=Source.choices)
    file_name = models.CharField(max_length=255, blank=True)
    data_source = models.CharField(
        "source of data", max_length=120, blank=True, help_text="e.g. In-house monitoring, accredited laboratory"
    )
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.VALIDATED)
    total_rows = models.PositiveIntegerField(default=0)
    valid_rows = models.PositiveIntegerField(default=0)
    missing_rows = models.PositiveIntegerField(default=0)
    rejected_rows = models.PositiveIntegerField(default=0)
    rows = models.JSONField(
        default=list, help_text="Row-by-row result for display: every problem row (capped) and a sample of valid rows."
    )
    stored_file = models.CharField(max_length=255, blank=True, help_text="Uploaded CSV kept under var/uploads.")
    file_warnings = models.JSONField(default=list)
    stored_at = models.DateTimeField(null=True, blank=True)
    stored_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "upload"

    def __str__(self):
        return f"Upload #{self.pk} ({self.file_name or self.get_source_display()})"


class Reading(models.Model):
    station = models.ForeignKey(Station, on_delete=models.PROTECT, related_name="readings")
    parameter = models.ForeignKey(Parameter, on_delete=models.PROTECT, related_name="readings")
    sampled_on = models.DateField(db_index=True)
    value = models.FloatField()
    note = models.CharField(max_length=160, blank=True)
    batch = models.ForeignKey(UploadBatch, null=True, blank=True, on_delete=models.SET_NULL, related_name="readings")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-sampled_on"]
        constraints = [
            models.UniqueConstraint(fields=["station", "parameter", "sampled_on"], name="one_reading_per_day")
        ]
        indexes = [models.Index(fields=["station", "parameter", "sampled_on"])]

    def __str__(self):
        return f"{self.station.code} {self.parameter.key} {self.sampled_on}: {self.value}"

    @property
    def risk_level(self):
        return self.parameter.risk_level(self.value)
