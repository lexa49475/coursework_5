"""API пользователей."""

from rest_framework import mixins, permissions, viewsets

from users.serializers import UserSerializer


class UserViewSet(mixins.CreateModelMixin, viewsets.GenericViewSet):
    """Регистрация пользователя."""

    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]
