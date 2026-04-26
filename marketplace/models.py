import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from core.models import TimeStampedModel


class PlatformConfiguration(TimeStampedModel):
    name = models.CharField(max_length=40, unique=True, default="default")
    site_name = models.CharField(max_length=120, default="Sen Artisan Premium")
    default_commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("10.00"))
    emergency_fee_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("15.00"))
    distance_fee_per_km = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("500.00"))
    loyalty_points_per_completed_service = models.PositiveIntegerField(default=25)
    support_phone = models.CharField(max_length=30, default="+221 77 000 00 00")
    support_email = models.EmailField(default="support@senartisan.sn")
    currency = models.CharField(max_length=10, default="FCFA")

    @classmethod
    def load(cls):
        config, _ = cls.objects.get_or_create(name="default")
        return config

    def __str__(self):
        return self.site_name


class ServiceCategory(TimeStampedModel):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=80, default="bi-tools")
    accent_color = models.CharField(max_length=40, default="#60a5fa")
    base_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("10000"))
    is_featured = models.BooleanField(default=False)

    class Meta:
        verbose_name_plural = "Service categories"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ServiceOffering(TimeStampedModel):
    artisan = models.ForeignKey("accounts.ArtisanProfile", on_delete=models.CASCADE, related_name="offerings")
    category = models.ForeignKey(ServiceCategory, on_delete=models.CASCADE, related_name="offerings")
    title = models.CharField(max_length=160)
    description = models.TextField()
    base_price = models.DecimalField(max_digits=12, decimal_places=2)
    duration_hours = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal("1.0"))
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_featured", "title"]

    def __str__(self):
        return f"{self.artisan.user.username} - {self.title}"


class ServiceRequest(TimeStampedModel):
    class Modes(models.TextChoices):
        STANDARD = "standard", "Standard"
        URGENT = "urgent", "Urgence"

    class Statuses(models.TextChoices):
        PENDING = "pending", "En attente"
        AWAITING_QUOTE = "awaiting_quote", "En attente de devis"
        QUOTED = "quoted", "Devise"
        CONFIRMED = "confirmed", "Confirme"
        IN_PROGRESS = "in_progress", "En cours"
        COMPLETED = "completed", "Termine"
        CANCELLED = "cancelled", "Annule"

    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="service_requests")
    artisan = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="assigned_requests",
        blank=True,
        null=True,
    )
    category = models.ForeignKey(ServiceCategory, on_delete=models.PROTECT, related_name="requests")
    offering = models.ForeignKey(ServiceOffering, on_delete=models.SET_NULL, blank=True, null=True, related_name="requests")
    title = models.CharField(max_length=180)
    description = models.TextField()
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=120)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    mode = models.CharField(max_length=20, choices=Modes.choices, default=Modes.STANDARD)
    status = models.CharField(max_length=30, choices=Statuses.choices, default=Statuses.PENDING)
    scheduled_for = models.DateTimeField(blank=True, null=True)
    estimated_budget = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    quote_amount = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("10.00"))
    tracking_code = models.CharField(max_length=32, unique=True, blank=True)
    distance_km = models.DecimalField(max_digits=8, decimal_places=1, blank=True, null=True)
    is_paid = models.BooleanField(default=False)
    loyalty_rewarded = models.BooleanField(default=False)
    started_at = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def total_amount(self):
        if self.quote_amount:
            return self.quote_amount
        if self.estimated_budget:
            return self.estimated_budget
        return Decimal("0")

    @property
    def commission_amount(self):
        return (self.total_amount * self.commission_rate) / Decimal("100")

    @property
    def artisan_net_amount(self):
        return self.total_amount - self.commission_amount

    def save(self, *args, **kwargs):
        previous_status = None
        if self.pk:
            previous_status = ServiceRequest.objects.filter(pk=self.pk).values_list("status", flat=True).first()
        if not self.tracking_code:
            self.tracking_code = uuid.uuid4().hex[:12].upper()
        if not self.commission_rate:
            self.commission_rate = PlatformConfiguration.load().default_commission_rate
        if self.status == self.Statuses.IN_PROGRESS and not self.started_at:
            self.started_at = timezone.now()
        if self.status == self.Statuses.COMPLETED and not self.completed_at:
            self.completed_at = timezone.now()
        super().save(*args, **kwargs)

        if self.status == self.Statuses.COMPLETED and self.is_paid and not self.loyalty_rewarded:
            from accounts.models import ClientProfile

            config = PlatformConfiguration.load()
            profile = ClientProfile.objects.filter(user=self.client).first()
            if profile:
                profile.loyalty_points += config.loyalty_points_per_completed_service
                profile.save(update_fields=["loyalty_points", "updated_at"])
            self.loyalty_rewarded = True
            super().save(update_fields=["loyalty_rewarded", "updated_at"])
        if previous_status != self.status and self.status == self.Statuses.COMPLETED and self.artisan:
            artisan_profile = getattr(self.artisan, "artisan_profile", None)
            if artisan_profile:
                artisan_profile.completed_jobs = artisan_profile.completed_jobs + 1
                artisan_profile.save(update_fields=["completed_jobs", "updated_at"])

    def __str__(self):
        return f"{self.title} - {self.client.username}"


