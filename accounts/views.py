from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseRedirect
from django.urls import reverse, reverse_lazy
from django.views.generic import DetailView, FormView

from .forms import KnowledgeAuthenticationForm, SignupForm
from .models import Profile
from .selectors import get_profile_for_user
from .services import create_user_account


class SignupView(FormView):
    form_class = SignupForm
    template_name = "accounts/signup.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return HttpResponseRedirect(reverse("accounts:profile"))
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = create_user_account(
            username=form.cleaned_data["username"],
            email=form.cleaned_data["email"],
            password=form.cleaned_data["password1"],
        )
        login(self.request, user)
        messages.success(self.request, "Your account is ready.")
        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self) -> str:
        return reverse("accounts:profile")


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
