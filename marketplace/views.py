from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import ArtisanProfile, User
from communications.models import Conversation, Notification
from marketplace.forms import PaymentTransactionForm, ReviewForm, ServiceRequestForm
from marketplace.models import PaymentTransaction, Review, ServiceCategory, ServiceOffering, ServiceRequest, TrackingUpdate
from marketplace.utils import calculate_distance_for_request, create_or_refresh_quote, ensure_platform_defaults, nearby_artisans


def search_artisans(request):
    ensure_platform_defaults()
    queryset = (
        ArtisanProfile.objects.select_related("user")
        .prefetch_related("offerings", "reviews")
        .filter(is_available=True)
    )
    q = request.GET.get("q", "").strip()
    city = request.GET.get("city", "").strip()
    category_slug = request.GET.get("category", "").strip()

    if q:
        queryset = queryset.filter(
            Q(craft__icontains=q)
            | Q(user__first_name__icontains=q)
            | Q(user__last_name__icontains=q)
            | Q(headline__icontains=q)
            | Q(skills__icontains=q)
        )
    if city:
        queryset = queryset.filter(Q(city__icontains=city) | Q(neighborhood__icontains=city))
    selected_category = None
    if category_slug:
        selected_category = get_object_or_404(ServiceCategory, slug=category_slug)
        queryset = queryset.filter(offerings__category=selected_category)

    latitude = request.GET.get("lat")
    longitude = request.GET.get("lng")
    if request.user.is_authenticated and request.user.role == User.Roles.CLIENT:
        latitude = latitude or request.user.client_profile.latitude
        longitude = longitude or request.user.client_profile.longitude
    latitude = float(latitude) if latitude not in (None, "") else None
    longitude = float(longitude) if longitude not in (None, "") else None

    artisans = nearby_artisans(queryset.distinct(), latitude, longitude)
    categories = ServiceCategory.objects.order_by("name")
    return render(
        request,
        "marketplace/search.html",
        {
            "artisans": artisans,
            "categories": categories,
            "selected_category": selected_category,
            "search_q": q,
            "search_city": city,
        },
    )


def artisan_detail(request, slug):
    artisan = get_object_or_404(ArtisanProfile.objects.select_related("user"), slug=slug)
    offerings = artisan.offerings.filter(is_active=True).select_related("category")
    reviews = artisan.reviews.select_related("client").order_by("-created_at")[:8]

    initial = {"city": artisan.city}
    if request.user.is_authenticated and request.user.role == User.Roles.CLIENT:
        initial.update(
            {
                "city": request.user.client_profile.city or artisan.city,
                "address": request.user.client_profile.address,
                "latitude": request.user.client_profile.latitude,
                "longitude": request.user.client_profile.longitude,
            }
        )
    form = ServiceRequestForm(initial=initial)
    form.fields["offering"].queryset = offerings
    return render(
        request,
        "marketplace/artisan_detail.html",
        {"artisan": artisan, "offerings": offerings, "reviews": reviews, "form": form},
    )


