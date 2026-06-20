from rest_framework import serializers

from .models import (
    MoneyRequisition,
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseRequest,
    PurchaseRequestItem,
    Quotation,
    QuotationItem,
)


class PurchaseRequestItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseRequestItem
        fields = "__all__"
        read_only_fields = ("purchase_request",)


class PurchaseRequestSerializer(serializers.ModelSerializer):
    items = PurchaseRequestItemSerializer(many=True, read_only=True)

    class Meta:
        model = PurchaseRequest
        fields = "__all__"
        read_only_fields = ("project", "requested_by", "created_at", "updated_at")


class PurchaseRequestFromRequisitionSerializer(serializers.Serializer):
    material_requisition = serializers.UUIDField()
    pr_no = serializers.CharField(max_length=64)
    required_date = serializers.DateField(required=False, allow_null=True)
    remarks = serializers.CharField(required=False, allow_blank=True)


class QuotationItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuotationItem
        fields = "__all__"
        read_only_fields = ("quotation",)


class QuotationSerializer(serializers.ModelSerializer):
    items = QuotationItemSerializer(many=True, read_only=True)

    class Meta:
        model = Quotation
        fields = "__all__"
        read_only_fields = ("project", "total_amount", "is_selected", "created_at")


class QuotationCreateSerializer(serializers.ModelSerializer):
    items = QuotationItemSerializer(many=True)

    class Meta:
        model = Quotation
        fields = (
            "purchase_request",
            "vendor",
            "quotation_no",
            "quotation_date",
            "valid_until",
            "remarks",
            "items",
        )

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("At least one quotation item is required.")
        return value


class PurchaseOrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseOrderItem
        fields = "__all__"
        read_only_fields = ("purchase_order", "quantity_received")


class PurchaseOrderSerializer(serializers.ModelSerializer):
    items = PurchaseOrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = "__all__"
        read_only_fields = (
            "project",
            "total_amount",
            "approved_by",
            "approved_at",
            "created_by",
            "created_at",
            "updated_at",
        )


class PurchaseOrderFromQuotationSerializer(serializers.Serializer):
    quotation = serializers.UUIDField()
    po_no = serializers.CharField(max_length=64)
    order_date = serializers.DateField()
    expected_delivery = serializers.DateField(required=False, allow_null=True)


class MoneyRequisitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MoneyRequisition
        fields = "__all__"
        read_only_fields = ("project", "requested_by", "approved_by", "approved_at")
