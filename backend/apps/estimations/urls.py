from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import EstimationViewSet

router = DefaultRouter()
router.register("", EstimationViewSet, basename="estimation")

urlpatterns = [
    path("", include(router.urls)),
]
