from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.forms import ArtisanDocumentForm
from accounts.models import ArtisanDocument, ArtisanProfile, User
from communications.models import Notification
from dashboard.forms import PlatformConfigurationForm
from marketplace.forms import ServiceOfferingForm
from marketplace.models import PaymentTransaction, PlatformConfiguration, ServiceCategory, ServiceRequest


@login_required
def home(request):
    if request.user.is_platform_admin:
        return redirect("dashboard:admin")
    if request.user.role == User.Roles.ARTISAN:
        return redirect("dashboard:artisan")
    return redirect("dashboard:client")


@login_required
def artisan_dashboard(request):
    if request.user.role != User.Roles.ARTISAN:
        return redirect("dashboard:home")

    profile = request.user.artisan_profile
    missions = ServiceRequest.objects.filter(artisan=request.user).select_related("client", "category")
    payments = PaymentTransaction.objects.filter(
        service_request__artisan=request.user,
        status=PaymentTransaction.Statuses.PAID,
    )
    earnings = payments.aggregate(total=Sum("amount"), commission=Sum("commission_amount"))
    offering_form = ServiceOfferingForm(request.POST or None, prefix="offering")
    document_form = ArtisanDocumentForm(request.POST or None, request.FILES or None, prefix="document")

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create_offering" and offering_form.is_valid():
            offering = offering_form.save(commit=False)
            offering.artisan = profile
            offering.save()
            messages.success(request, "Prestation ajoutee au catalogue.")
            return redirect("dashboard:artisan")
        if action == "upload_document" and document_form.is_valid():
            document = document_form.save(commit=False)
            document.artisan = profile
            document.save()
            messages.success(request, "Document envoye pour verification.")
            return redirect("dashboard:artisan")

    chart_data = list(
        missions.values("status").annotate(total=Count("id")).order_by("status")
    )
    return render(
        request,
        "dashboard/artisan_dashboard.html",
        {
            "profile": profile,
            "missions": missions[:8],
            "payments": payments[:6],
            "offerings": profile.offerings.select_related("category"),
            "documents": profile.documents.order_by("-created_at")[:6],
            "offering_form": offering_form,
            "document_form": document_form,
            "earnings_total": earnings["total"] or 0,
            "commission_total": earnings["commission"] or 0,
            "chart_data": chart_data,
        },
    )


@login_required
def toggle_availability(request):
    if request.user.role != User.Roles.ARTISAN:
        raise Http404
    profile = request.user.artisan_profile
    profile.is_available = not profile.is_available
    profile.save(update_fields=["is_available", "updated_at"])
    messages.success(request, "Disponibilite mise a jour.")
    return redirect("dashboard:artisan")


@login_required
def client_dashboard(request):
    if request.user.role != User.Roles.CLIENT:
        return redirect("dashboard:home")

    service_requests = request.user.service_requests.select_related("artisan", "category").prefetch_related("payments")
    recommended_artisans = ArtisanProfile.objects.filter(is_verified=True, city__icontains=request.user.city or "Dakar").order_by(
        "-average_rating",
        "-completed_jobs",
    )[:4]
    stats = {
        "active": service_requests.exclude(status=ServiceRequest.Statuses.COMPLETED).count(),
        "completed": service_requests.filter(status=ServiceRequest.Statuses.COMPLETED).count(),
        "paid": service_requests.filter(is_paid=True).count(),
        "points": request.user.client_profile.loyalty_points,
    }
    chart_data = list(service_requests.values("status").annotate(total=Count("id")).order_by("status"))
    return render(
        request,
        "dashboard/client_dashboard.html",
        {
            "service_requests": service_requests[:8],
            "recommended_artisans": recommended_artisans,
            "stats": stats,
            "notifications": request.user.notifications.all()[:8],
            "chart_data": chart_data,
        },
    )


@login_required
def admin_dashboard(request):
    if not request.user.is_platform_admin:
        raise Http404

    config = PlatformConfiguration.load()
    config_form = PlatformConfigurationForm(request.POST or None, instance=config)
    if request.method == "POST" and config_form.is_valid():
        config_form.save()
        messages.success(request, "Configuration plateforme mise a jour.")
        return redirect("dashboard:admin")

    pending_documents = ArtisanDocument.objects.select_related("artisan__user").filter(status=ArtisanDocument.Statuses.PENDING)
    recent_requests = ServiceRequest.objects.select_related("client", "artisan", "category")[:10]
    payments = PaymentTransaction.objects.filter(status=PaymentTransaction.Statuses.PAID)
    stats = {
        "artisans": ArtisanProfile.objects.count(),
        "verified_artisans": ArtisanProfile.objects.filter(is_verified=True).count(),
        "clients": User.objects.filter(role=User.Roles.CLIENT).count(),
        "revenue": payments.aggregate(total=Sum("commission_amount"))["total"] or 0,
        "missions": ServiceRequest.objects.count(),
    }
    payments_by_method = list(payments.values("method").annotate(total=Count("id")).order_by("method"))
    return render(
        request,
        "dashboard/admin_dashboard.html",
        {
            "config_form": config_form,
            "pending_documents": pending_documents,
            "recent_requests": recent_requests,
            "payments": payments.order_by("-paid_at")[:8],
            "categories": ServiceCategory.objects.order_by("name"),
            "stats": stats,
            "payments_by_method": payments_by_method,
        },
    )


@login_required
def review_document(request, pk, action):
    if not request.user.is_platform_admin:
        raise Http404

    document = get_object_or_404(ArtisanDocument.objects.select_related("artisan__user"), pk=pk)
    if action == "approve":
        document.status = ArtisanDocument.Statuses.APPROVED
        document.reviewed_by = request.user
        document.reviewed_at = timezone.now()
        document.rejection_reason = ""
        document.save()
        artisan_profile = document.artisan
        artisan_profile.is_verified = True
        artisan_profile.identity_verified_at = timezone.now()
        artisan_profile.save(update_fields=["is_verified", "identity_verified_at", "updated_at"])
        Notification.objects.create(
            recipient=document.artisan.user,
            title="Document approuve",
            body=f"Votre document '{document.label}' a ete valide.",
            link="/dashboard/artisan/",
            notification_type=Notification.Types.SYSTEM,
        )
        messages.success(request, "Document approuve.")
    elif action == "reject":
        document.status = ArtisanDocument.Statuses.REJECTED
        document.reviewed_by = request.user
        document.reviewed_at = timezone.now()
        document.rejection_reason = request.POST.get("reason", "Document non conforme.")
        document.save()
        Notification.objects.create(
            recipient=document.artisan.user,
            title="Document rejete",
            body=f"Votre document '{document.label}' doit etre renvoye.",
            link="/comptes/documents/",
            notification_type=Notification.Types.SYSTEM,
        )
        messages.warning(request, "Document rejete.")
    return redirect("dashboard:admin")

# Create your views here.
