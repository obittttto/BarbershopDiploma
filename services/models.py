from django.db import models


class ServiceCategory(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Название категории",
    )

    description = models.TextField(
        blank=True,
        verbose_name="Описание",
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name="Порядок сортировки",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="Активна",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )

    def __str__(self):
        return self.name



    class Meta:
        verbose_name = "Категория услуг"
        verbose_name_plural = "Категории услуг"
        ordering = ("sort_order", "name")

class Service(models.Model):

    category = models.ForeignKey(
        ServiceCategory,
        on_delete=models.PROTECT,
        related_name="services",
        verbose_name="Категория",
    )

    name = models.CharField(
        max_length=150,
        verbose_name="Название услуги",
    )

    description = models.TextField(
        blank=True,
        verbose_name="Описание",
    )

    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        verbose_name="Стоимость (BYN)",
    )

    duration = models.PositiveIntegerField(
        verbose_name="Продолжительность (минуты)",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="Активна",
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
        return self.name

    class Meta:
        verbose_name = "Услуга"
        verbose_name_plural = "Услуги"
        ordering = ("sort_order", "name")

        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gte=0),
                name="service_price_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(duration__gt=0),
                name="service_duration_positive",
            ),
        ]
# Create your models here.
