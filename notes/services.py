from django.db import transaction

from .models import Note


@transaction.atomic
def create_note(
    *,
    title: str,
    content: str,
    note_type: str = Note.NoteType.STANDARD,
    is_pinned: bool = False,
) -> Note:
    note = Note(
        title=title,
        content=content,
        note_type=note_type,
        is_pinned=is_pinned,
    )
    note.full_clean(exclude=["slug"])
    note.save()
    return note


@transaction.atomic
def update_note(
    *,
    note: Note,
    title: str,
    content: str,
    note_type: str,
    is_pinned: bool,
) -> Note:
    note.title = title
    note.content = content
    note.note_type = note_type
    note.is_pinned = is_pinned
    note.full_clean(exclude=["slug"])
    note.save()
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
