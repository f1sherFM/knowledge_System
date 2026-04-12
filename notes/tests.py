from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Note
from .selectors import get_hub_notes, get_note_by_slug, get_pinned_notes, get_recent_notes
from .services import create_note, pin_note, unpin_note, update_note


class NoteServiceTests(TestCase):
    def test_create_note_generates_slug_and_persists_fields(self):
        note = create_note(
            title="Django ORM Basics",
            content="Foundational ORM notes.",
            note_type=Note.NoteType.STANDARD,
            is_pinned=False,
        )

        self.assertEqual(note.slug, "django-orm-basics")
        self.assertEqual(note.note_type, Note.NoteType.STANDARD)
        self.assertFalse(note.is_pinned)

    def test_create_note_with_duplicate_title_generates_unique_slug(self):
        first = create_note(title="Knowledge Graph", content="", note_type=Note.NoteType.STANDARD)
        second = create_note(title="Knowledge Graph", content="", note_type=Note.NoteType.STANDARD)

        self.assertEqual(first.slug, "knowledge-graph")
        self.assertEqual(second.slug, "knowledge-graph-2")

    def test_update_note_changes_content_but_keeps_slug_immutable(self):
        note = create_note(title="Inbox Note", content="v1", note_type=Note.NoteType.STANDARD)
        original_slug = note.slug

        updated = update_note(
            note=note,
            title="Processed Note",
            content="v2",
            note_type=Note.NoteType.HUB,
            is_pinned=True,
        )

        self.assertEqual(updated.slug, original_slug)
        self.assertEqual(updated.title, "Processed Note")
        self.assertEqual(updated.content, "v2")
        self.assertEqual(updated.note_type, Note.NoteType.HUB)
        self.assertTrue(updated.is_pinned)

    def test_slug_cannot_be_changed_after_creation(self):
        note = create_note(title="Stable Slug", content="", note_type=Note.NoteType.STANDARD)

        note.slug = "manually-changed"

        with self.assertRaises(ValidationError):
            note.save()

    def test_pin_and_unpin_note_toggle_flag(self):
        note = create_note(title="Pin Me", content="", note_type=Note.NoteType.STANDARD)

        pin_note(note=note)
        note.refresh_from_db()
        self.assertTrue(note.is_pinned)

        unpin_note(note=note)
        note.refresh_from_db()
        self.assertFalse(note.is_pinned)


class NoteSelectorTests(TestCase):
    def test_selectors_return_expected_note_sets(self):
        standard = create_note(title="Alpha", content="", note_type=Note.NoteType.STANDARD)
        hub = create_note(
            title="Hub Note",
            content="overview",
            note_type=Note.NoteType.HUB,
            is_pinned=True,
        )

        recent_notes = list(get_recent_notes())
        hub_notes = list(get_hub_notes())
        pinned_notes = list(get_pinned_notes())

        self.assertIn(standard, recent_notes)
        self.assertIn(hub, recent_notes)
        self.assertEqual(hub_notes, [hub])
        self.assertEqual(pinned_notes, [hub])
        self.assertEqual(get_note_by_slug(slug=hub.slug), hub)


class NoteViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="writer", password="secret12345")
        self.client.force_login(self.user)

    def test_authenticated_user_can_create_and_list_notes(self):
        response = self.client.post(
            reverse("notes:create"),
            {
                "title": "Phase Three Note",
                "content": "Core note workflow.",
                "note_type": Note.NoteType.HUB,
                "is_pinned": "on",
            },
        )

        note = Note.objects.get(title="Phase Three Note")
        self.assertRedirects(response, reverse("notes:detail", kwargs={"slug": note.slug}))

        list_response = self.client.get(reverse("notes:list"))
        self.assertContains(list_response, "Phase Three Note")
        self.assertContains(list_response, "Pinned")

    def test_authenticated_user_can_edit_note_without_changing_slug(self):
        note = create_note(title="Original Title", content="draft", note_type=Note.NoteType.STANDARD)
        original_slug = note.slug

        response = self.client.post(
            reverse("notes:edit", kwargs={"slug": note.slug}),
            {
                "title": "Updated Title",
                "content": "revised",
                "note_type": Note.NoteType.HUB,
                "is_pinned": "",
            },
        )

        self.assertRedirects(response, reverse("notes:detail", kwargs={"slug": original_slug}))
        note.refresh_from_db()
        self.assertEqual(note.slug, original_slug)
        self.assertEqual(note.title, "Updated Title")
        self.assertEqual(note.content, "revised")
        self.assertEqual(note.note_type, Note.NoteType.HUB)
