from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated

from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = "__all__"


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["project_id", "user_id", "entity_type", "action_type"]
    ordering_fields = ["created_at"]

    def get_queryset(self):
        user = self.request.user
        if getattr(user, "is_system_admin", False):
            return AuditLog.objects.all()
        from apps.projects.models import UserProjectRole

        project_ids = UserProjectRole.objects.filter(
            user=user, is_active=True
        ).values_list("project_id", flat=True)
        return AuditLog.objects.filter(project_id__in=project_ids)
