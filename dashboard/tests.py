from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from notes.models import Note
from notes.services import create_note, update_note

from .selectors import get_home_overview


class DashboardSelectorTests(TestCase):
    def test_home_overview_groups_recent_pinned_hub_and_updated_notes(self):
        pinned_hub = create_note(
            title="Backend Hub",
            content="entry point",
            note_type=Note.NoteType.HUB,
            is_pinned=True,
        )
        recent_standard = create_note(
            title="Inbox Capture",
            content="fresh note",
            note_type=Note.NoteType.STANDARD,
        )
        older_standard = create_note(
            title="Older Note",
            content="needs update",
            note_type=Note.NoteType.STANDARD,
        )
        update_note(
            note=older_standard,
            title=older_standard.title,
            content="recently updated content",
            note_type=older_standard.note_type,
            tags_input="",
            is_pinned=older_standard.is_pinned,
        )

        overview = get_home_overview(recent_limit=3, secondary_limit=3)

        self.assertIn(recent_standard, overview["recent_notes"])
        self.assertIn(pinned_hub, overview["pinned_notes"])
        self.assertEqual(overview["hub_notes"], [pinned_hub])
        self.assertEqual(overview["recently_updated_notes"][0], older_standard)
        self.assertEqual(overview["pinned_count"], 1)
        self.assertEqual(overview["hub_count"], 1)


class DashboardViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="reader", password="secret12345")

    def test_home_requires_login(self):
        response = self.client.get(reverse("dashboard:home"))

        self.assertRedirects(response, f"{reverse('accounts:login')}?next={reverse('dashboard:home')}")

    def test_home_shows_note_overview_sections(self):
        self.client.force_login(self.user)
        create_note(
            title="Pinned Note",
            content="working note",
            note_type=Note.NoteType.STANDARD,
            is_pinned=True,
        )
        create_note(
            title="Topic Hub",
            content="overview",
            note_type=Note.NoteType.HUB,
        )

        response = self.client.get(reverse("dashboard:home"))

        self.assertContains(response, "Newest captures")
        self.assertContains(response, "Working set")
        self.assertContains(response, "Thematic entry points")
        self.assertContains(response, "Notes you touched most recently")
        self.assertContains(response, "Pinned Note")
        self.assertContains(response, "Topic Hub")
