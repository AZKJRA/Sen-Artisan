from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("inscription/", views.register_view, name="register"),
    path("profil/", views.profile_settings, name="profile"),
    path("documents/", views.artisan_documents, name="documents"),
]
