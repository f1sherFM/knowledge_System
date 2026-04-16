from collections.abc import Iterable

from django.db import transaction
from django.utils.text import slugify

from notes.models import Note

from .models import Tag


def normalize_tag_names(*, raw_tags: str | Iterable[str]) -> list[str]:
    if isinstance(raw_tags, str):
        candidates = raw_tags.split(",")
    else:
        candidates = raw_tags

    names_by_slug: dict[str, str] = {}

    for raw_tag in candidates:
        normalized_name = " ".join(raw_tag.split())
        if not normalized_name:
            continue

        slug = slugify(normalized_name)
        if not slug:
            continue

        names_by_slug.setdefault(slug, normalized_name)

    return list(names_by_slug.values())


@transaction.atomic
def sync_note_tags(*, note: Note, raw_tags: str | Iterable[str]) -> list[Tag]:
    normalized_names = normalize_tag_names(raw_tags=raw_tags)
    tags: list[Tag] = []

    for name in normalized_names:
        slug = slugify(name)
        tag, _ = Tag.objects.get_or_create(slug=slug, defaults={"name": name})
        tags.append(tag)

    note.tags.set(tags)
    return tags
