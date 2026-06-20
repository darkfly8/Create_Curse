from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import PendingApprovalsView, WorkflowDefinitionViewSet, WorkflowInstanceViewSet

router = DefaultRouter()
router.register("definitions", WorkflowDefinitionViewSet, basename="workflow-definition")
router.register("instances", WorkflowInstanceViewSet, basename="workflow-instance")

urlpatterns = [
    path("pending/", PendingApprovalsView.as_view(), name="workflow-pending"),
    path("", include(router.urls)),
]
