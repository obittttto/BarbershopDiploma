from django.contrib import admin

from .models import SalonSettings


@admin.register(SalonSettings)
class SalonSettingsAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "phone",
        "email",
        "currency",
        "timezone",
        "updated_at",
    )

    search_fields = (
        "name",
        "address",
        "phone",
        "email",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

# Register your models here.
