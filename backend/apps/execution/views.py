from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.mixins import ProjectScopedMixin
from common.permissions import HasProjectAccess

from .models import (
    EstimationMismatchAlert,
    ExecutionEstimation,
    ExecutionRecord,
    VarianceSnapshot,
)
from .serializers import (
    EstimationMismatchAlertSerializer,
    ExecutionEstimationCreateSerializer,
    ExecutionEstimationSerializer,
    ExecutionRecordCreateSerializer,
    ExecutionRecordSerializer,
    VarianceSnapshotSerializer,
)
from .services import (
    create_execution_estimation,
    create_execution_record,
    create_variance_snapshot,
    generate_mismatch_alerts,
    resolve_mismatch,
)


class ExecutionEstimationViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = ExecutionEstimation.objects.select_related(
        "wbs_node", "baseline_estimation", "created_by", "approved_by"
    ).prefetch_related("items", "mismatches")
    serializer_class = ExecutionEstimationSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["status", "wbs_node_id", "baseline_estimation_id", "version"]
    search_fields = ["remarks", "wbs_node__name"]

    def create(self, request, *args, **kwargs):
        serializer = ExecutionEstimationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        execution_estimation = create_execution_estimation(
            self.kwargs["project_id"], serializer.validated_data, request.user
        )
        return Response(
            self.get_serializer(execution_estimation).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="compare")
    def compare(self, request, project_id=None, pk=None):
        alerts = generate_mismatch_alerts(self.get_object())
        return Response(EstimationMismatchAlertSerializer(alerts, many=True).data)

    @action(detail=True, methods=["get"])
    def mismatches(self, request, project_id=None, pk=None):
        qs = self.get_object().mismatches.all()
        return Response(EstimationMismatchAlertSerializer(qs, many=True).data)


class EstimationMismatchAlertViewSet(ProjectScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = EstimationMismatchAlert.objects.select_related(
        "execution_estimation", "baseline_estimation", "resolved_by"
    )
    serializer_class = EstimationMismatchAlertSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["execution_estimation_id", "mismatch_type", "is_resolved"]

    def get_queryset(self):
        return super().get_queryset().filter(execution_estimation__project_id=self.kwargs["project_id"])

    @action(detail=True, methods=["post"])
    def resolve(self, request, project_id=None, pk=None):
        alert = resolve_mismatch(self.get_object(), request.user)
        return Response(self.get_serializer(alert).data)


class ExecutionRecordViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = ExecutionRecord.objects.select_related(
        "wbs_node", "execution_estimation", "material_issue", "recorded_by"
    ).prefetch_related("materials")
    serializer_class = ExecutionRecordSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["wbs_node_id", "execution_estimation_id", "work_date"]
    search_fields = ["remarks", "wbs_node__name"]
    ordering_fields = ["work_date", "created_at", "actual_quantity"]

    def create(self, request, *args, **kwargs):
        serializer = ExecutionRecordCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        record = create_execution_record(
            self.kwargs["project_id"], serializer.validated_data, request.user
        )
        return Response(self.get_serializer(record).data, status=status.HTTP_201_CREATED)


class VarianceSnapshotViewSet(ProjectScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = VarianceSnapshot.objects.select_related("wbs_node")
    serializer_class = VarianceSnapshotSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["wbs_node_id", "snapshot_date"]
    ordering_fields = ["snapshot_date", "actual_cost", "actual_material"]

    @action(detail=False, methods=["post"], url_path="generate")
    def generate(self, request, project_id=None):
        snapshot = create_variance_snapshot(
            project_id,
            request.data["wbs_node"],
            request.data["snapshot_date"],
        )
        return Response(self.get_serializer(snapshot).data)
