from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ManpowerRequisitionViewSet

router = DefaultRouter()
router.register("", ManpowerRequisitionViewSet, basename="manpower-requisition")

urlpatterns = [path("", include(router.urls))]
