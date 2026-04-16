from django.db.models import Q, QuerySet

from notes.models import Note


def search_notes(*, query: str) -> QuerySet[Note]:
    normalized_query = " ".join(query.split())
    if not normalized_query:
        return Note.objects.none()

    return (
        Note.objects.prefetch_related("tags")
        .filter(
            Q(title__icontains=normalized_query)
            | Q(content__icontains=normalized_query)
            | Q(tags__name__icontains=normalized_query)
        )
        .distinct()
        .order_by("-updated_at", "title")
    )
