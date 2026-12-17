from django.urls import path

from auth_app.api.views import CookieTokenRefreshView, LoginView, LogoutView, RegistrationView, TestAutheticatedView

urlpatterns = [
    path("register/", RegistrationView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("token/refresh/", CookieTokenRefreshView.as_view(), name="token_refresh"),
    path("only_authenticated/", TestAutheticatedView.as_view(), name="only_authenticated"),
    path("logout/", LogoutView.as_view(), name="logout"),
]
