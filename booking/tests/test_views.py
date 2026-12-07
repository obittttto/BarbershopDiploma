from decimal import Decimal

from barbers.models import Barber
from services.models import Service, ServiceCategory
from django.test import TestCase
from django.urls import reverse

from accounts.models import User


class BookingViewAccessTests(TestCase):

    def setUp(self):
        self.client_user = User.objects.create_user(
            email="client@test.by",
            password="TestPassword123",
            role=User.Role.CLIENT,
        )

        self.barber_user = User.objects.create_user(
            email="barber@test.by",
            password="TestPassword123",
            role=User.Role.BARBER,
        )

    def test_anonymous_user_redirected_from_booking_create(self):
        response = self.client.get(
            reverse("booking:create")
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_anonymous_user_redirected_from_booking_confirm(self):
        response = self.client.post(
            reverse("booking:confirm")
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_barber_cannot_access_booking_create(self):
        self.client.force_login(self.barber_user)

        response = self.client.get(
            reverse("booking:create")
        )

        self.assertRedirects(
            response,
            reverse("pages:home"),
        )

    def test_barber_cannot_confirm_booking(self):
        self.client.force_login(self.barber_user)

        response = self.client.post(
            reverse("booking:confirm"),
            {},
        )

        self.assertRedirects(
            response,
            reverse("pages:home"),
        )

    def test_client_cannot_book_service_not_provided_by_barber(self):
        self.client.force_login(self.client_user)

        response = self.client.post(
            reverse("booking:confirm"),
            {
                "barber": 99999,
                "service": 99999,
                "start_datetime": "2026-12-07T09:00:00+03:00",
            },
        )

        self.assertEqual(response.status_code, 404)

    def test_invalid_datetime_redirects_to_booking_create(self):
        self.client.force_login(self.client_user)

        barber = Barber.objects.create(
            user=self.barber_user,
            phone="+375291111111",
        )

        category = ServiceCategory.objects.create(
            name="Тестовая категория",
        )

        service = Service.objects.create(
            category=category,
            name="Тестовая стрижка",
            price=Decimal("30.00"),
            duration=60,
        )

        response = self.client.post(
            reverse("booking:confirm"),
            {
                "barber": barber.pk,
                "service": service.pk,
                "start_datetime": "invalid-datetime",
            },
        )

        self.assertRedirects(
            response,
            reverse("booking:create"),
        )