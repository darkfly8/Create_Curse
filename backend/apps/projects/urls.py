from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ProjectMemberDetailViewSet, ProjectViewSet

router = DefaultRouter()
router.register("", ProjectViewSet, basename="project")

member_detail = ProjectMemberDetailViewSet.as_view(
    {"get": "retrieve", "patch": "partial_update", "delete": "destroy"}
)

urlpatterns = [
    path("", include(router.urls)),
    path(
        "<uuid:project_id>/members/<uuid:pk>/",
        member_detail,
        name="project-member-detail",
    ),
]
