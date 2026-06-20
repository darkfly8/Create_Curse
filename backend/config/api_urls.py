from django.urls import include, path

urlpatterns = [
    path("auth/", include("apps.accounts.urls_auth")),
    path("users/", include("apps.accounts.urls_users")),
    path("roles/", include("apps.accounts.urls_roles")),
    path("permissions/", include("apps.accounts.urls_permissions")),
    path("projects/", include("apps.projects.urls")),
    path("master/", include("apps.masterdata.urls")),
    path("workflows/", include("apps.workflows.urls")),
    path("attachments/", include("apps.attachments.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("audit-logs/", include("apps.audit.urls")),
    path("sync/", include("apps.sync.urls")),
    # Nested under projects/{project_id}/
    path(
        "projects/<uuid:project_id>/wbs/",
        include("apps.wbs.urls"),
    ),
    path(
        "projects/<uuid:project_id>/estimations/",
        include("apps.estimations.urls"),
    ),
    path(
        "projects/<uuid:project_id>/execution-estimations/",
        include("apps.execution.urls_estimation"),
    ),
    path(
        "projects/<uuid:project_id>/material-requisitions/",
        include("apps.requisitions.urls_material"),
    ),
    path(
        "projects/<uuid:project_id>/manpower-requisitions/",
        include("apps.requisitions.urls_manpower"),
    ),
    path(
        "projects/<uuid:project_id>/inventory/",
        include("apps.inventory.urls"),
    ),
    path(
        "projects/<uuid:project_id>/procurement/",
        include("apps.procurement.urls"),
    ),
    path(
        "projects/<uuid:project_id>/finance/",
        include("apps.finance.urls"),
    ),
    path(
        "projects/<uuid:project_id>/execution/",
        include("apps.execution.urls_tracking"),
    ),
    path(
        "projects/<uuid:project_id>/dashboard/",
        include("apps.projects.urls_dashboard"),
    ),
    path(
        "projects/<uuid:project_id>/reports/",
        include("apps.projects.urls_reports"),
    ),
    path(
        "projects/<uuid:project_id>/store-locations/",
        include("apps.masterdata.urls_store_locations"),
    ),
]
