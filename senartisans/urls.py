from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

admin.site.site_header = "Sen Artisan Premium Admin"
admin.site.site_title = "Sen Artisan"
admin.site.index_title = "Pilotage de la plateforme"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("comptes/", include("accounts.urls")),
    path("services/", include("marketplace.urls")),
    path("messagerie/", include("communications.urls")),
    path("dashboard/", include("dashboard.urls")),
    path("api/", include("api.urls")),
    path("", include("django.contrib.auth.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
