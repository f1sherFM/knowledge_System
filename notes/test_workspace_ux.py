"""Server-rendered Workbench journeys and safe inline link regressions."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from links.models import NoteLink
from notes.models import Note
from notes.services import create_note, update_note


class WorkspaceUXTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user("owner", password="fixture-only")
        self.client.force_login(self.owner)

    def test_workspace_real_counts_and_working_set(self):
        self.assertEqual(self.client.get(reverse("dashboard:home")).context["note_count"], 0)
        create_note(title="Pinned", content="thought", is_pinned=True)
        create_note(title="Topic", content="overview", note_type=Note.NoteType.HUB)
        result = self.client.get(reverse("dashboard:home"))
        self.assertEqual(result.context["note_count"], 2)
        self.assertEqual(result.context["hub_count"], 1)
        self.assertEqual(result.context["pinned_count"], 1)
        self.assertContains(result, 'name="query"')
        self.assertContains(result, 'id="main-content"')
        self.assertContains(result, 'href="#main-content"')
        self.client.logout()
        for name in ("dashboard:home", "notes:list", "notes:create", "search:results"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 302)

    def test_inline_wikilinks_use_stable_binding_and_escape_text(self):
        target = create_note(title="Original title", content="An idea")
        source = create_note(title="Source", content="Start\n\n[[Original   title]] [[Missing]] <script>alert(1)</script>")
        update_note(note=target, title="Renamed target", content=target.content,
                    note_type=target.note_type, tags_input="", is_pinned=False)
        duplicate = create_note(title="Original title", content="replacement")
        response = self.client.get(reverse("notes:detail", args=[source.slug]))
        self.assertContains(response, f'<a class="wiki-link" href="{reverse("notes:detail", args=[target.slug])}">[[Original   title]]</a>', html=True)
        self.assertNotContains(response, f'<a class="wiki-link" href="{reverse("notes:detail", args=[duplicate.slug])}">', html=False)
        self.assertContains(response, "[[Missing]]")
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertEqual(NoteLink.objects.get(from_note=source).to_note, target)

    def test_legacy_group_stays_plain_and_connections_remain_visible(self):
        old = create_note(title="Old title", content="")
        source = create_note(title="Legacy source", content="[[One]] and [[Two]]")
        NoteLink.objects.create(from_note=source, to_note=old, legacy_tokens=["One", "Two"])
        create_note(title="One", content="")
        result = self.client.get(reverse("notes:detail", args=[source.slug]))
        self.assertEqual(result.context["body_segments"], [{"text": "[[One]]"}, {"text": " and "}, {"text": "[[Two]]"}])
        self.assertContains(result, "Old title")
        self.assertNotContains(result, 'class="wiki-link"')

    def test_edit_cancel_returns_to_note_and_validated_context_preserves_draft(self):
        note = create_note(title="Editable", content="Original")
        url = reverse("notes:edit", args=[note.slug])
        response = self.client.get(url)
        self.assertContains(response, f'<a class="secondary-link" href="{reverse("notes:detail", args=[note.slug])}">Cancel</a>', html=True)
        post = self.client.post(url, {"title": "", "content": "Draft", "note_type": "standard", "edit_token": response.context["form"]["edit_token"].value()}, HTTP_HX_REQUEST="true")
        self.assertContains(post, "Draft")
        self.assertContains(post, 'id="id_title_error"')
        self.assertContains(post, 'role="alert"')
        self.assertEqual(Note.objects.get(pk=note.pk).content, "Original")

    def test_create_hub_prefills_only_valid_type(self):
        url = reverse("notes:create")
        response = self.client.get(url, {"type": "hub"})
        self.assertEqual(response.context["form"]["note_type"].value(), Note.NoteType.HUB)
        invalid = self.client.get(url, {"type": "bad"})
        self.assertIsNone(invalid.context["form"]["note_type"].value())
        result = self.client.post(url + "?type=hub", {"title": "Standard override", "content": "", "note_type": "standard"})
        self.assertEqual(result.status_code, 302)
        self.assertEqual(Note.objects.get(title="Standard override").note_type, Note.NoteType.STANDARD)
