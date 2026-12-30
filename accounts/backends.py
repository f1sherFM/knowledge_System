"""Authentication boundary for the single-owner notebook."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class NotebookOwnerBackend(ModelBackend):
    def user_can_authenticate(self, user):
        # ModelBackend calls this both at login and when loading a session.
        # This also prevents non-owners from signing into Django admin.
        if not super().user_can_authenticate(user):
            return False

        owner = settings.NANDE_OWNER_USERNAME
        if owner:
            return user.get_username() == owner

        # No implicit choice among multiple existing users. Do not select
        # an arbitrary account or change ownership on the operator's behalf.
        active_ids = list(
            get_user_model().objects.filter(is_active=True)
            .order_by("pk")
            .values_list("pk", flat=True)[:2]
        )
        return active_ids == [user.pk]
