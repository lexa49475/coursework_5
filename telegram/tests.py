from datetime import datetime, time, timedelta
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from habits.models import Habit
from telegram.models import ReminderLog, TelegramChat
from telegram.services import send_telegram_message
from telegram.tasks import send_habit_reminder

User = get_user_model()


class TelegramModelTests(TestCase):
    def test_str_methods(self):
        user = User.objects.create_user(
            email="owner@example.com",
            password="password123",
        )
        chat = TelegramChat.objects.create(user=user, chat_id=123)
        habit = Habit.objects.create(
            user=user,
            place="Дом",
            time=time(10, 0),
            action="Читать",
            duration=60,
        )
        reminder = ReminderLog.objects.create(
            habit=habit,
            date=timezone.localdate(),
        )

        self.assertIn(user.email, str(chat))
        self.assertIn(habit.action, str(reminder))


class TelegramLinkAPITests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="owner@example.com",
            password="password123",
        )
        self.other = User.objects.create_user(
            email="other@example.com",
            password="password123",
        )
        self.client.force_authenticate(user=self.owner)

    def test_link_creates_chat(self):
        response = self.client.post(
            "/api/telegram/link/",
            {"chat_id": 123},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["chat_id"], 123)
        self.assertTrue(
            TelegramChat.objects.filter(
                user=self.owner,
                chat_id=123,
            ).exists()
        )

    def test_relink_updates_existing_chat(self):
        self.client.post(
            "/api/telegram/link/",
            {"chat_id": 123},
            format="json",
        )

        response = self.client.post(
            "/api/telegram/link/",
            {"chat_id": 456},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            TelegramChat.objects.get(user=self.owner).chat_id,
            456,
        )

    def test_link_rejects_chat_used_by_another_user(self):
        TelegramChat.objects.create(user=self.other, chat_id=999)

        response = self.client.post(
            "/api/telegram/link/",
            {"chat_id": 999},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("chat_id", response.data)

    def test_link_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.post(
            "/api/telegram/link/",
            {"chat_id": 123},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_link_rejects_invalid_chat_id(self):
        response = self.client.post(
            "/api/telegram/link/",
            {"chat_id": "not-a-number"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class TelegramServiceTests(TestCase):
    @override_settings(TELEGRAM_BOT_TOKEN="test-token", TELEGRAM_TIMEOUT=10)
    @patch("telegram.services.requests.post")
    def test_send_message_request(self, mock_post):
        response = MagicMock()
        mock_post.return_value = response

        send_telegram_message(123, "Привет")

        mock_post.assert_called_once_with(
            "https://api.telegram.org/bottest-token/sendMessage",
            data={"chat_id": 123, "text": "Привет"},
            timeout=10,
        )
        response.raise_for_status.assert_called_once()


class TelegramTaskTests(TestCase):
    def setUp(self):
        self.now = datetime(
            2026,
            1,
            10,
            10,
            0,
            tzinfo=timezone.get_current_timezone(),
        )
        self.today = self.now.date()
        self.user = User.objects.create_user(
            email="owner@example.com",
            password="password123",
        )
        self.chat = TelegramChat.objects.create(
            user=self.user,
            chat_id=123,
        )

    def make_habit(self, user=None, **overrides):
        data = {
            "user": user or self.user,
            "place": "Дом",
            "time": time(10, 0),
            "action": "Читать",
            "duration": 60,
        }
        data.update(overrides)
        return Habit.objects.create(**data)

    def run_task(self):
        with (
            patch(
                "telegram.tasks.timezone.localtime",
                return_value=self.now,
            ),
            patch(
                "telegram.tasks.send_telegram_message",
            ) as send,
        ):
            result = send_habit_reminder()
        return result, send

    def test_sends_only_due_active_habits_with_chat(self):
        due = self.make_habit(action="Читать")

        inactive = User.objects.create_user(
            email="inactive@example.com",
            password="password123",
            is_active=False,
        )
        TelegramChat.objects.create(user=inactive, chat_id=124)
        self.make_habit(user=inactive, action="Неактивная")

        no_chat = User.objects.create_user(
            email="nochat@example.com",
            password="password123",
        )
        self.make_habit(user=no_chat, action="Без чата")

        self.make_habit(action="Не сейчас", time=time(11, 0))

        result, send = self.run_task()

        self.assertEqual(result, 1)
        send.assert_called_once()
        self.assertEqual(send.call_args.args[0], self.chat.chat_id)
        self.assertIn("Читать", send.call_args.args[1])
        self.assertTrue(
            ReminderLog.objects.filter(
                habit=due,
                date=self.today,
            ).exists()
        )

    def test_does_not_send_twice_on_same_day(self):
        habit = self.make_habit()
        ReminderLog.objects.create(habit=habit, date=self.today)

        result, send = self.run_task()

        self.assertEqual(result, 0)
        send.assert_not_called()

    def test_skips_habit_until_periodicity_is_due(self):
        habit = self.make_habit(periodicity=2)
        ReminderLog.objects.create(
            habit=habit,
            date=self.today - timedelta(days=1),
        )

        result, send = self.run_task()

        self.assertEqual(result, 0)
        send.assert_not_called()

    def test_sends_habit_after_periodicity_interval(self):
        habit = self.make_habit(periodicity=2)
        ReminderLog.objects.create(
            habit=habit,
            date=self.today - timedelta(days=2),
        )

        result, send = self.run_task()

        self.assertEqual(result, 1)
        send.assert_called_once()

    def test_send_error_does_not_create_reminder_log(self):
        habit = self.make_habit()

        with (
            patch(
                "telegram.tasks.timezone.localtime",
                return_value=self.now,
            ),
            patch(
                "telegram.tasks.send_telegram_message",
                side_effect=Exception("Telegram unavailable"),
            ),
        ):
            result = send_habit_reminder()

        self.assertEqual(result, 0)
        self.assertFalse(
            ReminderLog.objects.filter(
                habit=habit,
                date=self.today,
            ).exists()
        )
