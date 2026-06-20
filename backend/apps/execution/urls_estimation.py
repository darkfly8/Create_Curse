from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ExecutionEstimationViewSet, EstimationMismatchAlertViewSet

router = DefaultRouter()
router.register("mismatches", EstimationMismatchAlertViewSet, basename="execution-mismatch")
router.register("", ExecutionEstimationViewSet, basename="execution-estimation")

urlpatterns = [path("", include(router.urls))]
