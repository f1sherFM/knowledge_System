from django import forms

from .models import Note


class NoteForm(forms.Form):
    title = forms.CharField(max_length=255)
    content = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 14}))
    note_type = forms.ChoiceField(choices=Note.NoteType.choices)
    is_pinned = forms.BooleanField(required=False)
