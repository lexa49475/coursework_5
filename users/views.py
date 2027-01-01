"""API пользователей."""

from django.contrib.auth import get_user_model
from rest_framework import permissions, viewsets

from users.serializers import UserSerializer

User = get_user_model()


class UserViewSet(viewsets.ModelViewSet):
    """Регистрация и управление пользователями."""

    queryset = User.objects.all()
    serializer_class = UserSerializer

    def get_permissions(self):
        """Разрешает регистрацию без авторизации."""
        if self.action == "create":
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]
