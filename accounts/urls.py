from django.urls import path

from .views import (
    KnowledgeLoginView,
    KnowledgeLogoutView,
    ProfileDetailView,
    SignupView,
)

app_name = "accounts"

urlpatterns = [
    path("signup/", SignupView.as_view(), name="signup"),
    path("login/", KnowledgeLoginView.as_view(), name="login"),
    path("logout/", KnowledgeLogoutView.as_view(), name="logout"),
    path("profile/", ProfileDetailView.as_view(), name="profile"),
]
