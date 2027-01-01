"""Отправка сообщений через Telegram Bot API."""

import requests
from django.conf import settings


def send_telegram_message(chat_id, message):
    """Отправляет сообщение и проверяет HTTP-ответ Telegram."""
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    response = requests.post(
        url,
        data={
            "chat_id": chat_id,
            "text": message,
        },
        timeout=settings.TELEGRAM_TIMEOUT,
    )
    response.raise_for_status()
