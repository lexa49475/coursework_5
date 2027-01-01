from django.contrib import admin

from habits.models import Habit


@admin.register(Habit)
class HabitAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "action",
        "time",
        "periodicity",
        "duration",
        "is_pleasant",
        "is_public",
        "created_at",
    )
    list_filter = (
        "is_pleasant",
        "is_public",
        "periodicity",
    )
    search_fields = (
        "action",
        "place",
        "user__email",
    )
    raw_id_fields = (
        "user",
        "related_habit",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
    )
