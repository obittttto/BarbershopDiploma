from django.conf import settings
from django.db import models
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import (
    DateTimeRangeField,
    RangeOperators,
)
from django.contrib.postgres.indexes import GistIndex
from django.db.models import F, Func, Value


class Appointment(models.Model):

    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "Подтверждена"
        CANCELLED = "cancelled", "Отменена"
        COMPLETED = "completed", "Завершена"
        NO_SHOW = "no_show", "Неявка"

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="appointments",
        verbose_name="Клиент",
    )

    barber = models.ForeignKey(
        "barbers.Barber",
        on_delete=models.PROTECT,
        related_name="appointments",
        verbose_name="Мастер",
    )

    service = models.ForeignKey(
        "services.Service",
        on_delete=models.PROTECT,
        related_name="appointments",
        verbose_name="Услуга",
    )

    start_datetime = models.DateTimeField(
        verbose_name="Начало записи",
    )

    end_datetime = models.DateTimeField(
        verbose_name="Окончание записи",
    )

    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        verbose_name="Стоимость на момент записи (BYN)",
    )

    duration = models.PositiveIntegerField(
        verbose_name="Продолжительность на момент записи (минуты)",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CONFIRMED,
        verbose_name="Статус",
    )

    comment = models.TextField(
        blank=True,
        verbose_name="Комментарий клиента",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Последнее обновление",
    )

    def __str__(self):
        return f"{self.client} — {self.barber} — {self.start_datetime}"

    class Meta:
        verbose_name = "Запись"
        verbose_name_plural = "Записи"
        ordering = ("-start_datetime",)

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    end_datetime__gt=models.F("start_datetime")
                ),
                name="appointment_end_after_start",
            ),
            models.CheckConstraint(
                condition=models.Q(price__gte=0),
                name="appointment_price_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(duration__gt=0),
                name="appointment_duration_positive",
            ),
            ExclusionConstraint(
                name="prevent_barber_appointment_overlap",
                expressions=[
                    ("barber", RangeOperators.EQUAL),
                    (
                        Func(
                            F("start_datetime"),
                            F("end_datetime"),
                            Value("[)"),
                            function="TSTZRANGE",
                            output_field=DateTimeRangeField(),
                        ),
                        RangeOperators.OVERLAPS,
                    ),
                ],
                condition=~models.Q(status="cancelled"),
            ),
        ]
# Create your models here.
