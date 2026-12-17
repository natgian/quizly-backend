from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework.views import APIView

from auth_app.api.serializers import RegistrationSerializer, CustomTokenObtainPairSerializer


class RegistrationView(APIView):
    """View for user registration."""

    permission_classes = [AllowAny]

    def post(self, request):
        """Handle POST requests for user registration."""
        serializer = RegistrationSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response({"detail": "User created successfully!"}, status=status.HTTP_201_CREATED)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(TokenObtainPairView):
    """View for obtaining JWT tokens and setting them in cookies."""

    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        """Handle POST requests for obtaining JWT tokens and setting them in cookies."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        access = serializer.validated_data["access"]
        refresh = serializer.validated_data["refresh"]
        user_data = serializer.validated_data["user"]

        response = Response(
            {
                "detail": "Login successfully!",
                "user": user_data,
            }
        )

        response.set_cookie(
            key="access_token",
            value=access,
            httponly=True,
            secure=True,
            samesite="Lax",
        )

        response.set_cookie(
            key="refresh_token",
            value=refresh,
            httponly=True,
            secure=True,
            samesite="Lax",
        )

        return response


class CookieTokenRefreshView(TokenRefreshView):
    """View for refreshing JWT tokens and updating the access token in cookies."""

    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        """Handle POST requests for refreshing JWT tokens and updating the access token in cookies."""
        refresh_token = request.COOKIES.get("refresh_token")

        if refresh_token is None:
            return Response(
                {"detail": "Refresh token not found"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        serializer = self.get_serializer(data={"refresh": refresh_token})

        try:
            serializer.is_valid(raise_exception=True)
        except (TokenError, ValidationError):
            return Response(
                {"detail": "Refresh token is invalid"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        access_token = serializer.validated_data.get("access")

        response = Response({"detail": "Token refreshed"})

        response.set_cookie(
            key="access_token",
            value=access_token,
            httponly=True,
            secure=True,
            samesite="Lax",
        )

        return response


class LogoutView(APIView):
    """View for logging out users and blacklisting the refresh token."""

    def post(self, request):
        """Handle POST requests for logging out users and blacklisting the refresh token."""
        refresh_token = request.COOKIES.get("refresh_token")

        response = Response(
            {
                "detail": "Log-Out successfully! All Tokens will be deleted. Refresh token is now invalid.",
            },
            status=status.HTTP_200_OK,
        )

        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except TokenError:
                pass

        response.delete_cookie(key="access_token", samesite="Lax")
        response.delete_cookie(key="refresh_token", samesite="Lax")

        return response


class TestAutheticatedView(APIView):

    def get(self, request):
        return Response({"message": "Welcome!"})
