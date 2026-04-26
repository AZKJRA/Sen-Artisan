from decimal import Decimal
from math import asin, cos, radians, sin, sqrt


TRANSLATIONS = {
    "fr": {
        "app_name": "Sen Artisan",
        "nav_home": "Accueil",
        "nav_search": "Trouver un artisan",
        "nav_dashboard": "Dashboard",
        "nav_messages": "Messagerie",
        "nav_login": "Connexion",
        "nav_register": "Inscription",
        "hero_title": "Le reseau premium des artisans fiables au Senegal",
        "hero_subtitle": "Recherchez, comparez, reservez et payez des professionnels verifies en toute confiance.",
        "hero_cta_primary": "Lancer une recherche",
        "hero_cta_secondary": "Devenir artisan partenaire",
        "trusted_label": "Artisans verifies",
        "premium_experience": "Experience premium",
        "book_now": "Reserver maintenant",
        "quote_now": "Obtenir un devis",
        "urgent_mode": "Mode urgence",
        "real_time_chat": "Chat en temps reel",
        "client_dashboard": "Dashboard client",
        "artisan_dashboard": "Dashboard artisan",
        "admin_dashboard": "Pilotage admin",
        "search_placeholder": "Metier, besoin ou artisan...",
        "city_placeholder": "Ville ou quartier",
        "language": "Langue",
        "footer_tagline": "La plateforme haut de gamme pour connecter clients et artisans au Senegal.",
    },
    "wo": {
        "app_name": "Sen Artisan",
        "nav_home": "Keur",
        "nav_search": "Seet liggeykat",
        "nav_dashboard": "Tablo",
        "nav_messages": "Waxandoo",
        "nav_login": "Dugg",
        "nav_register": "Bindu",
        "hero_title": "Réseau premium bu artisans yu woor ci Senegaal",
        "hero_subtitle": "Seetal, jappale, teer ak fey profesionele yu ñu seetlu ba woor.",
        "hero_cta_primary": "Tambali seet",
        "hero_cta_secondary": "Nekkal artisan partner",
        "trusted_label": "Artisans yu ñu wooral",
        "premium_experience": "Experience premium",
        "book_now": "Teral leegi",
        "quote_now": "Jot devis",
        "urgent_mode": "Mode urgence",
        "real_time_chat": "Chat ci jamono ji",
        "client_dashboard": "Tablo client",
        "artisan_dashboard": "Tablo artisan",
        "admin_dashboard": "Tablo admin",
        "search_placeholder": "Metier walla soxla...",
        "city_placeholder": "Dekk walla quartier",
        "language": "Lakk",
        "footer_tagline": "Platforme premium bi di boole clients ak artisans ci Senegaal.",
    },
}


def get_language(request):
    if request is None:
        return "fr"
    if hasattr(request, "session"):
        language = request.session.get("lang")
        if language:
            return language
    if getattr(request, "user", None) and request.user.is_authenticated:
        return request.user.preferred_language or "fr"
    return "fr"


def translate(key, language="fr"):
    if language not in TRANSLATIONS:
        language = "fr"
    return TRANSLATIONS[language].get(key, TRANSLATIONS["fr"].get(key, key))


def haversine_distance(lat1, lon1, lat2, lon2):
    if None in {lat1, lon1, lat2, lon2}:
        return None
    radius_km = 6371
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(a))
    return round(radius_km * c, 1)


def percent(value, rate):
    return (Decimal(value) * Decimal(rate)) / Decimal("100")
