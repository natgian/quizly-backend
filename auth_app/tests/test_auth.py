from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class RegistrationTests(APITestCase):
    """Tests for the user registration endpoint."""

    def setUp(self):
        """Set up the test case by defining the URL for registration and user data."""
        self.url = reverse("register")
        self.user_data = {
            "username": "testuser",
            "password": "password123",
            "confirmed_password": "password123",
            "email": "testuser@mail.com",
        }

    def test_user_registration_201_success(self):
        """Ensure a user can register successfully."""
        response = self.client.post(self.url, self.user_data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data, {"detail": "User created successfully!"})
        self.assertEqual(User.objects.count(), 1)

        user = User.objects.get()

        self.assertEqual(user.username, "testuser")
        self.assertEqual(user.email, "testuser@mail.com")
        self.assertNotEqual(user.password, "password123")

    def test_user_registation_400_fail_passwords_missmatch(self):
        """Ensure registration fails with a 400 error if passwords don't match."""
        self.user_data["confirmed_password"] = "wrongPassword"
        response = self.client.post(self.url, self.user_data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(User.objects.count(), 0)

    def test_user_registration_400_fail_passwords_missing_fields(self):
        """Ensure registration fails with a 400 error if required fields are missing."""
        self.user_data.pop("confirmed_password")
        response = self.client.post(self.url, self.user_data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(User.objects.count(), 0)

    def test_user_registration_400_fail_email_already_exists(self):
        """Ensure registration fails with a 400 error if the email already exists."""
        User.objects.create_user(
            username="existinguser",
            email="testuser@mail.com",
            password="password123",
        )

        response = self.client.post(self.url, self.user_data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(User.objects.count(), 1)
