
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create or update deployment superuser"

    def handle(self, *args, **options):
        User = get_user_model()

        username_field = User.USERNAME_FIELD
        email = os.getenv("DJANGO_SUPERUSER_EMAIL")
        password = os.getenv("DJANGO_SUPERUSER_PASSWORD")

        if not email or not password:
            raise CommandError(
                "Set DJANGO_SUPERUSER_EMAIL and "
                "DJANGO_SUPERUSER_PASSWORD in environment."
            )

        user, created = User.objects.get_or_create(
            **{username_field: email},
        )

        user.set_password(password)
        user.is_staff = True
        user.is_superuser = True

        if hasattr(user, "role"):
            user.role = "admin"

        user.save()

        action = "created" if created else "updated"
        self.stdout.write(
            self.style.SUCCESS(
                f"Superuser {action} successfully."
            )
        )
