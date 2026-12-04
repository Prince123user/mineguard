from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models


class AuditLog(models.Model):
    """Append-only record of who did what, and when.

    Every upload, alert, acknowledgment, threshold change, account change,
    model retraining and report export is written here.
    """

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    user_label = models.CharField(max_length=254, blank=True, help_text="Kept even if the account is later removed.")
    action = models.CharField(max_length=64, db_index=True)
    object_type = models.CharField(max_length=64, blank=True)
    object_id = models.CharField(max_length=64, blank=True)
    object_label = models.CharField(max_length=255, blank=True)
    details = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.user_label} {self.action}"

    @classmethod
    def record(cls, request, action, obj=None, details=None, user=None):
        """Write one entry. `request` may be None for system jobs."""
        if user is None and request is not None and request.user.is_authenticated:
            user = request.user
        return cls.objects.create(
            user=user,
            user_label=(user.email if user else "system"),
            action=action,
            object_type=obj._meta.verbose_name if obj is not None else "",
            object_id=str(obj.pk) if obj is not None else "",
            object_label=str(obj)[:255] if obj is not None else "",
            details=details or {},
            ip_address=_client_ip(request),
        )

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("Audit log entries cannot be changed.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Audit log entries cannot be deleted.")


def _client_ip(request):
    if request is None:
        return None
    return request.META.get("REMOTE_ADDR") or None
