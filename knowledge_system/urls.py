from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

from core.views import ecosystem_summary, healthz
from core.nande_i18n import set_nande_language

urlpatterns = [
    path("i18n/language/", set_nande_language, name="nande-set-language"),
    path("healthz/", healthz, name="healthz"),
    path("ecosystem/summary/", ecosystem_summary, name="ecosystem-summary"),
    path("", include("dashboard.urls")),
    path("accounts/", include("accounts.urls")),
    path("notes/", include("notes.urls")),
    path("search/", include("search.urls")),
    path("tags/", include("tags.urls")),
    path("admin/", admin.site.urls),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
