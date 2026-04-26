from django.urls import path

from . import views

app_name = "api"

urlpatterns = [
    path("artisans/search/", views.artisan_search_api, name="artisan_search"),
    path("quote-preview/", views.quote_preview_api, name="quote_preview"),
    path("conversations/<int:pk>/messages/", views.conversation_messages_api, name="conversation_messages"),
    path("conversations/<int:pk>/send/", views.send_message_api, name="send_message"),
    path("requests/<int:pk>/tracking/", views.tracking_api, name="tracking"),
    path("notifications/", views.notifications_api, name="notifications"),
    path("dashboard/stats/", views.dashboard_stats_api, name="dashboard_stats"),
]
