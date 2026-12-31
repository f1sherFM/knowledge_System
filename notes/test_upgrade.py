from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class AuditUpgradeTests(TransactionTestCase):
    def test_existing_rows_keep_foreign_keys_and_good_urls(self):
        before = [("notes", "0002_note_tags"), ("tags", "0001_initial"), ("links", "0001_initial")]
        executor = MigrationExecutor(connection)
        after = executor.loader.graph.leaf_nodes()
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(after))
        executor.migrate(before)
        old = executor.loader.project_state(before).apps
        Note = old.get_model("notes", "Note")
        Tag = old.get_model("tags", "Tag")
        Link = old.get_model("links", "NoteLink")
        reserved = Note.objects.create(title="Create", slug="create", content="ПРОЕКТ")
        stable = Note.objects.create(title="Создать", slug="create-2", content="[[Create]]")
        tag = Tag.objects.create(name="Café", slug="cafe")
        stable.tags.add(tag)
        edge = Link.objects.create(from_note=stable, to_note=reserved)
        # P1 allowed a target rename without touching its incoming edge.
        renamed = Note.objects.create(title="Renamed", slug="old")
        author = Note.objects.create(title="Author", slug="author", content="[[Original]]")
        Link.objects.create(from_note=author, to_note=renamed)
        another = Note.objects.create(title="Also renamed", slug="also-old")
        ambiguous = Note.objects.create(title="Ambiguous", slug="ambig", content="[[Old A]] [[Old B]]")
        Link.objects.create(from_note=ambiguous, to_note=renamed)
        Link.objects.create(from_note=ambiguous, to_note=another)
        if connection.vendor == "sqlite":
            long = Note.objects.create(title="x" * 255, slug="x" * 255 + "-2")
        executor = MigrationExecutor(connection)
        executor.migrate(after)
        current = executor.loader.project_state(after).apps
        Note = current.get_model("notes", "Note")
        self.assertEqual(Note.objects.get(pk=reserved.pk).slug, "create-3")
        found = Note.objects.get(pk=stable.pk)
        self.assertEqual((found.slug, found.title_fold), ("create-2", "создать"))
        self.assertEqual(Note.objects.get(pk=reserved.pk).content_fold, "проект")
        self.assertEqual((found.tags.get().slug, found.tags.get().name_fold), ("cafe", "café"))
        bound = current.get_model("links", "NoteLink").objects.get(pk=edge.pk)
        self.assertEqual((bound.to_note_id, bound.source_titles), (reserved.pk, ["Create"]))
        if connection.vendor == "sqlite":
            self.assertLessEqual(len(Note.objects.get(pk=long.pk).slug), 255)
        from links.services import sync_note_links
        from notes.models import Note as CurrentNote
        for source, expected in [(author, {renamed.pk}), (ambiguous, {renamed.pk, another.pk})]:
            current_source = CurrentNote.objects.get(pk=source.pk)
            for _ in range(2):
                sync_note_links(note=current_source)
                self.assertEqual(set(current_source.outgoing_note_links.values_list("to_note_id", flat=True)), expected)
                for target in expected:
                    self.assertTrue(CurrentNote.objects.get(pk=target).incoming_note_links.filter(from_note=source.pk).exists())
        current_source = CurrentNote.objects.get(pk=ambiguous.pk)
        current_source.content = "[[Renamed]]"
        sync_note_links(note=current_source)
        self.assertEqual(current_source.outgoing_note_links.get().to_note_id, renamed.pk)
