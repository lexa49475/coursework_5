from rest_framework import serializers

from telegram.models import TelegramChat


class TelegramChatSerializer(serializers.ModelSerializer):
    chat_id = serializers.IntegerField()

    def validate_chat_id(self, value):
        queryset = TelegramChat.objects.filter(chat_id=value)
        request = self.context.get("request")
        if request is not None:
            queryset = queryset.exclude(user=request.user)
        if queryset.exists():
            raise serializers.ValidationError(
                "Этот чат уже используется другим пользователем"
            )
        return value
