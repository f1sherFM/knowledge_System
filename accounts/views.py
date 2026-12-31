from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseForbidden
from django.urls import reverse_lazy
from django.utils.translation import gettext as _
from django.views.generic import DetailView, View

from .forms import KnowledgeAuthenticationForm
from .models import Profile
from .selectors import get_profile_for_user


class SignupView(View):
    """Public enrollment is never an ownership bootstrap mechanism."""

    def dispatch(self, request, *args, **kwargs):
        return HttpResponseForbidden(
            _("Public registration is disabled. Ask the notebook operator "
              "to provision the owner account.")
        )


class KnowledgeLoginView(LoginView):
    authentication_form = KnowledgeAuthenticationForm
    redirect_authenticated_user = True
    template_name = "registration/login.html"


class KnowledgeLogoutView(LogoutView):
    next_page = reverse_lazy("dashboard:home")


class ProfileDetailView(LoginRequiredMixin, DetailView):
    model = Profile
    template_name = "accounts/profile_detail.html"
    context_object_name = "profile"

    def get_object(self, queryset=None):
        return get_profile_for_user(user=self.request.user)
