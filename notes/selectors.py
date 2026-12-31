from django.db.models import QuerySet

from .models import Note


def get_note_by_slug(*, slug: str) -> Note:
    return Note.objects.defer("title_fold", "content_fold").prefetch_related("tags").get(slug=slug)


def get_recent_notes() -> QuerySet[Note]:
    return Note.objects.defer("title_fold", "content_fold").prefetch_related("tags").order_by("-created_at", "title", "pk")


def get_recently_updated_notes() -> QuerySet[Note]:
    return Note.objects.defer("title_fold", "content_fold").prefetch_related("tags").order_by("-updated_at", "title", "pk")


def get_hub_notes() -> QuerySet[Note]:
    return Note.objects.defer("title_fold", "content_fold").prefetch_related("tags").filter(note_type=Note.NoteType.HUB).order_by("title", "pk")


def get_pinned_notes() -> QuerySet[Note]:
    return Note.objects.defer("title_fold", "content_fold").prefetch_related("tags").filter(is_pinned=True).order_by("title", "pk")
