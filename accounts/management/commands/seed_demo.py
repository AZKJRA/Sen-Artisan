from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import ArtisanProfile, ClientProfile, User
from communications.models import Conversation, Message, Notification
from marketplace.models import (
    PaymentTransaction,
    PlatformConfiguration,
    Quote,
    Review,
    ServiceCategory,
    ServiceOffering,
    ServiceRequest,
    TrackingUpdate,
)
from marketplace.utils import ensure_platform_defaults


class Command(BaseCommand):
    help = "Charge un jeu de donnees de demonstration premium."

    def handle(self, *args, **options):
        ensure_platform_defaults()
        PlatformConfiguration.load()

        admin, _ = User.objects.get_or_create(
            username="admin",
            defaults={
                "first_name": "Admin",
                "last_name": "Platform",
                "email": "admin@senartisan.sn",
                "role": User.Roles.ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        admin.set_password("AdminPass123!")
        admin.save()

        artisan, created = User.objects.get_or_create(
            username="artisan_demo",
            defaults={
                "first_name": "Moussa",
                "last_name": "Ndiaye",
                "email": "artisan@senartisan.sn",
                "role": User.Roles.ARTISAN,
                "phone": "+221770000001",
                "city": "Dakar",
            },
        )
        artisan.set_password("DemoPass123!")
        artisan.save()

        client, _ = User.objects.get_or_create(
            username="client_demo",
            defaults={
                "first_name": "Awa",
                "last_name": "Diop",
                "email": "client@senartisan.sn",
                "role": User.Roles.CLIENT,
                "phone": "+221770000002",
                "city": "Dakar",
            },
        )
        client.set_password("DemoPass123!")
        client.save()

        artisan_profile = artisan.artisan_profile
        artisan_profile.craft = "Plombier"
        artisan_profile.headline = "Plombier premium - interventions rapides a Dakar"
        artisan_profile.bio = "Expert plomberie, depannage urgent, renovation et maintenance."
        artisan_profile.skills = "depannage, installation, renovation, fuite"
        artisan_profile.experience_years = 8
        artisan_profile.city = "Dakar"
        artisan_profile.neighborhood = "Mermoz"
        artisan_profile.address = "Mermoz, Dakar"
        artisan_profile.latitude = 14.7167
        artisan_profile.longitude = -17.4677
        artisan_profile.hourly_rate = Decimal("18000")
        artisan_profile.is_verified = True
        artisan_profile.is_available = True
        artisan_profile.average_rating = Decimal("4.80")
        artisan_profile.completed_jobs = 28
        artisan_profile.save()

        client_profile = client.client_profile
        client_profile.city = "Dakar"
        client_profile.address = "Almadies, Dakar"
        client_profile.latitude = 14.7430
        client_profile.longitude = -17.5120
        client_profile.loyalty_points = 120
        client_profile.save()

        plomberie = ServiceCategory.objects.get(slug="plomberie")
        offering, _ = ServiceOffering.objects.get_or_create(
            artisan=artisan_profile,
            category=plomberie,
            title="Depannage plomberie express",
            defaults={
                "description": "Intervention rapide en cas de fuite ou panne critique.",
                "base_price": Decimal("35000"),
                "duration_hours": Decimal("2.5"),
                "is_featured": True,
            },
        )

        request_obj, _ = ServiceRequest.objects.get_or_create(
            client=client,
            artisan=artisan,
            category=plomberie,
            offering=offering,
            title="Fuite d'eau dans la cuisine",
            defaults={
                "description": "Reparer une fuite sous evier et verifier l'installation.",
                "city": "Dakar",
                "address": "Almadies, Dakar",
                "latitude": 14.7430,
                "longitude": -17.5120,
                "mode": ServiceRequest.Modes.URGENT,
                "status": ServiceRequest.Statuses.CONFIRMED,
                "scheduled_for": timezone.now() + timedelta(hours=2),
                "estimated_budget": Decimal("30000"),
                "quote_amount": Decimal("38500"),
                "commission_rate": Decimal("10.00"),
                "is_paid": True,
            },
        )

        Quote.objects.get_or_create(
            service_request=request_obj,
            defaults={
                "proposed_amount": Decimal("38500"),
                "materials_cost": Decimal("10000"),
                "labor_cost": Decimal("22000"),
                "distance_fee": Decimal("1500"),
                "urgency_fee": Decimal("5000"),
                "estimated_hours": Decimal("2.5"),
                "breakdown": "Main d'oeuvre, joints, remplacement flexible et intervention express.",
                "valid_until": timezone.now() + timedelta(days=7),
            },
        )

        PaymentTransaction.objects.get_or_create(
            service_request=request_obj,
            method=PaymentTransaction.Methods.WAVE,
            defaults={
                "amount": Decimal("38500"),
                "commission_amount": Decimal("3850"),
                "provider_reference": "WAVE-DEMO-001",
                "status": PaymentTransaction.Statuses.PAID,
                "paid_at": timezone.now(),
            },
        )

        TrackingUpdate.objects.get_or_create(
            service_request=request_obj,
            stage=TrackingUpdate.Stages.ON_THE_WAY,
            defaults={
                "author": artisan,
                "note": "En route vers le client. Arrivee estimee: 15 minutes.",
                "latitude": 14.7250,
                "longitude": -17.4880,
            },
        )

        Review.objects.get_or_create(
            service_request=request_obj,
            defaults={
                "client": client,
                "artisan": artisan_profile,
                "rating": 5,
                "comment": "Intervention rapide, propre et tres professionnelle.",
            },
        )
        artisan_profile.update_rating()

        conversation, _ = Conversation.objects.get_or_create(
            service_request=request_obj,
            client=client,
            artisan=artisan,
            defaults={"title": "Mission plomberie urgente"},
        )
        Message.objects.get_or_create(
            conversation=conversation,
            sender=client,
            content="Bonjour, la fuite devient urgente. Pouvez-vous venir ce soir ?",
        )
        Message.objects.get_or_create(
            conversation=conversation,
            sender=artisan,
            content="Oui, je suis en route et j'ai deja prepare le materiel necessaire.",
        )
        Notification.objects.get_or_create(
            recipient=artisan,
            title="Nouvelle mission premium",
            body="Une demande urgente a ete confirmee a Dakar.",
            link=f"/services/demandes/{request_obj.pk}/",
            notification_type=Notification.Types.BOOKING,
        )

        if created:
            self.stdout.write(self.style.SUCCESS("Comptes de demonstration crees."))
        self.stdout.write(self.style.SUCCESS("Jeu de donnees demo charge avec succes."))
