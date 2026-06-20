from common.middleware import require_project_access
from apps.audit.context import set_audit_context


class ProjectScopedMixin:
    """Filter queryset by project_id from URL kwargs."""

    project_url_kwarg = "project_id"

    def get_project_id(self):
        return self.kwargs.get(self.project_url_kwarg)

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        set_audit_context(
            user=request.user,
            ip_address=request.META.get("REMOTE_ADDR"),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
        )
        if self.get_project_id():
            request.project_id = self.get_project_id()
            require_project_access(request)

    def get_queryset(self):
        qs = super().get_queryset()
        project_id = self.get_project_id()
        if project_id:
            field_names = {f.name for f in qs.model._meta.fields}
            if "project" in field_names:
                return qs.filter(project_id=project_id)
        return qs

    def perform_create(self, serializer):
        project_id = self.get_project_id()
        extra = {}
        if project_id:
            extra["project_id"] = project_id
        if hasattr(serializer.Meta.model, "created_by"):
            extra["created_by"] = self.request.user
        serializer.save(**extra)
