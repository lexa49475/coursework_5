from datetime import time

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from habits.models import Habit
from habits.serializers import HabitSerializer

User = get_user_model()


class HabitValidatorTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="owner@example.com",
            password="password123",
        )

    def make_habit(self, **overrides):
        data = {
            "user": self.user,
            "place": "Дом",
            "time": time(10, 0),
            "action": "Читать",
            "duration": 60,
        }
        data.update(overrides)
        return Habit(**data)

    def make_pleasant_habit(self):
        return Habit.objects.create(
            user=self.user,
            place="Дом",
            time=time(9, 0),
            action="Выпить кофе",
            is_pleasant=True,
            duration=30,
        )

    def test_valid_habit_passes_validation(self):
        self.make_habit().full_clean()

    def test_reward_and_related_habit_are_mutually_exclusive(self):
        pleasant = self.make_pleasant_habit()
        habit = self.make_habit(reward="Кофе", related_habit=pleasant)

        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_duration_cannot_exceed_120_seconds(self):
        self.make_habit(duration=120).full_clean()

        with self.assertRaises(ValidationError):
            self.make_habit(duration=121).full_clean()

    def test_related_habit_must_be_pleasant(self):
        useful = self.make_habit()
        useful.save()
        habit = self.make_habit(related_habit=useful)

        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_pleasant_habit_cannot_have_reward(self):
        habit = self.make_habit(is_pleasant=True, reward="Кофе")

        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_pleasant_habit_cannot_have_related_habit(self):
        pleasant = self.make_pleasant_habit()
        habit = self.make_habit(is_pleasant=True, related_habit=pleasant)

        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_periodicity_must_be_between_1_and_7(self):
        self.make_habit(periodicity=1).full_clean()
        self.make_habit(periodicity=7).full_clean()

        for periodicity in (0, 8):
            with self.subTest(periodicity=periodicity):
                with self.assertRaises(ValidationError):
                    self.make_habit(periodicity=periodicity).full_clean()

    def test_str_contains_user_email_and_action(self):
        habit = self.make_habit()
        habit.save()

        self.assertIn(self.user.email, str(habit))
        self.assertIn(habit.action, str(habit))


class HabitSerializerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="owner@example.com",
            password="password123",
        )
        self.habit = Habit.objects.create(
            user=self.user,
            place="Дом",
            time=time(10, 0),
            action="Читать",
            reward="Кофе",
            duration=60,
        )

    def test_partial_update_checks_existing_fields(self):
        serializer = HabitSerializer(
            instance=self.habit,
            data={"is_pleasant": True},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("reward", serializer.errors)


class HabitAPITests(APITestCase):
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
        self.habit = self.make_habit(user=self.owner, action="Моя привычка")

    def make_habit(self, **overrides):
        data = {
            "user": self.owner,
            "place": "Дом",
            "time": time(10, 0),
            "action": "Читать",
            "duration": 60,
        }
        data.update(overrides)
        return Habit.objects.create(**data)

    def test_list_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.get("/api/habits/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_returns_only_own_habits(self):
        self.make_habit(user=self.other, action="Чужая привычка")

        response = self.client.get("/api/habits/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["id"],
            self.habit.id,
        )

    def test_public_list_is_available_without_authentication(self):
        self.make_habit(
            user=self.owner,
            action="Публичная своя",
            is_public=True,
        )
        self.make_habit(
            user=self.other,
            action="Публичная чужая",
            is_public=True,
        )
        self.client.force_authenticate(user=None)

        response = self.client.get("/api/habits/public/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        self.assertTrue(all(item["is_public"] for item in response.data["results"]))

    def test_public_list_is_paginated_by_five(self):
        for index in range(6):
            self.make_habit(
                user=self.owner,
                action=f"Публичная {index}",
                is_public=True,
            )
        self.client.force_authenticate(user=None)

        response = self.client.get("/api/habits/public/?limit=5&offset=0")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 6)
        self.assertEqual(len(response.data["results"]), 5)
        self.assertIsNotNone(response.data["next"])

    def test_create_sets_owner_from_request(self):
        payload = {
            "place": "Дом",
            "time": "11:00",
            "action": "Гулять",
            "duration": 60,
        }

        response = self.client.post("/api/habits/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"], self.owner.id)
        self.assertTrue(
            Habit.objects.filter(
                user=self.owner,
                action="Гулять",
            ).exists()
        )

    def test_create_rejects_duration_over_120(self):
        payload = {
            "place": "Дом",
            "time": "11:00",
            "action": "Гулять",
            "duration": 121,
        }

        response = self.client.post("/api/habits/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("duration", response.data)

    def test_create_rejects_non_pleasant_related_habit(self):
        related = self.make_habit(action="Полезная связанная")
        payload = {
            "place": "Дом",
            "time": "11:00",
            "action": "Гулять",
            "duration": 60,
            "related_habit": related.id,
        }

        response = self.client.post("/api/habits/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("related_habit", response.data)

    def test_update_own_habit(self):
        response = self.client.patch(
            f"/api/habits/{self.habit.id}/",
            {"place": "Парк"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.habit.refresh_from_db()
        self.assertEqual(self.habit.place, "Парк")

    def test_update_other_users_habit_returns_404(self):
        other_habit = self.make_habit(user=self.other, action="Чужая")

        response = self.client.patch(
            f"/api/habits/{other_habit.id}/",
            {"place": "Парк"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_own_habit(self):
        response = self.client.delete(f"/api/habits/{self.habit.id}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Habit.objects.filter(pk=self.habit.id).exists())

    def test_delete_other_users_habit_returns_404(self):
        other_habit = self.make_habit(user=self.other, action="Чужая")

        response = self.client.delete(f"/api/habits/{other_habit.id}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Habit.objects.filter(pk=other_habit.id).exists())

    def test_public_endpoint_rejects_write(self):
        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            "/api/habits/public/",
            {"place": "Парк"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
