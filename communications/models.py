from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class Conversation(TimeStampedModel):
    service_request = models.OneToOneField(
        "marketplace.ServiceRequest",
        on_delete=models.CASCADE,
        related_name="conversation",
        blank=True,
        null=True,
    )
    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="client_conversations",
    )
    artisan = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="artisan_conversations",
        blank=True,
        null=True,
    )
    title = models.CharField(max_length=160, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.title or f"Conversation #{self.pk}"


class Message(TimeStampedModel):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="messages_sent")
    content = models.TextField()
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.conversation.save(update_fields=["updated_at"])

    def __str__(self):
        return f"{self.sender} -> {self.conversation}"


class Notification(TimeStampedModel):
    class Types(models.TextChoices):
        SYSTEM = "system", "Systeme"
        MESSAGE = "message", "Message"
        BOOKING = "booking", "Reservation"
        PAYMENT = "payment", "Paiement"
        REVIEW = "review", "Avis"

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=120)
    body = models.CharField(max_length=255)
    notification_type = models.CharField(max_length=20, choices=Types.choices, default=Types.SYSTEM)
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.recipient} - {self.title}"

# Create your models here.
