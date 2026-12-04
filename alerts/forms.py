from django import forms

from accounts.formstyle import Styled


class AcknowledgeForm(Styled, forms.Form):
    action_taken = forms.CharField(
        label="Action taken",
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="What was done or will be done, e.g. resampled, checked settling pond, informed MMT.",
        min_length=5,
    )
    notes = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False)
