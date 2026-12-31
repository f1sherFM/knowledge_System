from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import Note


class NoteEditConflict(Exception):
    """The note no longer matches the original editing snapshot."""


@transaction.atomic
def create_note(
    *,
    title: str,
    content: str,
    note_type: str = Note.NoteType.STANDARD,
    tags_input: str = "",
    is_pinned: bool = False,
) -> Note:
    from links.services import sync_note_links
    from tags.services import sync_note_tags

    note = Note(
        title=title,
        content=content,
        note_type=note_type,
        is_pinned=is_pinned,
    )
    note.full_clean(exclude=["slug"])
    note.save()
    sync_note_tags(note=note, raw_tags=tags_input)
    sync_note_links(note=note)
    return note


@transaction.atomic
def update_note(
    *,
    note: Note,
    title: str,
    content: str,
    note_type: str,
    tags_input: str,
    is_pinned: bool,
) -> Note:
    from links.services import sync_note_links
    from tags.services import sync_note_tags

    note.title = title
    note.content = content
    note.note_type = note_type
    note.is_pinned = is_pinned
    note.full_clean(exclude=["slug"])

    # Compare-and-swap is a single guarded SQL UPDATE, including on SQLite
    # (where SELECT FOR UPDATE has no effect). Keep all related writes in
    # this transaction, and never retry by silently using a newer revision.
    previous = note.updated_at
    if note.pk is None or previous is None or note.created_at is None:
        raise NoteEditConflict
    next_revision = max(timezone.now(), previous + timedelta(microseconds=1))
    updated = Note.objects.filter(
        pk=note.pk,
        slug=note.slug,
        created_at=note.created_at,
        updated_at=previous,
    ).update(
        title=title,
        content=content,
        title_fold=title.casefold(),
        content_fold=content.casefold(),
        note_type=note_type,
        is_pinned=is_pinned,
        updated_at=next_revision,
    )
    if updated != 1:
        raise NoteEditConflict
    note.updated_at = next_revision

    sync_note_tags(note=note, raw_tags=tags_input)
    sync_note_links(note=note)
    return note


@transaction.atomic
def pin_note(*, note: Note) -> Note:
    note.is_pinned = True
    note.save(update_fields=["is_pinned", "updated_at"])
    return note


@transaction.atomic
def unpin_note(*, note: Note) -> Note:
    note.is_pinned = False
    note.save(update_fields=["is_pinned", "updated_at"])
    return note
