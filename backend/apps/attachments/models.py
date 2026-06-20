from django.conf import settings
from django.db import models

from common.models import TimeStampedModel


class Attachment(TimeStampedModel):
    project = models.ForeignKey(
        "projects.Project", on_delete=models.CASCADE, null=True, blank=True
    )
    entity_type = models.CharField(max_length=64)
    entity_id = models.UUIDField()
    file_name = models.CharField(max_length=255)
    file = models.FileField(upload_to="attachments/%Y/%m/")
    mime_type = models.CharField(max_length=128, blank=True)
    file_size_bytes = models.BigIntegerField(null=True, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )

    class Meta:
        db_table = "attachments"
        indexes = [
            models.Index(fields=["entity_type", "entity_id"]),
        ]
