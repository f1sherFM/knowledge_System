from django.db.models import Q, QuerySet

from notes.models import Note


def search_notes(*, query: str) -> QuerySet[Note]:
    normalized_query = " ".join(query.split()).casefold()
    if not normalized_query:
        return Note.objects.none()

    return (
        Note.objects.defer("title_fold", "content_fold").prefetch_related("tags")
        .filter(
            Q(title_fold__contains=normalized_query)
            | Q(content_fold__contains=normalized_query)
            | Q(tags__name_fold__contains=normalized_query)
        )
        .distinct()
        .order_by("-updated_at", "title", "pk")
    )
