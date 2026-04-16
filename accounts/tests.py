from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Profile


class AccountsFlowTests(TestCase):
    def test_profile_is_auto_created_for_new_user(self):
        user = User.objects.create_user(username="kiril", password="secret12345")

        self.assertTrue(Profile.objects.filter(user=user).exists())

    def test_signup_creates_user_profile_and_logs_user_in(self):
        response = self.client.post(
            reverse("accounts:signup"),
            {
                "username": "nande",
                "email": "nande@example.com",
                "password1": "safe-password-123",
                "password2": "safe-password-123",
            },
        )

        self.assertRedirects(response, reverse("accounts:profile"))
        user = User.objects.get(username="nande")
        self.assertTrue(Profile.objects.filter(user=user).exists())
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_login_logout_and_profile_page_work(self):
        User.objects.create_user(username="reader", password="secret12345")

        login_response = self.client.post(
            reverse("accounts:login"),
            {
                "username": "reader",
                "password": "secret12345",
            },
        )
        self.assertEqual(login_response.status_code, 302)

        profile_response = self.client.get(reverse("accounts:profile"))
        self.assertContains(profile_response, "reader")

        logout_response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(logout_response, reverse("dashboard:home"), fetch_redirect_response=False)

        home_response = self.client.get(reverse("dashboard:home"))
        self.assertRedirects(home_response, f"{reverse('accounts:login')}?next={reverse('dashboard:home')}")
