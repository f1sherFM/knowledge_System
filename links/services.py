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
    # Bind each token to a stable identity while it remains in the source.
    # This preserves backlinks across a target rename and duplicate-title edits.
    existing = {link.to_note_id: link for link in NoteLink.objects.filter(from_note=note)}
    bound = {title: pk for pk, link in existing.items() for title in link.source_titles}
    current = set(referenced_titles)
    retained = {
        pk: link.legacy_tokens for pk, link in existing.items()
        if link.legacy_tokens and current.issuperset(link.legacy_tokens)
    }
    unresolved = current.difference(bound)
    for group in retained.values():
        unresolved.difference_update(group)
    for title, pk in (
        Note.objects.filter(title__in=unresolved).exclude(pk=note.pk)
        .order_by("pk").values_list("title", "pk")
    ):
        bound.setdefault(title, pk)  # oldest available target wins on first bind
    desired = {}
    for title in referenced_titles:
        if title in bound:
            desired.setdefault(bound[title], []).append(title)
    for pk in retained:
        desired.setdefault(pk, [])
    NoteLink.objects.filter(from_note=note).exclude(to_note_id__in=desired).delete()
    links = []
    for pk, titles in desired.items():
        link = existing.get(pk)
        if link is None:
            link = NoteLink.objects.create(from_note=note, to_note_id=pk, source_titles=titles)
        elif link.source_titles != titles or link.legacy_tokens != retained.get(pk, []):
            link.source_titles = titles
            link.legacy_tokens = retained.get(pk, [])
            link.save(update_fields=["source_titles", "legacy_tokens"])
        links.append(link)
    return links


@transaction.atomic
def rebuild_note_links() -> None:
    for note in Note.objects.all():
        sync_note_links(note=note)
