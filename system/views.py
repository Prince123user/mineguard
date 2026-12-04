from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect, render

from accounts.permissions import require
from audit.models import AuditLog

from .forms import ConfigurationForm
from .models import Configuration


@require("manage_settings")
def system_settings(request):
    cfg = Configuration.load()
    fields = ConfigurationForm.Meta.model._meta.get_fields()
    names = [f.name for f in fields if f.concrete and f.name not in ("id", "updated_at", "updated_by")]
    before = {n: getattr(cfg, n) for n in names}
    form = ConfigurationForm(request.POST or None, instance=cfg)
    if request.method == "POST" and form.is_valid():
        cfg = form.save(commit=False)
        cfg.updated_by = request.user
        cfg.save()
        changes = {n: [before[n], getattr(cfg, n)] for n in names if before[n] != getattr(cfg, n)}
        AuditLog.record(request, "system.settings_updated", cfg, details={"changes": changes})
        messages.success(request, "System settings saved.")
        return redirect("system_settings")
    deploy = {
        "Monitoring period": {"D": "Daily", "W": "Weekly", "M": "Monthly", "Q": "Quarterly"}[settings.AMP["PERIOD"]],
        "Forecast horizon (h)": f"{settings.AMP['HORIZON']} period(s)",
        "LSTM window": f"{settings.AMP['LOOKBACK']} periods",
        "Email delivery": "SMTP" if "smtp" in settings.EMAIL_BACKEND else "Saved to var/sent_emails (SMTP not set)",
        "Database": settings.DATABASES["default"]["NAME"],
    }
    return render(request, "system/settings.html", {"form": form, "cfg": cfg, "deploy": deploy})
