from rest_framework import serializers

from .models import ApprovalAction, WorkflowDefinition, WorkflowInstance, WorkflowStep


class WorkflowStepSerializer(serializers.ModelSerializer):
    role_code = serializers.CharField(source="role.code", read_only=True)

    class Meta:
        model = WorkflowStep
        fields = ("id", "step_order", "role_id", "role_code", "step_name", "is_final")


class WorkflowDefinitionSerializer(serializers.ModelSerializer):
    steps = WorkflowStepSerializer(many=True, read_only=True)

    class Meta:
        model = WorkflowDefinition
        fields = ("id", "code", "name", "module", "is_active", "steps", "created_at")


class ApprovalActionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApprovalAction
        fields = "__all__"


class WorkflowInstanceSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source="project.name", read_only=True)
    workflow_code = serializers.CharField(source="workflow_definition.code", read_only=True)

    class Meta:
        model = WorkflowInstance
        fields = (
            "id",
            "workflow_definition_id",
            "workflow_code",
            "project_id",
            "project_name",
            "entity_type",
            "entity_id",
            "current_step_order",
            "status",
            "submitted_by",
            "submitted_at",
            "completed_at",
        )
