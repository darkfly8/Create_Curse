import uuid

from django.db import models


class UUIDModel(models.Model):
    """Abstract base with UUID primary key."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimeStampedModel(UUIDModel):
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True


class TimeStampedUpdatedModel(TimeStampedModel):
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
