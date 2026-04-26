from accounts.models import ArtisanProfile
from marketplace.models import PlatformConfiguration, ServiceCategory
from marketplace.utils import ensure_platform_defaults


def platform_context(request):
    ensure_platform_defaults()
    language = request.session.get("lang")
    if not language and getattr(request.user, "is_authenticated", False):
        language = request.user.preferred_language
    language = language or "fr"
    return {
        "platform_config": PlatformConfiguration.load(),
        "nav_categories": ServiceCategory.objects.order_by("name")[:8],
        "verified_artisans_count": ArtisanProfile.objects.filter(is_verified=True).count(),
        "active_language": language,
        "supported_languages": [("fr", "Francais"), ("wo", "Wolof")],
    }
