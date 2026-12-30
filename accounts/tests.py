from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Profile


class AccountsFlowTests(TestCase):
    def test_profile_is_auto_created_for_new_user(self):
        user = User.objects.create_user(username="kiril", password="secret12345")

        self.assertTrue(Profile.objects.filter(user=user).exists())

    @override_settings(NANDE_OWNER_USERNAME="")
    def test_signup_is_closed_even_before_bootstrap(self):
        response = self.client.post(
            reverse("accounts:signup"),
            {
                "username": "nande",
                "email": "nande@example.com",
                "password1": "safe-password-123",
                "password2": "safe-password-123",
            },
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get(reverse("accounts:signup")).status_code, 403)
        self.assertFalse(User.objects.filter(username="nande").exists())
        self.assertNotIn("_auth_user_id", self.client.session)

    @override_settings(NANDE_OWNER_USERNAME="")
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


@override_settings(NANDE_OWNER_USERNAME="", NANDE_SUMMARY_TOKEN="")
class NotebookAdmissionTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="fixture-owner-pass")
        self.note = self._note()

    def _note(self):
        from notes.services import create_note

        return create_note(title="Fixture note", content="Original body", tags_input="fixture")

    def test_provisioned_owner_can_use_notebook_and_enrollment_is_closed(self):
        self.assertTrue(self.client.login(username="owner", password="fixture-owner-pass"))
        self.assertContains(self.client.get(reverse("notes:list")), self.note.title)
        self.client.logout()
        self.assertEqual(self.client.post(reverse("accounts:signup"), {}).status_code, 403)
        self.assertEqual(User.objects.count(), 1)

    def test_no_owner_is_selected_when_multiple_active_users_exist(self):
        second = User.objects.create_superuser(username="other", password="fixture-other-pass")
        self.assertFalse(self.client.login(username="owner", password="fixture-owner-pass"))
        self.assertFalse(self.client.login(username="other", password="fixture-other-pass"))
        with self.settings(NANDE_OWNER_USERNAME="owner"):
            self.assertTrue(self.client.login(username="owner", password="fixture-owner-pass"))
            self.assertContains(self.client.get(reverse("notes:list")), self.note.title)
        # Re-evaluate the session once the configuration is ambiguous again.
        self.assertEqual(self.client.get(reverse("notes:list")).status_code, 302)
        self.assertTrue(User.objects.filter(pk=second.pk).exists())

    def test_nonowners_denied_on_notebook_routes_and_admin(self):
        other = User.objects.create_superuser(username="other", password="fixture-other-pass")
        with self.settings(NANDE_OWNER_USERNAME="owner"):
            self.assertFalse(self.client.login(username="other", password="fixture-other-pass"))
            # Even a session created by an old flow must not bypass admission.
            self.client.force_login(other)
            for url in [
                reverse("dashboard:home"),
                reverse("notes:list"),
                reverse("notes:hub_list"),
                reverse("notes:detail", kwargs={"slug": self.note.slug}),
                reverse("notes:edit", kwargs={"slug": self.note.slug}),
                reverse("notes:create"),
                reverse("search:results"),
                reverse("tags:detail", kwargs={"slug": "fixture"}),
                reverse("admin:index"),
            ]:
                with self.subTest(url=url):
                    self.assertEqual(self.client.get(url).status_code, 302)
            self.assertEqual(self.client.post(reverse("notes:create"), {
                "title": "Blocked", "note_type": "standard",
            }).status_code, 302)
            self.note.refresh_from_db()
            self.assertEqual(self.note.content, "Original body")
            self.assertEqual(self.note.__class__.objects.count(), 1)

    def test_inactive_accounts_do_not_count_in_single_owner_fallback(self):
        User.objects.create_user(username="inactive", password="fixture-pass", is_active=False)
        self.assertTrue(self.client.login(username="owner", password="fixture-owner-pass"))
        self.owner.is_active = False
        self.owner.save(update_fields=["is_active"])
        self.assertEqual(self.client.get(reverse("notes:list")).status_code, 302)

    def test_missing_explicit_owner_does_not_fall_back_to_existing_user(self):
        with self.settings(NANDE_OWNER_USERNAME="missing"):
            self.assertFalse(self.client.login(username="owner", password="fixture-owner-pass"))
