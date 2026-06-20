from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.estimations.models import EstimationItemMaterial
from apps.inventory.models import MaterialIssueItem
from apps.masterdata.models import Material, Unit
from common.choices import MismatchType, RecordStatus
from common.exceptions import BusinessRuleViolation

from .models import (
    EstimationMismatchAlert,
    ExecutionEstimation,
    ExecutionEstimationItem,
    ExecutionRecord,
    ExecutionRecordMaterial,
    VarianceSnapshot,
)


@transaction.atomic
def create_execution_estimation(project_id, data, user):
    items = data.pop("items")
    baseline = data["baseline_estimation"]
    wbs_node = data["wbs_node"]
    if baseline.project_id != project_id or wbs_node.project_id != project_id:
        raise BusinessRuleViolation("Execution estimation references another project.")
    if baseline.status != RecordStatus.APPROVED:
        raise BusinessRuleViolation("Execution estimation requires an approved baseline estimate.")

    execution_estimation = ExecutionEstimation.objects.create(
        project_id=project_id,
        created_by=user,
        **data,
    )
    total = Decimal("0")
    for item in items:
        total += item["quantity"] * item["rate"]
        ExecutionEstimationItem.objects.create(
            execution_estimation=execution_estimation,
            **item,
        )
    execution_estimation.total_cost = total
    execution_estimation.save(update_fields=["total_cost", "updated_at"])
    generate_mismatch_alerts(execution_estimation)
    return execution_estimation


def generate_mismatch_alerts(execution_estimation):
    EstimationMismatchAlert.objects.filter(
        execution_estimation=execution_estimation,
        is_resolved=False,
    ).delete()
    alerts = []
    baseline_items = {
        item.id: item for item in execution_estimation.baseline_estimation.items.all()
    }
    for item in execution_estimation.items.select_related("baseline_estimation_item").all():
        baseline_item = baseline_items.get(item.baseline_estimation_item_id)
        if not baseline_item:
            alerts.append(
                EstimationMismatchAlert(
                    execution_estimation=execution_estimation,
                    baseline_estimation=execution_estimation.baseline_estimation,
                    mismatch_type=MismatchType.QUANTITY,
                    field_name="baseline_estimation_item",
                    baseline_value="missing",
                    execution_value=str(item.description),
                )
            )
            continue
        if item.quantity != baseline_item.quantity:
            alerts.append(
                EstimationMismatchAlert(
                    execution_estimation=execution_estimation,
                    baseline_estimation=execution_estimation.baseline_estimation,
                    mismatch_type=MismatchType.QUANTITY,
                    field_name="quantity",
                    baseline_value=str(baseline_item.quantity),
                    execution_value=str(item.quantity),
                )
            )
        if item.rate != baseline_item.rate:
            alerts.append(
                EstimationMismatchAlert(
                    execution_estimation=execution_estimation,
                    baseline_estimation=execution_estimation.baseline_estimation,
                    mismatch_type=MismatchType.RATE,
                    field_name="rate",
                    baseline_value=str(baseline_item.rate),
                    execution_value=str(item.rate),
                )
            )
    EstimationMismatchAlert.objects.bulk_create(alerts)
    return alerts


def _estimated_material_qty(project_id, wbs_node_id, material_id):
    result = EstimationItemMaterial.objects.filter(
        estimation_item__estimation__project_id=project_id,
        estimation_item__estimation__wbs_node_id=wbs_node_id,
        estimation_item__estimation__status=RecordStatus.APPROVED,
        material_id=material_id,
    ).aggregate(total=Sum("quantity"))
    return result["total"] or Decimal("0")


def _issued_material_qty(material_issue, material_id):
    if not material_issue:
        return Decimal("0")
    result = MaterialIssueItem.objects.filter(
        material_issue=material_issue,
        material_id=material_id,
    ).aggregate(total=Sum("quantity"))
    return result["total"] or Decimal("0")


