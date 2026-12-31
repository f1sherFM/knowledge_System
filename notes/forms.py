from django import forms

from tags.services import normalize_tag_names

from .models import Note


class NoteForm(forms.Form):
    title = forms.CharField(max_length=255)
    content = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 14}))
    note_type = forms.ChoiceField(choices=Note.NoteType.choices)
    tags_input = forms.CharField(
        required=False,
        help_text="Comma-separated tags, for example: django, pkm, architecture",
    )
    is_pinned = forms.BooleanField(required=False)


    def clean_tags_input(self):
        value = self.cleaned_data["tags_input"]
        normalize_tag_names(raw_tags=value)
        return value


class NoteEditForm(NoteForm):
    edit_token = forms.CharField(
        label="Edit version",
        widget=forms.HiddenInput,
        max_length=2048,
        error_messages={
            "required": "This edit has no saved version. Copy your draft and reopen the note.",
        },
    )
