from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from accounts.models import ArtisanProfile
from marketplace.models import Review, ServiceCategory, ServiceRequest
from marketplace.utils import ensure_platform_defaults


def home(request):
    ensure_platform_defaults()
    categories = ServiceCategory.objects.order_by("-is_featured", "name")[:6]
    artisans = (
        ArtisanProfile.objects.select_related("user")
        .filter(is_verified=True)
        .order_by("-average_rating", "-completed_jobs")[:6]
    )
    recent_reviews = Review.objects.select_related("artisan__user", "client").order_by("-created_at")[:5]
    stats = {
        "artisans": ArtisanProfile.objects.filter(is_verified=True).count(),
        "clients": ServiceRequest.objects.values("client").distinct().count(),
        "missions": ServiceRequest.objects.count(),
        "urgent": ServiceRequest.objects.filter(mode=ServiceRequest.Modes.URGENT).count(),
    }
    return render(
        request,
        "core/home.html",
        {
            "categories": categories,
            "artisans": artisans,
            "recent_reviews": recent_reviews,
            "stats": stats,
        },
    )


@require_POST
def set_language(request):
    lang = request.POST.get("lang", "fr")
    if lang not in {"fr", "wo"}:
        lang = "fr"
    request.session["lang"] = lang
    if request.user.is_authenticated:
        request.user.preferred_language = lang
        request.user.save(update_fields=["preferred_language"])
    messages.success(request, "Langue mise a jour.")
    return redirect(request.POST.get("next") or "core:home")

# Create your views here.
