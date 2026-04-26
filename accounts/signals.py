from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import ArtisanProfile, ClientProfile, User


@receiver(post_save, sender=User)
def sync_profiles(sender, instance, created, **kwargs):
    if instance.role == User.Roles.ARTISAN:
        ArtisanProfile.objects.get_or_create(user=instance)
    elif instance.role == User.Roles.CLIENT:
        ClientProfile.objects.get_or_create(user=instance)

    if created and instance.role == User.Roles.ADMIN:
        instance.is_staff = True
        instance.save(update_fields=["is_staff"])
