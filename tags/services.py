from collections.abc import Iterable

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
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

        if len(normalized_name) > 80:
            raise ValidationError(_("Each tag must be 80 characters or fewer."))
        key = slugify(normalized_name, allow_unicode=True)
        if not key or len(key) > 80:
            raise ValidationError(_("Each tag must form a nonempty label of at most 80 letters, numbers, hyphens or underscores."))
        names_by_slug.setdefault(normalized_name.casefold(), normalized_name)

    return list(names_by_slug.values())


@transaction.atomic
def sync_note_tags(*, note: Note, raw_tags: str | Iterable[str]) -> list[Tag]:
    normalized_names = normalize_tag_names(raw_tags=raw_tags)
    tags: list[Tag] = []

    for name in normalized_names:
        # Keep existing public URLs (including legacy ASCII transliterations).
        tag = Tag.objects.filter(name_fold=name.casefold()).order_by("pk").first()
        if tag is None:
            base = slugify(name, allow_unicode=True)
            index = 1
            while True:
                suffix = "" if index == 1 else f"-{index}"
                tag, _ = Tag.objects.get_or_create(
                    slug=base[:80 - len(suffix)] + suffix, defaults={"name": name}
                )
                if tag.name.casefold() == name.casefold():
                    break
                index += 1
        tags.append(tag)

    note.tags.set(tags)
    return tags
