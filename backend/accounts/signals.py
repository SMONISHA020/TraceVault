from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import UserProfile


@receiver(post_save, sender=User)
def sync_user_profile(sender, instance, created, **kwargs):
    role = UserProfile.ROLE_ADMIN if (instance.is_superuser or instance.is_staff) else UserProfile.ROLE_VIEWER
    profile, created_profile = UserProfile.objects.get_or_create(user=instance)
    if created or created_profile or (instance.is_superuser or instance.is_staff) and profile.role != UserProfile.ROLE_ADMIN:
        if instance.is_superuser or instance.is_staff:
            profile.role = UserProfile.ROLE_ADMIN
        elif created_profile:
            profile.role = role
        profile.save(update_fields=["role"])
