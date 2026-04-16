from django.urls import path

from .views import HubNoteListView, NoteCreateView, NoteDetailView, NoteListView, NoteUpdateView

app_name = "notes"

urlpatterns = [
    path("", NoteListView.as_view(), name="list"),
    path("hubs/", HubNoteListView.as_view(), name="hub_list"),
    path("create/", NoteCreateView.as_view(), name="create"),
    path("<slug:slug>/", NoteDetailView.as_view(), name="detail"),
    path("<slug:slug>/edit/", NoteUpdateView.as_view(), name="edit"),
]
