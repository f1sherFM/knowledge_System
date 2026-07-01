from django.test import SimpleTestCase, TestCase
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
    def test_summary_returns_note_metrics_and_recent_items(self):
        tag = Tag.objects.create(name="Systems")
        note = Note.objects.create(title="NANDE map", content="Architecture", is_pinned=True)
        hub = Note.objects.create(title="Knowledge hub", note_type=Note.NoteType.HUB)
        note.tags.add(tag)
        NoteLink.objects.create(from_note=hub, to_note=note)

        response = self.client.get(reverse("ecosystem-summary"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["service"], "knowledge_system")
        self.assertEqual(payload["status"], "ok")
        self.assertIn({"label": "Notes", "value": 2}, payload["metrics"])
        self.assertIn({"label": "Hub notes", "value": 1}, payload["metrics"])
        self.assertIn({"label": "Pinned", "value": 1}, payload["metrics"])
        self.assertEqual(payload["recent_items"][0]["label"], "Knowledge hub")
