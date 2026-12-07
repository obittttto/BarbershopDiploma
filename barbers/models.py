from django.conf import settings
from django.db import models


class Barber(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="barber_profile",
        verbose_name="Пользователь",
    )

    photo = models.ImageField(
        upload_to="barbers/",
        blank=True,
        verbose_name="Фотография",
    )

    description = models.TextField(
        blank=True,
        verbose_name="Описание мастера",
    )

    phone = models.CharField(
        max_length=20,
        verbose_name="Телефон",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="Активен",
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name="Порядок сортировки",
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
        return self.user.get_full_name() or self.user.email

    class Meta:
        verbose_name = "Мастер"
        verbose_name_plural = "Мастера"
        ordering = ("sort_order", "id")

class BarberService(models.Model):

    barber = models.ForeignKey(
        Barber,
        on_delete=models.CASCADE,
        related_name="barber_services",
        verbose_name="Мастер",
    )

    service = models.ForeignKey(
        "services.Service",
        on_delete=models.PROTECT,
        related_name="barber_services",
        verbose_name="Услуга",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата добавления",
    )

    def __str__(self):
        return f"{self.barber} — {self.service}"

    class Meta:
        verbose_name = "Услуга мастера"
        verbose_name_plural = "Услуги мастеров"
        constraints = [
            models.UniqueConstraint(
                fields=("barber", "service"),
                name="unique_barber_service",
            ),
        ]
# Create your models here.
