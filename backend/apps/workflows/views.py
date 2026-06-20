from django.db.models import F
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.choices import RecordStatus

from .models import WorkflowDefinition, WorkflowInstance
from .serializers import WorkflowDefinitionSerializer, WorkflowInstanceSerializer
from .services import approve_step, reject_step


class WorkflowDefinitionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = WorkflowDefinition.objects.filter(is_active=True).prefetch_related("steps")
    serializer_class = WorkflowDefinitionSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "code"
    lookup_value_regex = "[^/]+"


class WorkflowInstanceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = WorkflowInstance.objects.select_related("workflow_definition", "project")
    serializer_class = WorkflowInstanceSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["entity_type", "status", "project_id"]

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        instance = self.get_object()
        instance = approve_step(
            instance=instance,
            user=request.user,
            comments=request.data.get("comments", ""),
        )
        return Response(WorkflowInstanceSerializer(instance).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        instance = self.get_object()
        comments = request.data.get("comments", "")
        if not comments:
            return Response(
                {"error": {"code": "validation_error", "message": "comments required"}},
                status=400,
            )
        instance = reject_step(instance=instance, user=request.user, comments=comments)
        return Response(WorkflowInstanceSerializer(instance).data)


class PendingApprovalsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from apps.projects.models import UserProjectRole

        if getattr(request.user, "is_system_admin", False):
            qs = WorkflowInstance.objects.filter(
                status__in=[RecordStatus.SUBMITTED, RecordStatus.PENDING_REVIEW]
            )
        else:
            role_ids = UserProjectRole.objects.filter(
                user=request.user, is_active=True
            ).values_list("role_id", flat=True)
            qs = (
                WorkflowInstance.objects.filter(
                    status__in=[RecordStatus.SUBMITTED, RecordStatus.PENDING_REVIEW],
                    workflow_definition__steps__step_order=F("current_step_order"),
                    workflow_definition__steps__role_id__in=role_ids,
                )
                .select_related("project", "workflow_definition")
                .distinct()
            )
        return Response(WorkflowInstanceSerializer(qs, many=True).data)
