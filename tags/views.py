from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.http import Http404
from django.views.generic import DetailView

from .models import Tag
from .selectors import get_notes_by_tag, get_tag_by_slug


class TagDetailView(LoginRequiredMixin, DetailView):
    context_object_name = "tag"
    model = Tag
    template_name = "tags/tag_detail.html"

    def get_object(self, queryset=None):
        try:
            return get_tag_by_slug(slug=self.kwargs["slug"])
        except Tag.DoesNotExist as exc:
            raise Http404 from exc

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        page = Paginator(get_notes_by_tag(tag=self.object), 25).get_page(self.request.GET.get("page"))
        context.update(notes=page.object_list, page_obj=page)
        return context