@transaction.atomic
def create_execution_record(project_id, data, user):
    materials = data.pop("materials", [])
    wbs_node = data["wbs_node"]
    if wbs_node.project_id != project_id:
        raise BusinessRuleViolation("WBS node does not exist in this project.")
    execution_estimation = data.get("execution_estimation")
    if execution_estimation and execution_estimation.project_id != project_id:
        raise BusinessRuleViolation("Execution estimation does not exist in this project.")
    material_issue = data.get("material_issue")
    if material_issue and material_issue.project_id != project_id:
        raise BusinessRuleViolation("Material issue does not exist in this project.")

    actual_quantity = data.get("actual_quantity")
    productivity_rate = None
    if actual_quantity and data.get("actual_manpower_hours"):
        productivity_rate = actual_quantity / data["actual_manpower_hours"]

    record = ExecutionRecord.objects.create(
        project_id=project_id,
        recorded_by=user,
        productivity_rate=productivity_rate,
        **data,
    )

    total_wastage = Decimal("0")
    for item in materials:
        material = item["material"]
        if not hasattr(material, "id"):
            material = Material.objects.filter(id=material).first()
        unit = item["unit"]
        if not hasattr(unit, "id"):
            unit = Unit.objects.filter(id=unit).first()
        if not material or not unit:
            raise BusinessRuleViolation("Execution material references an invalid material or unit.")
        consumed_qty = Decimal(str(item.get("consumed_qty") or "0"))
        issued_qty = item.get("issued_qty")
        if issued_qty is None:
            issued_qty = _issued_material_qty(material_issue, material.id)
        else:
            issued_qty = Decimal(str(issued_qty))
        estimated_qty = item.get("estimated_qty")
        if estimated_qty is None:
            estimated_qty = _estimated_material_qty(project_id, wbs_node.id, material.id)
        else:
            estimated_qty = Decimal(str(estimated_qty))
        wastage_qty = max(issued_qty - consumed_qty, Decimal("0"))
        total_wastage += wastage_qty
        ExecutionRecordMaterial.objects.create(
            execution_record=record,
            material=material,
            estimated_qty=estimated_qty,
            issued_qty=issued_qty,
            consumed_qty=consumed_qty,
            wastage_qty=wastage_qty,
            unit=unit,
        )
    record.wastage_quantity = total_wastage
    record.save(update_fields=["wastage_quantity"])
    create_variance_snapshot(project_id, wbs_node.id, data["work_date"])
    return record


def create_variance_snapshot(project_id, wbs_node_id, snapshot_date):
    estimated_cost = (
        ExecutionEstimation.objects.filter(
            project_id=project_id,
            wbs_node_id=wbs_node_id,
            status__in=[RecordStatus.APPROVED, RecordStatus.DRAFT, RecordStatus.PENDING_REVIEW],
        ).aggregate(total=Sum("total_cost"))["total"]
        or Decimal("0")
    )
    actual_material_rows = ExecutionRecordMaterial.objects.filter(
        execution_record__project_id=project_id,
        execution_record__wbs_node_id=wbs_node_id,
    )
    actual_material = actual_material_rows.aggregate(total=Sum("consumed_qty"))["total"] or Decimal("0")
    estimated_material = actual_material_rows.aggregate(total=Sum("estimated_qty"))["total"] or Decimal("0")
    actual_cost = Decimal("0")
    for row in actual_material_rows.select_related("material"):
        actual_cost += row.consumed_qty

    snapshot, _ = VarianceSnapshot.objects.update_or_create(
        project_id=project_id,
        wbs_node_id=wbs_node_id,
        snapshot_date=snapshot_date,
        defaults={
            "estimated_cost": estimated_cost,
            "actual_cost": actual_cost,
            "estimated_material": estimated_material,
            "actual_material": actual_material,
        },
    )
    return snapshot


def resolve_mismatch(alert, user):
    alert.is_resolved = True
    alert.resolved_by = user
    alert.resolved_at = timezone.now()
    alert.save(update_fields=["is_resolved", "resolved_by", "resolved_at"])
    return alert
