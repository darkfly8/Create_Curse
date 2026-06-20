from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.masterdata.models import Material, StoreLocation, Unit
from apps.requisitions.models import MaterialRequisition, MaterialRequisitionItem
from apps.wbs.models import WbsNode
from common.choices import InventoryTxType, RecordStatus
from common.exceptions import BusinessRuleViolation

from .models import (
    InventoryBalance,
    InventoryTransaction,
    MaterialIssue,
    MaterialIssueItem,
    MaterialReturn,
    MaterialReturnItem,
)


def _get_project_obj(model, project_id, obj_id, label):
    obj = model.objects.filter(id=obj_id, project_id=project_id).first()
    if not obj:
        raise BusinessRuleViolation(f"{label} does not exist in this project.")
    return obj


def _get_balance(project_id, store_location_id, material_id):
    return (
        InventoryBalance.objects.select_for_update()
        .filter(
            project_id=project_id,
            store_location_id=store_location_id,
            material_id=material_id,
        )
        .first()
    )


def _ensure_balance(project_id, store_location, material, unit, min_stock_level=0):
    balance, _ = InventoryBalance.objects.select_for_update().get_or_create(
        project_id=project_id,
        store_location=store_location,
        material=material,
        defaults={
            "unit": unit,
            "min_stock_level": min_stock_level,
            "current_balance": 0,
        },
    )
    return balance


def _post_transaction(
    *,
    balance,
    tx_type,
    quantity,
    unit_cost,
    performed_by,
    reference_type="",
    reference_id=None,
    requisition_item=None,
    wbs_node=None,
    batch_no="",
    remarks="",
):
    InventoryTransaction.objects.create(
        project=balance.project,
        store_location=balance.store_location,
        material=balance.material,
        unit=balance.unit,
        transaction_type=tx_type,
        quantity=quantity,
        unit_cost=unit_cost,
        balance_after=balance.current_balance,
        reference_type=reference_type,
        reference_id=reference_id,
        requisition_item=requisition_item,
        wbs_node=wbs_node,
        batch_no=batch_no,
        remarks=remarks,
        performed_by=performed_by,
    )


@transaction.atomic
def set_opening_stock(project_id, data, user):
    store_location = _get_project_obj(
        StoreLocation, project_id, data["store_location"], "Store location"
    )
    material = Material.objects.filter(id=data["material"]).first()
    if not material:
        raise BusinessRuleViolation("Material does not exist.")

    quantity = data["quantity"]
    unit_cost = data.get("unit_cost") or Decimal("0")
    balance = _ensure_balance(
        project_id,
        store_location,
        material,
        material.default_unit,
        data.get("min_stock_level") or Decimal("0"),
    )
    if InventoryTransaction.objects.filter(
        project_id=project_id,
        store_location=store_location,
        material=material,
        transaction_type=InventoryTxType.OPENING,
    ).exists():
        raise BusinessRuleViolation("Opening stock has already been posted.")

    balance.opening_stock = quantity
    balance.current_balance = quantity
    balance.avg_unit_cost = unit_cost
    balance.min_stock_level = data.get("min_stock_level") or balance.min_stock_level
    balance.last_movement_at = timezone.now()
    balance.save()
    _post_transaction(
        balance=balance,
        tx_type=InventoryTxType.OPENING,
        quantity=quantity,
        unit_cost=unit_cost,
        performed_by=user,
        reference_type="opening_stock",
        remarks=data.get("remarks", ""),
    )
    return balance


@transaction.atomic
def adjust_stock(project_id, data, user):
    store_location = _get_project_obj(
        StoreLocation, project_id, data["store_location"], "Store location"
    )
    material = Material.objects.filter(id=data["material"]).first()
    if not material:
        raise BusinessRuleViolation("Material does not exist.")
    balance = _ensure_balance(project_id, store_location, material, material.default_unit)

    quantity_delta = data["quantity_delta"]
    new_balance = balance.current_balance + quantity_delta
    if new_balance < 0:
        raise BusinessRuleViolation("Stock adjustment would make balance negative.")

    balance.adjusted_qty += quantity_delta
    balance.current_balance = new_balance
    balance.last_movement_at = timezone.now()
    if data.get("unit_cost"):
        balance.avg_unit_cost = data["unit_cost"]
    balance.save()
    _post_transaction(
        balance=balance,
        tx_type=InventoryTxType.ADJUSTMENT,
        quantity=quantity_delta,
        unit_cost=data.get("unit_cost") or Decimal("0"),
        performed_by=user,
        reference_type="stock_adjustment",
        remarks=data["remarks"],
    )
    return balance


