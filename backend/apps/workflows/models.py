from django.conf import settings
from django.db import models

from common.choices import RecordStatus
from common.models import TimeStampedModel, UUIDModel


class WorkflowDefinition(TimeStampedModel):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=128)
    module = models.CharField(max_length=64)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "workflow_definitions"


class WorkflowStep(UUIDModel):
    workflow_definition = models.ForeignKey(
        WorkflowDefinition, on_delete=models.CASCADE, related_name="steps"
    )
    step_order = models.IntegerField()
    role = models.ForeignKey("accounts.Role", on_delete=models.PROTECT)
    step_name = models.CharField(max_length=128)
    is_final = models.BooleanField(default=False)

    class Meta:
        db_table = "workflow_steps"
        unique_together = [["workflow_definition", "step_order"]]
        ordering = ["step_order"]


class WorkflowInstance(TimeStampedModel):
    workflow_definition = models.ForeignKey(WorkflowDefinition, on_delete=models.PROTECT)
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    entity_type = models.CharField(max_length=64)
    entity_id = models.UUIDField()
    current_step_order = models.IntegerField(default=1)
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.SUBMITTED
    )
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "workflow_instances"


class ApprovalAction(TimeStampedModel):
    workflow_instance = models.ForeignKey(
        WorkflowInstance, on_delete=models.CASCADE, related_name="actions"
    )
    step_order = models.IntegerField()
    action = models.CharField(max_length=32)
    acted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    comments = models.TextField(blank=True)
    acted_at = models.DateTimeField(auto_now_add=True)
    delegated_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="delegated_approvals",
    )

    class Meta:
        db_table = "approval_actions"
