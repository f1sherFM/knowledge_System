from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection
from django.test import TestCase, TransactionTestCase
from django.urls import resolve, reverse

from .models import Note
from .services import create_note


class NoteRouteTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user("notebook"))

    def test_reserved_and_long_titles_reach_the_created_record(self):
        for title in ["Create", "Hubs"] + ["a" * 255] * 11:
            response = self.client.post(reverse("notes:create"), {"title": title, "note_type": "standard"})
            self.assertEqual(response.status_code, 302)
            location = response.url
            self.assertEqual(resolve(location).view_name, "notes:detail")
            note = Note.objects.latest("pk")
            self.assertEqual(self.client.get(location).context["note"].pk, note.pk)
            self.assertEqual(self.client.get(reverse("notes:edit", args=[note.slug])).status_code, 200)
            self.assertLessEqual(len(note.slug), 255)
        self.assertEqual(note.slug, "a" * 252 + "-11")

    def test_missing_edit_requires_login_then_returns_404(self):
        url = reverse("notes:edit", args=["does-not-exist"])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)


class SlugConcurrencyTests(TransactionTestCase):
    @skipUnless(connection.vendor == "postgresql", "parallel inserts use PostgreSQL in this test matrix")
    def test_two_independent_writers_allocate_reachable_slugs(self):
        gate = Barrier(2, timeout=10)
        def create(_):
            close_old_connections()
            try:
                gate.wait()
                return create_note(title="Pair", content="").slug
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(set(pool.map(create, range(2))), {"pair", "pair-2"})
