from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth import views as auth_views
from django.contrib.auth.forms import PasswordChangeForm
from django.http import HttpResponseServerError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from audit.models import AuditLog
from system.conf import amp
from system.models import Configuration

from . import lockout
from .forms import ProfileForm, SetupForm, UserForm
from .models import Role, User
from .permissions import require


class LoginView(auth_views.LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        email = request.POST.get("username", "")
        if lockout.is_locked(email):
            AuditLog.record(request, "auth.login_blocked", details={"email": email[:254]})
            form = self.get_form()
            form.errors.clear()
            return self.render_to_response(
                self.get_context_data(form=form, locked=True, minutes=amp()["LOGIN_LOCKOUT_MINUTES"])
            )
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        lockout.clear(form.get_user().email)
        return super().form_valid(form)

    def form_invalid(self, form):
        lockout.record_failure(self.request.POST.get("username", ""))
        return super().form_invalid(form)


def setup(request):
    """First-run: create the first administrator. Closed once any account exists."""
    if User.objects.exists():
        return redirect("login")
    form = SetupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.role, user.is_staff, user.is_superuser = Role.ADMIN, True, True
        user.set_password(form.cleaned_data["password"])
        user.save()
        Configuration.load()
        login(request, user)
        AuditLog.record(request, "user.created", user, details={"first_run_setup": True, "role": "admin"})
        messages.success(request, "Administrator account created. Follow the setup checklist to get started.")
        return redirect("dashboard")
    return render(request, "accounts/setup.html", {"form": form})


def account(request):
    """The signed-in user's own profile and password."""
    profile = ProfileForm(request.POST if "save_profile" in request.POST else None, instance=request.user)
    pw = PasswordChangeForm(request.user, request.POST if "change_password" in request.POST else None)
    for f in pw.fields.values():
        f.widget.attrs["class"] = "form-control"
    if request.method == "POST":
        if "save_profile" in request.POST and profile.is_valid():
            profile.save()
            AuditLog.record(request, "user.profile_updated", request.user)
            messages.success(request, "Profile saved.")
            return redirect("account")
        if "change_password" in request.POST and pw.is_valid():
            pw.save()
            update_session_auth_hash(request, pw.user)
            AuditLog.record(request, "user.password_changed", request.user)
            messages.success(request, "Password changed.")
            return redirect("account")
    return render(request, "accounts/account.html", {"profile": profile, "pw": pw})


def forbidden(request, exception=None):
    return render(request, "403.html", status=403)


def not_found(request, exception=None):
    return render(request, "404.html", status=404)


def server_error(request):
    # Rendered without context processors: the database may be the problem.
    from django.template import loader

    return HttpResponseServerError(loader.get_template("500.html").render())


AUDITED_FIELDS = ["email", "first_name", "last_name", "position", "role", "receives_alert_email", "is_active"]


def _snapshot(user):
    return {f: getattr(user, f) for f in AUDITED_FIELDS}


@require("manage_users")
def user_list(request):
    users = User.objects.all()
    counts = {r.value: users.filter(role=r.value, is_active=True).count() for r in Role}
    return render(request, "accounts/user_list.html", {"users": users, "role_counts": counts, "roles": Role})


@require("manage_users")
def user_edit(request, pk=None):
    user = get_object_or_404(User, pk=pk) if pk else None
    before = _snapshot(user) if user else None
    form = UserForm(request.POST or None, instance=user)
    if user and user == request.user:
        # An administrator cannot lock themselves out.
        form.fields["role"].disabled = True
        form.fields["is_active"].disabled = True
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        after = _snapshot(saved)
        changes = {k: [before[k], after[k]] for k in AUDITED_FIELDS if before and before[k] != after[k]}
        if form.cleaned_data.get("password") and before:
            changes["password"] = ["(hidden)", "reset"]
        AuditLog.record(
            request,
            "user.created" if not before else "user.updated",
            saved,
            details={"changes": changes} if before else after,
        )
        messages.success(request, f"Saved account for {saved}.")
        return redirect("users")
    return render(request, "accounts/user_form.html", {"form": form, "edited": user})


@require("manage_users")
@require_POST
def user_toggle_active(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user == request.user:
        messages.error(request, "You cannot deactivate your own account.")
        return redirect("users")
    user.is_active = not user.is_active
    user.save(update_fields=["is_active"])
    AuditLog.record(request, "user.activated" if user.is_active else "user.deactivated", user)
    messages.success(request, f"{user} is now {'active' if user.is_active else 'deactivated'}.")
    return redirect("users")
