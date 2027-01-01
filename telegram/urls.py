"""Маршруты Telegram-привязки."""

from django.urls import path

from telegram.views import TelegramLinkAPIView

urlpatterns = [
    path("telegram/link/", TelegramLinkAPIView.as_view(), name="telegram-link"),
]
