from django import forms
from django.contrib.auth import password_validation

from .formstyle import Styled
from .models import Role, User


class UserForm(Styled, forms.ModelForm):
    password = forms.CharField(
        label="Temporary password",
        widget=forms.PasswordInput(render_value=False),
        required=False,
        help_text="Required for new accounts. Leave blank to keep the current password.",
    )

    class Meta:
        model = User
        fields = ["email", "first_name", "last_name", "position", "role", "receives_alert_email", "is_active"]
        labels = {"is_active": "Active (can sign in)", "receives_alert_email": "Receives alert emails"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["role"].choices = Role.choices
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True

    def clean_password(self):
        pw = self.cleaned_data.get("password")
        if not self.instance.pk and not pw:
            raise forms.ValidationError("Set a temporary password for the new account.")
        if pw:
            password_validation.validate_password(pw, self.instance)
        return pw

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data.get("password"):
            user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class SetupForm(Styled, forms.ModelForm):
    """Creates the first administrator on a new installation."""

    password = forms.CharField(widget=forms.PasswordInput, help_text="At least 10 characters, not a common password.")
    confirm = forms.CharField(label="Confirm password", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "position"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in ("first_name", "last_name"):
            self.fields[f].required = True

    def clean(self):
        c = super().clean()
        if c.get("password") and c.get("password") != c.get("confirm"):
            self.add_error("confirm", "The passwords do not match.")
        elif c.get("password"):
            password_validation.validate_password(c["password"], User(email=c.get("email", "")))
        return c


class ProfileForm(Styled, forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "position", "receives_alert_email"]
        labels = {"receives_alert_email": "Email me new alerts and reminders"}
