from django.core.exceptions import ValidationError
from datetime import date, time, timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from barbers.models import Barber, BarberService
from services.models import Service, ServiceCategory
from schedule.models import WorkingHours
from booking.models import Appointment
from booking.services import create_appointment
from booking.services import cancel_appointment
from booking.services import complete_appointment

class CreateAppointmentTests(TestCase):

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

        self.barber = Barber.objects.create(
            user=self.barber_user,
            phone="+375291111111",
        )

        self.category = ServiceCategory.objects.create(
            name="Тестовая категория",
        )

        self.service = Service.objects.create(
            category=self.category,
            name="Тестовая стрижка",
            price=Decimal("30.00"),
            duration=60,
        )

        BarberService.objects.create(
            barber=self.barber,
            service=self.service,
        )

        self.future_date = timezone.localdate() + timedelta(days=3)

        WorkingHours.objects.create(
            barber=self.barber,
            weekday=self.future_date.weekday(),
            start_time=time(9, 0),
            end_time=time(18, 0),
        )

    def test_create_appointment_successfully(self):
        start_datetime = timezone.make_aware(
            timezone.datetime.combine(
                self.future_date,
                time(10, 0),
            )
        )

        appointment = create_appointment(
            client=self.client_user,
            barber=self.barber,
            service=self.service,
            start_datetime=start_datetime,
        )

        self.assertEqual(appointment.status, Appointment.Status.CONFIRMED)
        self.assertEqual(appointment.price, Decimal("30.00"))
        self.assertEqual(appointment.duration, 60)
        self.assertEqual(Appointment.objects.count(), 1)

    def test_cannot_book_overlapping_appointment(self):
        start_datetime = timezone.make_aware(
            timezone.datetime.combine(
                self.future_date,
                time(10, 0),
            )
        )

        create_appointment(
            client=self.client_user,
            barber=self.barber,
            service=self.service,
            start_datetime=start_datetime,
        )

        with self.assertRaises(ValidationError):
            create_appointment(
                client=self.client_user,
                barber=self.barber,
                service=self.service,
                start_datetime=start_datetime + timedelta(minutes=30),
            )

    def test_barber_cannot_create_appointment_as_client(self):
        start_datetime = timezone.make_aware(
            timezone.datetime.combine(
                self.future_date,
                time(10, 0),
            )
        )

        with self.assertRaises(ValidationError):
            create_appointment(
                client=self.barber_user,
                barber=self.barber,
                service=self.service,
                start_datetime=start_datetime,
            )

    def test_client_can_cancel_own_appointment(self):
        start_datetime = timezone.make_aware(
            timezone.datetime.combine(
                self.future_date,
                time(10, 0),
            )
        )

        appointment = create_appointment(
            client=self.client_user,
            barber=self.barber,
            service=self.service,
            start_datetime=start_datetime,
        )

        cancelled_appointment = cancel_appointment(
            user=self.client_user,
            appointment=appointment,
        )

        self.assertEqual(
            cancelled_appointment.status,
            Appointment.Status.CANCELLED,
        )

        cancelled_appointment.refresh_from_db()

        self.assertEqual(
            cancelled_appointment.status,
            Appointment.Status.CANCELLED,
        )

    def test_client_cannot_cancel_another_clients_appointment(self):
        another_client = User.objects.create_user(
            email="another@test.by",
            password="TestPassword123",
            role=User.Role.CLIENT,
        )

        start_datetime = timezone.make_aware(
            timezone.datetime.combine(
                self.future_date,
                time(10, 0),
            )
        )

        appointment = create_appointment(
            client=self.client_user,
            barber=self.barber,
            service=self.service,
            start_datetime=start_datetime,
        )

        with self.assertRaises(ValidationError):
            cancel_appointment(
                user=another_client,
                appointment=appointment,
            )

    def test_cannot_cancel_already_cancelled_appointment(self):
        start_datetime = timezone.make_aware(
            timezone.datetime.combine(
                self.future_date,
                time(10, 0),
            )
        )

        appointment = create_appointment(
            client=self.client_user,
            barber=self.barber,
            service=self.service,
            start_datetime=start_datetime,
        )

        cancel_appointment(
            user=self.client_user,
            appointment=appointment,
        )

        with self.assertRaises(ValidationError):
            cancel_appointment(
                user=self.client_user,
                appointment=appointment,
            )

    def test_admin_can_cancel_any_appointment(self):
        admin_user = User.objects.create_superuser(
            email="admin@test.by",
            password="TestPassword123",
        )

        start_datetime = timezone.make_aware(
            timezone.datetime.combine(
                self.future_date,
                time(10, 0),
            )
        )

        appointment = create_appointment(
            client=self.client_user,
            barber=self.barber,
            service=self.service,
            start_datetime=start_datetime,
        )

        cancelled_appointment = cancel_appointment(
            user=admin_user,
            appointment=appointment,
        )

        self.assertEqual(
            cancelled_appointment.status,
            Appointment.Status.CANCELLED,
        )

    def test_cancelled_appointment_releases_time_slot(self):
        start_datetime = timezone.make_aware(
            timezone.datetime.combine(
                self.future_date,
                time(10, 0),
            )
        )

        appointment = create_appointment(
            client=self.client_user,
            barber=self.barber,
            service=self.service,
            start_datetime=start_datetime,
        )

        cancel_appointment(
            user=self.client_user,
            appointment=appointment,
        )

        another_client = User.objects.create_user(
            email="second@test.by",
            password="TestPassword123",
            role=User.Role.CLIENT,
        )

        new_appointment = create_appointment(
            client=another_client,
            barber=self.barber,
            service=self.service,
            start_datetime=start_datetime,
        )

        self.assertEqual(
            new_appointment.status,
            Appointment.Status.CONFIRMED,
        )

        self.assertEqual(Appointment.objects.count(), 2)

    def test_cannot_cancel_completed_appointment(self):
        start_datetime = timezone.make_aware(
            timezone.datetime.combine(
                self.future_date,
                time(10, 0),
            )
        )

        appointment = create_appointment(
            client=self.client_user,
            barber=self.barber,
            service=self.service,
            start_datetime=start_datetime,
        )

        appointment.status = Appointment.Status.COMPLETED
        appointment.save(update_fields=["status", "updated_at"])

        with self.assertRaises(ValidationError):
            cancel_appointment(
                user=self.client_user,
                appointment=appointment,
            )

    def test_cannot_cancel_past_appointment(self):
        past_start_datetime = timezone.make_aware(
            timezone.datetime.combine(
                timezone.localdate() - timedelta(days=1),
                time(10, 0),
            )
        )

        appointment = Appointment.objects.create(
            client=self.client_user,
            barber=self.barber,
            service=self.service,
            start_datetime=past_start_datetime,
            end_datetime=past_start_datetime + timedelta(minutes=60),
            price=Decimal("30.00"),
            duration=60,
            status=Appointment.Status.CONFIRMED,
        )

        with self.assertRaises(ValidationError):
            cancel_appointment(
                user=self.client_user,
                appointment=appointment,
            )



    def test_barber_can_complete_own_finished_appointment(self):
        end_datetime = timezone.now() - timedelta(minutes=1)
        start_datetime = end_datetime - timedelta(minutes=60)

        appointment = Appointment.objects.create(
            client=self.client_user,
            barber=self.barber,
            service=self.service,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            price=Decimal("30.00"),
            duration=60,
            status=Appointment.Status.CONFIRMED,
        )

        completed = complete_appointment(
            user=self.barber_user,
            appointment=appointment,
        )

        self.assertEqual(
            completed.status,
            Appointment.Status.COMPLETED,
        )

        completed.refresh_from_db()

        self.assertEqual(
            completed.status,
            Appointment.Status.COMPLETED,
        )


    def test_barber_cannot_complete_another_barbers_appointment(self):
        another_barber_user = User.objects.create_user(
            email="another_barber@test.by",
            password="TestPassword123",
            role=User.Role.BARBER,
        )

        another_barber = Barber.objects.create(
            user=another_barber_user,
            phone="+375292222222",
        )

        start_datetime = timezone.now() - timedelta(hours=2)

        appointment = Appointment.objects.create(
            client=self.client_user,
            barber=another_barber,
            service=self.service,
            start_datetime=start_datetime,
            end_datetime=start_datetime + timedelta(minutes=60),
            price=Decimal("30.00"),
            duration=60,
            status=Appointment.Status.CONFIRMED,
        )

        with self.assertRaises(ValidationError):
            complete_appointment(
                user=self.barber_user,
                appointment=appointment,
            )


    def test_cannot_complete_appointment_before_end(self):
        start_datetime = timezone.now() + timedelta(hours=1)

        appointment = Appointment.objects.create(
            client=self.client_user,
            barber=self.barber,
            service=self.service,
            start_datetime=start_datetime,
            end_datetime=start_datetime + timedelta(minutes=60),
            price=Decimal("30.00"),
            duration=60,
            status=Appointment.Status.CONFIRMED,
        )

        with self.assertRaises(ValidationError):
            complete_appointment(
                user=self.barber_user,
                appointment=appointment,
            )
