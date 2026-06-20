from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    MoneyRequisitionViewSet,
    PurchaseOrderViewSet,
    PurchaseRequestViewSet,
    QuotationViewSet,
)

router = DefaultRouter()
router.register("purchase-requests", PurchaseRequestViewSet, basename="purchase-request")
router.register("quotations", QuotationViewSet, basename="quotation")
router.register("purchase-orders", PurchaseOrderViewSet, basename="purchase-order")
router.register("money-requisitions", MoneyRequisitionViewSet, basename="money-requisition")

urlpatterns = [path("", include(router.urls))]
