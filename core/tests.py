from django.test import TestCase

from marketplace.utils import ensure_platform_defaults


class HomePageTests(TestCase):
    def setUp(self):
        ensure_platform_defaults()

    def test_home_page_returns_success(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sen Artisan")

# Create your tests here.
