from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    InventoryBalanceViewSet,
    InventoryTransactionViewSet,
    MaterialIssueViewSet,
    MaterialReturnViewSet,
)

router = DefaultRouter()
router.register("balances", InventoryBalanceViewSet, basename="inventory-balance")
router.register("transactions", InventoryTransactionViewSet, basename="inventory-transaction")
router.register("issues", MaterialIssueViewSet, basename="material-issue")
router.register("returns", MaterialReturnViewSet, basename="material-return")

urlpatterns = [path("", include(router.urls))]
