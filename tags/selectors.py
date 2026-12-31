from django.db.models import QuerySet

from notes.models import Note

from .models import Tag


def get_tag_by_slug(*, slug: str) -> Tag:
    return Tag.objects.get(slug=slug)


def get_note_tags(*, note: Note) -> QuerySet[Tag]:
    return note.tags.order_by("name")


def get_notes_by_tag(*, tag: Tag) -> QuerySet[Note]:
    return tag.notes.defer("content_fold", "title_fold").prefetch_related("tags").order_by("-updated_at", "title", "pk")
