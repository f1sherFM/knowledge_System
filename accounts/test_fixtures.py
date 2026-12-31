import os
from tempfile import NamedTemporaryFile

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Profile


class FixtureTests(TestCase):
    def test_restore_with_non_matching_sequence_and_preserve_profile_data(self):
        User = get_user_model()
        # Explicit nonmatching keys reproduce loading a user before its real profile.
        throwaway = User.objects.create_user("discarded")
        owner = User.objects.create_user("owner", password="fixture")
        Profile.objects.filter(user=owner).delete()
        p = Profile.objects.create(pk=729, user=owner, bio="Restored bio")
        throwaway.delete()
        with NamedTemporaryFile(suffix=".json", delete=False) as fixture:
            name = fixture.name
        self.addCleanup(os.unlink, name)
        call_command("dumpdata", "auth.user", "accounts.profile", output=name, verbosity=0)
        User.objects.all().delete()
        call_command("loaddata", name, verbosity=0)
        self.assertEqual(Profile.objects.get(user_id=owner.pk).pk, p.pk)
        self.assertTrue(self.client.login(username="owner", password="fixture"))
        self.assertContains(self.client.get(reverse("accounts:profile")), "Restored bio")

    def test_admin_refuses_lone_profile_deletion_and_legacy_missing_recovers(self):
        owner = get_user_model().objects.create_superuser("owner", password="fixture")
        self.client.force_login(owner)
        pk = owner.profile.pk
        self.assertEqual(self.client.post(reverse("admin:accounts_profile_delete", args=[pk]),
                                          {"post": "yes"}).status_code, 403)
        Profile.objects.filter(pk=pk).delete()
        self.assertContains(self.client.get(reverse("accounts:profile")), "owner")
        self.assertEqual(Profile.objects.filter(user=owner).count(), 1)
