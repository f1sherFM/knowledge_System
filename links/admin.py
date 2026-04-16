from django.contrib import admin

from .models import NoteLink


@admin.register(NoteLink)
class NoteLinkAdmin(admin.ModelAdmin):
    list_display = ("from_note", "to_note", "created_at")
    search_fields = ("from_note__title", "to_note__title")
    autocomplete_fields = ("from_note", "to_note")
