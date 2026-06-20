from rest_framework import serializers

from .models import (
    InventoryBalance,
    InventoryTransaction,
    MaterialIssue,
    MaterialIssueItem,
    MaterialReturn,
    MaterialReturnItem,
)


class InventoryBalanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = InventoryBalance
        fields = "__all__"
        read_only_fields = (
            "project",
            "received_qty",
            "issued_qty",
            "returned_qty",
            "adjusted_qty",
            "current_balance",
            "avg_unit_cost",
            "last_movement_at",
            "updated_at",
        )


class InventoryTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = InventoryTransaction
        fields = "__all__"
        read_only_fields = (
            "id",
            "project",
            "store_location",
            "material",
            "unit",
            "transaction_type",
            "quantity",
            "unit_cost",
            "balance_after",
            "reference_type",
            "reference_id",
            "batch_no",
            "wbs_node",
            "requisition_item",
            "remarks",
            "performed_by",
            "transaction_at",
            "client_tx_uuid",
        )


class OpeningStockSerializer(serializers.Serializer):
    store_location = serializers.UUIDField()
    material = serializers.UUIDField()
    unit = serializers.PrimaryKeyRelatedField(read_only=True)
    quantity = serializers.DecimalField(max_digits=18, decimal_places=4, min_value=0)
    unit_cost = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=0, required=False, default=0
    )
    min_stock_level = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=0, required=False, default=0
    )
    remarks = serializers.CharField(required=False, allow_blank=True)


class StockAdjustmentSerializer(serializers.Serializer):
    store_location = serializers.UUIDField()
    material = serializers.UUIDField()
    quantity_delta = serializers.DecimalField(max_digits=18, decimal_places=4)
    unit_cost = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=0, required=False, default=0
    )
    remarks = serializers.CharField()

    def validate_remarks(self, value):
        if not value.strip():
            raise serializers.ValidationError("Remarks are required for stock adjustments.")
        return value


class MaterialIssueItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaterialIssueItem
        fields = "__all__"
        read_only_fields = ("material_issue",)


class MaterialIssueSerializer(serializers.ModelSerializer):
    items = MaterialIssueItemSerializer(many=True, read_only=True)

    class Meta:
        model = MaterialIssue
        fields = "__all__"
        read_only_fields = ("project", "issued_by", "issued_at")


class MaterialIssueCreateItemSerializer(serializers.Serializer):
    material_requisition_item = serializers.UUIDField(required=False, allow_null=True)
    material = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=18, decimal_places=4, min_value=0)
    unit = serializers.UUIDField()
    unit_cost = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=0, required=False, default=0
    )
    batch_no = serializers.CharField(required=False, allow_blank=True)


class MaterialIssueCreateSerializer(serializers.Serializer):
    issue_no = serializers.CharField(max_length=64)
    material_requisition = serializers.UUIDField(required=False, allow_null=True)
    store_location = serializers.UUIDField()
    issued_to_user = serializers.UUIDField(required=False, allow_null=True)
    wbs_node = serializers.UUIDField(required=False, allow_null=True)
    remarks = serializers.CharField(required=False, allow_blank=True)
    items = MaterialIssueCreateItemSerializer(many=True)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("At least one issue item is required.")
        return value


class MaterialReturnItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaterialReturnItem
        fields = "__all__"
        read_only_fields = ("material_return",)


class MaterialReturnSerializer(serializers.ModelSerializer):
    items = MaterialReturnItemSerializer(many=True, read_only=True)

    class Meta:
        model = MaterialReturn
        fields = "__all__"
        read_only_fields = ("project", "returned_at")


class MaterialReturnCreateItemSerializer(serializers.Serializer):
    material = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=18, decimal_places=4, min_value=0)
    unit = serializers.UUIDField()
    batch_no = serializers.CharField(required=False, allow_blank=True)
    condition_notes = serializers.CharField(required=False, allow_blank=True)


class MaterialReturnCreateSerializer(serializers.Serializer):
    return_no = serializers.CharField(max_length=64)
    material_issue = serializers.UUIDField(required=False, allow_null=True)
    store_location = serializers.UUIDField()
    returned_by_user = serializers.UUIDField(required=False, allow_null=True)
    remarks = serializers.CharField(required=False, allow_blank=True)
    items = MaterialReturnCreateItemSerializer(many=True)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("At least one return item is required.")
        return value
