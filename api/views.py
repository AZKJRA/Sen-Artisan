from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_POST

from accounts.models import ArtisanProfile, User
from communications.models import Conversation, Message, Notification
from core.utils import haversine_distance
from marketplace.models import ServiceCategory, ServiceOffering, ServiceRequest
from marketplace.utils import build_quote_payload, ensure_platform_defaults


@require_GET
def artisan_search_api(request):
    ensure_platform_defaults()
    queryset = ArtisanProfile.objects.select_related("user").filter(is_available=True)
    q = request.GET.get("q")
    city = request.GET.get("city")
    category_slug = request.GET.get("category")
    if q:
        queryset = queryset.filter(
            Q(craft__icontains=q)
            | Q(user__first_name__icontains=q)
            | Q(user__last_name__icontains=q)
            | Q(headline__icontains=q)
        )
    if city:
        queryset = queryset.filter(Q(city__icontains=city) | Q(neighborhood__icontains=city))
    if category_slug:
        queryset = queryset.filter(offerings__category__slug=category_slug)

    latitude = request.GET.get("lat")
    longitude = request.GET.get("lng")
    latitude = float(latitude) if latitude not in (None, "") else None
    longitude = float(longitude) if longitude not in (None, "") else None
    results = []
    for artisan in queryset.distinct()[:24]:
        results.append(
            {
                "id": artisan.id,
                "slug": artisan.slug,
                "name": artisan.user.get_full_name() or artisan.user.username,
                "craft": artisan.craft,
                "city": artisan.city,
                "verified": artisan.is_verified,
                "available": artisan.is_available,
                "rating": float(artisan.average_rating),
                "hourly_rate": float(artisan.hourly_rate),
                "distance_km": haversine_distance(latitude, longitude, artisan.latitude, artisan.longitude),
            }
        )
    return JsonResponse({"results": results})


@require_GET
def quote_preview_api(request):
    category = get_object_or_404(ServiceCategory, pk=request.GET.get("category"))
    offering = None
    offering_id = request.GET.get("offering")
    if offering_id:
        offering = get_object_or_404(ServiceOffering, pk=offering_id)
    urgent = request.GET.get("mode") == "urgent"
    distance_km = request.GET.get("distance_km")
    payload = build_quote_payload(category, offering=offering, urgent=urgent, distance_km=distance_km)
    return JsonResponse(
        {
            "quote": {
                "amount": float(payload["proposed_amount"]),
                "materials_cost": float(payload["materials_cost"]),
                "labor_cost": float(payload["labor_cost"]),
                "distance_fee": float(payload["distance_fee"]),
                "urgency_fee": float(payload["urgency_fee"]),
                "estimated_hours": float(payload["estimated_hours"]),
            }
        }
    )


def _check_conversation_access(user, conversation):
    return user.is_platform_admin or conversation.client_id == user.id or conversation.artisan_id == user.id


@login_required
@require_GET
def conversation_messages_api(request, pk):
    conversation = get_object_or_404(Conversation, pk=pk)
    if not _check_conversation_access(request.user, conversation):
        raise Http404
    Message.objects.filter(conversation=conversation).exclude(sender=request.user).update(is_read=True)
    messages = [
        {
            "id": message.id,
            "sender": message.sender.get_full_name() or message.sender.username,
            "sender_id": message.sender_id,
            "content": message.content,
            "created_at": message.created_at.strftime("%d/%m/%Y %H:%M"),
            "is_read": message.is_read,
        }
        for message in conversation.messages.select_related("sender")
    ]
    return JsonResponse({"messages": messages})


@login_required
@require_POST
def send_message_api(request, pk):
    conversation = get_object_or_404(Conversation, pk=pk)
    if not _check_conversation_access(request.user, conversation):
        raise Http404
    content = (request.POST.get("content") or "").strip()
    if not content:
        return JsonResponse({"error": "Message vide."}, status=400)
    message = Message.objects.create(conversation=conversation, sender=request.user, content=content)
    recipient = conversation.artisan if request.user == conversation.client else conversation.client
    if recipient:
        Notification.objects.create(
            recipient=recipient,
            title="Nouveau message",
            body=content[:120],
            link=f"/messagerie/{conversation.pk}/",
            notification_type=Notification.Types.MESSAGE,
        )
    return JsonResponse(
        {
            "message": {
                "id": message.id,
                "content": message.content,
                "sender_id": message.sender_id,
                "created_at": message.created_at.strftime("%d/%m/%Y %H:%M"),
            }
        }
    )


@login_required
@require_GET
def tracking_api(request, pk):
    service_request = get_object_or_404(ServiceRequest, pk=pk)
    if request.user.id not in {service_request.client_id, service_request.artisan_id} and not request.user.is_platform_admin:
        raise Http404
    updates = [
        {
            "stage": item.get_stage_display(),
            "note": item.note,
            "lat": item.latitude,
            "lng": item.longitude,
            "created_at": item.created_at.strftime("%d/%m/%Y %H:%M"),
        }
        for item in service_request.tracking_updates.select_related("author")
    ]
    return JsonResponse({"tracking": updates, "status": service_request.get_status_display()})


@login_required
@require_GET
def notifications_api(request):
    notifications = request.user.notifications.all()[:10]
    data = [
        {
            "id": item.id,
            "title": item.title,
            "body": item.body,
            "link": item.link,
            "type": item.notification_type,
            "is_read": item.is_read,
            "created_at": item.created_at.strftime("%d/%m/%Y %H:%M"),
        }
        for item in notifications
    ]
    unread = request.user.notifications.filter(is_read=False).count()
    if request.GET.get("mark_read") == "1":
        request.user.notifications.filter(is_read=False).update(is_read=True)
    return JsonResponse({"notifications": data, "unread": unread})


@login_required
@require_GET
def dashboard_stats_api(request):
    if request.user.role == User.Roles.ARTISAN:
        requests_qs = ServiceRequest.objects.filter(artisan=request.user)
        payments = requests_qs.aggregate(
            revenue=Sum("quote_amount"),
            paid=Count("id", filter=Q(is_paid=True)),
        )
        return JsonResponse(
            {
                "role": "artisan",
                "stats": {
                    "missions": requests_qs.count(),
                    "completed": requests_qs.filter(status=ServiceRequest.Statuses.COMPLETED).count(),
                    "paid": payments["paid"] or 0,
                    "revenue": float(payments["revenue"] or 0),
                },
            }
        )
    if request.user.role == User.Roles.CLIENT:
        requests_qs = request.user.service_requests.all()
        return JsonResponse(
            {
                "role": "client",
                "stats": {
                    "requests": requests_qs.count(),
                    "active": requests_qs.exclude(status=ServiceRequest.Statuses.COMPLETED).count(),
                    "paid": requests_qs.filter(is_paid=True).count(),
                    "loyalty_points": request.user.client_profile.loyalty_points,
                },
            }
        )
    return JsonResponse(
        {
            "role": "admin",
            "stats": {
                "artisans": ArtisanProfile.objects.count(),
                "clients": User.objects.filter(role=User.Roles.CLIENT).count(),
                "requests": ServiceRequest.objects.count(),
            },
        }
    )

# Create your views here.
