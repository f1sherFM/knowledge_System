from django.db import transaction

from .models import Note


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
    note.save()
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
