from django.conf import settings
from django.db import models

from common.choices import RecordStatus
from common.models import TimeStampedModel, TimeStampedUpdatedModel, UUIDModel


class WbsNode(TimeStampedUpdatedModel):
    project = models.ForeignKey(
        "projects.Project", on_delete=models.CASCADE, related_name="wbs_nodes"
    )
    parent = models.ForeignKey(
        "self", on_delete=models.RESTRICT, null=True, blank=True, related_name="children"
    )
    code = models.CharField(max_length=64)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    sequence_no = models.IntegerField(default=0)
    level = models.IntegerField(default=1)
    path = models.TextField(blank=True)
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )
    version = models.IntegerField(default=1)
    is_leaf = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="wbs_created",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="wbs_approved",
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "wbs_nodes"
        unique_together = [["project", "code", "version"]]
        ordering = ["sequence_no", "code"]


class WbsRevision(TimeStampedModel):
    wbs_node = models.ForeignKey(WbsNode, on_delete=models.CASCADE, related_name="revisions")
    version = models.IntegerField()
    snapshot_json = models.JSONField()
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    change_reason = models.TextField(blank=True)

    class Meta:
        db_table = "wbs_revisions"
        unique_together = [["wbs_node", "version"]]
