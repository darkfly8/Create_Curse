from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ExecutionRecordViewSet, VarianceSnapshotViewSet

router = DefaultRouter()
router.register("records", ExecutionRecordViewSet, basename="execution-record")
router.register("variance-snapshots", VarianceSnapshotViewSet, basename="variance-snapshot")

urlpatterns = [path("", include(router.urls))]
