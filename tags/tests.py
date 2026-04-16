from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from notes.models import Note
from notes.services import create_note, update_note

from .models import Tag
from .selectors import get_note_tags, get_notes_by_tag
from .services import normalize_tag_names, sync_note_tags


class TagServiceTests(TestCase):
    def test_normalize_tag_names_is_deterministic(self):
        normalized_names = normalize_tag_names(raw_tags="python, django, python,   pkm notes  ")

        self.assertEqual(normalized_names, ["python", "django", "pkm notes"])

    def test_sync_note_tags_creates_and_assigns_tags(self):
        note = create_note(title="Tagged Note", content="", note_type=Note.NoteType.STANDARD)

        tags = sync_note_tags(note=note, raw_tags="python, django")

        self.assertEqual([tag.name for tag in tags], ["python", "django"])
        self.assertEqual(list(get_note_tags(note=note).values_list("name", flat=True)), ["django", "python"])

    def test_note_update_replaces_tags_via_sync_flow(self):
        note = create_note(
            title="Tag Update",
            content="",
            note_type=Note.NoteType.STANDARD,
            tags_input="python, django",
        )

        update_note(
            note=note,
            title="Tag Update",
            content="updated",
            note_type=Note.NoteType.HUB,
            is_pinned=False,
            tags_input="django, architecture",
        )

        self.assertEqual(list(get_note_tags(note=note).values_list("name", flat=True)), ["architecture", "django"])

    def test_tag_slug_is_immutable_after_creation(self):
        note = create_note(
            title="Tagged Note",
            content="",
            note_type=Note.NoteType.STANDARD,
            tags_input="python",
        )
        tag = get_note_tags(note=note).get()

        tag.slug = "manually-changed"

        with self.assertRaises(ValidationError):
            tag.save()


class TagViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tagger", password="secret12345")
        self.client.force_login(self.user)

    def test_tag_page_lists_related_notes(self):
        tagged_note = create_note(
            title="Django Services",
            content="service layer",
            note_type=Note.NoteType.STANDARD,
            tags_input="django, services",
        )
        create_note(
            title="Hub Overview",
            content="overview",
            note_type=Note.NoteType.HUB,
            tags_input="moc",
        )

        django_tag = Tag.objects.get(slug="django")
        response = self.client.get(reverse("tags:detail", kwargs={"slug": django_tag.slug}))

        self.assertContains(response, "Django Services")
        self.assertNotContains(response, "Hub Overview")
        self.assertEqual(list(get_notes_by_tag(tag=django_tag)), [tagged_note])