class Quote(TimeStampedModel):
    service_request = models.OneToOneField(ServiceRequest, on_delete=models.CASCADE, related_name="quote")
    proposed_amount = models.DecimalField(max_digits=12, decimal_places=2)
    materials_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    labor_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    distance_fee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    urgency_fee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    estimated_hours = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal("1.0"))
    breakdown = models.TextField(blank=True)
    valid_until = models.DateTimeField(blank=True, null=True)
    accepted_at = models.DateTimeField(blank=True, null=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.service_request.quote_amount = self.proposed_amount
        if self.service_request.status in {ServiceRequest.Statuses.PENDING, ServiceRequest.Statuses.AWAITING_QUOTE}:
            self.service_request.status = ServiceRequest.Statuses.QUOTED
        self.service_request.save(update_fields=["quote_amount", "status", "updated_at"])

    def __str__(self):
        return f"Devis #{self.service_request_id}"


class Review(TimeStampedModel):
    service_request = models.OneToOneField(ServiceRequest, on_delete=models.CASCADE, related_name="review")
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews_written")
    artisan = models.ForeignKey("accounts.ArtisanProfile", on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField()

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.artisan.update_rating()

    def __str__(self):
        return f"{self.artisan} - {self.rating}/5"


class PaymentTransaction(TimeStampedModel):
    class Methods(models.TextChoices):
        WAVE = "wave", "Wave"
        ORANGE = "orange_money", "Orange Money"
        CASH = "cash", "Cash"
        CARD = "card", "Carte"

    class Statuses(models.TextChoices):
        PENDING = "pending", "En attente"
        PAID = "paid", "Paye"
        FAILED = "failed", "Echec"
        REFUNDED = "refunded", "Rembourse"

    service_request = models.ForeignKey(ServiceRequest, on_delete=models.CASCADE, related_name="payments")
    method = models.CharField(max_length=20, choices=Methods.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    commission_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    provider_reference = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=Statuses.choices, default=Statuses.PENDING)
    paid_at = models.DateTimeField(blank=True, null=True)

    def save(self, *args, **kwargs):
        if self.status == self.Statuses.PAID and not self.paid_at:
            self.paid_at = timezone.now()
        super().save(*args, **kwargs)
        if self.status == self.Statuses.PAID and not self.service_request.is_paid:
            self.service_request.is_paid = True
            if self.service_request.status == ServiceRequest.Statuses.QUOTED:
                self.service_request.status = ServiceRequest.Statuses.CONFIRMED
            self.service_request.save(update_fields=["is_paid", "status", "updated_at"])

    def __str__(self):
        return f"{self.get_method_display()} - {self.amount}"


class TrackingUpdate(TimeStampedModel):
    class Stages(models.TextChoices):
        REQUESTED = "requested", "Demande recue"
        QUOTED = "quoted", "Devis disponible"
        CONFIRMED = "confirmed", "Mission confirmee"
        ON_THE_WAY = "on_the_way", "En route"
        STARTED = "started", "Intervention demarree"
        COMPLETED = "completed", "Mission terminee"

    service_request = models.ForeignKey(ServiceRequest, on_delete=models.CASCADE, related_name="tracking_updates")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True)
    stage = models.CharField(max_length=20, choices=Stages.choices)
    note = models.CharField(max_length=255, blank=True)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.service_request} - {self.get_stage_display()}"

# Create your models here.
