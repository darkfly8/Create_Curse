from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import viewsets

from common.exceptions import BusinessRuleViolation
from common.mixins import ProjectScopedMixin
from common.permissions import HasProjectAccess
from common.viewsets import SubmitWorkflowMixin

from .models import WbsNode, WbsRevision
from .serializers import WbsNodeSerializer, WbsNodeTreeSerializer, WbsRevisionSerializer


class WbsNodeViewSet(ProjectScopedMixin, SubmitWorkflowMixin, viewsets.ModelViewSet):
    workflow_code = "wbs_approval"
    entity_type = "wbs_node"
    queryset = WbsNode.objects.select_related("parent")
    serializer_class = WbsNodeSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["parent_id", "status", "level", "is_leaf"]
    search_fields = ["code", "name"]

    def perform_create(self, serializer):
        parent_id = self.request.data.get("parent_id")
        level = 1
        if parent_id:
            parent = WbsNode.objects.filter(
                id=parent_id, project_id=self.kwargs["project_id"]
            ).first()
            if parent:
                level = parent.level + 1
                parent.is_leaf = False
                parent.save(update_fields=["is_leaf"])
        serializer.save(
            project_id=self.kwargs["project_id"],
            created_by=self.request.user,
            level=level,
        )

    @action(detail=False, methods=["get"])
    def tree(self, request, project_id=None):
        roots = self.get_queryset().filter(parent__isnull=True).order_by("sequence_no")
        return Response(WbsNodeTreeSerializer(roots, many=True).data)

    @action(detail=True, methods=["post"])
    def revise(self, request, project_id=None, pk=None):
        node = self.get_object()
        if node.status != "approved":
            raise BusinessRuleViolation("Only approved WBS can be revised.")
        WbsRevision.objects.create(
            wbs_node=node,
            version=node.version,
            snapshot_json=WbsNodeSerializer(node).data,
            changed_by=request.user,
            change_reason=request.data.get("change_reason", ""),
        )
        node.version += 1
        node.status = "draft"
        node.save()
        return Response(WbsNodeSerializer(node).data)

    @action(detail=True, methods=["get"])
    def revisions(self, request, project_id=None, pk=None):
        node = self.get_object()
        qs = WbsRevision.objects.filter(wbs_node=node)
        return Response(WbsRevisionSerializer(qs, many=True).data)
