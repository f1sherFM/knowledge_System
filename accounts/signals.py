from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

from .services import ensure_profile_for_user


@receiver(post_save, sender=User)
def create_profile_for_new_user(sender, instance: User, created: bool, raw: bool, **kwargs) -> None:
    if created and not raw:
        ensure_profile_for_user(user=instance)
