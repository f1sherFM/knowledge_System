from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.template.response import TemplateResponse
from django.views.generic import TemplateView

from .forms import SearchForm
from .selectors import search_notes


class SearchView(LoginRequiredMixin, TemplateView):
    template_name = "search/search_results.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = SearchForm(self.request.GET or None)
        query = ""
        results = search_notes(query="")

        if form.is_valid():
            query = form.cleaned_data["query"]
            results = search_notes(query=query)

        context["form"] = form
        context["query"] = query
        page = Paginator(results, 25).get_page(self.request.GET.get("page"))
        context.update(results=page.object_list, page_obj=page)
        return context

    def render_to_response(self, context, **response_kwargs):
        if self.request.htmx:
            return TemplateResponse(
                self.request,
                "search/partials/search_results_list.html",
                context,
                **response_kwargs,
            )

        return super().render_to_response(context, **response_kwargs)
