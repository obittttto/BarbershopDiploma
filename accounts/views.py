from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .models import TelegramLinkToken
from django.contrib.auth import login
from django.shortcuts import render, redirect

from .forms import ClientRegistrationForm


def register(request):
    if request.method == "POST":
        form = ClientRegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("pages:home")
    else:
        form = ClientRegistrationForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form},
    )


from django.contrib.auth.decorators import login_required
from booking.models import Appointment


@login_required
def profile(request):
    telegram_link = None

    if request.method == "POST" and "create_telegram_link" in request.POST:
        if not request.user.telegram_chat_id:
            # Удаляем предыдущие неиспользованные токены
            TelegramLinkToken.objects.filter(
                user=request.user,
                used_at__isnull=True,
            ).delete()

            # Создаём новый токен на 10 минут
            token = TelegramLinkToken.objects.create(
                user=request.user,
                expires_at=timezone.now() + timedelta(minutes=10),
            )

            telegram_link = (
                f"https://t.me/{settings.TELEGRAM_BOT_USERNAME}"
                f"?start={token.token}"
            )

    appointments = (
        Appointment.objects
        .filter(client=request.user)
        .select_related(
            "barber__user",
            "service",
        )
        .order_by("-start_datetime")
    )

    return render(
        request,
        "accounts/profile.html",
        {
            "appointments": appointments,
            "telegram_link": telegram_link,
        },
    )

# Create your views here.
