from django.conf import settings

from common.exceptions import ProjectAccessDenied, ProjectContextRequired


class ProjectContextMiddleware:
    """
    Parses X-Project-Id and validates access for project-scoped URL paths.
  Skips auth, admin, schema, and non-project routes.
    """

    SKIP_PREFIXES = (
        "/admin/",
        "/api/schema/",
        "/api/docs/",
        "/api/v1/auth/",
        "/api/v1/users/",
        "/api/v1/roles/",
        "/api/v1/permissions/",
        "/api/v1/master/",
        "/api/v1/workflows/",
        "/api/v1/attachments/",
        "/api/v1/notifications/",
        "/api/v1/audit-logs/",
        "/api/v1/sync/",
    )

    PROJECT_SCOPED_MARKERS = (
        "/projects/",
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.project_id = None
        path = request.path

        if any(path.startswith(p) for p in self.SKIP_PREFIXES):
            return self.get_response(request)

        # Nested routes: /api/v1/projects/<uuid>/...
        if "/projects/" in path and path.count("/projects/") == 1:
            parts = path.split("/projects/")
            if len(parts) > 1:
                rest = parts[1]
                project_part = rest.split("/")[0]
                if project_part and len(project_part) == 36:  # UUID length
                    try:
                        import uuid as _uuid

                        request.project_id = _uuid.UUID(project_part)
                    except ValueError:
                        pass

        header = request.META.get(settings.PROJECT_ID_HEADER)
        if header:
            try:
                import uuid as _uuid

                request.project_id = _uuid.UUID(header)
            except ValueError:
                pass

        response = self.get_response(request)
        return response


def require_project_access(request):
    """Call from views/mixins when project context is mandatory."""
    if request.project_id is None:
        raise ProjectContextRequired()
    user = request.user
    if not user.is_authenticated:
        return
    if getattr(user, "is_system_admin", False):
        return
    from apps.projects.models import UserProjectRole

    if not UserProjectRole.objects.filter(
        user=user, project_id=request.project_id, is_active=True
    ).exists():
        raise ProjectAccessDenied()
