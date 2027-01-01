"""Сериализация привычек и проверка данных API."""

from copy import copy

from rest_framework import serializers

from habits.models import Habit


class HabitSerializer(serializers.ModelSerializer):
    """Сериализатор привычки с проверкой модели."""

    user = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Habit
        fields = [
            "id",
            "user",
            "place",
            "time",
            "action",
            "is_pleasant",
            "related_habit",
            "periodicity",
            "reward",
            "duration",
            "is_public",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]

    def validate(self, attrs):
        """Проверяет итоговое состояние привычки."""
        # Копия позволяет проверить старые поля вместе с новыми данными.
        instance = copy(self.instance) if self.instance else Habit()
        for field, value in attrs.items():
            setattr(instance, field, value)
        instance.clean()
        return attrs
