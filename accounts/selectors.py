from django.contrib.auth.models import User

from .models import Profile


def get_profile_for_user(*, user: User) -> Profile:
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile
