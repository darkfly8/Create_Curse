from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.mixins import ProjectScopedMixin
from common.permissions import HasProjectAccess

from .models import ManpowerRequisition, MaterialRequisition
from .serializers import (
    AutoGenerateMaterialRequisitionSerializer,
    ManpowerRequisitionSerializer,
    MaterialRequisitionCreateSerializer,
    MaterialRequisitionSerializer,
)
from .services import (
    create_material_requisition,
    generate_material_requisition_from_estimation,
    submit_material_requisition,
)


class MaterialRequisitionViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = MaterialRequisition.objects.select_related(
        "wbs_node", "estimation", "created_by"
    ).prefetch_related("items")
    serializer_class = MaterialRequisitionSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["status", "priority", "wbs_node_id", "estimation_id"]
    search_fields = ["requisition_no", "remarks"]
    ordering_fields = ["required_date", "created_at", "updated_at"]

    def create(self, request, *args, **kwargs):
        serializer = MaterialRequisitionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        requisition = create_material_requisition(
            self.kwargs["project_id"], serializer.validated_data, request.user
        )
        return Response(
            self.get_serializer(requisition).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["post"], url_path="generate-from-estimation")
    def generate_from_estimation(self, request, project_id=None):
        serializer = AutoGenerateMaterialRequisitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        requisition = generate_material_requisition_from_estimation(
            project_id, serializer.validated_data, request.user
        )
        return Response(
            self.get_serializer(requisition).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def submit(self, request, project_id=None, pk=None):
        requisition = submit_material_requisition(self.get_object(), request.user)
        return Response(self.get_serializer(requisition).data)


class ManpowerRequisitionViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = ManpowerRequisition.objects.select_related(
        "wbs_node", "estimation", "created_by"
    ).prefetch_related("items")
    serializer_class = ManpowerRequisitionSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["status", "wbs_node_id", "estimation_id"]
    search_fields = ["requisition_no", "remarks"]
