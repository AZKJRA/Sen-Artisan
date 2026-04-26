from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.home, name="home"),
    path("artisan/", views.artisan_dashboard, name="artisan"),
    path("artisan/disponibilite/", views.toggle_availability, name="toggle_availability"),
    path("client/", views.client_dashboard, name="client"),
    path("admin/", views.admin_dashboard, name="admin"),
    path("admin/documents/<int:pk>/<str:action>/", views.review_document, name="review_document"),
]
