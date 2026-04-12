from django.contrib import admin

from .models import Note


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("title", "note_type", "is_pinned", "updated_at")
    list_filter = ("note_type", "is_pinned")
    readonly_fields = ("slug", "created_at", "updated_at")
    search_fields = ("title", "content")
