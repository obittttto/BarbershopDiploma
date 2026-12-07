from django.db import models
from barbers.models import Barber


class WorkingHours(models.Model):

    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Понедельник"
        TUESDAY = 1, "Вторник"
        WEDNESDAY = 2, "Среда"
        THURSDAY = 3, "Четверг"
        FRIDAY = 4, "Пятница"
        SATURDAY = 5, "Суббота"
        SUNDAY = 6, "Воскресенье"

    barber = models.ForeignKey(
        Barber,
        on_delete=models.CASCADE,
        related_name="working_hours",
        verbose_name="Мастер",
    )

    weekday = models.PositiveSmallIntegerField(
        choices=Weekday.choices,
        verbose_name="День недели",
    )

    start_time = models.TimeField(
        verbose_name="Начало работы",
    )

    end_time = models.TimeField(
        verbose_name="Окончание работы",
    )

    is_day_off = models.BooleanField(
        default=False,
        verbose_name="Выходной",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )

    def __str__(self):
        return f"{self.barber} — {self.get_weekday_display()}"

    class Meta:
        verbose_name = "Рабочее время"
        verbose_name_plural = "Рабочее время"
        ordering = ("weekday", "start_time")
        constraints = [
            models.UniqueConstraint(
                fields=("barber", "weekday"),
                name="unique_barber_weekday",
            ),
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F("start_time")),
                name="working_hours_end_after_start",
            ),
        ]

class WorkingBreak(models.Model):

    working_hours = models.ForeignKey(
        WorkingHours,
        on_delete=models.CASCADE,
        related_name="breaks",
        verbose_name="Рабочий день",
    )

    start_time = models.TimeField(
        verbose_name="Начало перерыва",
    )

    end_time = models.TimeField(
        verbose_name="Окончание перерыва",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )

    def __str__(self):
        return (
            f"{self.working_hours} — "
            f"{self.start_time}-{self.end_time}"
        )

    class Meta:
        verbose_name = "Перерыв мастера"
        verbose_name_plural = "Перерывы мастеров"
        ordering = ("start_time",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    end_time__gt=models.F("start_time")
                ),
                name="working_break_end_after_start",
            ),
        ]

class ScheduleException(models.Model):

    class ExceptionType(models.TextChoices):
        DAY_OFF = "day_off", "Выходной"
        WORKING = "working", "Рабочий день"

    barber = models.ForeignKey(
        Barber,
        on_delete=models.CASCADE,
        related_name="schedule_exceptions",
        verbose_name="Мастер",
    )

    date = models.DateField(
        verbose_name="Дата",
    )

    exception_type = models.CharField(
        max_length=20,
        choices=ExceptionType.choices,
        verbose_name="Тип исключения",
    )

    start_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name="Начало работы",
    )

    end_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name="Окончание работы",
    )

    reason = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Причина",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )

    def __str__(self):
        return f"{self.barber} — {self.date}"

    class Meta:
        verbose_name = "Исключение расписания"
        verbose_name_plural = "Исключения расписания"
        ordering = ("date",)
        constraints = [
            models.UniqueConstraint(
                fields=("barber", "date"),
                name="unique_barber_schedule_exception",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        exception_type="day_off",
                        start_time__isnull=True,
                        end_time__isnull=True,
                    )
                    | models.Q(
                        exception_type="working",
                        start_time__isnull=False,
                        end_time__isnull=False,
                        end_time__gt=models.F("start_time"),
                    )
                ),
                name="valid_schedule_exception_times",
            ),
        ]
# Create your models here.
