from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Note
from .selectors import (
    get_hub_notes,
    get_note_by_slug,
    get_pinned_notes,
    get_recent_notes,
    get_recently_updated_notes,
)
from .services import NoteEditConflict, create_note, pin_note, unpin_note, update_note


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

    def edit_token(self, note):
        response = self.client.get(reverse("notes:edit", kwargs={"slug": note.slug}))
        self.assertEqual(response.status_code, 200)
        return response.context["form"].initial["edit_token"]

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
                "edit_token": self.edit_token(note),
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
                "edit_token": self.edit_token(note),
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


    def test_two_editor_tabs_cannot_overwrite_first_successful_edit(self):
        target = create_note(title="Target", content="")
        note = create_note(title="Draft", content="Original", tags_input="original")
        first, second = self.edit_token(note), self.edit_token(note)
        url = reverse("notes:edit", kwargs={"slug": note.slug})
        payload = {
            "title": "Draft", "content": "New text [[Target]]",
            "note_type": "standard", "tags_input": "fresh", "edit_token": first,
        }
        self.assertEqual(self.client.post(url, payload).status_code, 302)
        saved = Note.objects.get(pk=note.pk)
        stale_payload = {
            "title": "Changed title", "content": "Old unsaved draft", "note_type": "hub",
            "tags_input": "stale", "edit_token": second,
        }
        response = self.client.post(url, stale_payload)
        self.assertContains(response, "Your draft is below and has not been saved.", status_code=409)
        self.assertContains(response, "Old unsaved draft", status_code=409)
        self.assertEqual(response.context["form"]["edit_token"].value(), second)
        note.refresh_from_db()
        self.assertEqual((note.title, note.content, note.note_type, note.updated_at),
                         (saved.title, saved.content, saved.note_type, saved.updated_at))
        self.assertEqual(list(note.tags.values_list("name", flat=True)), ["fresh"])
        self.assertEqual(list(note.outgoing_note_links.values_list("to_note_id", flat=True)), [target.pk])
        htmx = self.client.post(url, stale_payload, headers={"HX-Request": "true"})
        self.assertContains(htmx, "Your draft is below and has not been saved.")
        self.assertContains(htmx, "Old unsaved draft")
        self.assertNotIn("HX-Redirect", htmx.headers)

    def test_old_editor_cannot_write_into_replacement_or_deleted_note(self):
        note = create_note(title="Same title", content="Old")
        token = self.edit_token(note)
        url = reverse("notes:edit", kwargs={"slug": note.slug})
        note.delete()
        payload = {
            "title": "Same title", "content": "Old draft", "note_type": "standard",
            "tags_input": "old-tags", "edit_token": token,
        }
        response = self.client.post(url, payload)
        self.assertContains(response, "Old draft", status_code=409)
        replacement = create_note(title="Same title", content="Replacement", tags_input="new-tags")
        response = self.client.post(url, payload)
        self.assertContains(response, "Old draft", status_code=409)
        replacement.refresh_from_db()
        self.assertEqual(replacement.content, "Replacement")
        self.assertEqual(list(replacement.tags.values_list("name", flat=True)), ["new-tags"])

    def test_missing_invalid_or_wrong_note_token_fails_without_losing_draft(self):
        a = create_note(title="First", content="First body")
        b = create_note(title="Second", content="Second body")
        url = reverse("notes:edit", kwargs={"slug": a.slug})
        for token in ["", "malformed", self.edit_token(b)]:
            with self.subTest(token=token):
                response = self.client.post(url, {
                    "title": "First", "content": "Draft remains visible",
                    "note_type": "standard", "edit_token": token,
                }, headers={"HX-Request": "true"})
                self.assertContains(response, "Draft remains visible")
                self.assertContains(response, "form-errors")
                self.assertNotIn("HX-Redirect", response.headers)
                a.refresh_from_db()
                self.assertEqual(a.content, "First body")

    def test_stale_service_snapshot_detected_atomically(self):
        note = create_note(title="Service draft", content="Old")
        stale = Note.objects.get(pk=note.pk)
        update_note(note=note, title=note.title, content="New", note_type=note.note_type,
                    tags_input="fresh", is_pinned=True)
        with self.assertRaises(NoteEditConflict):
            update_note(note=stale, title="Stale", content="Old", note_type=stale.note_type,
                        tags_input="stale", is_pinned=False)
        stale.refresh_from_db()
        self.assertEqual(stale.content, "New")
        self.assertTrue(stale.is_pinned)
        self.assertEqual(list(stale.tags.values_list("name", flat=True)), ["fresh"])

    def test_pin_after_editor_open_invalidates_snapshot(self):
        note = create_note(title="Pin state", content="Body")
        token = self.edit_token(note)
        pin_note(note=note)
        response = self.client.post(reverse("notes:edit", kwargs={"slug": note.slug}), {
            "title": "Stale", "content": "Draft", "note_type": "standard", "edit_token": token,
        })
        self.assertEqual(response.status_code, 409)
        note.refresh_from_db()
        self.assertTrue(note.is_pinned)
        self.assertEqual(note.content, "Body")


    def test_edit_snapshot_race_after_view_validation_is_rejected(self):
        from unittest.mock import patch

        note = create_note(title="Race", content="Original")
        edit_token = self.edit_token(note)
        url = reverse("notes:edit", kwargs={"slug": note.slug})

        def intervening_update(*, note, **changes):
            fresh = Note.objects.get(pk=note.pk)
            update_note(
                note=fresh, title=fresh.title, content="Committed in between",
                note_type=fresh.note_type, tags_input="winner", is_pinned=True,
            )
            # The view had already validated the old snapshot. Only the
            # database's guarded update can detect this interleaving.
            return update_note(note=note, **changes)

        with patch("notes.views.update_note", side_effect=intervening_update):
            response = self.client.post(url, {
                "title": "Race", "content": "My older draft", "note_type": "standard",
                "tags_input": "loser", "edit_token": edit_token,
            })
        self.assertContains(response, "My older draft", status_code=409)
        note.refresh_from_db()
        self.assertEqual(note.content, "Committed in between")
        self.assertEqual(list(note.tags.values_list("name", flat=True)), ["winner"])
        self.assertTrue(note.is_pinned)

    def test_related_write_failure_rolls_back_guarded_update(self):
        from unittest.mock import patch

        note = create_note(title="Rollback", content="Original", tags_input="original")
        prior_revision = note.updated_at
        with patch("links.services.sync_note_links", side_effect=RuntimeError("fixture failure")):
            with self.assertRaises(RuntimeError):
                update_note(
                    note=note, title=note.title, content="Uncommitted", note_type=note.note_type,
                    tags_input="new", is_pinned=False,
                )
        note.refresh_from_db()
        self.assertEqual(note.content, "Original")
        self.assertEqual(note.updated_at, prior_revision)
        self.assertEqual(list(note.tags.values_list("name", flat=True)), ["original"])



