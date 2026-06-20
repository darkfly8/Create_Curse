from rest_framework.permissions import BasePermission

from common.exceptions import ProjectAccessDenied


class IsSystemAdmin(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and getattr(request.user, "is_system_admin", False)
        )


class HasProjectAccess(BasePermission):
    """User must be assigned to request.project_id or be system admin."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if getattr(request.user, "is_system_admin", False):
            return True
        project_id = getattr(request, "project_id", None) or view.kwargs.get("project_id")
        if not project_id:
            return True
        from apps.projects.models import UserProjectRole

        return UserProjectRole.objects.filter(
            user=request.user, project_id=project_id, is_active=True
        ).exists()


class HasProjectPermission(BasePermission):
    """
    Check permission code on view: permission_required = 'wbs.create'
    Uses role_permissions for user's roles on the project.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if getattr(request.user, "is_system_admin", False):
            return True
        code = getattr(view, "permission_required", None)
        if not code:
            return HasProjectAccess().has_permission(request, view)
        project_id = getattr(request, "project_id", None) or view.kwargs.get("project_id")
        if not project_id:
            raise ProjectAccessDenied()
        return request.user.has_project_permission(project_id, code)