@login_required
def create_request(request, slug=None):
    if request.user.role != User.Roles.CLIENT:
        messages.error(request, "Seuls les clients peuvent creer une reservation.")
        return redirect("dashboard:home")

    artisan = None
    offerings = ServiceOffering.objects.select_related("category", "artisan__user").filter(is_active=True)
    if slug:
        artisan = get_object_or_404(ArtisanProfile.objects.select_related("user"), slug=slug)
        offerings = offerings.filter(artisan=artisan)

    form = ServiceRequestForm(request.POST or None)
    form.fields["offering"].queryset = offerings
    if request.method == "POST" and form.is_valid():
        service_request = form.save(commit=False)
        service_request.client = request.user
        if artisan:
            service_request.artisan = artisan.user
        if service_request.offering and not service_request.artisan:
            service_request.artisan = service_request.offering.artisan.user
        if service_request.artisan and getattr(service_request.artisan, "artisan_profile", None):
            artisan_profile = service_request.artisan.artisan_profile
            if service_request.latitude is not None and service_request.longitude is not None:
                service_request.distance_km = calculate_distance_for_request(
                    artisan_profile,
                    service_request.latitude,
                    service_request.longitude,
                )
        service_request.status = ServiceRequest.Statuses.AWAITING_QUOTE
        service_request.save()
        quote = create_or_refresh_quote(service_request)
        TrackingUpdate.objects.create(
            service_request=service_request,
            author=request.user,
            stage=TrackingUpdate.Stages.REQUESTED,
            note="Nouvelle demande creee via la plateforme premium.",
            latitude=service_request.latitude,
            longitude=service_request.longitude,
        )
        TrackingUpdate.objects.create(
            service_request=service_request,
            author=service_request.artisan,
            stage=TrackingUpdate.Stages.QUOTED,
            note="Devis automatique genere et envoye au client.",
            latitude=getattr(service_request.artisan.artisan_profile, "latitude", None) if service_request.artisan else None,
            longitude=getattr(service_request.artisan.artisan_profile, "longitude", None) if service_request.artisan else None,
        )
        conversation = Conversation.objects.create(
            service_request=service_request,
            client=request.user,
            artisan=service_request.artisan,
            title=f"Mission - {service_request.title}",
        )
        Notification.objects.create(
            recipient=request.user,
            title="Reservation creee",
            body=f"Votre demande '{service_request.title}' a ete enregistree avec un devis automatique.",
            link=f"/services/demandes/{service_request.pk}/",
            notification_type=Notification.Types.BOOKING,
        )
        if service_request.artisan:
            Notification.objects.create(
                recipient=service_request.artisan,
                title="Nouvelle mission a valider",
                body=f"Une nouvelle demande premium vous a ete assignee pour {service_request.city}.",
                link=f"/services/demandes/{service_request.pk}/",
                notification_type=Notification.Types.BOOKING,
            )
        messages.success(
            request,
            f"Reservation enregistree. Devis automatique estime a {quote.proposed_amount:.0f} FCFA.",
        )
        return redirect("marketplace:request_detail", pk=service_request.pk)

    return render(request, "marketplace/request_detail.html", {"request_form": form})


def _check_request_access(user, service_request):
    if user.is_platform_admin:
        return True
    if service_request.client_id == user.id:
        return True
    if service_request.artisan_id == user.id:
        return True
    return False


@login_required
def request_detail(request, pk):
    service_request = get_object_or_404(
        ServiceRequest.objects.select_related("client", "artisan", "category", "offering", "quote")
        .prefetch_related("tracking_updates", "payments"),
        pk=pk,
    )
    if not _check_request_access(request.user, service_request):
        raise Http404

    conversation = Conversation.objects.filter(service_request=service_request).first()
    quote_obj = getattr(service_request, "quote", None)
    has_review = hasattr(service_request, "review")
    review_form = ReviewForm()
    payment_form = PaymentTransactionForm()
    payments_total = service_request.payments.filter(status=PaymentTransaction.Statuses.PAID).aggregate(
        total=Sum("amount")
    )["total"]
    return render(
        request,
        "marketplace/request_detail.html",
        {
            "service_request": service_request,
            "quote_obj": quote_obj,
            "has_review": has_review,
            "conversation": conversation,
            "review_form": review_form,
            "payment_form": payment_form,
            "payments_total": payments_total or 0,
        },
    )


@login_required
def confirm_quote(request, pk):
    service_request = get_object_or_404(ServiceRequest, pk=pk, client=request.user)
    if service_request.status not in {ServiceRequest.Statuses.QUOTED, ServiceRequest.Statuses.AWAITING_QUOTE}:
        messages.info(request, "Cette mission est deja traitee.")
        return redirect("marketplace:request_detail", pk=pk)
    service_request.status = ServiceRequest.Statuses.CONFIRMED
    service_request.save()
    TrackingUpdate.objects.create(
        service_request=service_request,
        author=request.user,
        stage=TrackingUpdate.Stages.CONFIRMED,
        note="Le client a confirme le devis et la mission.",
    )
    if service_request.artisan:
        Notification.objects.create(
            recipient=service_request.artisan,
            title="Mission confirmee",
            body=f"Le client a confirme la mission '{service_request.title}'.",
            link=f"/services/demandes/{service_request.pk}/",
            notification_type=Notification.Types.BOOKING,
        )
    messages.success(request, "Devis confirme.")
    return redirect("marketplace:request_detail", pk=pk)


