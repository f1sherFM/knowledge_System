from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core import signing
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.generic import DetailView, FormView, ListView

from .forms import NoteEditForm, NoteForm
from .models import Note
from .selectors import get_hub_notes, get_note_by_slug, get_recent_notes
from .services import NoteEditConflict, create_note, update_note
from links.selectors import (
    get_note_backlinks, get_note_links, get_unlinked_mentions, get_wikilink_segments,
)
from tags.selectors import get_note_tags


class NoteListView(LoginRequiredMixin, ListView):
    paginate_by = 25
    context_object_name = "notes"
    template_name = "notes/note_list.html"

    def get_queryset(self):
        return get_recent_notes()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["hub_count"] = get_hub_notes().count()
        return context


class HubNoteListView(LoginRequiredMixin, ListView):
    paginate_by = 25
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
        context["outgoing_links"] = list(get_note_links(note=self.object))
        context["body_segments"] = get_wikilink_segments(
            content=self.object.content, links=context["outgoing_links"]
        )
        context["backlinks"] = get_note_backlinks(note=self.object)
        context["unlinked_mentions"] = get_unlinked_mentions(note=self.object)
        context["is_hub_note"] = self.object.note_type == Note.NoteType.HUB
        return context


class NoteCreateView(LoginRequiredMixin, FormView):
    form_class = NoteForm
    template_name = "notes/note_form.html"

    def get_initial(self):
        initial = super().get_initial()
        if self.request.GET.get("type") == Note.NoteType.HUB:
            initial["note_type"] = Note.NoteType.HUB
        return initial

    def form_valid(self, form):
        note = create_note(**form.cleaned_data)
        messages.success(self.request, _("Note created."))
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
                # Only this validation partial is swappable, not arbitrary 4xx responses.
            )

        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = _("Create Note")
        context["submit_label"] = _("Create note")
        return context


class NoteUpdateView(LoginRequiredMixin, FormView):
    form_class = NoteEditForm
    template_name = "notes/note_form.html"
    token_salt = "notes.edit.v1"

    @staticmethod
    def snapshot(note):
        return {
            "id": note.pk,
            "slug": note.slug,
            "created": note.created_at.isoformat(),
            "revision": note.updated_at.isoformat(),
        }

    def get(self, request, *args, **kwargs):
        try:
            self.note = get_note_by_slug(slug=self.kwargs["slug"])
        except Note.DoesNotExist as exc:
            raise Http404 from exc
        return super().get(request, *args, **kwargs)

    def get_initial(self):
        # Django also calls get_initial when building a bound POST form.
        # Never populate a missing or stale submitted snapshot with fresh data.
        if self.request.method != "GET":
            return {}
        return {
            "title": self.note.title,
            "content": self.note.content,
            "note_type": self.note.note_type,
            "tags_input": ", ".join(get_note_tags(note=self.note).values_list("name", flat=True)),
            "is_pinned": self.note.is_pinned,
            "edit_token": signing.dumps(self.snapshot(self.note), salt=self.token_salt),
        }

    def form_valid(self, form):
        token = form.cleaned_data["edit_token"]
        try:
            expected = signing.loads(token, salt=self.token_salt)
            self.note = get_note_by_slug(slug=self.kwargs["slug"])
            if expected != self.snapshot(self.note):
                raise NoteEditConflict
            changes = {
                name: value for name, value in form.cleaned_data.items() if name != "edit_token"
            }
            note = update_note(note=self.note, **changes)
        except (signing.BadSignature, Note.DoesNotExist, NoteEditConflict):
            form.add_error(
                None,
                _("This note changed or was removed after you opened the editor. "
                  "Your draft is below and has not been saved. Copy it before "
                  "reopening the current note in a new editor."),
            )
            return self.render_edit_error(form, conflict=True)

        messages.success(self.request, _("Note updated."))
        detail_url = reverse("notes:detail", kwargs={"slug": note.slug})

        if self.request.htmx:
            response = HttpResponse(status=204)
            response["HX-Redirect"] = detail_url
            return response

        return HttpResponseRedirect(detail_url)

    def render_edit_error(self, form, *, conflict=False):
        if self.request.htmx:
            # The edit form deliberately swaps its validation/conflict state.
            # HTMX's default response handling discards 4xx fragments.
            return render(
                self.request,
                "notes/partials/note_form_card.html",
                self.get_context_data(form=form),
            )
        return self.render_to_response(
            self.get_context_data(form=form), status=409 if conflict else 200
        )

    def form_invalid(self, form):
        if form.has_error("edit_token"):
            # A hidden field still needs visible error feedback.
            form.add_error(
                None,
                _("The edit version is missing or invalid. Copy your draft and reopen the note."),
            )
        return self.render_edit_error(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        note = getattr(self, "note", None)
        context["note"] = note
        context["page_title"] = _("Edit %(title)s") % {"title": note.title} if note else _("Edit note")
        context["submit_label"] = _("Save note")
        return context
