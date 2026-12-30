from secrets import compare_digest

from django.conf import settings
from django.http import JsonResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache

from links.models import NoteLink
from notes.models import Note
from tags.models import Tag


def healthz(request):
    return JsonResponse({"status": "ok", "service": "knowledge_system"})


@never_cache
def ecosystem_summary(request):
    expected = settings.NANDE_SUMMARY_TOKEN
    if not expected:
        return JsonResponse({"status": "unavailable"}, status=403)

    scheme, _, supplied = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not compare_digest(
        supplied.encode("utf-8"), expected.encode("utf-8")
    ):
        response = JsonResponse({"status": "unauthorized"}, status=401)
        response["WWW-Authenticate"] = "Bearer"
        return response
    notes = Note.objects.all()
    latest_notes = notes.order_by("-updated_at")[:3]
    return JsonResponse(
        {
            "service": "knowledge_system",
            "status": "ok",
            "generated_at": timezone.now().isoformat(),
            "metrics": [
                {"label": "Notes", "value": notes.count()},
                {"label": "Hub notes", "value": notes.filter(note_type=Note.NoteType.HUB).count()},
                {"label": "Pinned", "value": notes.filter(is_pinned=True).count()},
                {"label": "Tags", "value": Tag.objects.count()},
                {"label": "Note links", "value": NoteLink.objects.count()},
            ],
            "recent_items": [
                {
                    "label": note.title,
                    "detail": note.get_note_type_display(),
                    "url": reverse("notes:detail", kwargs={"slug": note.slug}),
                }
                for note in latest_notes
            ],
            "links": [
                {"label": "Notes", "url": reverse("notes:list")},
                {"label": "Search", "url": reverse("search:results")},
                {"label": "Hubs", "url": reverse("notes:hub_list")},
            ],
        }
    )
