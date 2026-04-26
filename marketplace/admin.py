from django.contrib import admin

from .models import (
    PaymentTransaction,
    PlatformConfiguration,
    Quote,
    Review,
    ServiceCategory,
    ServiceOffering,
    ServiceRequest,
    TrackingUpdate,
)


@admin.register(PlatformConfiguration)
class PlatformConfigurationAdmin(admin.ModelAdmin):
    list_display = ("site_name", "default_commission_rate", "emergency_fee_percent", "currency")


@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "base_price", "is_featured")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(ServiceOffering)
class ServiceOfferingAdmin(admin.ModelAdmin):
    list_display = ("title", "artisan", "category", "base_price", "is_active", "is_featured")
    list_filter = ("category", "is_active", "is_featured")


@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = ("title", "client", "artisan", "city", "mode", "status", "is_paid", "quote_amount")
    list_filter = ("mode", "status", "city", "is_paid")
    search_fields = ("title", "client__username", "artisan__username", "city")


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ("service_request", "proposed_amount", "estimated_hours", "valid_until")


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ("service_request", "method", "amount", "commission_amount", "status", "paid_at")
    list_filter = ("method", "status")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("service_request", "artisan", "client", "rating", "created_at")


@admin.register(TrackingUpdate)
class TrackingUpdateAdmin(admin.ModelAdmin):
    list_display = ("service_request", "stage", "author", "created_at")

# Register your models here.