@transaction.atomic
def confirm_issue(project_id, data, user):
    store_location = _get_project_obj(
        StoreLocation, project_id, data["store_location"], "Store location"
    )
    material_requisition = None
    if data.get("material_requisition"):
        material_requisition = _get_project_obj(
            MaterialRequisition,
            project_id,
            data["material_requisition"],
            "Material requisition",
        )
        if material_requisition.status != RecordStatus.APPROVED:
            raise BusinessRuleViolation("Materials can only be issued against approved requisitions.")

    issued_to_user = None
    if data.get("issued_to_user"):
        issued_to_user = User.objects.filter(id=data["issued_to_user"]).first()
    wbs_node = None
    if data.get("wbs_node"):
        wbs_node = _get_project_obj(WbsNode, project_id, data["wbs_node"], "WBS node")

    issue = MaterialIssue.objects.create(
        project_id=project_id,
        issue_no=data["issue_no"],
        material_requisition=material_requisition,
        store_location=store_location,
        issued_to_user=issued_to_user,
        wbs_node=wbs_node,
        status=RecordStatus.APPROVED,
        issued_by=user,
        issued_at=timezone.now(),
        remarks=data.get("remarks", ""),
    )

    for item in data["items"]:
        material = Material.objects.filter(id=item["material"]).first()
        unit = Unit.objects.filter(id=item["unit"]).first()
        if not material or not unit:
            raise BusinessRuleViolation("Issue item references an invalid material or unit.")
        requisition_item = None
        if item.get("material_requisition_item"):
            requisition_item = MaterialRequisitionItem.objects.select_for_update().filter(
                id=item["material_requisition_item"],
                material_requisition__project_id=project_id,
            ).first()
            if not requisition_item:
                raise BusinessRuleViolation("Requisition item does not exist in this project.")
            approved_qty = requisition_item.quantity_approved or requisition_item.quantity_requested
            if requisition_item.quantity_issued + item["quantity"] > approved_qty:
                raise BusinessRuleViolation(
                    f"Issue exceeds approved quantity. Approved: {approved_qty}, "
                    f"already issued: {requisition_item.quantity_issued}."
                )

        balance = _get_balance(project_id, store_location.id, material.id)
        if not balance or balance.current_balance < item["quantity"]:
            available = balance.current_balance if balance else Decimal("0")
            raise BusinessRuleViolation(
                f"Insufficient stock for {material.name}. Available: {available}."
            )

        MaterialIssueItem.objects.create(
            material_issue=issue,
            material_requisition_item=requisition_item,
            material=material,
            quantity=item["quantity"],
            unit=unit,
            unit_cost=item.get("unit_cost") or Decimal("0"),
            batch_no=item.get("batch_no", ""),
        )
        balance.issued_qty += item["quantity"]
        balance.current_balance -= item["quantity"]
        balance.last_movement_at = timezone.now()
        balance.save()
        if requisition_item:
            requisition_item.quantity_issued += item["quantity"]
            requisition_item.quantity_fulfilled = requisition_item.quantity_issued
            requisition_item.status = (
                RecordStatus.CLOSED
                if requisition_item.quantity_issued >= approved_qty
                else RecordStatus.PARTIALLY_FULFILLED
            )
            requisition_item.save()
        _post_transaction(
            balance=balance,
            tx_type=InventoryTxType.ISSUE,
            quantity=item["quantity"],
            unit_cost=item.get("unit_cost") or Decimal("0"),
            performed_by=user,
            reference_type="material_issue",
            reference_id=issue.id,
            requisition_item=requisition_item,
            wbs_node=wbs_node,
            batch_no=item.get("batch_no", ""),
            remarks=data.get("remarks", ""),
        )

    return issue


@transaction.atomic
def confirm_return(project_id, data, user):
    store_location = _get_project_obj(
        StoreLocation, project_id, data["store_location"], "Store location"
    )
    material_issue = None
    if data.get("material_issue"):
        material_issue = _get_project_obj(
            MaterialIssue, project_id, data["material_issue"], "Material issue"
        )
    returned_by_user = None
    if data.get("returned_by_user"):
        returned_by_user = User.objects.filter(id=data["returned_by_user"]).first()

    material_return = MaterialReturn.objects.create(
        project_id=project_id,
        return_no=data["return_no"],
        material_issue=material_issue,
        store_location=store_location,
        returned_by_user=returned_by_user,
        status=RecordStatus.APPROVED,
        returned_at=timezone.now(),
        remarks=data.get("remarks", ""),
    )

    for item in data["items"]:
        material = Material.objects.filter(id=item["material"]).first()
        unit = Unit.objects.filter(id=item["unit"]).first()
        if not material or not unit:
            raise BusinessRuleViolation("Return item references an invalid material or unit.")
        balance = _ensure_balance(project_id, store_location, material, unit)
        MaterialReturnItem.objects.create(
            material_return=material_return,
            material=material,
            quantity=item["quantity"],
            unit=unit,
            batch_no=item.get("batch_no", ""),
            condition_notes=item.get("condition_notes", ""),
        )
        balance.returned_qty += item["quantity"]
        balance.current_balance += item["quantity"]
        balance.last_movement_at = timezone.now()
        balance.save()
        _post_transaction(
            balance=balance,
            tx_type=InventoryTxType.RETURN,
            quantity=item["quantity"],
            unit_cost=balance.avg_unit_cost,
            performed_by=user,
            reference_type="material_return",
            reference_id=material_return.id,
            batch_no=item.get("batch_no", ""),
            remarks=data.get("remarks", ""),
        )
    return material_return
