from django.contrib.auth.models import User
from django.db import transaction

from .models import Profile


@transaction.atomic
def ensure_profile_for_user(*, user: User) -> Profile:
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile


@transaction.atomic
def create_user_account(
    *,
    username: str,
    password: str,
    email: str = "",
) -> User:
    user = User.objects.create_user(
        username=username,
        password=password,
        email=email,
    )
    ensure_profile_for_user(user=user)
    return user
