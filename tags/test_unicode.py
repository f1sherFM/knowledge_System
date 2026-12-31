from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from notes.models import Note
from notes.services import create_note, update_note
from .models import Tag


class UnicodeTagTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user("writer"))

    def test_create_reopen_filter_and_search_unicode_labels(self):
        payload = {"title": "Notes", "content": "text", "note_type": "standard",
                   "tags_input": "проект, важное, english, ПРОЕКТ"}
        self.assertEqual(self.client.post(reverse("notes:create"), payload).status_code, 302)
        note = Note.objects.get()
        edit = reverse("notes:edit", args=[note.slug])
        self.assertEqual(set(self.client.get(edit).context["form"].initial["tags_input"].split(", ")),
                         {"проект", "важное", "english"})
        for tag in note.tags.all():
            self.assertContains(self.client.get(reverse("tags:detail", args=[tag.slug])), note.title)
            self.assertContains(self.client.get(reverse("search:results"), {"query": tag.name.upper()}), note.title)
        legacy = Tag.objects.create(name="Café", slug="cafe")
        create_note(title="More", content="", tags_input="CAFÉ")
        self.assertEqual(legacy.notes.get().title, "More")

    def test_invalid_token_does_not_replace_or_partially_update(self):
        note = create_note(title="Keep", content="Original", tags_input="ж" * 80)
        edit = reverse("notes:edit", args=[note.slug])
        token = self.client.get(edit).context["form"].initial["edit_token"]
        for invalid in ["я" * 81, "!!!"]:
            response = self.client.post(edit, {"title": "Unsaved", "note_type": "standard",
                "content": "Draft", "edit_token": token, "tags_input": f"valid, {invalid}"})
            self.assertIn("tags_input", response.context["form"].errors)
            self.assertContains(response, "Draft")
        note.refresh_from_db()
        self.assertEqual(note.title, "Keep")
        self.assertEqual(note.tags.get().name, "ж" * 80)
        with self.assertRaises(ValidationError):
            update_note(note=note, title="Bad", content="", note_type="standard",
                        is_pinned=False, tags_input="z" * 81)
        self.assertFalse(Tag.objects.filter(name="valid").exists())
