from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from notes.models import Note
from notes.services import create_note, update_note
from .services import sync_note_links


class BindingTests(TestCase):
    def edit(self, note, **changes):
        options = dict(title=note.title, content=note.content, note_type=note.note_type,
                       tags_input="", is_pinned=False)
        return update_note(note=note, **(options | changes))

    def test_duplicate_titles_do_not_retarget_after_body_edit_or_rename(self):
        a = create_note(title="Target", content="")
        b = create_note(title="Target", content="")
        source = create_note(title="Source", content="[[Target]] [[Source]] [[Target]]")
        for options in [dict(content="New body"), dict(title="New title")]:
            self.edit(a, **options)
            for _ in range(2):
                sync_note_links(note=source)
                self.assertEqual(source.outgoing_note_links.get().to_note_id, a.pk)
                self.assertEqual(a.incoming_note_links.get().from_note_id, source.pk)
                self.assertFalse(b.incoming_note_links.exists())
        self.edit(source, content="[[New title]] and [[Target]]")
        self.assertEqual(set(source.outgoing_note_links.get().source_titles), {"Target", "New title"})
        self.edit(source, content="")
        self.assertFalse(a.incoming_note_links.exists())
        self.edit(source, content="[[Target]]")
        self.assertEqual(b.incoming_note_links.get().from_note_id, source.pk)

    def test_admin_cannot_overwrite_derived_edges(self):
        self.client.force_login(get_user_model().objects.create_superuser("owner", password="fixture"))
        target = create_note(title="Existing", content="")
        source = create_note(title="Source", content="[[Existing]]")
        edge = source.outgoing_note_links.get()
        self.assertEqual(self.client.get(reverse("admin:links_notelink_changelist")).status_code, 200)
        for action, args, data in [
            ("add", [], {"from_note": target.pk, "to_note": source.pk}),
            ("change", [edge.pk], {"from_note": target.pk, "to_note": source.pk}),
            ("delete", [edge.pk], {"post": "yes"}),
        ]:
            with self.subTest(action=action):
                self.assertEqual(self.client.post(reverse(f"admin:links_notelink_{action}", args=args), data).status_code, 403)
        edge.refresh_from_db()
        self.assertEqual((edge.from_note_id, edge.to_note_id, edge.source_titles), (source.pk, target.pk, ["Existing"]))

    def test_admin_creation_binds_both_directions(self):
        self.client.force_login(get_user_model().objects.create_superuser("owner", password="fixture"))
        target = create_note(title="Existing", content="")
        self.assertEqual(self.client.post(reverse("admin:notes_note_add"), {
            "title": "Admin", "note_type": "standard", "content": "[[Existing]] [[Admin]]", "_save": "Save"
        }).status_code, 302)
        source = Note.objects.get(title="Admin")
        self.assertEqual(source.outgoing_note_links.get().to_note_id, target.pk)
        self.assertEqual(target.incoming_note_links.get().from_note_id, source.pk)
