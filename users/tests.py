from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class UserManagerTests(TestCase):
    def test_create_user_normalizes_email_and_hashes_password(self):
        user = User.objects.create_user(
            email="Test@Example.com",
            password="password123",
        )

        self.assertEqual(user.email, "test@example.com")
        self.assertTrue(user.check_password("password123"))
        self.assertEqual(str(user), "test@example.com")

    def test_create_user_requires_email(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password="password123")

    def test_create_superuser_sets_flags(self):
        user = User.objects.create_superuser(
            email="admin@example.com",
            password="password123",
        )

        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_active)


class UserAPITests(APITestCase):
    def test_registration_creates_user(self):
        response = self.client.post(
            "/api/users/",
            {
                "email": "new@example.com",
                "password": "password123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", response.data)
        self.assertTrue(User.objects.filter(email="new@example.com").exists())

    def test_registration_requires_password(self):
        response = self.client.post(
            "/api/users/",
            {"email": "new@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)

    def test_registration_rejects_duplicate_email(self):
        User.objects.create_user(
            email="owner@example.com",
            password="password123",
        )

        response = self.client.post(
            "/api/users/",
            {
                "email": "OWNER@example.com",
                "password": "password123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_jwt_login_and_refresh(self):
        owner = User.objects.create_user(
            email="owner@example.com",
            password="password123",
        )
        login_response = self.client.post(
            "/api/token/",
            {
                "email": owner.email,
                "password": "password123",
            },
            format="json",
        )

        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        self.assertIn("access", login_response.data)
        self.assertIn("refresh", login_response.data)

        refresh_response = self.client.post(
            "/api/token/refresh/",
            {"refresh": login_response.data["refresh"]},
            format="json",
        )

        self.assertEqual(refresh_response.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_response.data)

    def test_user_list_is_not_available(self):
        response = self.client.get("/api/users/")

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_user_update_and_delete_are_not_available(self):
        owner = User.objects.create_user(
            email="owner@example.com",
            password="password123",
        )
        other = User.objects.create_user(
            email="other@example.com",
            password="password123",
        )
        self.client.force_authenticate(user=owner)

        update_response = self.client.patch(
            f"/api/users/{other.id}/",
            {"first_name": "Взлом"},
            format="json",
        )
        delete_response = self.client.delete(f"/api/users/{other.id}/")

        self.assertEqual(update_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(delete_response.status_code, status.HTTP_404_NOT_FOUND)
        other.refresh_from_db()
        self.assertEqual(other.first_name, "")
