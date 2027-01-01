"""Проверки бизнес-правил привычки."""

from django.core.exceptions import ValidationError


def validate_reward_and_related(habit):
    """Нельзя одновременно указывать вознаграждение и связанную привычку."""
    if habit.reward and habit.related_habit:
        raise ValidationError(
            "Нельзя одновременно указывать вознаграждение и связанную привычку."
        )


def validate_duration(habit):
    """Время выполнения не должно превышать 120 секунд."""
    if habit.duration > 120:
        raise ValidationError(
            {"duration": "Время выполнения не должно превышать 120 секунд."}
        )


def validate_related_habit(habit):
    """Связанная привычка должна быть приятной."""
    if habit.related_habit and not habit.related_habit.is_pleasant:
        raise ValidationError(
            {"related_habit": "Связанная привычка должна быть приятной."}
        )


def validate_pleasant_habit(habit):
    """У приятной привычки не может быть награды или связанной привычки."""
    if not habit.is_pleasant:
        return

    if habit.reward:
        raise ValidationError(
            {"reward": "Приятная привычка не может иметь вознаграждение."}
        )
    if habit.related_habit:
        raise ValidationError(
            {"related_habit": "Приятная привычка не может иметь связанную привычку."}
        )


def validate_periodicity(habit):
    """Периодичность должна быть от 1 до 7 дней."""
    if not 1 <= habit.periodicity <= 7:
        raise ValidationError(
            {"periodicity": "Периодичность должна быть от 1 до 7 дней."}
        )
