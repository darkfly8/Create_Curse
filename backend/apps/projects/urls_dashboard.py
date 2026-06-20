from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.middleware import require_project_access
from common.permissions import HasProjectAccess
from .models import Project
from .reporting import dashboard_summary


class ProjectDashboardView(APIView):
    permission_classes = [IsAuthenticated, HasProjectAccess]

    def get(self, request, project_id):
        request.project_id = project_id
        require_project_access(request)
        project = Project.objects.get(id=project_id)
        return Response(dashboard_summary(project))


from django.urls import path  # noqa: E402


urlpatterns = [
    path("", ProjectDashboardView.as_view(), name="project-dashboard"),
]
