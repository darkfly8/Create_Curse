from rest_framework import serializers

from .models import (
    ManpowerRequisition,
    ManpowerRequisitionItem,
    MaterialRequisition,
    MaterialRequisitionItem,
)


class MaterialRequisitionItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaterialRequisitionItem
        fields = "__all__"
        read_only_fields = (
            "material_requisition",
            "quantity_issued",
            "quantity_fulfilled",
            "status",
        )


class MaterialRequisitionSerializer(serializers.ModelSerializer):
    items = MaterialRequisitionItemSerializer(many=True, read_only=True)

    class Meta:
        model = MaterialRequisition
        fields = "__all__"
        read_only_fields = (
            "project",
            "created_by",
            "submitted_at",
            "approved_at",
        )


class MaterialRequisitionCreateSerializer(serializers.ModelSerializer):
    items = MaterialRequisitionItemSerializer(many=True)

    class Meta:
        model = MaterialRequisition
        fields = (
            "requisition_no",
            "wbs_node",
            "estimation",
            "priority",
            "required_date",
            "remarks",
            "items",
        )

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("At least one material item is required.")
        return value


class AutoGenerateMaterialRequisitionSerializer(serializers.Serializer):
    estimation = serializers.UUIDField()
    requisition_no = serializers.CharField(max_length=64)
    required_date = serializers.DateField(required=False, allow_null=True)
    priority = serializers.CharField(required=False)
    remarks = serializers.CharField(required=False, allow_blank=True)


class ManpowerRequisitionItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ManpowerRequisitionItem
        fields = "__all__"
        read_only_fields = ("manpower_requisition", "status")


class ManpowerRequisitionSerializer(serializers.ModelSerializer):
    items = ManpowerRequisitionItemSerializer(many=True, read_only=True)

    class Meta:
        model = ManpowerRequisition
        fields = "__all__"
        read_only_fields = ("project", "created_by")
