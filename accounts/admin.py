from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import ArtisanDocument, ArtisanProfile, ClientProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "role", "city", "is_staff", "is_active")
    list_filter = ("role", "city", "preferred_language", "is_active")
    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "Infos plateforme",
            {
                "fields": (
                    "role",
                    "phone",
                    "city",
                    "preferred_language",
                    "is_phone_verified",
                    "onboarding_completed",
                )
            },
        ),
    )


@admin.register(ArtisanProfile)
class ArtisanProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "craft", "city", "is_verified", "is_available", "average_rating")
    list_filter = ("craft", "city", "is_verified", "is_available", "emergency_available")
    search_fields = ("user__username", "user__first_name", "user__last_name", "craft", "city")
    prepopulated_fields = {}


@admin.register(ClientProfile)
class ClientProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "city", "diaspora_country", "loyalty_points")
    search_fields = ("user__username", "city", "diaspora_country")


@admin.register(ArtisanDocument)
class ArtisanDocumentAdmin(admin.ModelAdmin):
    list_display = ("artisan", "doc_type", "status", "reviewed_by", "reviewed_at")
    list_filter = ("doc_type", "status")
    search_fields = ("artisan__user__username", "label")

# Register your models here.
