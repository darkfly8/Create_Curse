from rest_framework import serializers

from .models import Project, UserProjectRole


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = (
            "id",
            "code",
            "name",
            "location",
            "client_name",
            "description",
            "start_date",
            "estimated_completion_date",
            "status",
            "valuation_method",
            "created_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_by", "created_at", "updated_at")


class UserProjectRoleSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    user_full_name = serializers.CharField(source="user.full_name", read_only=True)
    role_code = serializers.CharField(source="role.code", read_only=True)
    role_name = serializers.CharField(source="role.name", read_only=True)

    class Meta:
        model = UserProjectRole
        fields = (
            "id",
            "user_id",
            "user_email",
            "user_full_name",
            "project_id",
            "role_id",
            "role_code",
            "role_name",
            "is_active",
            "assigned_at",
        )
        read_only_fields = ("id", "assigned_at")


class UserProjectRoleBriefSerializer(serializers.ModelSerializer):
    project_id = serializers.UUIDField(source="project.id")
    project_code = serializers.CharField(source="project.code")
    project_name = serializers.CharField(source="project.name")
    role_code = serializers.CharField(source="role.code")
    role_name = serializers.CharField(source="role.name")

    class Meta:
        model = UserProjectRole
        fields = (
            "project_id",
            "project_code",
            "project_name",
            "role_code",
            "role_name",
        )


class AssignMemberSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    role_id = serializers.UUIDField()
    is_active = serializers.BooleanField(default=True)
