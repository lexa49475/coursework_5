from django.contrib import admin

from telegram.models import TelegramChat, ReminderLog


@admin.register(TelegramChat)
class TelegramChatAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "chat_id",
    )
    search_fields = (
        "user__email",
        "chat_id",
    )
    raw_id_fields = (
        "user",
    )

@admin.register(ReminderLog)
class ReminderLogAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "habit",
        "date",
    )
    list_filter = (
        "date",
    )
    raw_id_fields = (
        "habit",
    )
