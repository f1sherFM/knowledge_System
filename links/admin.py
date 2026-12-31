from django.contrib import admin

from .models import NoteLink


@admin.register(NoteLink)
class NoteLinkAdmin(admin.ModelAdmin):
    list_display = ("from_note", "to_note", "created_at")
    search_fields = ("from_note__title", "to_note__title")
    # Edges are an index of the note body; editing it independently would
    # detach stored token bindings from the text and the guarded note editor.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
