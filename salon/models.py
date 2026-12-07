from django.db import models


class SalonSettings(models.Model):

    name = models.CharField(
        max_length=150,
        verbose_name="Название барбершопа",
    )

    description = models.TextField(
        blank=True,
        verbose_name="Описание",
    )

    address = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Адрес",
    )

    phone = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="Телефон",
    )

    email = models.EmailField(
        blank=True,
        verbose_name="Электронная почта",
    )

    currency = models.CharField(
        max_length=3,
        default="BYN",
        verbose_name="Валюта",
    )

    timezone = models.CharField(
        max_length=50,
        default="Europe/Minsk",
        verbose_name="Часовой пояс",
    )

    singleton = models.BooleanField(
        default=True,
        unique=True,
        editable=False,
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
        return self.name

    class Meta:
        verbose_name = "Настройки барбершопа"
        verbose_name_plural = "Настройки барбершопа"

        constraints = [
            models.CheckConstraint(
                condition=models.Q(singleton=True),
                name="salon_settings_singleton_true",
            ),
        ]

# Create your models here.
