from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("api/", include("apps.core.urls")),
    path("api/v1/", include("apps.finance.urls")),
]
# La demo no expone el admin: es una instancia pública con un usuario compartido.
if not settings.DEMO_MODE:
    urlpatterns.insert(0, path("admin/", admin.site.urls))
