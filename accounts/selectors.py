from django.contrib.auth.models import User

from .models import Profile


def get_profile_for_user(*, user: User) -> Profile:
    return Profile.objects.select_related("user").get(user=user)
