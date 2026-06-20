from rest_framework import serializers

from .models import (
    EstimationMismatchAlert,
    ExecutionEstimation,
    ExecutionEstimationItem,
    ExecutionRecord,
    ExecutionRecordMaterial,
    VarianceSnapshot,
)


class ExecutionEstimationItemSerializer(serializers.ModelSerializer):
    total_cost = serializers.SerializerMethodField()

    class Meta:
        model = ExecutionEstimationItem
        fields = "__all__"
        read_only_fields = ("execution_estimation",)

    def get_total_cost(self, obj):
        return obj.quantity * obj.rate


class ExecutionEstimationSerializer(serializers.ModelSerializer):
    items = ExecutionEstimationItemSerializer(many=True, read_only=True)

    class Meta:
        model = ExecutionEstimation
        fields = "__all__"
        read_only_fields = (
            "project",
            "total_cost",
            "created_by",
            "approved_by",
            "approved_at",
            "created_at",
            "updated_at",
        )


class ExecutionEstimationCreateSerializer(serializers.ModelSerializer):
    items = ExecutionEstimationItemSerializer(many=True)

    class Meta:
        model = ExecutionEstimation
        fields = (
            "wbs_node",
            "baseline_estimation",
            "version",
            "remarks",
            "items",
        )

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("At least one execution estimation item is required.")
        return value


class EstimationMismatchAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = EstimationMismatchAlert
        fields = "__all__"
        read_only_fields = (
            "execution_estimation",
            "baseline_estimation",
            "mismatch_type",
            "field_name",
            "baseline_value",
            "execution_value",
            "resolved_by",
            "resolved_at",
            "created_at",
        )


class ExecutionRecordMaterialSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(source="material.name", read_only=True)

    class Meta:
        model = ExecutionRecordMaterial
        fields = "__all__"
        read_only_fields = ("execution_record", "estimated_qty", "issued_qty", "wastage_qty")


class ExecutionRecordSerializer(serializers.ModelSerializer):
    materials = ExecutionRecordMaterialSerializer(many=True, read_only=True)

    class Meta:
        model = ExecutionRecord
        fields = "__all__"
        read_only_fields = (
            "project",
            "recorded_by",
            "wastage_quantity",
            "productivity_rate",
            "created_at",
        )


class ExecutionRecordCreateSerializer(serializers.ModelSerializer):
    materials = serializers.ListField(child=serializers.DictField(), required=False)

    class Meta:
        model = ExecutionRecord
        fields = (
            "wbs_node",
            "execution_estimation",
            "material_issue",
            "work_date",
            "actual_quantity",
            "actual_manpower_hours",
            "actual_equipment_hours",
            "remarks",
            "materials",
        )


class VarianceSnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = VarianceSnapshot
        fields = "__all__"
        read_only_fields = fields
