from django import forms

from .models import PaymentTransaction, Review, ServiceOffering, ServiceRequest


class ServiceRequestForm(forms.ModelForm):
    class Meta:
        model = ServiceRequest
        fields = (
            "category",
            "offering",
            "title",
            "description",
            "address",
            "city",
            "latitude",
            "longitude",
            "scheduled_for",
            "estimated_budget",
            "mode",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "scheduled_for": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ("rating", "comment")
        widgets = {"comment": forms.Textarea(attrs={"rows": 3})}


class ServiceOfferingForm(forms.ModelForm):
    class Meta:
        model = ServiceOffering
        fields = ("category", "title", "description", "base_price", "duration_hours", "is_active", "is_featured")
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class PaymentTransactionForm(forms.ModelForm):
    class Meta:
        model = PaymentTransaction
        fields = ("method",)
