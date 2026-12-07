from django.urls import path

from . import views

app_name = "booking"

urlpatterns = [
    path("create/", views.booking_create, name="create"),
    path("confirm/", views.booking_confirm, name="confirm"),
    path("cancel/<int:appointment_id>/", views.booking_cancel, name="cancel"),
    path("barber/", views.barber_dashboard, name="barber_dashboard"),
    path(
        "complete/<int:appointment_id>/",
        views.appointment_complete,
        name="complete",
    ),
]