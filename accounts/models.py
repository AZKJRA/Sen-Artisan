from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Avg
from django.utils.text import slugify

from core.models import TimeStampedModel


class User(AbstractUser):
    class Roles(models.TextChoices):
        CLIENT = "client", "Client"
        ARTISAN = "artisan", "Artisan"
        ADMIN = "admin", "Administrateur"

    class Languages(models.TextChoices):
        FRENCH = "fr", "Francais"
        WOLOF = "wo", "Wolof"

    role = models.CharField(max_length=20, choices=Roles.choices, default=Roles.CLIENT)
    phone = models.CharField(max_length=30, blank=True)
    preferred_language = models.CharField(
        max_length=2,
        choices=Languages.choices,
        default=Languages.FRENCH,
    )
    city = models.CharField(max_length=120, blank=True)
    is_phone_verified = models.BooleanField(default=False)
    onboarding_completed = models.BooleanField(default=False)

    @property
    def is_artisan(self):
        return self.role == self.Roles.ARTISAN

    @property
    def is_client(self):
        return self.role == self.Roles.CLIENT

    @property
    def is_platform_admin(self):
        return self.role == self.Roles.ADMIN or self.is_staff or self.is_superuser

    def __str__(self):
        return self.get_full_name() or self.username


class ClientProfile(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="client_profile")
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=120, blank=True)
    diaspora_country = models.CharField(max_length=120, blank=True)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    loyalty_points = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"Client - {self.user}"


class ArtisanProfile(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="artisan_profile")
    slug = models.SlugField(unique=True, blank=True, max_length=180)
    craft = models.CharField(max_length=120, blank=True)
    headline = models.CharField(max_length=160, blank=True)
    bio = models.TextField(blank=True)
    skills = models.TextField(blank=True, help_text="Competences separees par des virgules.")
    experience_years = models.PositiveIntegerField(default=0)
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=120, blank=True)
    neighborhood = models.CharField(max_length=120, blank=True)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    hourly_rate = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("15000"))
    response_time_minutes = models.PositiveIntegerField(default=30)
    service_radius_km = models.PositiveIntegerField(default=25)
    is_verified = models.BooleanField(default=False)
    is_available = models.BooleanField(default=True)
    emergency_available = models.BooleanField(default=True)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("0.00"))
    completed_jobs = models.PositiveIntegerField(default=0)
    portfolio_link = models.URLField(blank=True)
    identity_verified_at = models.DateTimeField(blank=True, null=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f"{self.craft or 'artisan'}-{self.user.username}")
            slug = base
            counter = 1
            while ArtisanProfile.objects.exclude(pk=self.pk).filter(slug=slug).exists():
                counter += 1
                slug = f"{base}-{counter}"
            self.slug = slug
        super().save(*args, **kwargs)

    def update_rating(self):
        from marketplace.models import Review

        avg_rating = Review.objects.filter(artisan=self).aggregate(avg=Avg("rating"))["avg"]
        self.average_rating = Decimal(str(round(avg_rating or 0, 2)))
        self.completed_jobs = Review.objects.filter(artisan=self).count()
        self.save(update_fields=["average_rating", "completed_jobs", "updated_at"])

    def __str__(self):
        return f"{self.user} - {self.craft or 'Artisan'}"


class ArtisanDocument(TimeStampedModel):
    class Types(models.TextChoices):
        CNI = "cni", "CNI"
        DIPLOMA = "diploma", "Diplome"
        CERTIFICATE = "certificate", "Certificat"
        LICENSE = "license", "Autorisation"

    class Statuses(models.TextChoices):
        PENDING = "pending", "En attente"
        APPROVED = "approved", "Approuve"
        REJECTED = "rejected", "Rejete"

    artisan = models.ForeignKey(ArtisanProfile, on_delete=models.CASCADE, related_name="documents")
    doc_type = models.CharField(max_length=30, choices=Types.choices)
    label = models.CharField(max_length=120)
    file = models.FileField(upload_to="artisan_documents/")
    status = models.CharField(max_length=20, choices=Statuses.choices, default=Statuses.PENDING)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="reviewed_documents",
    )
    reviewed_at = models.DateTimeField(blank=True, null=True)
    rejection_reason = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.artisan.user.username} - {self.label}"

# Create your models here.
