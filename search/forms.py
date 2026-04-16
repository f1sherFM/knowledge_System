from django import forms


class SearchForm(forms.Form):
    query = forms.CharField(
        required=False,
        label="Search",
        max_length=200,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Search titles, content, or tags",
                "hx-trigger": "input changed delay:300ms, search",
            }
        ),
    )
