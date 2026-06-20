import hashlib
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.conf import settings
from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from common.permissions import IsSystemAdmin
from apps.audit.services import create_security_audit

from .jwt import EmailTokenObtainPairSerializer

from .models import PasswordResetToken, Permission, Role, RolePermission
from .serializers import (
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    PermissionSerializer,
    RoleListSerializer,
    RolePermissionsUpdateSerializer,
    RoleSerializer,
    UserCreateSerializer,
    UserMeSerializer,
    UserSerializer,
)

User = get_user_model()


def _token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _request_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


class LoginView(TokenObtainPairView):
    permission_classes = [AllowAny]
    serializer_class = EmailTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        email = request.data.get("email") or request.data.get(User.USERNAME_FIELD)
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            if email:
                User.objects.filter(email=email).update(last_login_at=timezone.now())
            user = User.objects.get(email=email)
            create_security_audit(
                action_type="login",
                user=user,
                ip_address=_request_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
            )
            data = response.data
            data["user"] = UserMeSerializer(user).data
            response.data = data
        return response

    def handle_exception(self, exc):
        email = self.request.data.get("email") or self.request.data.get(User.USERNAME_FIELD)
        user = User.objects.filter(email=email).first() if email else None
        create_security_audit(
            action_type="login_failed",
            user=user,
            ip_address=_request_ip(self.request),
            user_agent=self.request.META.get("HTTP_USER_AGENT", ""),
            metadata={"email": email or ""},
        )
        return super().handle_exception(exc)


class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]


class LogoutView(APIView):
    """Blacklist refresh token on logout."""

    def post(self, request):
        try:
            from rest_framework_simplejwt.tokens import RefreshToken

            refresh = request.data.get("refresh")
            if refresh:
                token = RefreshToken(refresh)
                token.blacklist()
        except Exception:
            pass
        create_security_audit(
            action_type="logout",
            user=request.user if request.user.is_authenticated else None,
            ip_address=_request_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(generics.RetrieveAPIView):
    serializer_class = UserMeSerializer

    def get_object(self):
        return self.request.user


class PasswordChangeView(APIView):
    def post(self, request):
        user = request.user
        old = request.data.get("old_password")
        new = request.data.get("new_password")
        if not old or not new:
            return Response(
                {"error": {"code": "validation_error", "message": "old_password and new_password required"}},
                status=400,
            )
        if not user.check_password(old):
            return Response(
                {"error": {"code": "validation_error", "message": "Invalid current password"}},
                status=400,
            )
        user.set_password(new)
        user.password_changed_at = timezone.now()
        user.save()
        create_security_audit(
            action_type="password_change",
            user=user,
            ip_address=_request_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
        )
        return Response({"detail": "Password updated."})


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        user = User.objects.filter(email=email, is_active=True).first()
        response_data = {
            "detail": "If the email exists, a password reset token has been generated."
        }
        if user:
            token = secrets.token_urlsafe(32)
            PasswordResetToken.objects.create(
                user=user,
                token_hash=_token_hash(token),
                expires_at=timezone.now() + timedelta(hours=1),
                requested_ip=_request_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
            )
            create_security_audit(
                action_type="password_reset_request",
                user=user,
                ip_address=_request_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
            )
            if settings.DEBUG:
                response_data["reset_token"] = token
        else:
            create_security_audit(
                action_type="password_reset_request_unknown",
                ip_address=_request_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
                metadata={"email": email},
            )
        return Response(response_data)


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reset_token = PasswordResetToken.objects.select_related("user").filter(
            token_hash=_token_hash(serializer.validated_data["token"]),
            used_at__isnull=True,
        ).first()
        if not reset_token or reset_token.is_expired:
            return Response(
                {"error": {"code": "validation_error", "message": "Invalid or expired reset token."}},
                status=400,
            )
        user = reset_token.user
        user.set_password(serializer.validated_data["new_password"])
        user.password_changed_at = timezone.now()
        user.save()
        reset_token.used_at = timezone.now()
        reset_token.save(update_fields=["used_at"])
        PasswordResetToken.objects.filter(user=user, used_at__isnull=True).exclude(
            id=reset_token.id
        ).update(used_at=timezone.now())
        create_security_audit(
            action_type="password_reset_confirm",
            user=user,
            ip_address=_request_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
        )
        return Response({"detail": "Password reset completed."})


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("-created_at")
    permission_classes = [IsAuthenticated, IsSystemAdmin]

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserSerializer

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        user = self.get_object()
        user.is_active = False
        user.save(update_fields=["is_active"])
        return Response(UserSerializer(user).data)

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        user = self.get_object()
        user.is_active = True
        user.save(update_fields=["is_active"])
        return Response(UserSerializer(user).data)


class RoleViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Role.objects.all()
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return RoleSerializer
        return RoleListSerializer

    @action(detail=True, methods=["put"], permission_classes=[IsAuthenticated, IsSystemAdmin])
    def permissions(self, request, pk=None):
        role = self.get_object()
        ser = RolePermissionsUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        RolePermission.objects.filter(role=role).delete()
        for pid in ser.validated_data["permission_ids"]:
            RolePermission.objects.create(role=role, permission_id=pid)
        return Response(RoleSerializer(role).data)


class PermissionListView(generics.ListAPIView):
    queryset = Permission.objects.all()
    serializer_class = PermissionSerializer
    permission_classes = [IsAuthenticated, IsSystemAdmin]
