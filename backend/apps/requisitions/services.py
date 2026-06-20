from collections import defaultdict

from django.db import transaction
from django.utils import timezone

from apps.estimations.models import Estimation
from apps.notifications.models import Notification
from apps.projects.models import UserProjectRole
from common.choices import NotificationChannel, PriorityLevel, RecordStatus
from common.exceptions import BusinessRuleViolation

from .models import MaterialRequisition, MaterialRequisitionItem


OPEN_REQUISITION_STATUSES = (
    RecordStatus.DRAFT,
    RecordStatus.SUBMITTED,
    RecordStatus.PENDING_REVIEW,
    RecordStatus.APPROVED,
    RecordStatus.REVISED,
    RecordStatus.PARTIALLY_FULFILLED,
)


def _check_duplicate_open(project_id, wbs_node_id, material_ids):
    existing = MaterialRequisitionItem.objects.filter(
        material_requisition__project_id=project_id,
        material_requisition__wbs_node_id=wbs_node_id,
        material_requisition__status__in=OPEN_REQUISITION_STATUSES,
        material_id__in=material_ids,
    ).select_related("material", "material_requisition")
    if existing.exists():
        item = existing.first()
        raise BusinessRuleViolation(
            "Duplicate open requisition exists for "
            f"{item.material.name} on requisition {item.material_requisition.requisition_no}."
        )


def _notify_role(project, role_code, title, message, entity_type, entity_id):
    user_ids = UserProjectRole.objects.filter(
        project=project, role__code=role_code, is_active=True
    ).values_list("user_id", flat=True)
    notifications = [
        Notification(
            user_id=user_id,
            project=project,
            channel=NotificationChannel.IN_APP,
            title=title,
            message=message,
            entity_type=entity_type,
            entity_id=entity_id,
        )
        for user_id in user_ids
    ]
    Notification.objects.bulk_create(notifications)


@transaction.atomic
def create_material_requisition(project_id, data, user):
    items = data.pop("items")
    material_ids = [item["material"].id for item in items]
    wbs_node = data.get("wbs_node")
    if wbs_node:
        _check_duplicate_open(project_id, wbs_node.id, material_ids)

    requisition = MaterialRequisition.objects.create(
        project_id=project_id,
        created_by=user,
        **data,
    )
    for item in items:
        MaterialRequisitionItem.objects.create(
            material_requisition=requisition,
            quantity_approved=item.get("quantity_approved") or item["quantity_requested"],
            **item,
        )
    return requisition


@transaction.atomic
def generate_material_requisition_from_estimation(project_id, data, user):
    estimation = (
        Estimation.objects.filter(id=data["estimation"], project_id=project_id)
        .prefetch_related("items__materials")
        .first()
    )
    if not estimation:
        raise BusinessRuleViolation("Estimation does not exist in this project.")
    if estimation.status != RecordStatus.APPROVED:
        raise BusinessRuleViolation("Only approved estimations can generate requisitions.")

    material_totals = defaultdict(lambda: {"quantity": 0, "unit": None, "material": None})
    for estimation_item in estimation.items.all():
        for material_line in estimation_item.materials.all():
            bucket = material_totals[material_line.material_id]
            bucket["quantity"] += material_line.quantity
            bucket["unit"] = material_line.unit
            bucket["material"] = material_line.material

    if not material_totals:
        raise BusinessRuleViolation("Estimation has no material lines to requisition.")

    _check_duplicate_open(project_id, estimation.wbs_node_id, material_totals.keys())
    priority = data.get("priority") or PriorityLevel.NORMAL
    requisition = MaterialRequisition.objects.create(
        project_id=project_id,
        requisition_no=data["requisition_no"],
        wbs_node=estimation.wbs_node,
        estimation=estimation,
        priority=priority,
        required_date=data.get("required_date"),
        remarks=data.get("remarks", ""),
        created_by=user,
    )
    for material_data in material_totals.values():
        MaterialRequisitionItem.objects.create(
            material_requisition=requisition,
            material=material_data["material"],
            specification=material_data["material"].specification,
            quantity_requested=material_data["quantity"],
            quantity_approved=material_data["quantity"],
            unit=material_data["unit"],
            required_date=data.get("required_date"),
            priority=priority,
        )
    return requisition


def submit_material_requisition(requisition, user):
    if requisition.status not in (RecordStatus.DRAFT, RecordStatus.REVISED):
        raise BusinessRuleViolation("Only draft or revised requisitions can be submitted.")
    from apps.workflows.services import start_workflow

    start_workflow(
        workflow_code="material_requisition_approval",
        project=requisition.project,
        entity_type="material_requisition",
        entity_id=requisition.id,
        user=user,
    )
    requisition.status = RecordStatus.PENDING_REVIEW
    requisition.submitted_at = timezone.now()
    requisition.save(update_fields=["status", "submitted_at", "updated_at"])
    _notify_role(
        requisition.project,
        "head_estimator",
        "Material requisition pending review",
        f"Requisition {requisition.requisition_no} is waiting for review.",
        "material_requisition",
        requisition.id,
    )
    return requisition
