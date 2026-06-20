from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import viewsets

from common.mixins import ProjectScopedMixin
from common.permissions import HasProjectAccess
from common.viewsets import SubmitWorkflowMixin

from .models import Estimation, EstimationItem
from .serializers import (
    CalculateRequestSerializer,
    EstimationItemSerializer,
    EstimationSerializer,
)
from .services import calculate_quantity


class EstimationViewSet(ProjectScopedMixin, SubmitWorkflowMixin, viewsets.ModelViewSet):
    workflow_code = "estimation_approval"
    entity_type = "estimation"
    queryset = Estimation.objects.prefetch_related("items")
    serializer_class = EstimationSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["wbs_node_id", "status", "version"]

    def perform_create(self, serializer):
        serializer.save(project_id=self.kwargs["project_id"], created_by=self.request.user)

    @action(detail=False, methods=["post"])
    def calculate(self, request, project_id=None):
        ser = CalculateRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        result = calculate_quantity(
            ser.validated_data["calculation_type"],
            ser.validated_data["inputs"],
        )
        return Response(result)

    @action(detail=True, methods=["get", "post"], url_path="items")
    def items(self, request, project_id=None, pk=None):
        estimation = self.get_object()
        if request.method == "GET":
            qs = EstimationItem.objects.filter(estimation=estimation)
            return Response(EstimationItemSerializer(qs, many=True).data)
        ser = EstimationItemSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        ser.save(estimation=estimation)
        return Response(ser.data, status=201)
