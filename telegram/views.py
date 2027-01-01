"""Представление привязки Telegram-чата."""

from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from telegram.models import TelegramChat
from telegram.serializers import TelegramChatSerializer


@extend_schema(request=TelegramChatSerializer, responses=TelegramChatSerializer)
class TelegramLinkAPIView(APIView):
    """Привязывает чат к текущему пользователю."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Создаёт или обновляет привязку чата."""
        serializer = TelegramChatSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        # Повторная привязка обновляет chat_id, а не создаёт вторую запись.
        chat, created = TelegramChat.objects.update_or_create(
            user=request.user,
            defaults={"chat_id": serializer.validated_data["chat_id"]},
        )

        return Response(
            {"chat_id": chat.chat_id},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
