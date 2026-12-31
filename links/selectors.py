import re

from django.db.models import QuerySet

from notes.models import Note

from .models import NoteLink
from .services import WIKILINK_PATTERN


def get_note_links(*, note: Note) -> QuerySet[NoteLink]:
    return NoteLink.objects.select_related("to_note").only("from_note_id", "to_note_id", "to_note__title", "to_note__slug", "source_titles", "legacy_tokens").filter(from_note=note).order_by("to_note__title")


def get_note_backlinks(*, note: Note) -> QuerySet[NoteLink]:
    return NoteLink.objects.select_related("from_note").only("from_note_id", "to_note_id", "from_note__title", "from_note__slug").filter(to_note=note).order_by("from_note__title")


def get_unlinked_mentions(*, note: Note) -> list[Note]:
    content_without_wikilinks = WIKILINK_PATTERN.sub(" ", note.content)
    linked_note_ids = set(get_note_links(note=note).values_list("to_note_id", flat=True))
    candidates = (
        Note.objects.exclude(pk=note.pk)
        .exclude(pk__in=linked_note_ids)
        .only("id", "title", "slug").order_by("title", "pk")
    )

    matches: list[Note] = []
    for candidate in candidates.iterator(chunk_size=256):
        pattern = re.compile(rf"(?<!\w){re.escape(candidate.title)}(?!\w)", re.IGNORECASE)
        if pattern.search(content_without_wikilinks):
            matches.append(candidate)

    return matches


def get_wikilink_segments(*, content: str, links: list[NoteLink]) -> list[dict[str, str]]:
    """Split original text into safely-rendered runs using persisted bindings only.

    Never guess legacy ambiguous tokens or rematch already bound titles.
    The template autoescapes every text run (including unresolved tokens).
    """
    ambiguous = {token for link in links for token in link.legacy_tokens}
    bindings: dict[str, set[str]] = {}
    for link in links:
        for title in link.source_titles:
            bindings.setdefault(title, set()).add(link.to_note.slug)

    segments = []
    cursor = 0
    for match in WIKILINK_PATTERN.finditer(content):
        if match.start() > cursor:
            segments.append({"text": content[cursor:match.start()]})
        title = " ".join(match.group(1).split())
        candidates = bindings.get(title, set())
        segment = {"text": match.group(0)}
        if title not in ambiguous and len(candidates) == 1:
            segment["slug"] = next(iter(candidates))
        segments.append(segment)
        cursor = match.end()
    if cursor < len(content):
        segments.append({"text": content[cursor:]})
    return segments
