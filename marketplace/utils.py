from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from django.utils.text import slugify

from core.utils import haversine_distance

from .models import PlatformConfiguration, Quote, ServiceCategory, ServiceOffering, ServiceRequest


DEFAULT_CATEGORIES = [
    {
        "name": "Plomberie",
        "description": "Depannage, installation et maintenance des reseaux d'eau.",
        "icon": "bi-droplet-half",
        "base_price": Decimal("18000"),
        "accent_color": "#38bdf8",
        "is_featured": True,
    },
    {
        "name": "Electricite",
        "description": "Installation, diagnostic et depannage electrique.",
        "icon": "bi-lightning-charge-fill",
        "base_price": Decimal("22000"),
        "accent_color": "#94a3b8",
        "is_featured": True,
    },
    {
        "name": "Maconnerie",
        "description": "Renovation, gros oeuvre et finitions premium.",
        "icon": "bi-building-gear",
        "base_price": Decimal("35000"),
        "accent_color": "#60a5fa",
        "is_featured": True,
    },
    {
        "name": "Menuiserie",
        "description": "Meubles sur mesure, amenagements et reparations.",
        "icon": "bi-hammer",
        "base_price": Decimal("25000"),
        "accent_color": "#cbd5e1",
        "is_featured": False,
    },
    {
        "name": "Services administratifs",
        "description": "Aide administrative, formalites et accompagnement.",
        "icon": "bi-file-earmark-text-fill",
        "base_price": Decimal("12000"),
        "accent_color": "#7dd3fc",
        "is_featured": False,
    },
]


def ensure_platform_defaults():
    PlatformConfiguration.load()
    for item in DEFAULT_CATEGORIES:
        slug = slugify(item["name"])
        ServiceCategory.objects.filter(name=item["name"], slug="").update(slug=slug)
        ServiceCategory.objects.update_or_create(
            slug=slug,
            defaults={**item, "slug": slug},
        )


def calculate_distance_for_request(artisan_profile, latitude, longitude):
    distance = haversine_distance(artisan_profile.latitude, artisan_profile.longitude, latitude, longitude)
    return Decimal(str(distance or 0))


def build_quote_payload(category, offering=None, urgent=False, distance_km=None):
    config = PlatformConfiguration.load()
    base_price = offering.base_price if offering else category.base_price
    labor_cost = Decimal(base_price)
    materials_cost = labor_cost * Decimal("0.35")
    distance_fee = Decimal("0")
    if distance_km:
        distance_fee = Decimal(distance_km) * config.distance_fee_per_km
    urgency_fee = Decimal("0")
    if urgent:
        urgency_fee = (labor_cost * config.emergency_fee_percent) / Decimal("100")
    total = labor_cost + materials_cost + distance_fee + urgency_fee
    return {
        "proposed_amount": total.quantize(Decimal("0.01")),
        "materials_cost": materials_cost.quantize(Decimal("0.01")),
        "labor_cost": labor_cost.quantize(Decimal("0.01")),
        "distance_fee": distance_fee.quantize(Decimal("0.01")),
        "urgency_fee": urgency_fee.quantize(Decimal("0.01")),
        "estimated_hours": getattr(offering, "duration_hours", Decimal("2.0")),
        "valid_until": timezone.now() + timedelta(days=7),
    }


def create_or_refresh_quote(service_request):
    urgent = service_request.mode == ServiceRequest.Modes.URGENT
    payload = build_quote_payload(
        category=service_request.category,
        offering=service_request.offering,
        urgent=urgent,
        distance_km=service_request.distance_km,
    )
    quote, _ = Quote.objects.update_or_create(
        service_request=service_request,
        defaults={
            **payload,
            "breakdown": "Calcul automatique selon le metier, le niveau d'urgence, les frais de deplacement et le bareme premium.",
        },
    )
    return quote


def nearby_artisans(queryset, latitude=None, longitude=None):
    artisans = list(queryset)
    for artisan in artisans:
        artisan.distance_km = haversine_distance(latitude, longitude, artisan.latitude, artisan.longitude)
    artisans.sort(
        key=lambda item: (
            item.distance_km is None,
            item.distance_km if item.distance_km is not None else 9999,
            -float(item.average_rating),
        )
    )
    return artisans
