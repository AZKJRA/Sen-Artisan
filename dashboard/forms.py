from django import forms

from marketplace.models import PlatformConfiguration


class PlatformConfigurationForm(forms.ModelForm):
    class Meta:
        model = PlatformConfiguration
        fields = (
            "site_name",
            "default_commission_rate",
            "emergency_fee_percent",
            "distance_fee_per_km",
            "loyalty_points_per_completed_service",
            "support_phone",
            "support_email",
        )
