from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    BillViewSet,
    GoodsReceiptNoteViewSet,
    PaymentAdjustmentViewSet,
    PaymentLedgerViewSet,
    PaymentViewSet,
)

router = DefaultRouter()
router.register("payments", PaymentViewSet, basename="payment")
router.register("payment-adjustments", PaymentAdjustmentViewSet, basename="payment-adjustment")
router.register("payment-ledger", PaymentLedgerViewSet, basename="payment-ledger")
router.register("bills", BillViewSet, basename="bill")
router.register("grns", GoodsReceiptNoteViewSet, basename="grn")

urlpatterns = [path("", include(router.urls))]
