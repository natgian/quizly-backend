from django.urls import path, include
from rest_framework.routers import SimpleRouter

from quiz_app.api.views import QuizViewSet

router = SimpleRouter()
router.register(r"quizzes", QuizViewSet, basename="quiz")

urlpatterns = [
    path("", include(router.urls)),
]
