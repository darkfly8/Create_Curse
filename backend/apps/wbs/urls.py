from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import WbsNodeViewSet

router = DefaultRouter()
router.register("nodes", WbsNodeViewSet, basename="wbs-node")

urlpatterns = [
    path("", include(router.urls)),
]
