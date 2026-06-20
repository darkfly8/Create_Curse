from django.conf import settings
from django.db import models

from common.choices import ProjectStatus, ValuationMethod
from common.models import TimeStampedUpdatedModel, UUIDModel


class Project(TimeStampedUpdatedModel):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=255)
    location = models.CharField(max_length=255, blank=True)
    client_name = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    start_date = models.DateField(null=True, blank=True)
    estimated_completion_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=32,
        choices=ProjectStatus.choices,
        default=ProjectStatus.PLANNED,
    )
    valuation_method = models.CharField(
        max_length=32,
        choices=ValuationMethod.choices,
        default=ValuationMethod.WEIGHTED_AVERAGE,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_projects",
    )

    class Meta:
        db_table = "projects"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} — {self.name}"


class UserProjectRole(UUIDModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="project_roles",
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="member_roles",
    )
    role = models.ForeignKey(
        "accounts.Role",
        on_delete=models.PROTECT,
        related_name="user_project_roles",
    )
    is_active = models.BooleanField(default=True)
    assigned_at = models.DateTimeField(auto_now_add=True)
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assignments_made",
    )

    class Meta:
        db_table = "user_project_roles"
        unique_together = [["user", "project", "role"]]

    def __str__(self):
        return f"{self.user} @ {self.project} ({self.role})"
