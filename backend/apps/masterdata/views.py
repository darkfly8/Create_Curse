from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from common.mixins import ProjectScopedMixin
from common.permissions import HasProjectAccess, IsSystemAdmin

from .models import (
    EquipmentType,
    Material,
    MaterialCategory,
    StoreLocation,
    Unit,
    UnitConversion,
    Vendor,
    WorkerType,
)
from .serializers import (
    EquipmentTypeSerializer,
    MaterialCategorySerializer,
    MaterialSerializer,
    StoreLocationSerializer,
    UnitConversionSerializer,
    UnitSerializer,
    VendorSerializer,
    WorkerTypeSerializer,
)


class UnitViewSet(viewsets.ModelViewSet):
    queryset = Unit.objects.all()
    serializer_class = UnitSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["code", "name"]


class UnitConversionViewSet(viewsets.ModelViewSet):
    queryset = UnitConversion.objects.select_related("from_unit", "to_unit")
    serializer_class = UnitConversionSerializer
    permission_classes = [IsAuthenticated, IsSystemAdmin]


class MaterialCategoryViewSet(viewsets.ModelViewSet):
    queryset = MaterialCategory.objects.all()
    serializer_class = MaterialCategorySerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["code", "name"]


class MaterialViewSet(viewsets.ModelViewSet):
    queryset = Material.objects.select_related("category", "default_unit")
    serializer_class = MaterialSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["code", "name"]
    filterset_fields = ["category", "is_active"]

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        obj = self.get_object()
        obj.is_active = False
        obj.save(update_fields=["is_active", "updated_at"])
        return Response(MaterialSerializer(obj).data)


class VendorViewSet(viewsets.ModelViewSet):
    queryset = Vendor.objects.all()
    serializer_class = VendorSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["code", "name"]

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        return Response({"vendor_id": pk, "purchase_orders": [], "total_spend": 0})


class WorkerTypeViewSet(viewsets.ModelViewSet):
    queryset = WorkerType.objects.all()
    serializer_class = WorkerTypeSerializer
    permission_classes = [IsAuthenticated]


class EquipmentTypeViewSet(viewsets.ModelViewSet):
    queryset = EquipmentType.objects.all()
    serializer_class = EquipmentTypeSerializer
    permission_classes = [IsAuthenticated]


class StoreLocationViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = StoreLocation.objects.all()
    serializer_class = StoreLocationSerializer
    permission_classes = [IsAuthenticated, HasProjectAccess]

    def perform_create(self, serializer):
        from apps.projects.models import Project

        serializer.save(project_id=self.kwargs["project_id"])
