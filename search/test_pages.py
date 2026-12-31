from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from dashboard.selectors import get_home_overview
from links.selectors import get_unlinked_mentions
from notes.models import Note
from notes.services import create_note, update_note
from tags.models import Tag


class PagesAndSearchTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user("owner"))

    def test_non_ascii_casefold_title_body_tags_and_partial_search(self):
        title = create_note(title="Проект Title", content="")
        body = create_note(title="Body", content="ПРОЕКТ, Straße")
        tagged = create_note(title="Tags", content="проект", tags_input="Проект, проектный")
        for query in ("проек", "ПРОЕК"):
            result = self.client.get(reverse("search:results"), {"query": query})
            self.assertEqual(sorted(n.pk for n in result.context["results"]), [title.pk, body.pk, tagged.pk])
        for query, expected in [("STRASSE", body), ("tITLe", title), ("ПРОЕКТНЫЙ", tagged)]:
            result = self.client.get(reverse("search:results"), {"query": query})
            self.assertEqual(list(result.context["results"]), [expected])
        update_note(note=title, title="Другое", content="active", note_type="standard", tags_input="", is_pinned=False)
        self.assertEqual(list(self.client.get(reverse("search:results"), {"query": "другое"}).context["results"]), [title])
        self.assertEqual(list(self.client.get(reverse("search:results"), {"query": " "}).context["results"]), [])

    def test_paginated_routes_and_preview_counts(self):
        for _ in range(28):
            create_note(title="Same", content="", tags_input="Group", is_pinned=True, note_type="hub")
        overview = get_home_overview()
        for key in ["pinned", "hub"]:
            self.assertEqual(overview[key + "_count"], 28)
            self.assertEqual(len(overview[key + "_notes"]), 5)
        for url, q, field in [(reverse("notes:list"), {}, "notes"), (reverse("notes:hub_list"), {}, "notes"),
                             (reverse("tags:detail", args=[Tag.objects.get().slug]), {}, "notes"),
                             (reverse("search:results"), {"query":"Same"}, "results")]:
            page1 = self.client.get(url, q)
            page2 = self.client.get(url, q | {"page": 2})
            first = {n.pk for n in page1.context[field]}
            second = {n.pk for n in page2.context[field]}
            self.assertEqual((len(first), len(second)), (25, 3))
            self.assertTrue(first.isdisjoint(second))
            self.assertContains(page1, "Next")
            self.assertContains(page2, "Previous")
            if q:
                self.assertContains(page1, "query=Same&amp;page=2")

    def test_mention_candidates_do_not_fetch_other_bodies_even_when_rendered(self):
        source = create_note(title="Source", content="Read Big Note")
        create_note(title="Big Note", content="x" * 65536)
        for size in (1, 200000):
            Note.objects.create(title=f"Other {size}", content="y" * size)
            with CaptureQueriesContext(connection) as trace:
                result = [(n.title, n.slug) for n in get_unlinked_mentions(note=source)]
            self.assertEqual(result, [("Big Note", "big-note")])
            self.assertFalse(any('"content"' in q["sql"] or '"content_fold"' in q["sql"] for q in trace))