@override_settings(NANDE_OWNER_USERNAME="")
class NoteAdminGuardTests(TestCase):
    def setUp(self):
        owner = User.objects.create_superuser(username="admin-owner", password="fixture-admin-pass")
        self.client.force_login(owner)

    def test_existing_admin_note_is_readonly_and_legacy_post_cannot_overwrite(self):
        target = create_note(title="Target", content="")
        note = create_note(title="Admin draft", content="Original", tags_input="original")
        admin_url = reverse("admin:notes_note_change", args=[note.pk])
        edit_url = reverse("notes:edit", kwargs={"slug": note.slug})
        admin_page = self.client.get(admin_url)
        self.assertContains(admin_page, "Open guarded note editor")
        self.assertContains(admin_page, edit_url)
        self.assertNotContains(admin_page, 'name="content"')

        form = self.client.get(edit_url).context["form"]
        self.assertEqual(self.client.post(edit_url, {
            "title": note.title, "content": "New [[Target]]", "note_type": "standard",
            "tags_input": "new", "is_pinned": "on", "edit_token": form.initial["edit_token"],
        }).status_code, 302)
        prior = Note.objects.get(pk=note.pk)
        # Represents a form opened before the read-only policy was deployed.
        stale = self.client.post(admin_url, {
            "title": "Stale title", "content": "Original", "note_type": "hub",
            "tags": [], "_save": "Save",
        })
        self.assertEqual(stale.status_code, 403)
        note.refresh_from_db()
        self.assertEqual(
            (note.title, note.content, note.note_type, note.is_pinned, note.updated_at),
            (prior.title, prior.content, prior.note_type, prior.is_pinned, prior.updated_at),
        )
        self.assertEqual(list(note.tags.values_list("name", flat=True)), ["new"])
        self.assertEqual(list(note.outgoing_note_links.values_list("to_note_id", flat=True)), [target.pk])

    def test_admin_can_still_add_browse_and_delete_note(self):
        self.assertEqual(self.client.get(reverse("admin:notes_note_add")).status_code, 200)
        created = self.client.post(reverse("admin:notes_note_add"), {
            "title": "Admin added note", "content": "Body", "note_type": "standard",
            "_save": "Save",
        })
        self.assertEqual(created.status_code, 302)
        note = Note.objects.get(title="Admin added note")
        self.assertContains(self.client.get(reverse("admin:notes_note_changelist")), note.title)
        self.assertContains(
            self.client.get(reverse("admin:notes_note_change", args=[note.pk])),
            "Open guarded note editor",
        )
        deleted = self.client.post(reverse("admin:notes_note_delete", args=[note.pk]), {"post": "yes"})
        self.assertEqual(deleted.status_code, 302)
        self.assertFalse(Note.objects.filter(pk=note.pk).exists())
