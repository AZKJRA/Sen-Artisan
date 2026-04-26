from django.urls import path

from . import views

app_name = "marketplace"

urlpatterns = [
    path("", views.search_artisans, name="search"),
    path("artisans/<slug:slug>/", views.artisan_detail, name="artisan_detail"),
    path("artisans/<slug:slug>/reserver/", views.create_request, name="create_request_for_artisan"),
    path("reserver/", views.create_request, name="create_request"),
    path("demandes/<int:pk>/", views.request_detail, name="request_detail"),
    path("demandes/<int:pk>/confirmer/", views.confirm_quote, name="confirm_quote"),
    path("demandes/<int:pk>/statut/<str:status>/", views.update_status, name="update_status"),
    path("demandes/<int:pk>/payer/", views.make_payment, name="make_payment"),
    path("demandes/<int:pk>/avis/", views.submit_review, name="submit_review"),
]
