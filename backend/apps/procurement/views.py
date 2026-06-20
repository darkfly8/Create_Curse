from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.mixins import ProjectScopedMixin
from common.permissions import HasProjectAccess

from .models import MoneyRequisition, PurchaseOrder, PurchaseRequest, Quotation
from .serializers import (
    MoneyRequisitionSerializer,
    PurchaseOrderFromQuotationSerializer,
    PurchaseOrderSerializer,
    PurchaseRequestFromRequisitionSerializer,
    PurchaseRequestSerializer,
    QuotationCreateSerializer,
    QuotationSerializer,
)
from .services import (
    compare_quotations,
    create_purchase_order_from_quotation,
    create_purchase_request_from_requisition,
    create_quotation,
    select_quotation,
)


class PurchaseRequestViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = PurchaseRequest.objects.select_related("requested_by").prefetch_related("items")
    serializer_class = PurchaseRequestSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["status"]
    search_fields = ["pr_no", "remarks"]

    @action(detail=False, methods=["post"], url_path="from-requisition")
    def from_requisition(self, request, project_id=None):
        serializer = PurchaseRequestFromRequisitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        purchase_request = create_purchase_request_from_requisition(
            project_id, serializer.validated_data, request.user
        )
        return Response(
            self.get_serializer(purchase_request).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["get"], url_path="quotation-comparison")
    def quotation_comparison(self, request, project_id=None, pk=None):
        return Response(compare_quotations(self.get_object()))


class QuotationViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = Quotation.objects.select_related("purchase_request", "vendor").prefetch_related(
        "items"
    )
    serializer_class = QuotationSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["purchase_request_id", "vendor_id", "is_selected"]
    search_fields = ["quotation_no", "vendor__name"]

    def create(self, request, *args, **kwargs):
        serializer = QuotationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quotation = create_quotation(
            self.kwargs["project_id"], serializer.validated_data
        )
        return Response(
            self.get_serializer(quotation).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def select(self, request, project_id=None, pk=None):
        quotation = select_quotation(project_id, self.get_object())
        return Response(self.get_serializer(quotation).data)


class PurchaseOrderViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.select_related(
        "purchase_request", "vendor", "quotation", "created_by"
    ).prefetch_related("items")
    serializer_class = PurchaseOrderSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["status", "vendor_id", "purchase_request_id"]
    search_fields = ["po_no", "vendor__name"]

    @action(detail=False, methods=["post"], url_path="from-quotation")
    def from_quotation(self, request, project_id=None):
        serializer = PurchaseOrderFromQuotationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        purchase_order = create_purchase_order_from_quotation(
            project_id, serializer.validated_data, request.user
        )
        return Response(
            self.get_serializer(purchase_order).data,
            status=status.HTTP_201_CREATED,
        )


class MoneyRequisitionViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = MoneyRequisition.objects.select_related("purchase_order", "requested_by")
    serializer_class = MoneyRequisitionSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["status", "purchase_order_id"]
    search_fields = ["mr_no"]
