
from django.shortcuts import render

from services.models import ServiceCategory
from barbers.models import Barber


def home(request):
    categories = (
        ServiceCategory.objects
        .filter(is_active=True)
        .prefetch_related("services")
        .order_by("sort_order", "name")
    )

    return render(
        request,
        "pages/home.html",
        {"categories": categories},
    )


def barber_list(request):
    barbers = (
        Barber.objects
        .filter(is_active=True, user__is_active=True)
        .prefetch_related(
            "barber_services__service"
        )
        .order_by("sort_order", "id")
    )

    return render(
        request,
        "pages/barber_list.html",
        {"barbers": barbers},
    )


# Create your views here.
