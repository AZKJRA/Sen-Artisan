from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import ArtisanDocumentForm, ArtisanProfileForm, ClientProfileForm, SignUpForm, UserProfileForm
from .models import User


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")

    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Votre compte a ete cree avec succes.")
            return redirect("dashboard:home")
    else:
        form = SignUpForm()
    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile_settings(request):
    user_form = UserProfileForm(request.POST or None, instance=request.user, prefix="user")
    profile_form = None

    if request.user.role == User.Roles.ARTISAN:
        profile_form = ArtisanProfileForm(
            request.POST or None,
            instance=request.user.artisan_profile,
            prefix="profile",
        )
    elif request.user.role == User.Roles.CLIENT:
        profile_form = ClientProfileForm(
            request.POST or None,
            instance=request.user.client_profile,
            prefix="profile",
        )

    if request.method == "POST":
        forms_valid = user_form.is_valid()
        if profile_form is not None:
            forms_valid = forms_valid and profile_form.is_valid()
        if forms_valid:
            user_form.save()
            if profile_form is not None:
                profile_form.save()
            messages.success(request, "Profil mis a jour.")
            return redirect("accounts:profile")

    return render(
        request,
        "accounts/profile.html",
        {"user_form": user_form, "profile_form": profile_form},
    )


@login_required
def artisan_documents(request):
    if request.user.role != User.Roles.ARTISAN:
        messages.error(request, "Seuls les artisans peuvent gerer des documents.")
        return redirect("dashboard:home")

    form = ArtisanDocumentForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        document = form.save(commit=False)
        document.artisan = request.user.artisan_profile
        document.save()
        messages.success(request, "Document envoye pour validation.")
        return redirect("accounts:documents")

    documents = request.user.artisan_profile.documents.order_by("-created_at")
    return render(
        request,
        "accounts/documents.html",
        {"form": form, "documents": documents},
    )

# Create your views here.
