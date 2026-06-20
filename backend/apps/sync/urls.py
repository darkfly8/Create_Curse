from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import SyncConflictViewSet, SyncPushView, SyncQueueViewSet, SyncStatusView

router = DefaultRouter()
router.register("queue", SyncQueueViewSet, basename="sync-queue")
router.register("conflicts", SyncConflictViewSet, basename="sync-conflict")

urlpatterns = [
    path("push/", SyncPushView.as_view(), name="sync-push"),
    path("status/", SyncStatusView.as_view(), name="sync-status"),
    path("", include(router.urls)),
]
