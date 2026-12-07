from datetime import datetime, timedelta

from django.utils import timezone

from schedule.models import WorkingHours, ScheduleException
from booking.models import Appointment
from django.core.exceptions import ValidationError
from django.db import transaction

from accounts.models import User
from barbers.models import Barber, BarberService
from services.models import Service


def get_working_schedule(barber, target_date):
    """
    Возвращает рабочее расписание мастера на конкретную дату.
    """

    exception = ScheduleException.objects.filter(
        barber=barber,
        date=target_date,
    ).first()

    # Проверяем индивидуальное исключение
    if exception:
        if exception.exception_type == ScheduleException.ExceptionType.DAY_OFF:
            return None

        return {
            "start_time": exception.start_time,
            "end_time": exception.end_time,
            "breaks": [],
        }

    # Если исключения нет, используем обычное расписание
    working_hours = WorkingHours.objects.filter(
        barber=barber,
        weekday=target_date.weekday(),
    ).prefetch_related("breaks").first()

    if not working_hours or working_hours.is_day_off:
        return None

    return {
        "start_time": working_hours.start_time,
        "end_time": working_hours.end_time,
        "breaks": list(working_hours.breaks.all()),
    }

def generate_time_slots(barber, target_date, duration, step=15):
    if step <= 0:
        raise ValueError("Шаг генерации должен быть положительным")
    schedule = get_working_schedule(barber, target_date)

    if not schedule:
        return []

    breaks = schedule["breaks"]

    current_time = timezone.make_aware(
        datetime.combine(target_date, schedule["start_time"])
    )

    working_end = timezone.make_aware(
        datetime.combine(target_date, schedule["end_time"])
    )

    slots = []

    while current_time + timedelta(minutes=duration) <= working_end:
        if (
            is_slot_available(current_time, duration, breaks)
            and is_appointment_slot_available(barber, current_time, duration)
            and current_time > timezone.now()
        ):
            slots.append(current_time)

        current_time += timedelta(minutes=step)

    return slots

def is_slot_available(start, duration, breaks):
    slot_end = start + timedelta(minutes=duration)

    # Не поддерживаем запись через полночь
    if slot_end.date() != start.date():
        return False

    for pause in breaks:
        if hasattr(pause, "start_time"):
            break_start = pause.start_time
            break_end = pause.end_time
        else:
            break_start, break_end = pause

        if start.time() < break_end and slot_end.time() > break_start:
            return False

    return True


def is_appointment_slot_available(barber, start, duration):
    slot_end = start + timedelta(minutes=duration)

    return not Appointment.objects.filter(
        barber=barber,
        start_datetime__lt=slot_end,
        end_datetime__gt=start,
    ).exclude(
        status=Appointment.Status.CANCELLED
    ).exists()

@transaction.atomic
def create_appointment(client, barber, service, start_datetime, comment=""):
    """
    Создаёт подтверждённую запись клиента к мастеру.
    """

    if not client.is_authenticated:
        raise ValidationError("Для записи необходимо авторизоваться.")

    if client.role != User.Role.CLIENT:
        raise ValidationError("Записываться могут только клиенты.")

    barber = Barber.objects.select_for_update().select_related("user").get(
        pk=barber.pk
    )

    if not barber.is_active or not barber.user.is_active:
        raise ValidationError("Мастер недоступен для записи.")

    if not service.is_active or not service.category.is_active:
        raise ValidationError("Услуга недоступна.")

    if service.price < 0 or service.duration <= 0:
        raise ValidationError("Некорректные параметры услуги.")

    if not BarberService.objects.filter(
        barber=barber,
        service=service,
    ).exists():
        raise ValidationError("Мастер не оказывает выбранную услугу.")

    if start_datetime <= timezone.now():
        raise ValidationError("Нельзя записаться на прошедшее время.")

    validate_appointment_time(
        barber=barber,
        service=service,
        start_datetime=start_datetime,
    )

    end_datetime = start_datetime + timedelta(minutes=service.duration)

    if not is_appointment_slot_available(
        barber,
        start_datetime,
        service.duration,
    ):
        raise ValidationError("Выбранное время уже занято.")

    return Appointment.objects.create(
        client=client,
        barber=barber,
        service=service,
        start_datetime=start_datetime,
        end_datetime=end_datetime,
        price=service.price,
        duration=service.duration,
        status=Appointment.Status.CONFIRMED,
        comment=comment,
    )

@transaction.atomic
def cancel_appointment(user, appointment):
    """
    Отменяет запись клиента или администратора.
    """

    if not user.is_authenticated:
        raise ValidationError("Для отмены необходимо авторизоваться.")

    appointment = Appointment.objects.select_for_update().get(
        pk=appointment.pk
    )

    if user.role == User.Role.CLIENT:
        if appointment.client_id != user.pk:
            raise ValidationError(
                "Вы можете отменять только собственные записи."
            )

    elif user.role != User.Role.ADMIN:
        raise ValidationError(
            "У вас нет прав для отмены записи."
        )

    if appointment.status != Appointment.Status.CONFIRMED:
        raise ValidationError(
            "Можно отменить только подтверждённую запись."
        )

    if appointment.start_datetime <= timezone.now():
        raise ValidationError(
            "Нельзя отменить запись, время которой уже наступило."
        )

    appointment.status = Appointment.Status.CANCELLED
    appointment.save(update_fields=["status", "updated_at"])

    return appointment


@transaction.atomic
def complete_appointment(user, appointment):
    """Завершает запись мастера."""

    if not user.is_authenticated:
        raise ValidationError(
            "Для завершения записи необходимо авторизоваться."
        )

    if user.role != User.Role.BARBER:
        raise ValidationError(
            "Завершать записи могут только мастера."
        )

    appointment = Appointment.objects.select_for_update().get(
        pk=appointment.pk
    )

    if appointment.barber.user_id != user.pk:
        raise ValidationError(
            "Вы можете завершать только собственные записи."
        )

    if appointment.status != Appointment.Status.CONFIRMED:
        raise ValidationError(
            "Завершить можно только подтверждённую запись."
        )

    if appointment.end_datetime > timezone.now():
        raise ValidationError(
            "Нельзя завершить запись до окончания услуги."
        )

    appointment.status = Appointment.Status.COMPLETED
    appointment.save(update_fields=["status", "updated_at"])

    return appointment


def validate_appointment_time(barber, service, start_datetime):
    now = timezone.now()

    if not timezone.is_aware(start_datetime):
        raise ValidationError("Дата и время должны содержать часовой пояс.")

    local_start = timezone.localtime(start_datetime)

    if (
            local_start.minute % 15 != 0
            or local_start.second != 0
            or local_start.microsecond != 0
    ):
        raise ValidationError(
            "Запись возможна только с шагом 15 минут."
        )

    if start_datetime > now + timedelta(days=30):
        raise ValidationError(
            "Запись доступна не более чем на 30 дней вперёд."
        )

    target_date = timezone.localtime(start_datetime).date()

    schedule = get_working_schedule(barber, target_date)

    if not schedule:
        raise ValidationError("В выбранный день мастер не работает.")

    start_time = timezone.localtime(start_datetime).time()
    end_time = (
        timezone.localtime(
            start_datetime + timedelta(minutes=service.duration)
        ).time()
    )

    if start_time < schedule["start_time"]:
        raise ValidationError("Запись начинается раньше рабочего времени.")

    if end_time > schedule["end_time"]:
        raise ValidationError("Запись выходит за пределы рабочего времени.")

    if not is_slot_available(
        start_datetime,
        service.duration,
        schedule["breaks"],
    ):
        raise ValidationError("Запись пересекается с перерывом мастера.")