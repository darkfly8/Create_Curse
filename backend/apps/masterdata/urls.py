from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    EquipmentTypeViewSet,
    MaterialCategoryViewSet,
    MaterialViewSet,
    UnitConversionViewSet,
    UnitViewSet,
    VendorViewSet,
    WorkerTypeViewSet,
)

router = DefaultRouter()
router.register("units", UnitViewSet, basename="unit")
router.register("unit-conversions", UnitConversionViewSet, basename="unit-conversion")
router.register("material-categories", MaterialCategoryViewSet, basename="material-category")
router.register("materials", MaterialViewSet, basename="material")
router.register("vendors", VendorViewSet, basename="vendor")
router.register("worker-types", WorkerTypeViewSet, basename="worker-type")
router.register("equipment-types", EquipmentTypeViewSet, basename="equipment-type")

urlpatterns = [
    path("", include(router.urls)),
]
