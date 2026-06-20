from rest_framework import serializers

from .models import (
    Bill,
    BillItem,
    GoodsReceiptNote,
    GrnItem,
    Payment,
    PaymentAdjustment,
    PaymentLedger,
)


class GrnItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = GrnItem
        fields = "__all__"
        read_only_fields = ("grn",)


class GoodsReceiptNoteSerializer(serializers.ModelSerializer):
    items = GrnItemSerializer(many=True, read_only=True)

    class Meta:
        model = GoodsReceiptNote
        fields = "__all__"
        read_only_fields = (
            "project",
            "received_by",
            "received_at",
            "verified_by",
            "verified_at",
        )


class GoodsReceiptNoteCreateSerializer(serializers.ModelSerializer):
    items = GrnItemSerializer(many=True)

    class Meta:
        model = GoodsReceiptNote
        fields = (
            "grn_no",
            "purchase_order",
            "vendor",
            "store_location",
            "remarks",
            "items",
        )

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("At least one GRN item is required.")
        return value


class BillItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = BillItem
        fields = "__all__"
        read_only_fields = ("bill",)


class BillSerializer(serializers.ModelSerializer):
    items = BillItemSerializer(many=True, read_only=True)

    class Meta:
        model = Bill
        fields = "__all__"
        read_only_fields = (
            "project",
            "submitted_by",
            "verified_by",
            "verified_at",
            "created_at",
            "updated_at",
        )


class BillCreateSerializer(serializers.ModelSerializer):
    items = BillItemSerializer(many=True)

    class Meta:
        model = Bill
        fields = (
            "bill_no",
            "vendor",
            "purchase_order",
            "grn",
            "bill_date",
            "total_amount",
            "items",
        )

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("At least one bill item is required.")
        return value


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = "__all__"
        read_only_fields = ("project", "recorded_by", "created_at")


class PaymentAdjustmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentAdjustment
        fields = "__all__"
        read_only_fields = ("project", "adjusted_by", "adjusted_at")


class PaymentLedgerSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentLedger
        fields = "__all__"
        read_only_fields = (
            "id",
            "project",
            "vendor",
            "entry_type",
            "amount",
            "balance_after",
            "reference_type",
            "reference_id",
            "recorded_by",
            "recorded_at",
        )
