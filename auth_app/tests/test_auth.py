from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken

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


class LoginTests(APITestCase):
    """Tests for the user login endpoint and JWT token handling."""

    def setUp(self):
        """Set up the test case by defining the URL for login and creating a test user."""
        self.login_url = reverse("login")
        self.refresh_url = reverse("token_refresh")
        self.user = User.objects.create_user(
            username="testuser",
            email="testuser@mail.com",
            password="password123",
        )

    def test_login_200_success_sets_httponly_cookies(self):
        """Ensure login sets an HttpOnly cookie and returns a 200 status code on success."""
        user_data = {"username": self.user.username, "password": "password123"}

        response = self.client.post(self.login_url, user_data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        expected_data = {
            "detail": "Login successfully!",
            "user": {
                "id": self.user.id,
                "username": self.user.username,
                "email": self.user.email,
            },
        }

        self.assertEqual(expected_data, response.data)
        self.assertIn("access_token", response.cookies)
        self.assertIn("refresh_token", response.cookies)
        self.assertTrue(response.cookies["access_token"]["httponly"])
        self.assertTrue(response.cookies["refresh_token"]["httponly"])

    def test_login_401_fail_invalid_credentials(self):
        """Ensure login fails with a 401 status code when invalid credentials are provided."""
        self.user_data = {"username": self.user.username, "password": "wrongPassword"}

        response = self.client.post(self.login_url, self.user_data, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data["detail"], "No active account found with the given credentials")
        self.assertNotIn("access_token", response.cookies)
        self.assertNotIn("refresh_token", response.cookies)

    def test_token_refresh_200_success(self):
        """Ensure that the token refresh endpoint works correctly and sets a new access token in the cookies."""
        self.user_data = {"username": self.user.username, "password": "password123"}

        login_response = self.client.post(self.login_url, self.user_data, format="json")

        self.assertEqual(login_response.status_code, status.HTTP_200_OK)

        refresh_response = self.client.post(self.refresh_url, format="json")

        self.assertEqual(refresh_response.status_code, status.HTTP_200_OK)
        self.assertEqual(refresh_response.data["detail"], "Token refreshed")
        self.assertIn("access_token", refresh_response.cookies)
        self.assertTrue(refresh_response.cookies["access_token"]["httponly"])

    def test_token_refresh_401_fail_missing_cookie(self):
        """Ensure that the token refresh endpoint returns a 401 status code when the refresh token cookie is missing."""
        response = self.client.post(self.refresh_url, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data, {"detail": "Refresh token not found"})

    def test_token_refresh_401_fail_invalid_token(self):
        """Ensure that the token refresh endpoint returns a 401 status code when an invalid refresh token is provided."""
        self.client.cookies["refresh_token"] = "invalidToken"
        response = self.client.post(self.refresh_url, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data, {"detail": "Refresh token is invalid"})


class LogoutTests(APITestCase):
    """Tests for the user logout endpoint and JWT token blacklisting."""

    def setUp(self):
        """Set up the test case by defining the URL for login and creating a test user."""
        self.login_url = reverse("login")
        self.logout_url = reverse("logout")
        self.refresh_url = reverse("token_refresh")
        self.user = User.objects.create_user(
            username="testuser",
            email="testuser@mail.com",
            password="password123",
        )

    def test_logout_200_success_blacklist_token(self):
        """Ensure that the logout endpoint works correctly, blacklists the refresh token and deletes the cookies."""
        user_data = {"username": self.user.username, "password": "password123"}

        login_response = self.client.post(self.login_url, user_data, format="json")
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)

        logout_response = self.client.post(self.logout_url, format="json")

        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)
        self.assertEqual(logout_response.data, {"detail": "Log-Out successfully! All Tokens will be deleted. Refresh token is now invalid."})

        # Cookies have been cleared and set to max-age=0
        self.assertEqual(logout_response.cookies["access_token"].value, "")
        self.assertEqual(logout_response.cookies["refresh_token"].value, "")
        self.assertEqual(logout_response.cookies["access_token"]["max-age"], 0)
        self.assertEqual(logout_response.cookies["refresh_token"]["max-age"], 0)

        # Check if the token is actually on the blacklist
        self.assertEqual(BlacklistedToken.objects.count(), 1)

    def test_logout_401_fail_not_authenticated(self):
        """Ensure that the logout endpoint returns a 401 status code when the user is not authenticated."""
        response = self.client.post(self.logout_url, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(BlacklistedToken.objects.count(), 0)

    def test_logout_401_fail_blacklisted_refresh_token(self):
        """Ensure that the logout endpoint returns a 401 status code when the refresh token is already blacklisted."""
        user_data = {"username": self.user.username, "password": "password123"}

        login_response = self.client.post(self.login_url, user_data, format="json")
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)

        old_refresh_token = login_response.cookies["refresh_token"].value

        logout_response = self.client.post(self.logout_url, format="json")
        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)

        self.client.cookies["refresh_token"] = old_refresh_token

        refresh_response = self.client.post(self.refresh_url, format="json")
        self.assertEqual(refresh_response.status_code, status.HTTP_401_UNAUTHORIZED)
