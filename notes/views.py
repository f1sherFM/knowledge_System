from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.views.generic import DetailView, FormView, ListView

from .forms import NoteForm
from .models import Note
from .selectors import get_hub_notes, get_note_by_slug, get_recent_notes
from .services import create_note, update_note
from links.selectors import get_note_backlinks, get_note_links, get_unlinked_mentions
from tags.selectors import get_note_tags


class NoteListView(LoginRequiredMixin, ListView):
    context_object_name = "notes"
    template_name = "notes/note_list.html"

    def get_queryset(self):
        return get_recent_notes()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["hub_count"] = get_hub_notes().count()
        return context


class HubNoteListView(LoginRequiredMixin, ListView):
    context_object_name = "notes"
    template_name = "notes/hub_note_list.html"

    def get_queryset(self):
        return get_hub_notes()


class NoteDetailView(LoginRequiredMixin, DetailView):
    context_object_name = "note"
    model = Note
    template_name = "notes/note_detail.html"

    def get_object(self, queryset=None):
        try:
            return get_note_by_slug(slug=self.kwargs["slug"])
        except Note.DoesNotExist as exc:
            raise Http404 from exc

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["outgoing_links"] = get_note_links(note=self.object)
        context["backlinks"] = get_note_backlinks(note=self.object)
        context["unlinked_mentions"] = get_unlinked_mentions(note=self.object)
        context["is_hub_note"] = self.object.note_type == Note.NoteType.HUB
        return context


class NoteCreateView(LoginRequiredMixin, FormView):
    form_class = NoteForm
    template_name = "notes/note_form.html"

    def form_valid(self, form):
        note = create_note(**form.cleaned_data)
        messages.success(self.request, "Note created.")
        detail_url = reverse("notes:detail", kwargs={"slug": note.slug})

        if self.request.htmx:
            response = HttpResponse(status=204)
            response["HX-Redirect"] = detail_url
            return response

        return HttpResponseRedirect(detail_url)

    def form_invalid(self, form):
        if self.request.htmx:
            return render(
                self.request,
                "notes/partials/note_form_card.html",
                self.get_context_data(form=form),
                status=422,
            )

        return super().form_invalid(form)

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
            "tags_input": ", ".join(get_note_tags(note=self.note).values_list("name", flat=True)),
            "is_pinned": self.note.is_pinned,
        }

    def form_valid(self, form):
        note = update_note(note=self.note, **form.cleaned_data)
        messages.success(self.request, "Note updated.")
        detail_url = reverse("notes:detail", kwargs={"slug": note.slug})

        if self.request.htmx:
            response = HttpResponse(status=204)
            response["HX-Redirect"] = detail_url
            return response

        return HttpResponseRedirect(detail_url)

    def form_invalid(self, form):
        if self.request.htmx:
            return render(
                self.request,
                "notes/partials/note_form_card.html",
                self.get_context_data(form=form),
                status=422,
            )

        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["note"] = self.note
        context["page_title"] = f"Edit {self.note.title}"
        context["submit_label"] = "Save note"
        return context
