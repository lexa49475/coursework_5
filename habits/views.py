"""Представления API привычек."""

from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from habits.models import Habit
from habits.serializers import HabitSerializer


class HabitViewSet(viewsets.ModelViewSet):
    """CRUD своих привычек и публичный список."""

    queryset = Habit.objects.all()
    serializer_class = HabitSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Возвращает только привычки текущего пользователя."""
        return (
            Habit.objects.filter(user=self.request.user)
            .select_related("related_habit")
            .order_by("id")
        )

    def perform_create(self, serializer):
        """Назначает владельцем текущего пользователя."""
        serializer.save(user=self.request.user)

    @action(
        detail=False,
        methods=["get"],
        permission_classes=[permissions.AllowAny],
        url_path="public",
    )
    def public(self, request):
        """Отдаёт публичные привычки без авторизации."""
        queryset = (
            Habit.objects.filter(is_public=True)
            .select_related("user", "related_habit")
            .order_by("id")
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
