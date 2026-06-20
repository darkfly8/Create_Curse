from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import StoreLocationViewSet

router = DefaultRouter()
router.register("", StoreLocationViewSet, basename="store-location")

urlpatterns = [
    path("", include(router.urls)),
]
