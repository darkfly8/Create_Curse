from rest_framework import serializers

from common.choices import ConflictResolution
from .models import SyncConflict, SyncQueue


class SyncTransactionSerializer(serializers.Serializer):
    client_tx_uuid = serializers.UUIDField()
    project_id = serializers.UUIDField()
    entity_type = serializers.CharField(max_length=64)
    entity_id = serializers.UUIDField(required=False, allow_null=True)
    operation = serializers.ChoiceField(choices=["create", "update", "delete"])
    payload = serializers.DictField(required=False, default=dict)
    base_updated_at = serializers.DateTimeField(required=False, allow_null=True)


class SyncPushSerializer(serializers.Serializer):
    transactions = SyncTransactionSerializer(many=True)


class SyncQueueSerializer(serializers.ModelSerializer):
    class Meta:
        model = SyncQueue
        fields = "__all__"
        read_only_fields = fields


class SyncConflictSerializer(serializers.ModelSerializer):
    client_tx_uuid = serializers.UUIDField(
        source="sync_queue.client_tx_uuid", read_only=True
    )

    class Meta:
        model = SyncConflict
        fields = (
            "id",
            "client_tx_uuid",
            "entity_type",
            "entity_id",
            "server_version",
            "client_version",
            "resolution",
            "resolved_by",
            "resolved_at",
            "created_at",
        )
        read_only_fields = fields


class ConflictResolveSerializer(serializers.Serializer):
    resolution = serializers.ChoiceField(
        choices=[
            ConflictResolution.CLIENT_WINS,
            ConflictResolution.SERVER_WINS,
            ConflictResolution.MANUAL,
            ConflictResolution.MERGED,
        ]
    )
    merged_version = serializers.DictField(required=False)
