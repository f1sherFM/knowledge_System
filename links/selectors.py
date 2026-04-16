import re

from django.db.models import QuerySet

from notes.models import Note

from .models import NoteLink
from .services import WIKILINK_PATTERN


def get_note_links(*, note: Note) -> QuerySet[NoteLink]:
    return NoteLink.objects.select_related("to_note").filter(from_note=note).order_by("to_note__title")


def get_note_backlinks(*, note: Note) -> QuerySet[NoteLink]:
    return NoteLink.objects.select_related("from_note").filter(to_note=note).order_by("from_note__title")


def get_unlinked_mentions(*, note: Note) -> list[Note]:
    content_without_wikilinks = WIKILINK_PATTERN.sub(" ", note.content)
    linked_note_ids = set(get_note_links(note=note).values_list("to_note_id", flat=True))
    candidates = (
        Note.objects.exclude(pk=note.pk)
        .exclude(pk__in=linked_note_ids)
        .order_by("title")
    )

    matches: list[Note] = []
    for candidate in candidates:
        pattern = re.compile(rf"(?<!\w){re.escape(candidate.title)}(?!\w)", re.IGNORECASE)
        if pattern.search(content_without_wikilinks):
            matches.append(candidate)

    return matches
