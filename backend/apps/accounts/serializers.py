from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Permission, Role

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "phone",
            "is_active",
            "is_system_admin",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ("email", "full_name", "phone", "password", "is_system_admin")

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)


class UserMeSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()
    project_roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "phone",
            "is_active",
            "is_system_admin",
            "two_factor_enabled",
            "permissions",
            "project_roles",
        )

    def get_permissions(self, obj):
        return obj.get_permission_codes()

    def get_project_roles(self, obj):
        from apps.projects.serializers import UserProjectRoleBriefSerializer
        from apps.projects.models import UserProjectRole

        qs = UserProjectRole.objects.filter(user=obj, is_active=True).select_related(
            "project", "role"
        )
        return UserProjectRoleBriefSerializer(qs, many=True).data


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ("id", "code", "module", "action", "description", "created_at")


class RoleSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ("id", "code", "name", "description", "permissions", "created_at")

    def get_permissions(self, obj):
        from .models import RolePermission

        perms = Permission.objects.filter(
            id__in=RolePermission.objects.filter(role=obj).values_list("permission_id", flat=True)
        )
        return PermissionSerializer(perms, many=True).data


class RoleListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ("id", "code", "name", "description", "created_at")


class RolePermissionsUpdateSerializer(serializers.Serializer):
    permission_ids = serializers.ListField(child=serializers.UUIDField())


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(min_length=8, write_only=True)
