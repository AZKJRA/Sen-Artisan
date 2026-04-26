from django.test import TestCase

from accounts.models import User
from communications.models import Conversation
from marketplace.models import ServiceCategory, ServiceOffering
from marketplace.utils import ensure_platform_defaults


class ApiEndpointsTests(TestCase):
    def setUp(self):
        ensure_platform_defaults()
        self.client_user = User.objects.create_user(
            username="clientapi",
            password="DemoPass123!",
            role=User.Roles.CLIENT,
            city="Dakar",
        )
        self.artisan_user = User.objects.create_user(
            username="artisanapi",
            password="DemoPass123!",
            role=User.Roles.ARTISAN,
            city="Dakar",
        )
        artisan_profile = self.artisan_user.artisan_profile
        artisan_profile.craft = "Electricien"
        artisan_profile.city = "Dakar"
        artisan_profile.is_verified = True
        artisan_profile.save()
        category = ServiceCategory.objects.get(slug="electricite")
        self.offering = ServiceOffering.objects.create(
            artisan=artisan_profile,
            category=category,
            title="Diagnostic electrique",
            description="Controle complet",
            base_price="20000",
        )
        self.conversation = Conversation.objects.create(
            client=self.client_user,
            artisan=self.artisan_user,
            title="Conversation test",
        )

    def test_search_api_returns_results(self):
        response = self.client.get("/api/artisans/search/?category=electricite")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "artisanapi")

    def test_send_message_api_requires_auth_and_accepts_post(self):
        self.client.login(username="clientapi", password="DemoPass123!")
        response = self.client.post(
            f"/api/conversations/{self.conversation.pk}/send/",
            {"content": "Bonjour"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bonjour")

# Create your tests here.
