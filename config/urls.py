from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("", include("pages.urls")),
    path("booking/", include("booking.urls")),
    path("telegram/", include("telegram_bot.urls")),
]
