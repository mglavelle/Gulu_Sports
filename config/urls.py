from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path

admin.site.site_header = "Gulu Sports admin"
admin.site.site_title = "Gulu Sports admin"

urlpatterns = [
    path("healthz", lambda request: HttpResponse("ok", content_type="text/plain")),
    path("django-admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("commish/", include("events.manage_urls")),
    path("", include("events.urls")),
]
