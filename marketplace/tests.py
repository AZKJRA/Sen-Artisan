from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from marketplace.models import ServiceCategory, ServiceOffering, ServiceRequest
from marketplace.utils import ensure_platform_defaults


class BookingFlowTests(TestCase):
    def setUp(self):
        ensure_platform_defaults()
        self.client_user = User.objects.create_user(
            username="clienttest",
            password="DemoPass123!",
            role=User.Roles.CLIENT,
            city="Dakar",
        )
        self.artisan_user = User.objects.create_user(
            username="artisantest",
            password="DemoPass123!",
            role=User.Roles.ARTISAN,
            city="Dakar",
        )
        artisan_profile = self.artisan_user.artisan_profile
        artisan_profile.craft = "Plombier"
        artisan_profile.city = "Dakar"
        artisan_profile.latitude = 14.71
        artisan_profile.longitude = -17.46
        artisan_profile.is_verified = True
        artisan_profile.save()
        category = ServiceCategory.objects.get(slug="plomberie")
        self.offering = ServiceOffering.objects.create(
            artisan=artisan_profile,
            category=category,
            title="Depannage express",
            description="Intervention rapide",
            base_price="30000",
        )

    def test_client_can_create_request_with_auto_quote(self):
        self.client.login(username="clienttest", password="DemoPass123!")
        response = self.client.post(
            f"/services/artisans/{self.artisan_user.artisan_profile.slug}/reserver/",
            {
                "category": self.offering.category_id,
                "offering": self.offering.id,
                "title": "Nouvelle fuite",
                "description": "Fuite urgente a la maison",
                "address": "Ouakam",
                "city": "Dakar",
                "latitude": "14.72",
                "longitude": "-17.47",
                "scheduled_for": timezone.now().strftime("%Y-%m-%dT%H:%M"),
                "estimated_budget": "25000",
                "mode": "urgent",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        booking = ServiceRequest.objects.get(title="Nouvelle fuite")
        self.assertEqual(booking.artisan, self.artisan_user)
        self.assertEqual(booking.status, ServiceRequest.Statuses.QUOTED)
        self.assertIsNotNone(booking.quote_amount)

# Create your tests here.
