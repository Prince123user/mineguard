from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from .models import AuditLog, _client_ip


@receiver(user_logged_in)
def on_login(sender, request, user, **kwargs):
    AuditLog.record(request, "auth.login", user=user)


@receiver(user_logged_out)
def on_logout(sender, request, user, **kwargs):
    if user is not None:
        AuditLog.record(request, "auth.logout", user=user)


@receiver(user_login_failed)
def on_login_failed(sender, credentials, request=None, **kwargs):
    AuditLog.objects.create(
        user_label=str(credentials.get("username", ""))[:254],
        action="auth.login_failed",
        ip_address=_client_ip(request),
    )
