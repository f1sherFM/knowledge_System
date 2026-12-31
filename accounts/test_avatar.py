"""Exercise the owner-only admin image form with ordinary avatar uploads."""

from io import BytesIO
from tempfile import TemporaryDirectory

from PIL import Image
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(NANDE_OWNER_USERNAME="owner")
class AvatarUploadTests(TestCase):
    def test_owner_can_upload_png_and_jpeg_but_invalid_image_keeps_saved_avatar(self):
        owner = get_user_model().objects.create_superuser(
            username="owner", password="avatar-test-fixture"
        )
        self.client.force_login(owner)
        profile = owner.profile
        change = reverse("admin:accounts_profile_change", args=[profile.pk])

        with TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            for image_format, extension, mime_type in (
                ("PNG", "png", "image/png"),
                ("JPEG", "jpg", "image/jpeg"),
            ):
                with self.subTest(format=image_format):
                    buffer = BytesIO()
                    Image.new("RGB", (16, 16), (40, 100, 140)).save(
                        buffer, format=image_format
                    )
                    upload = SimpleUploadedFile(
                        f"avatar.{extension}", buffer.getvalue(), content_type=mime_type
                    )
                    response = self.client.post(
                        change, {"avatar": upload, "bio": "Owner profile", "_save": "Save"}
                    )
                    self.assertRedirects(
                        response,
                        reverse("admin:accounts_profile_changelist"),
                        fetch_redirect_response=False,
                    )
                    profile.refresh_from_db()
                    with profile.avatar.open("rb") as saved, Image.open(saved) as image:
                        self.assertEqual(image.format, image_format)
                        self.assertEqual(image.size, (16, 16))
                        image.verify()
                    self.assertContains(
                        self.client.get(reverse("accounts:profile")), profile.avatar.url
                    )

            saved_name = profile.avatar.name
            invalid = SimpleUploadedFile(
                "avatar.png", b"not an image", content_type="image/png"
            )
            response = self.client.post(
                change, {"avatar": invalid, "bio": "Unsaved change", "_save": "Save"}
            )
            self.assertEqual(response.status_code, 200)
            self.assertIn("avatar", response.context["adminform"].form.errors)
            profile.refresh_from_db()
            self.assertEqual(profile.avatar.name, saved_name)
            self.assertEqual(profile.bio, "Owner profile")
