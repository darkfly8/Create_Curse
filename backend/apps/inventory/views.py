from django.db import models
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.mixins import ProjectScopedMixin
from common.permissions import HasProjectAccess

from .models import (
    InventoryBalance,
    InventoryTransaction,
    MaterialIssue,
    MaterialReturn,
)
from .serializers import (
    InventoryBalanceSerializer,
    InventoryTransactionSerializer,
    MaterialIssueCreateSerializer,
    MaterialIssueSerializer,
    MaterialReturnCreateSerializer,
    MaterialReturnSerializer,
    OpeningStockSerializer,
    StockAdjustmentSerializer,
)
from .services import adjust_stock, confirm_issue, confirm_return, set_opening_stock


class InventoryBalanceViewSet(ProjectScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = InventoryBalance.objects.select_related(
        "store_location", "material", "unit"
    )
    serializer_class = InventoryBalanceSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["store_location_id", "material_id", "material__category_id"]
    search_fields = ["material__code", "material__name", "store_location__code"]
    ordering_fields = ["current_balance", "last_movement_at", "updated_at"]

    @action(detail=False, methods=["get"], url_path="low-stock")
    def low_stock(self, request, project_id=None):
        qs = self.filter_queryset(self.get_queryset()).filter(
            current_balance__lte=models.F("min_stock_level"),
            min_stock_level__gt=0,
        )
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=False, methods=["post"], url_path="opening-stock")
    def opening_stock(self, request, project_id=None):
        serializer = OpeningStockSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        balance = set_opening_stock(project_id, serializer.validated_data, request.user)
        return Response(self.get_serializer(balance).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="adjust")
    def adjust(self, request, project_id=None):
        serializer = StockAdjustmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        balance = adjust_stock(project_id, serializer.validated_data, request.user)
        return Response(self.get_serializer(balance).data)


class InventoryTransactionViewSet(ProjectScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = InventoryTransaction.objects.select_related(
        "store_location", "material", "unit", "performed_by"
    )
    serializer_class = InventoryTransactionSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = [
        "store_location_id",
        "material_id",
        "transaction_type",
        "wbs_node_id",
        "requisition_item_id",
    ]
    search_fields = ["material__code", "material__name", "reference_type", "remarks"]
    ordering_fields = ["transaction_at", "quantity", "balance_after"]


class MaterialIssueViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = MaterialIssue.objects.select_related(
        "material_requisition", "store_location", "issued_to_user", "wbs_node"
    ).prefetch_related("items")
    serializer_class = MaterialIssueSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["status", "store_location_id", "material_requisition_id"]
    search_fields = ["issue_no", "remarks"]
    ordering_fields = ["issued_at", "created_at"]

    def create(self, request, *args, **kwargs):
        serializer = MaterialIssueCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        issue = confirm_issue(
            self.kwargs["project_id"], serializer.validated_data, request.user
        )
        return Response(
            MaterialIssueSerializer(issue, context=self.get_serializer_context()).data,
            status=status.HTTP_201_CREATED,
        )


class MaterialReturnViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = MaterialReturn.objects.select_related(
        "material_issue", "store_location", "returned_by_user"
    ).prefetch_related("items")
    serializer_class = MaterialReturnSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["status", "store_location_id", "material_issue_id"]
    search_fields = ["return_no", "remarks"]
    ordering_fields = ["returned_at", "created_at"]

    def create(self, request, *args, **kwargs):
        serializer = MaterialReturnCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        material_return = confirm_return(
            self.kwargs["project_id"], serializer.validated_data, request.user
        )
        return Response(
            MaterialReturnSerializer(
                material_return, context=self.get_serializer_context()
            ).data,
            status=status.HTTP_201_CREATED,
        )
