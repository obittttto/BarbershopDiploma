from django.contrib import admin
from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "client",
        "barber",
        "service",
        "start_datetime",
        "end_datetime",
        "price",
        "status",
    )

    list_filter = (
        "status",
        "start_datetime",
        "barber",
        "service",
    )

    search_fields = (
        "client__email",
        "client__first_name",
        "client__last_name",
        "barber__user__email",
        "service__name",
    )

    list_select_related = (
        "client",
        "barber",
        "service",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    date_hierarchy = "start_datetime"
# Register your models here.
