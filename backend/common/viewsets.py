from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.choices import RecordStatus
from common.exceptions import BusinessRuleViolation
from common.mixins import ProjectScopedMixin
from common.permissions import HasProjectAccess


def make_project_viewset(model, serializer_class, basename=None):
    """Factory for standard project-scoped CRUD ViewSets."""

    class ProjectModelViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
        queryset = model.objects.all()
        serializer_class = serializer_class
        permission_classes = [HasProjectAccess]

        def perform_create(self, serializer):
            serializer.save(project_id=self.kwargs["project_id"])

    ProjectModelViewSet.__name__ = f"{model.__name__}ViewSet"
    return ProjectModelViewSet


class SubmitWorkflowMixin:
    workflow_code = None
    entity_type = None

    @action(detail=True, methods=["post"])
    def submit(self, request, project_id=None, pk=None):
        obj = self.get_object()
        if obj.status not in (RecordStatus.DRAFT, RecordStatus.REVISED):
            raise BusinessRuleViolation("Only draft or revised records can be submitted.")
        from apps.workflows.services import start_workflow

        start_workflow(
            workflow_code=self.workflow_code,
            project=obj.project,
            entity_type=self.entity_type,
            entity_id=obj.id,
            user=request.user,
        )
        obj.status = RecordStatus.PENDING_REVIEW
        if hasattr(obj, "submitted_at"):
            from django.utils import timezone

            obj.submitted_at = timezone.now()
        obj.save()
        return Response(self.get_serializer(obj).data)
