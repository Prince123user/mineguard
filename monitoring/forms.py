from django import forms

from accounts.formstyle import Styled

from .models import Parameter, Station


class UploadForm(Styled, forms.Form):
    file = forms.FileField(label="CSV file", help_text="Comma-separated, UTF-8. Maximum 10 MB.")
    data_source = forms.CharField(
        label="Source of data", max_length=120, required=False,
        widget=forms.TextInput(attrs={"placeholder": "e.g. In-house monitoring, accredited laboratory"}),
    )  # fmt: skip
    period_start = forms.DateField(label="Monitoring period from", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    period_end = forms.DateField(label="to", required=False, widget=forms.DateInput(attrs={"type": "date"}))

    def clean_file(self):
        f = self.cleaned_data["file"]
        if not f.name.lower().endswith((".csv", ".txt")):
            raise forms.ValidationError("Upload a .csv file. Save Excel sheets as CSV (UTF-8) first.")
        return f

    def clean(self):
        c = super().clean()
        if c.get("period_start") and c.get("period_end") and c["period_start"] > c["period_end"]:
            raise forms.ValidationError("The monitoring period ends before it starts.")
        return c


class ManualEntryForm(Styled, forms.Form):
    station = forms.ModelChoiceField(queryset=Station.objects.filter(is_active=True))
    sampled_on = forms.DateField(label="Sampling date", widget=forms.DateInput(attrs={"type": "date"}))
    data_source = forms.CharField(label="Source of data", max_length=120, required=False)

    def __init__(self, *args, station=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.param_fields = []
        if station:
            for p in station.parameters.all():
                name = f"p_{p.key}"
                self.fields[name] = forms.CharField(
                    label=p.name, required=False, help_text=p.unit,
                    widget=forms.TextInput(attrs={"inputmode": "decimal", "placeholder": p.unit}),
                )  # fmt: skip
                self.param_fields.append((name, p))

    def values(self):
        return {p.key: self.cleaned_data.get(name, "") for name, p in self.param_fields}


class ThresholdForm(Styled, forms.ModelForm):
    class Meta:
        model = Parameter
        fields = [
            "lower_limit", "warn_lower", "warn_upper", "upper_limit", "limit_basis", "averaging",
            "valid_min", "valid_max", "unit_aliases", "verified", "notes",
        ]  # fmt: skip
        widgets = {"notes": forms.Textarea(attrs={"rows": 2})}

    def clean(self):
        c = super().clean()
        lo, wl, wu, hi = (c.get(k) for k in ("lower_limit", "warn_lower", "warn_upper", "upper_limit"))
        if lo is not None and hi is not None and lo >= hi:
            raise forms.ValidationError("The lower limit must be below the upper limit.")
        if wl is not None and (lo is None or wl < lo):
            self.add_error("warn_lower", "The lower medium-risk cutoff must be at or above the lower limit.")
        if wu is not None and (hi is None or wu > hi):
            self.add_error("warn_upper", "The upper medium-risk cutoff must be at or below the upper limit.")
        if c.get("valid_min") is not None and c.get("valid_max") is not None and c["valid_min"] >= c["valid_max"]:
            self.add_error("valid_max", "Must be above the plausible minimum.")
        return c


class StationForm(Styled, forms.ModelForm):
    class Meta:
        model = Station
        fields = ["code", "name", "medium", "description", "parameters", "is_active", "sort_order"]
        labels = {"is_active": "Active (accepts uploads, shown on the dashboard)", "sort_order": "Display order"}
        widgets = {"parameters": forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["parameters"].widget.attrs.pop("class", None)
        self.fields["parameters"].help_text = "Parameters measured at this station. Uploads for others are rejected."

    def clean_code(self):
        return self.cleaned_data["code"].strip().upper()


class ParameterForm(Styled, forms.ModelForm):
    class Meta:
        model = Parameter
        fields = [
            "key", "name", "unit", "medium", "lower_limit", "warn_lower", "warn_upper", "upper_limit",
            "limit_basis", "averaging", "valid_min", "valid_max", "decimals", "unit_aliases", "notes",
        ]  # fmt: skip
        widgets = {"notes": forms.Textarea(attrs={"rows": 2})}

    clean = ThresholdForm.clean
