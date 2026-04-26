from django import forms
from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from .models import ArtisanDocument, ArtisanProfile, ClientProfile, User


class SignUpForm(UserCreationForm):
    craft = forms.CharField(required=False)
    bio = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 4}))
    experience_years = forms.IntegerField(required=False, min_value=0)
    address = forms.CharField(required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "first_name",
            "last_name",
            "username",
            "email",
            "phone",
            "city",
            "preferred_language",
            "role",
        )

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.phone = self.cleaned_data.get("phone", "")
        user.city = self.cleaned_data.get("city", "")
        user.onboarding_completed = True
        if user.role == User.Roles.ADMIN:
            user.is_staff = True
        if commit:
            user.save()
            if user.role == User.Roles.ARTISAN:
                profile = user.artisan_profile
                profile.craft = self.cleaned_data.get("craft", "")
                profile.bio = self.cleaned_data.get("bio", "")
                profile.city = self.cleaned_data.get("city", "")
                profile.address = self.cleaned_data.get("address", "")
                profile.experience_years = self.cleaned_data.get("experience_years") or 0
                profile.headline = f"{profile.craft or 'Artisan'} premium disponible a {profile.city or 'Dakar'}"
                profile.save()
            elif user.role == User.Roles.CLIENT:
                profile = user.client_profile
                profile.city = self.cleaned_data.get("city", "")
                profile.address = self.cleaned_data.get("address", "")
                profile.save()
        return user


class UserProfileForm(UserChangeForm):
    password = None

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "phone", "city", "preferred_language")


class ArtisanProfileForm(forms.ModelForm):
    class Meta:
        model = ArtisanProfile
        fields = (
            "craft",
            "headline",
            "bio",
            "skills",
            "experience_years",
            "address",
            "city",
            "neighborhood",
            "latitude",
            "longitude",
            "hourly_rate",
            "response_time_minutes",
            "service_radius_km",
            "is_available",
            "emergency_available",
            "portfolio_link",
        )
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 4}),
            "skills": forms.Textarea(attrs={"rows": 3}),
        }


class ClientProfileForm(forms.ModelForm):
    class Meta:
        model = ClientProfile
        fields = ("address", "city", "diaspora_country", "latitude", "longitude")


class ArtisanDocumentForm(forms.ModelForm):
    class Meta:
        model = ArtisanDocument
        fields = ("doc_type", "label", "file")
