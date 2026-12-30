from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from links.models import NoteLink
from notes.models import Note
from tags.models import Tag


class HealthCheckTests(SimpleTestCase):
    def test_healthz_returns_ok(self):
        response = self.client.get(reverse("healthz"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ok", "service": "knowledge_system"},
        )


class EcosystemSummaryTests(TestCase):
    @override_settings(NANDE_SUMMARY_TOKEN="summary-fixture-token")
    def test_summary_returns_note_metrics_and_recent_items(self):
        tag = Tag.objects.create(name="Systems")
        note = Note.objects.create(title="NANDE map", content="Architecture", is_pinned=True)
        hub = Note.objects.create(title="Knowledge hub", note_type=Note.NoteType.HUB)
        note.tags.add(tag)
        NoteLink.objects.create(from_note=hub, to_note=note)

        response = self.client.get(
            reverse("ecosystem-summary"), headers={"Authorization": "Bearer summary-fixture-token"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response.headers["Cache-Control"])
        payload = response.json()
        self.assertEqual(payload["service"], "knowledge_system")
        self.assertEqual(payload["status"], "ok")
        self.assertIn({"label": "Notes", "value": 2}, payload["metrics"])
        self.assertIn({"label": "Hub notes", "value": 1}, payload["metrics"])
        self.assertIn({"label": "Pinned", "value": 1}, payload["metrics"])
        self.assertEqual(payload["recent_items"][0]["label"], "Knowledge hub")


    def test_summary_denied_before_private_queries_for_missing_or_invalid_auth(self):
        with self.settings(NANDE_SUMMARY_TOKEN="summary-fixture-token"):
            for auth in ["", "Basic summary-fixture-token", "Bearer wrong", "Bearer  summary-fixture-token"]:
                with self.subTest(auth=auth):
                    with self.assertNumQueries(0):
                        response = self.client.get(reverse("ecosystem-summary"), headers={"Authorization": auth})
                    self.assertEqual(response.status_code, 401)
                    self.assertEqual(response.json(), {"status": "unauthorized"})
                    self.assertIn("no-store", response.headers["Cache-Control"])
                    self.assertEqual(response.headers["WWW-Authenticate"], "Bearer")
        with self.settings(NANDE_SUMMARY_TOKEN=""):
            with self.assertNumQueries(0):
                response = self.client.get(
                    reverse("ecosystem-summary"), headers={"Authorization": "Bearer summary-fixture-token"}
                )
            self.assertEqual(response.status_code, 403)
            self.assertEqual(response.json(), {"status": "unavailable"})
            self.assertIn("no-store", response.headers["Cache-Control"])
