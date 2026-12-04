from django import forms

from accounts.formstyle import Styled

from .models import Configuration


class ConfigurationForm(Styled, forms.ModelForm):
    class Meta:
        model = Configuration
        exclude = ["updated_at", "updated_by"]
