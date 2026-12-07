
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(TELEGRAM_WEBHOOK_SECRET="test-secret")
class TelegramWebhookTests(TestCase):

    def test_webhook_rejects_request_without_secret(self):
        response = self.client.post(
            reverse("telegram_bot:webhook"),
            data="{}",
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)


    def test_webhook_rejects_wrong_secret(self):
        response = self.client.post(
            reverse("telegram_bot:webhook"),
            data="{}",
            content_type="application/json",
            HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN="wrong-secret",
        )

        self.assertEqual(response.status_code, 403)

    def test_webhook_rejects_get_request(self):
        response = self.client.get(
            reverse("telegram_bot:webhook"),
        )

        self.assertEqual(response.status_code, 405)


# Create your tests here.
