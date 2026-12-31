from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import Note


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("title", "note_type", "is_pinned", "updated_at")
    list_filter = ("note_type", "is_pinned")
    readonly_fields = ("slug", "created_at", "updated_at")
    search_fields = ("title", "content")

    def save_related(self, request, form, formsets, change):
        from links.services import sync_note_links

        super().save_related(request, form, formsets, change)
        sync_note_links(note=form.instance)

    def has_change_permission(self, request, obj=None):
        # Older/deployed admin forms have no editing snapshot. Never let an
        # unconditional ModelAdmin save overwrite a newer guarded edit.
        # View, add and delete permissions retain their normal Django policy.
        return False

    def get_readonly_fields(self, request, obj=None):
        fields = super().get_readonly_fields(request, obj)
        return (*fields, "guarded_editor") if obj is not None else fields

    @admin.display(description=_("Edit note"))
    def guarded_editor(self, obj):
        return format_html(
            '<a href="{}">{}</a>',
            reverse("notes:edit", kwargs={"slug": obj.slug}),
            _("Open guarded note editor"),
        )
