import json
import hmac
import logging

logger = logging.getLogger(__name__)

from asgiref.sync import sync_to_async
from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from telegram import Update
from telegram.ext import Application, CommandHandler

from accounts.models import User, TelegramLinkToken


@sync_to_async
def link_telegram_account(token, chat_id):
    try:
        with transaction.atomic():
            link_token = (
                TelegramLinkToken.objects
                .select_for_update()
                .select_related("user")
                .get(token=token)
            )

            user = User.objects.select_for_update().get(
                pk=link_token.user_id
            )

            if link_token.used_at is not None:
                return "used"

            if link_token.expires_at <= timezone.now():
                return "expired"

            if user.role != "client":
                return "wrong_role"

            if user.telegram_chat_id and user.telegram_chat_id != chat_id:
                return "already_linked"

            other_user = User.objects.filter(
                telegram_chat_id=chat_id
            ).exclude(pk=user.pk).exists()

            if other_user:
                return "chat_taken"

            user.telegram_chat_id = chat_id
            user.save(update_fields=["telegram_chat_id"])

            link_token.used_at = timezone.now()
            link_token.save(update_fields=["used_at"])

            return "success"

    except TelegramLinkToken.DoesNotExist:
        return "invalid"

    except IntegrityError:
        return "chat_taken"


async def start(update: Update, context):
    if not update.message:
        return

    chat_id = update.effective_chat.id

    if not context.args:
        await update.message.reply_text(
            "Привет! 👋\n"
            "Это официальный бот BARBER SHOP.\n\n"
            "Чтобы привязать Telegram к личному кабинету, "
            "открой ссылку привязки из профиля на сайте."
        )
        return

    token = context.args[0]

    result = await link_telegram_account(token, chat_id)

    messages = {
        "success": "✅ Telegram успешно привязан к твоему аккаунту!",
        "expired": "⌛ Ссылка истекла. Создай новую в личном кабинете.",
        "used": "Этот токен уже использован.",
        "invalid": "❌ Ссылка недействительна.",
        "wrong_role": "Привязка доступна только клиентам.",
        "already_linked": "К аккаунту уже привязан другой Telegram.",
        "chat_taken": "Этот Telegram уже привязан к другому аккаунту.",
    }

    await update.message.reply_text(
        messages.get(result, "Не удалось выполнить привязку.")
    )


async def process_telegram_update(request):
    application = (
        Application.builder()
        .token(settings.TELEGRAM_BOT_TOKEN)
        .build()
    )

    application.add_handler(CommandHandler("start", start))

    await application.initialize()

    try:
        update = Update.de_json(
            json.loads(request.body.decode("utf-8")),
            application.bot,
        )
        await application.process_update(update)

    finally:
        await application.shutdown()

    return JsonResponse({"ok": True})


@csrf_exempt
async def telegram_webhook(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    expected_secret = settings.TELEGRAM_WEBHOOK_SECRET
    received_secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token",
        "",
    )

    if not expected_secret or not hmac.compare_digest(
        expected_secret,
        received_secret,
    ):
        return JsonResponse({"error": "Forbidden"}, status=403)

    if not settings.TELEGRAM_BOT_TOKEN:
        return JsonResponse(
            {"error": "Telegram bot token is not configured"},
            status=500,
        )

    try:
        return await process_telegram_update(request)
    except Exception:
        logger.exception("Telegram webhook processing failed")
        return JsonResponse(
            {"error": "Telegram processing failed"},
            status=500,
        )




# Create your views here.
