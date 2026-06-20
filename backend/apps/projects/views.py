from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.audit.context import set_audit_context
from common.permissions import HasProjectAccess, IsSystemAdmin

from .models import Project, UserProjectRole
from .reporting import dashboard_summary
from .serializers import (
    AssignMemberSerializer,
    ProjectSerializer,
    UserProjectRoleSerializer,
)


class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["code", "name", "client_name"]
    filterset_fields = ["status"]
    ordering_fields = ["created_at", "name", "code"]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        set_audit_context(
            user=request.user,
            ip_address=request.META.get("REMOTE_ADDR"),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
        )

    def get_queryset(self):
        user = self.request.user
        if getattr(user, "is_system_admin", False):
            return Project.objects.all()
        project_ids = UserProjectRole.objects.filter(
            user=user, is_active=True
        ).values_list("project_id", flat=True)
        return Project.objects.filter(id__in=project_ids)

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "archive"):
            return [IsAuthenticated(), IsSystemAdmin()]
        return super().get_permissions()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["post"])
    def archive(self, request, pk=None):
        project = self.get_object()
        project.status = "archived"
        project.save(update_fields=["status", "updated_at"])
        return Response(ProjectSerializer(project).data)

    @action(detail=True, methods=["get"], url_path="summary")
    def summary(self, request, pk=None):
        project = self.get_object()
        return Response(dashboard_summary(project))

    @action(detail=True, methods=["get", "post"], url_path="members")
    def members(self, request, pk=None):
        project = self.get_object()
        if request.method == "GET":
            qs = UserProjectRole.objects.filter(project=project).select_related(
                "user", "role"
            )
            return Response(UserProjectRoleSerializer(qs, many=True).data)
        ser = AssignMemberSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        member, created = UserProjectRole.objects.update_or_create(
            user_id=ser.validated_data["user_id"],
            project=project,
            role_id=ser.validated_data["role_id"],
            defaults={
                "is_active": ser.validated_data.get("is_active", True),
                "assigned_by": request.user,
            },
        )
        return Response(
            UserProjectRoleSerializer(member).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class ProjectMemberDetailViewSet(viewsets.ModelViewSet):
    """PATCH/DELETE /projects/{id}/members/{member_id}/ — use nested router or manual."""

    serializer_class = UserProjectRoleSerializer
    permission_classes = [IsAuthenticated, IsSystemAdmin]

    def get_queryset(self):
        return UserProjectRole.objects.filter(project_id=self.kwargs["project_id"])
