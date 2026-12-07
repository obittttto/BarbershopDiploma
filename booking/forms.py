
from django import forms
from django.utils import timezone

from services.models import Service
from barbers.models import Barber


class BookingRequestForm(forms.Form):
    service = forms.ModelChoiceField(
        queryset=Service.objects.filter(
            is_active=True,
            category__is_active=True,
        ),
        label="Услуга",
        empty_label="Выберите услугу",
    )

    barber = forms.ModelChoiceField(
        queryset=Barber.objects.filter(
            is_active=True,
            user__is_active=True,
        ),
        label="Мастер",
        empty_label="Выберите мастера",
    )

    appointment_date = forms.DateField(
        label="Дата записи",
        widget=forms.DateInput(attrs={"type": "date"}),
        initial=timezone.localdate,
    )

    comment = forms.CharField(
        label="Комментарий",
        required=False,
        widget=forms.Textarea(attrs={
            "rows": 3,
            "placeholder": "Дополнительные пожелания...",
        }),
    )

    def clean_appointment_date(self):
        appointment_date = self.cleaned_data["appointment_date"]

        if appointment_date < timezone.localdate():
            raise forms.ValidationError(
                "Нельзя записаться на прошедшую дату."
            )

        return appointment_date

    def clean(self):
        cleaned_data = super().clean()

        service = cleaned_data.get("service")
        barber = cleaned_data.get("barber")

        if service and barber:
            if not barber.barber_services.filter(
                service=service
            ).exists():
                raise forms.ValidationError(
                    "Выбранный мастер не оказывает эту услугу."
                )

        return cleaned_data

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            elif isinstance(field.widget, forms.DateInput):
                field.widget.attrs["class"] = "form-control"
            elif isinstance(field.widget, forms.Textarea):
                field.widget.attrs["class"] = "form-control"