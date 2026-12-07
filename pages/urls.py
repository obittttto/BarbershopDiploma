
from django.urls import path

from . import views

app_name = "pages"

urlpatterns = [
    path("", views.home, name="home"),
    path("barbers/", views.barber_list, name="barber_list"),
]