@login_required
def update_status(request, pk, status):
    service_request = get_object_or_404(ServiceRequest, pk=pk)
    if not _check_request_access(request.user, service_request):
        raise Http404
    if request.user.id not in {service_request.artisan_id, service_request.client_id} and not request.user.is_platform_admin:
        raise Http404

    allowed_statuses = {
        "in_progress": (ServiceRequest.Statuses.IN_PROGRESS, TrackingUpdate.Stages.STARTED, "Intervention demarree."),
        "completed": (ServiceRequest.Statuses.COMPLETED, TrackingUpdate.Stages.COMPLETED, "Mission terminee."),
        "cancelled": (ServiceRequest.Statuses.CANCELLED, TrackingUpdate.Stages.REQUESTED, "Mission annulee."),
    }
    if status not in allowed_statuses:
        raise Http404
    new_status, stage, note = allowed_statuses[status]
    service_request.status = new_status
    service_request.save()
    TrackingUpdate.objects.create(service_request=service_request, author=request.user, stage=stage, note=note)
    recipient = service_request.client if request.user == service_request.artisan else service_request.artisan
    if recipient:
        Notification.objects.create(
            recipient=recipient,
            title="Mise a jour de mission",
            body=f"Le statut de '{service_request.title}' est maintenant {service_request.get_status_display().lower()}.",
            link=f"/services/demandes/{service_request.pk}/",
            notification_type=Notification.Types.SYSTEM,
        )
    messages.success(request, "Statut mis a jour.")
    return redirect("marketplace:request_detail", pk=pk)


@login_required
def make_payment(request, pk):
    service_request = get_object_or_404(ServiceRequest, pk=pk, client=request.user)
    form = PaymentTransactionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        payment = form.save(commit=False)
        payment.service_request = service_request
        payment.amount = service_request.total_amount
        payment.commission_amount = service_request.commission_amount
        payment.status = PaymentTransaction.Statuses.PAID
        payment.provider_reference = f"{payment.method.upper()}-{timezone.now().strftime('%Y%m%d%H%M%S')}"
        payment.save()
        Notification.objects.create(
            recipient=request.user,
            title="Paiement confirme",
            body=f"Paiement {payment.get_method_display()} enregistre avec succes.",
            link=f"/services/demandes/{service_request.pk}/",
            notification_type=Notification.Types.PAYMENT,
        )
        if service_request.artisan:
            Notification.objects.create(
                recipient=service_request.artisan,
                title="Paiement client recu",
                body=f"Le client a paye la mission '{service_request.title}'.",
                link=f"/services/demandes/{service_request.pk}/",
                notification_type=Notification.Types.PAYMENT,
            )
        messages.success(request, "Paiement mobile simule avec succes.")
    return redirect("marketplace:request_detail", pk=pk)


@login_required
def submit_review(request, pk):
    service_request = get_object_or_404(ServiceRequest, pk=pk, client=request.user)
    if service_request.status != ServiceRequest.Statuses.COMPLETED:
        messages.error(request, "Vous pouvez noter une mission uniquement apres completion.")
        return redirect("marketplace:request_detail", pk=pk)
    if hasattr(service_request, "review"):
        messages.info(request, "Un avis existe deja pour cette mission.")
        return redirect("marketplace:request_detail", pk=pk)

    form = ReviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid() and service_request.artisan:
        review = form.save(commit=False)
        review.service_request = service_request
        review.client = request.user
        review.artisan = service_request.artisan.artisan_profile
        review.save()
        Notification.objects.create(
            recipient=service_request.artisan,
            title="Nouvel avis client",
            body=f"Vous avez recu une note de {review.rating}/5.",
            link=f"/services/artisans/{service_request.artisan.artisan_profile.slug}/",
            notification_type=Notification.Types.REVIEW,
        )
        messages.success(request, "Merci pour votre avis.")
    return redirect("marketplace:request_detail", pk=pk)

# Create your views here.
