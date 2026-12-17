from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, AuthenticationFailed


class CookieJWTAuthentication(JWTAuthentication):
    """Custom JWT authentication class that retrieves the JWT token from cookies instead of the Authorization header."""

    def authenticate(self, request):
        """Authenticate the user based on the JWT token stored in cookies."""
        raw_token = request.COOKIES.get("access_token")

        if raw_token is None:
            return None

        try:
            validated_token = self.get_validated_token(raw_token)
        except (InvalidToken, AuthenticationFailed):
            return None

        return self.get_user(validated_token), validated_token
