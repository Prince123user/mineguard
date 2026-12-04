from django.conf import settings
from django.shortcuts import redirect
from django.urls import reverse

PUBLIC_PREFIXES = ("/login/", "/setup/", "/static/", "/django-admin/")


class FirstRunMiddleware:
    """Until an account exists, every page leads to the first-run setup."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.has_users = False

    def __call__(self, request):
        if not self.has_users:
            from .models import User

            self.has_users = User.objects.exists()
            if not self.has_users and not request.path.startswith(("/setup/", "/static/")):
                return redirect("setup")
        return self.get_response(request)


class LoginRequiredMiddleware:
    """Every page except sign-in and first-run setup needs an active, signed-in user."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.user.is_authenticated and not request.path.startswith(PUBLIC_PREFIXES):
            return redirect(f"{reverse(settings.LOGIN_URL)}?next={request.path}")
        return self.get_response(request)
