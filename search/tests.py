from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from notes.models import Note
from notes.services import create_note, update_note

from .selectors import search_notes


class SearchSelectorTests(TestCase):
    def test_title_search_returns_matching_note(self):
        matching_note = create_note(title="Django Services", content="layered app", note_type=Note.NoteType.STANDARD)
        create_note(title="Rust Notes", content="systems", note_type=Note.NoteType.STANDARD)

        results = list(search_notes(query="Django"))

        self.assertEqual(results, [matching_note])

    def test_content_search_returns_matching_note(self):
        matching_note = create_note(title="Architecture", content="Thin views and services.", note_type=Note.NoteType.STANDARD)
        create_note(title="Unrelated", content="gardening", note_type=Note.NoteType.STANDARD)

        results = list(search_notes(query="Thin views"))

        self.assertEqual(results, [matching_note])

    def test_tag_based_search_returns_matching_note(self):
        matching_note = create_note(
            title="Knowledge Workflow",
            content="capture connect revisit",
            note_type=Note.NoteType.STANDARD,
            tags_input="pkm, notes",
        )
        create_note(title="Backend", content="django", note_type=Note.NoteType.STANDARD, tags_input="python")

        results = list(search_notes(query="pkm"))

        self.assertEqual(results, [matching_note])

    def test_mixed_search_results_are_distinct(self):
        matching_note = create_note(
            title="Django PKM",
            content="django notes",
            note_type=Note.NoteType.HUB,
            tags_input="django, pkm",
        )

        results = list(search_notes(query="django"))

        self.assertEqual(results, [matching_note])

    def test_empty_query_returns_no_results(self):
        create_note(title="Anything", content="content", note_type=Note.NoteType.STANDARD)

        self.assertEqual(list(search_notes(query="   ")), [])

    def test_search_results_are_ordered_by_recent_update(self):
        older = create_note(title="Django One", content="django", note_type=Note.NoteType.STANDARD)
        newer = create_note(title="Django Two", content="django", note_type=Note.NoteType.STANDARD)

        update_note(
            note=older,
            title=older.title,
            content="django refreshed",
            note_type=older.note_type,
            tags_input="",
            is_pinned=False,
        )

        self.assertEqual(list(search_notes(query="django")), [older, newer])


class SearchViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="finder", password="secret12345")
        self.client.force_login(self.user)

    def test_search_page_shows_results(self):
        create_note(title="Django Search", content="retrieval", note_type=Note.NoteType.STANDARD)

        response = self.client.get(reverse("search:results"), {"query": "Django"})

        self.assertContains(response, "Django Search")

    def test_search_page_handles_no_results(self):
        create_note(title="Only Note", content="retrieval", note_type=Note.NoteType.STANDARD)

        response = self.client.get(reverse("search:results"), {"query": "nomatch"})

        self.assertContains(response, "No notes matched your search.")

    def test_search_page_handles_empty_query(self):
        response = self.client.get(reverse("search:results"))

        self.assertContains(response, "Enter a search term to find notes by title, content, or tags.")

    def test_htmx_search_returns_results_partial(self):
        create_note(title="HTMX Search", content="retrieval", note_type=Note.NoteType.STANDARD)

        response = self.client.get(
            reverse("search:results"),
            {"query": "HTMX"},
            HTTP_HX_REQUEST="true",
        )

        self.assertContains(response, "HTMX Search")
        self.assertNotContains(response, "<html", html=False)

    def test_htmx_search_returns_empty_state_partial(self):
        response = self.client.get(
            reverse("search:results"),
            {"query": "nomatch"},
            HTTP_HX_REQUEST="true",
        )

        self.assertContains(response, "No notes matched your search.")
        self.assertNotContains(response, "Find notes")
