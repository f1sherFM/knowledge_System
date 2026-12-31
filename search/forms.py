from django import forms
from django.utils.translation import gettext_lazy as _


class SearchForm(forms.Form):
    query = forms.CharField(
        required=False,
        label=_("Search"),
        max_length=200,
        widget=forms.TextInput(
            attrs={
                "placeholder": _("Search titles, content, or tags"),
            }
        ),
    )
