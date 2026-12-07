from django.contrib import admin
from .models import Barber, BarberService


class BarberServiceInline(admin.TabularInline):
    model = BarberService
    extra = 1
    autocomplete_fields = ("service",)


@admin.register(Barber)
class BarberAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "phone",
        "is_active",
        "sort_order",
    )

    list_filter = ("is_active",)

    search_fields = (
        "user__email",
        "user__first_name",
        "user__last_name",
        "phone",
    )

    list_select_related = ("user",)

    inlines = (BarberServiceInline,)


@admin.register(BarberService)
class BarberServiceAdmin(admin.ModelAdmin):

    list_display = (
        "barber",
        "service",
        "created_at",
    )

    list_select_related = ("barber", "service")

    search_fields = (
        "barber__user__email",
        "service__name",
    )

# Register your models here.
