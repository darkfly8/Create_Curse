from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import MarkAllReadView, NotificationViewSet, UnreadCountView

router = DefaultRouter()
router.register("", NotificationViewSet, basename="notification")

urlpatterns = [
    path("unread-count/", UnreadCountView.as_view(), name="notification-unread-count"),
    path("read-all/", MarkAllReadView.as_view(), name="notification-read-all"),
    path("", include(router.urls)),
]
