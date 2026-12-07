from django.contrib import admin
from .models import WorkingHours, WorkingBreak, ScheduleException


class WorkingBreakInline(admin.TabularInline):
    model = WorkingBreak
    extra = 1


@admin.register(WorkingHours)
class WorkingHoursAdmin(admin.ModelAdmin):

    list_display = (
        "barber",
        "weekday",
        "start_time",
        "end_time",
        "is_day_off",
    )

    list_filter = (
        "weekday",
        "is_day_off",
    )

    list_select_related = ("barber",)

    inlines = (WorkingBreakInline,)


@admin.register(ScheduleException)
class ScheduleExceptionAdmin(admin.ModelAdmin):

    list_display = (
        "barber",
        "date",
        "exception_type",
        "start_time",
        "end_time",
        "reason",
    )

    list_filter = (
        "exception_type",
        "date",
    )

    search_fields = (
        "barber__user__email",
        "reason",
    )

    list_select_related = ("barber",)
# Register your models here.
