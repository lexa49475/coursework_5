"""Модели Telegram-чатов и журнала напоминаний."""

from django.conf import settings
from django.db import models


class TelegramChat(models.Model):
    """Telegram-чат, привязанный к пользователю."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="telegram_chat",
        verbose_name="Пользователь",
    )
    chat_id = models.BigIntegerField(
        unique=True,
        verbose_name="ID чата",
    )

    class Meta:
        verbose_name = "Telegram чат"
        verbose_name_plural = "Telegram чаты"

    def __str__(self):
        return f"{self.user.email}: {self.chat_id}"


class ReminderLog(models.Model):
    """Отметка об отправленном напоминании."""

    habit = models.ForeignKey(
        "habits.Habit",
        on_delete=models.CASCADE,
        related_name="reminder_logs",
        verbose_name="Привычка",
    )
    date = models.DateField(
        verbose_name="Дата напоминания",
    )

    class Meta:
        verbose_name = "Запись напоминания"
        verbose_name_plural = "Записи напоминаний"
        constraints = [
            models.UniqueConstraint(
                fields=["habit", "date"],
                name="unique_habit_reminder_date",
            )
        ]

    def __str__(self):
        return f"{self.habit.action} - {self.date}"
