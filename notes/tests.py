from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Note
from .selectors import (
    get_hub_notes,
    get_note_by_slug,
    get_pinned_notes,
    get_recent_notes,
    get_recently_updated_notes,
)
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
            tags_input="",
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

    def test_create_note_syncs_tags_and_existing_wikilinks(self):
        target = create_note(title="Django ORM", content="", note_type=Note.NoteType.STANDARD)
        note = create_note(
            title="Workflow Note",
            content="Reference [[Django ORM]].",
            note_type=Note.NoteType.STANDARD,
            tags_input="django, architecture",
            is_pinned=True,
        )

        self.assertEqual(list(note.tags.values_list("name", flat=True)), ["architecture", "django"])
        self.assertEqual(list(note.outgoing_note_links.values_list("to_note", flat=True)), [target.pk])
        self.assertTrue(note.is_pinned)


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

    def test_recent_and_recently_updated_selectors_have_distinct_ordering(self):
        first = create_note(title="First Note", content="initial", note_type=Note.NoteType.STANDARD)
        second = create_note(title="Second Note", content="newer capture", note_type=Note.NoteType.STANDARD)

        update_note(
            note=first,
            title="First Note",
            content="now most recently updated",
            note_type=Note.NoteType.STANDARD,
            tags_input="",
            is_pinned=False,
        )

        self.assertEqual(list(get_recent_notes()[:2]), [second, first])
        self.assertEqual(list(get_recently_updated_notes()[:2]), [first, second])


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

    def test_htmx_create_returns_redirect_header(self):
        response = self.client.post(
            reverse("notes:create"),
            {
                "title": "HTMX Note",
                "content": "Saved inline.",
                "note_type": Note.NoteType.STANDARD,
                "tags_input": "",
                "is_pinned": "",
            },
            HTTP_HX_REQUEST="true",
        )

        note = Note.objects.get(title="HTMX Note")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.headers["HX-Redirect"], reverse("notes:detail", kwargs={"slug": note.slug}))

    def test_htmx_invalid_create_returns_form_partial(self):
        response = self.client.post(
            reverse("notes:create"),
            {
                "title": "",
                "content": "Missing title.",
                "note_type": Note.NoteType.STANDARD,
                "tags_input": "",
                "is_pinned": "",
            },
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 422)
        self.assertContains(response, "id=\"note-form-card\"", html=False, status_code=422)
        self.assertContains(response, "This field is required.", status_code=422)

    def test_htmx_update_returns_redirect_header(self):
        note = create_note(title="Editable Note", content="draft", note_type=Note.NoteType.STANDARD)

        response = self.client.post(
            reverse("notes:edit", kwargs={"slug": note.slug}),
            {
                "title": "Editable Note",
                "content": "saved with htmx",
                "note_type": Note.NoteType.HUB,
                "tags_input": "pkm",
                "is_pinned": "on",
            },
            HTTP_HX_REQUEST="true",
        )

        note.refresh_from_db()
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.headers["HX-Redirect"], reverse("notes:detail", kwargs={"slug": note.slug}))
        self.assertEqual(note.content, "saved with htmx")
        self.assertEqual(note.note_type, Note.NoteType.HUB)
        self.assertTrue(note.is_pinned)

    def test_note_detail_shows_outgoing_links_and_backlinks(self):
        create_note(title="Target Note", content="", note_type=Note.NoteType.STANDARD)
        source = create_note(
            title="Source Note",
            content="See [[Target Note]].",
            note_type=Note.NoteType.STANDARD,
        )
        create_note(
            title="Backlinking Note",
            content="Reference [[Source Note]].",
            note_type=Note.NoteType.STANDARD,
        )

        response = self.client.get(reverse("notes:detail", kwargs={"slug": source.slug}))

        self.assertContains(response, "Links From This Note")
        self.assertContains(response, "Target Note")
        self.assertContains(response, "Backlinks")
        self.assertContains(response, "Backlinking Note")

    def test_note_detail_shows_empty_link_states(self):
        note = create_note(title="Isolated Note", content="standalone", note_type=Note.NoteType.STANDARD)

        response = self.client.get(reverse("notes:detail", kwargs={"slug": note.slug}))

        self.assertContains(response, "This note does not link to other notes yet.")
        self.assertContains(response, "No other notes link here yet.")
        self.assertContains(response, "No likely unlinked mentions found.")

    def test_hub_note_is_visible_in_hub_listing(self):
        create_note(title="Standard Note", content="regular", note_type=Note.NoteType.STANDARD)
        hub_note = create_note(title="Backend Hub", content="entry point", note_type=Note.NoteType.HUB)

        response = self.client.get(reverse("notes:hub_list"))

        self.assertContains(response, "Backend Hub")
        self.assertNotContains(response, "Standard Note")
        self.assertContains(response, "Hub")
        self.assertContains(response, reverse("notes:detail", kwargs={"slug": hub_note.slug}))

    def test_hub_note_detail_is_visually_distinct(self):
        hub_note = create_note(title="Knowledge Hub", content="topic overview", note_type=Note.NoteType.HUB)

        response = self.client.get(reverse("notes:detail", kwargs={"slug": hub_note.slug}))

        self.assertContains(response, "Hub Note")
        self.assertContains(response, "Thematic entry point")
        self.assertContains(response, "All hub notes")

    def test_note_detail_shows_unlinked_mentions(self):
        create_note(title="Django ORM", content="", note_type=Note.NoteType.STANDARD)
        note = create_note(
            title="Source Note",
            content="I should revisit Django ORM patterns soon.",
            note_type=Note.NoteType.STANDARD,
        )

        response = self.client.get(reverse("notes:detail", kwargs={"slug": note.slug}))

        self.assertContains(response, "Possible Unlinked Mentions")
        self.assertContains(response, "Django ORM")
