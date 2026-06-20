from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.mixins import ProjectScopedMixin
from common.permissions import HasProjectAccess

from .models import Bill, GoodsReceiptNote, Payment, PaymentAdjustment, PaymentLedger
from .serializers import (
    BillCreateSerializer,
    BillSerializer,
    GoodsReceiptNoteCreateSerializer,
    GoodsReceiptNoteSerializer,
    PaymentAdjustmentSerializer,
    PaymentLedgerSerializer,
    PaymentSerializer,
)
from .services import adjust_payment, create_bill, create_grn, record_payment, verify_bill


class GoodsReceiptNoteViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = GoodsReceiptNote.objects.select_related(
        "purchase_order", "vendor", "store_location", "received_by", "verified_by"
    ).prefetch_related("items")
    serializer_class = GoodsReceiptNoteSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["status", "vendor_id", "purchase_order_id", "store_location_id"]
    search_fields = ["grn_no", "remarks"]

    def create(self, request, *args, **kwargs):
        serializer = GoodsReceiptNoteCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        grn = create_grn(self.kwargs["project_id"], serializer.validated_data, request.user)
        return Response(self.get_serializer(grn).data, status=status.HTTP_201_CREATED)


class BillViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = Bill.objects.select_related(
        "vendor", "purchase_order", "grn", "submitted_by", "verified_by"
    ).prefetch_related("items")
    serializer_class = BillSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["status", "vendor_id", "purchase_order_id", "grn_id"]
    search_fields = ["bill_no"]

    def create(self, request, *args, **kwargs):
        serializer = BillCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        bill = create_bill(self.kwargs["project_id"], serializer.validated_data, request.user)
        return Response(self.get_serializer(bill).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def verify(self, request, project_id=None, pk=None):
        bill = verify_bill(self.get_object(), request.user)
        return Response(self.get_serializer(bill).data)


class PaymentViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = Payment.objects.select_related("vendor", "money_requisition", "bill")
    serializer_class = PaymentSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["vendor_id", "payment_type", "payment_method", "bill_id"]
    search_fields = ["voucher_no", "paid_to", "remarks"]

    def perform_create(self, serializer):
        payment = record_payment(
            self.kwargs["project_id"],
            serializer.validated_data,
            self.request.user,
        )
        serializer.instance = payment


class PaymentAdjustmentViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
    queryset = PaymentAdjustment.objects.select_related("payment", "bill", "adjusted_by")
    serializer_class = PaymentAdjustmentSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["payment_id", "bill_id"]

    def perform_create(self, serializer):
        adjustment = adjust_payment(
            self.kwargs["project_id"],
            serializer.validated_data,
            self.request.user,
        )
        serializer.instance = adjustment


class PaymentLedgerViewSet(ProjectScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = PaymentLedger.objects.select_related("vendor", "recorded_by")
    serializer_class = PaymentLedgerSerializer
    permission_classes = [HasProjectAccess]
    filterset_fields = ["vendor_id", "entry_type", "reference_type"]
    search_fields = ["reference_type"]
