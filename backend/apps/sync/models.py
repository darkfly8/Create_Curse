from django.conf import settings
from django.db import models

from common.choices import ConflictResolution, SyncStatus
from common.models import TimeStampedModel, UUIDModel


class SyncQueue(TimeStampedModel):
    client_tx_uuid = models.UUIDField(unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    entity_type = models.CharField(max_length=64)
    entity_id = models.UUIDField(null=True, blank=True)
    operation = models.CharField(max_length=16)
    payload = models.JSONField()
    status = models.CharField(
        max_length=16, choices=SyncStatus.choices, default=SyncStatus.PENDING
    )
    error_message = models.TextField(blank=True)
    synced_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "sync_queue"


class SyncConflict(TimeStampedModel):
    sync_queue = models.ForeignKey(SyncQueue, on_delete=models.CASCADE)
    entity_type = models.CharField(max_length=64)
    entity_id = models.UUIDField()
    server_version = models.JSONField()
    client_version = models.JSONField()
    resolution = models.CharField(
        max_length=16,
        choices=ConflictResolution.choices,
        default=ConflictResolution.PENDING,
    )
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "sync_conflicts"
