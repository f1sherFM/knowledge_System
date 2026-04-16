import re

from django.db import transaction

from notes.models import Note

from .models import NoteLink

WIKILINK_PATTERN = re.compile(r"\[\[([^\[\]]+)\]\]")


def extract_wikilink_titles(*, content: str) -> list[str]:
    seen_titles: set[str] = set()
    ordered_titles: list[str] = []

    for match in WIKILINK_PATTERN.findall(content):
        title = " ".join(match.split())
        if not title or title in seen_titles:
            continue

        seen_titles.add(title)
        ordered_titles.append(title)

    return ordered_titles


@transaction.atomic
def sync_note_links(*, note: Note) -> list[NoteLink]:
    referenced_titles = extract_wikilink_titles(content=note.content)
    referenced_notes = {
        linked_note.title: linked_note
        for linked_note in Note.objects.filter(title__in=referenced_titles).exclude(pk=note.pk)
    }

    target_note_ids = [referenced_notes[title].pk for title in referenced_titles if title in referenced_notes]

    NoteLink.objects.filter(from_note=note).exclude(to_note_id__in=target_note_ids).delete()

    links: list[NoteLink] = []
    for title in referenced_titles:
        linked_note = referenced_notes.get(title)
        if linked_note is None:
            continue

        link, _ = NoteLink.objects.get_or_create(from_note=note, to_note=linked_note)
        links.append(link)

    return links


@transaction.atomic
def rebuild_note_links() -> None:
    for note in Note.objects.all():
        sync_note_links(note=note)
