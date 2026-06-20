from django.utils import timezone

from apps.audit.services import create_action_audit, serialize_instance
from common.choices import RecordStatus

from .models import ApprovalAction, WorkflowDefinition, WorkflowInstance


ENTITY_MODEL_PATHS = {
    "wbs_node": "apps.wbs.models.WbsNode",
    "estimation": "apps.estimations.models.Estimation",
    "material_requisition": "apps.requisitions.models.MaterialRequisition",
    "manpower_requisition": "apps.requisitions.models.ManpowerRequisition",
    "purchase_order": "apps.procurement.models.PurchaseOrder",
    "bill": "apps.finance.models.Bill",
}


def _get_entity(instance):
    model_path = ENTITY_MODEL_PATHS.get(instance.entity_type)
    if not model_path:
        return None
    module_path, class_name = model_path.rsplit(".", 1)
    module = __import__(module_path, fromlist=[class_name])
    model = getattr(module, class_name)
    return model.objects.filter(
        id=instance.entity_id,
        project=instance.project,
    ).first()


def _update_entity_status(instance, status, user=None):
    entity = _get_entity(instance)
    if not entity:
        return
    previous_value = serialize_instance(entity)
    entity.status = status
    update_fields = ["status"]
    if status == RecordStatus.APPROVED:
        if hasattr(entity, "approved_at"):
            entity.approved_at = timezone.now()
            update_fields.append("approved_at")
        if user is not None and hasattr(entity, "approved_by"):
            entity.approved_by = user
            update_fields.append("approved_by")
    entity.save(update_fields=update_fields)
    create_action_audit(
        "approve" if status == RecordStatus.APPROVED else "reject",
        entity,
        user=user,
        previous_value=previous_value,
    )


def start_workflow(*, workflow_code, project, entity_type, entity_id, user):
    """Create workflow instance for an entity submission."""
    definition = WorkflowDefinition.objects.get(code=workflow_code, is_active=True)
    return WorkflowInstance.objects.create(
        workflow_definition=definition,
        project=project,
        entity_type=entity_type,
        entity_id=entity_id,
        current_step_order=1,
        status=RecordStatus.PENDING_REVIEW,
        submitted_by=user,
    )


def approve_step(*, instance, user, comments=""):
    step = instance.workflow_definition.steps.filter(
        step_order=instance.current_step_order
    ).first()
    ApprovalAction.objects.create(
        workflow_instance=instance,
        step_order=instance.current_step_order,
        action="approve",
        acted_by=user,
        comments=comments,
    )
    final = step and step.is_final
    next_step = instance.workflow_definition.steps.filter(
        step_order=instance.current_step_order + 1
    ).first()
    if final or not next_step:
        instance.status = RecordStatus.APPROVED
        instance.completed_at = timezone.now()
    else:
        instance.current_step_order += 1
        instance.status = RecordStatus.PENDING_REVIEW
    instance.save()
    if instance.status == RecordStatus.APPROVED:
        _update_entity_status(instance, RecordStatus.APPROVED, user)
    return instance


def reject_step(*, instance, user, comments):
    ApprovalAction.objects.create(
        workflow_instance=instance,
        step_order=instance.current_step_order,
        action="reject",
        acted_by=user,
        comments=comments,
    )
    instance.status = RecordStatus.REJECTED
    instance.completed_at = timezone.now()
    instance.save()
    _update_entity_status(instance, RecordStatus.REJECTED, user)
    return instance
