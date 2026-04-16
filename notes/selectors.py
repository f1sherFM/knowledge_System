from django.db.models import QuerySet

from .models import Note


def get_note_by_slug(*, slug: str) -> Note:
    return Note.objects.prefetch_related("tags").get(slug=slug)


def get_recent_notes() -> QuerySet[Note]:
    return Note.objects.prefetch_related("tags").order_by("-created_at", "title")


def get_recently_updated_notes() -> QuerySet[Note]:
    return Note.objects.prefetch_related("tags").order_by("-updated_at", "title")


def get_hub_notes() -> QuerySet[Note]:
    return Note.objects.prefetch_related("tags").filter(note_type=Note.NoteType.HUB).order_by("title")


def get_pinned_notes() -> QuerySet[Note]:
    return Note.objects.prefetch_related("tags").filter(is_pinned=True).order_by("title")
