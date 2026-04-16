from django.test import TestCase

from notes.models import Note
from notes.services import create_note, update_note

from .models import NoteLink
from .selectors import get_note_backlinks, get_note_links, get_unlinked_mentions
from .services import extract_wikilink_titles


class LinkParsingTests(TestCase):
    def test_extract_wikilink_titles_is_deterministic_and_deduplicated(self):
        titles = extract_wikilink_titles(
            content="See [[Django ORM]] and [[PKM Hub]]. Repeat [[Django ORM]] and [[  Clean Code  ]].",
        )

        self.assertEqual(titles, ["Django ORM", "PKM Hub", "Clean Code"])


class NoteLinkSyncTests(TestCase):
    def test_create_note_syncs_links_for_existing_notes_only(self):
        target = create_note(title="Django ORM", content="", note_type=Note.NoteType.STANDARD)
        source = create_note(
            title="Source Note",
            content="Reference [[Django ORM]] and [[Missing Note]].",
            note_type=Note.NoteType.STANDARD,
        )

        links = list(get_note_links(note=source))

        self.assertEqual([link.to_note for link in links], [target])
        self.assertEqual(NoteLink.objects.count(), 1)

    def test_update_note_content_replaces_note_links(self):
        first = create_note(title="First Target", content="", note_type=Note.NoteType.STANDARD)
        second = create_note(title="Second Target", content="", note_type=Note.NoteType.STANDARD)
        source = create_note(
            title="Changing Links",
            content="Link [[First Target]].",
            note_type=Note.NoteType.STANDARD,
        )

        update_note(
            note=source,
            title="Changing Links",
            content="Now link [[Second Target]].",
            note_type=Note.NoteType.STANDARD,
            tags_input="",
            is_pinned=False,
        )

        self.assertEqual(list(get_note_links(note=source).values_list("to_note__title", flat=True)), ["Second Target"])
        self.assertEqual(list(get_note_backlinks(note=first)), [])
        self.assertEqual(list(get_note_backlinks(note=second).values_list("from_note__title", flat=True)), ["Changing Links"])

    def test_duplicate_references_do_not_duplicate_note_link_rows(self):
        target = create_note(title="Repeated Target", content="", note_type=Note.NoteType.STANDARD)
        source = create_note(
            title="Duplicate Source",
            content="[[Repeated Target]] and again [[Repeated Target]].",
            note_type=Note.NoteType.STANDARD,
        )

        self.assertEqual(NoteLink.objects.filter(from_note=source, to_note=target).count(), 1)

    def test_missing_referenced_notes_do_not_break_note_flow(self):
        source = create_note(
            title="Missing Link Source",
            content="Reference [[Ghost Note]] only.",
            note_type=Note.NoteType.STANDARD,
        )

        self.assertEqual(list(get_note_links(note=source)), [])

    def test_backlinks_are_returned_in_deterministic_title_order(self):
        target = create_note(title="Shared Target", content="", note_type=Note.NoteType.STANDARD)
        alpha = create_note(
            title="Alpha Source",
            content="[[Shared Target]]",
            note_type=Note.NoteType.STANDARD,
        )
        beta = create_note(
            title="Beta Source",
            content="[[Shared Target]]",
            note_type=Note.NoteType.STANDARD,
        )

        self.assertEqual(list(get_note_backlinks(note=target).values_list("from_note__title", flat=True)), [alpha.title, beta.title])


class UnlinkedMentionTests(TestCase):
    def test_detects_title_based_unlinked_mentions(self):
        mentioned = create_note(title="Django ORM", content="", note_type=Note.NoteType.STANDARD)
        source = create_note(
            title="Source Note",
            content="I should revisit Django ORM patterns soon.",
            note_type=Note.NoteType.STANDARD,
        )

        self.assertEqual(get_unlinked_mentions(note=source), [mentioned])

    def test_self_note_is_not_included(self):
        note = create_note(
            title="Source Note",
            content="Source Note should not mention itself as a candidate.",
            note_type=Note.NoteType.STANDARD,
        )

        self.assertEqual(get_unlinked_mentions(note=note), [])

    def test_already_linked_note_is_not_repeated_as_unlinked_mention(self):
        create_note(title="Linked Note", content="", note_type=Note.NoteType.STANDARD)
        source = create_note(
            title="Source Note",
            content="See [[Linked Note]] and also Linked Note in prose.",
            note_type=Note.NoteType.STANDARD,
        )

        self.assertEqual(get_unlinked_mentions(note=source), [])

    def test_output_is_stable_and_deterministic(self):
        alpha = create_note(title="Alpha Note", content="", note_type=Note.NoteType.STANDARD)
        beta = create_note(title="Beta Note", content="", note_type=Note.NoteType.STANDARD)
        source = create_note(
            title="Source Note",
            content="Beta Note appears first in prose, then Alpha Note.",
            note_type=Note.NoteType.STANDARD,
        )

        self.assertEqual(get_unlinked_mentions(note=source), [alpha, beta])
