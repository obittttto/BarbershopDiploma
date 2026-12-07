from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_datetime

from barbers.models import Barber
from services.models import Service
from datetime import datetime, time

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect
from django.utils import timezone

from .forms import BookingRequestForm
from .services import (
    generate_time_slots,
    create_appointment,
    cancel_appointment,
    complete_appointment,
)
from .models import Appointment


@login_required
def booking_create(request):
    if request.user.role != "client":
        messages.error(request, "Записываться могут только клиенты.")
        return redirect("pages:home")

    form = BookingRequestForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        service = form.cleaned_data["service"]
        barber = form.cleaned_data["barber"]
        appointment_date = form.cleaned_data["appointment_date"]

        slots = generate_time_slots(
            barber=barber,
            target_date=appointment_date,
            duration=service.duration,
        )

        if not slots:
            form.add_error(
                None,
                "На выбранную дату нет свободного времени.",
            )
        else:
            # Пока предлагаем выбрать свободное время на следующем шаге.
            return render(
                request,
                "booking/slots.html",
                {
                    "form": form,
                    "slots": slots,
                    "service": service,
                    "barber": barber,
                    "appointment_date": appointment_date,
                    "comment": form.cleaned_data["comment"],
                },
            )

    return render(
        request,
        "booking/create.html",
        {"form": form},
    )

@login_required
def booking_confirm(request):
    if request.method != "POST":
        return redirect("booking:create")

    if request.user.role != "client":
        messages.error(request, "Записываться могут только клиенты.")
        return redirect("pages:home")

    barber = get_object_or_404(
        Barber,
        pk=request.POST.get("barber"),
    )

    service = get_object_or_404(
        Service,
        pk=request.POST.get("service"),
    )

    start_datetime = parse_datetime(
        request.POST.get("start_datetime", "")
    )

    if not start_datetime:
        messages.error(request, "Некорректная дата и время.")
        return redirect("booking:create")

    try:
        appointment = create_appointment(
            client=request.user,
            barber=barber,
            service=service,
            start_datetime=start_datetime,
            comment=request.POST.get("comment", ""),
        )

    except ValidationError as error:
        messages.error(request, error.messages[0])
        return redirect("booking:create")

    messages.success(request, "Вы успешно записаны!")

    return redirect("accounts:profile")

@login_required
def booking_cancel(request, appointment_id):
    if request.method != "POST":
        return redirect("accounts:profile")

    appointment = get_object_or_404(
        Appointment,
        pk=appointment_id,
    )

    try:
        cancel_appointment(
            user=request.user,
            appointment=appointment,
        )
    except ValidationError as error:
        messages.error(request, error.messages[0])
    else:
        messages.success(request, "Запись успешно отменена.")

    return redirect("accounts:profile")

@login_required
def barber_dashboard(request):
    if request.user.role != "barber":
        messages.error(
            request,
            "Доступ разрешён только мастерам.",
        )
        return redirect("pages:home")

    barber = get_object_or_404(
        Barber,
        user=request.user,
    )

    appointments = (
        Appointment.objects
        .filter(barber=barber)
        .select_related("client", "service")
        .order_by("start_datetime")
    )

    return render(
        request,
        "booking/barber_dashboard.html",
        {
            "barber": barber,
            "appointments": appointments,
            "now": timezone.now(),
        },
    )

@login_required
def appointment_complete(request, appointment_id):
    if request.method != "POST":
        return redirect("booking:barber_dashboard")

    appointment = get_object_or_404(
        Appointment,
        pk=appointment_id,
    )

    try:
        complete_appointment(
            user=request.user,
            appointment=appointment,
        )
        messages.success(
            request,
            "Запись успешно завершена.",
        )
    except ValidationError as error:
        messages.error(request, error.message)

    return redirect("booking:barber_dashboard")