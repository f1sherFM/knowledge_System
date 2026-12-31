from django import forms
from django.utils.translation import gettext_lazy as _

from tags.services import normalize_tag_names

from .models import Note


class NoteForm(forms.Form):
    title = forms.CharField(label=_("Title"), max_length=255, widget=forms.TextInput(attrs={"placeholder": _("Give this thought a title")}))
    content = forms.CharField(label=_("Content"), required=False, widget=forms.Textarea(attrs={"rows": 16, "placeholder": _("Start writing…")}))
    note_type = forms.ChoiceField(label=_("Note type"), choices=[(Note.NoteType.STANDARD, _("Standard")), (Note.NoteType.HUB, _("Hub"))], help_text=_("Standard for a thought; Hub for a collection of related ideas."))
    tags_input = forms.CharField(
        label=_("Tags input"),
        required=False,
        help_text=_("Comma-separated tags, for example: django, pkm, architecture"),
    )
    is_pinned = forms.BooleanField(label=_("Pin to working set"), required=False)


    def clean_tags_input(self):
        value = self.cleaned_data["tags_input"]
        normalize_tag_names(raw_tags=value)
        return value


class NoteEditForm(NoteForm):
    edit_token = forms.CharField(
        label=_("Edit version"),
        widget=forms.HiddenInput,
        max_length=2048,
        error_messages={
            "required": _("This edit has no saved version. Copy your draft and reopen the note."),
        },
    )
