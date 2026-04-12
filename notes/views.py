from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404, HttpResponseRedirect
from django.urls import reverse
from django.views.generic import DetailView, FormView, ListView

from .forms import NoteForm
from .models import Note
from .selectors import get_note_by_slug, get_recent_notes
from .services import create_note, update_note


class NoteListView(LoginRequiredMixin, ListView):
    context_object_name = "notes"
    template_name = "notes/note_list.html"

    def get_queryset(self):
        return get_recent_notes()


class NoteDetailView(LoginRequiredMixin, DetailView):
    context_object_name = "note"
    model = Note
    template_name = "notes/note_detail.html"

    def get_object(self, queryset=None):
        try:
            return get_note_by_slug(slug=self.kwargs["slug"])
        except Note.DoesNotExist as exc:
            raise Http404 from exc


class NoteCreateView(LoginRequiredMixin, FormView):
    form_class = NoteForm
    template_name = "notes/note_form.html"

    def form_valid(self, form):
        note = create_note(**form.cleaned_data)
        messages.success(self.request, "Note created.")
        return HttpResponseRedirect(reverse("notes:detail", kwargs={"slug": note.slug}))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Create Note"
        context["submit_label"] = "Create note"
        return context


class NoteUpdateView(LoginRequiredMixin, FormView):
    form_class = NoteForm
    template_name = "notes/note_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.note = get_note_by_slug(slug=self.kwargs["slug"])
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        return {
            "title": self.note.title,
            "content": self.note.content,
            "note_type": self.note.note_type,
            "is_pinned": self.note.is_pinned,
        }

    def form_valid(self, form):
        note = update_note(note=self.note, **form.cleaned_data)
        messages.success(self.request, "Note updated.")
        return HttpResponseRedirect(reverse("notes:detail", kwargs={"slug": note.slug}))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["note"] = self.note
        context["page_title"] = f"Edit {self.note.title}"
        context["submit_label"] = "Save note"
        return context
