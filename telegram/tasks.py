"""Периодическая задача отправки напоминаний."""

import logging

from celery import shared_task
from django.utils import timezone

from habits.models import Habit
from telegram.models import ReminderLog
from telegram.services import send_telegram_message

logger = logging.getLogger(__name__)


@shared_task
def send_habit_reminder():
    """Отправляет напоминания на текущую минуту и возвращает их количество."""
    now = timezone.localtime()
    today = now.date()

    habits = (
        Habit.objects.filter(
            user__is_active=True,
            user__telegram_chat__isnull=False,
            time__hour=now.hour,
            time__minute=now.minute,
        )
        .select_related("user", "user__telegram_chat")
        .order_by("id")
    )

    sent = 0

    for habit in habits:
        # Одна отправка в день.
        if ReminderLog.objects.filter(habit=habit, date=today).exists():
            continue

        # Не отправляем раньше, чем закончился период привычки.
        last_log = ReminderLog.objects.filter(habit=habit).order_by("-date").first()
        if last_log and (today - last_log.date).days < habit.periodicity:
            continue

        try:
            send_telegram_message(
                habit.user.telegram_chat.chat_id,
                f"Пора выполнить привычку: {habit.action}. " f"Место: {habit.place}.",
            )
        except Exception:
            logger.exception("Не удалось отправить напоминание")
            continue

        ReminderLog.objects.create(habit=habit, date=today)
        sent += 1

    return sent
