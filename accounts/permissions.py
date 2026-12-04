"""Role-based access, as set out in the system concept (Users and access)."""
from functools import wraps

from django.core.exceptions import PermissionDenied

from .models import Role

# permission -> roles allowed
PERMISSIONS = {
    "view_dashboard": {Role.ADMIN, Role.OFFICER, Role.VIEWER},
    "view_predictions": {Role.ADMIN, Role.OFFICER, Role.VIEWER},
    "export_reports": {Role.ADMIN, Role.OFFICER, Role.VIEWER},
    "upload_data": {Role.ADMIN, Role.OFFICER},
    "view_alerts": {Role.ADMIN, Role.OFFICER},
    "acknowledge_alerts": {Role.ADMIN, Role.OFFICER},
    "manage_thresholds": {Role.ADMIN},
    "manage_users": {Role.ADMIN},
    "view_audit_log": {Role.ADMIN},
    "manage_models": {Role.ADMIN},
    "manage_stations": {Role.ADMIN},
    "manage_settings": {Role.ADMIN},
}


def role_can(role, permission):
    return role in PERMISSIONS[permission]


def require(permission):
    """View decorator: 403 unless the signed-in user's role allows `permission`."""

    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated or not request.user.can(permission):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return wrapped

    return decorator
