from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.inventory.services import _ensure_balance, _post_transaction
from common.choices import InventoryTxType, PaymentType, RecordStatus
from common.exceptions import BusinessRuleViolation

from .models import (
    Bill,
    BillItem,
    GoodsReceiptNote,
    GrnItem,
    Payment,
    PaymentAdjustment,
    PaymentLedger,
)


@transaction.atomic
def create_grn(project_id, data, user):
    items = data.pop("items")
    purchase_order = data.get("purchase_order")
    store_location = data["store_location"]
    if not purchase_order:
        raise BusinessRuleViolation("GRN requires a purchase order.")
    if purchase_order.project_id != project_id:
        raise BusinessRuleViolation("Purchase order does not exist in this project.")
    if store_location.project_id != project_id:
        raise BusinessRuleViolation("Store location does not exist in this project.")
    if purchase_order.status != RecordStatus.APPROVED:
        raise BusinessRuleViolation("GRN requires an approved purchase order.")

    grn = GoodsReceiptNote.objects.create(
        project_id=project_id,
        status=RecordStatus.APPROVED,
        received_by=user,
        received_at=timezone.now(),
        verified_by=user,
        verified_at=timezone.now(),
        **data,
    )
    for item in items:
        po_item = item.get("purchase_order_item")
        if po_item and po_item.purchase_order_id != purchase_order.id:
            raise BusinessRuleViolation("GRN item does not match the purchase order.")
        if po_item and po_item.quantity_received + item["quantity_received"] > po_item.quantity_ordered:
            raise BusinessRuleViolation("Received quantity exceeds purchase order quantity.")

        grn_item = GrnItem.objects.create(grn=grn, **item)
        if po_item:
            po_item.quantity_received += item["quantity_received"]
            po_item.save(update_fields=["quantity_received"])

        balance = _ensure_balance(
            project_id,
            store_location,
            item["material"],
            item["unit"],
            item["material"].min_stock_level,
        )
        old_qty = balance.current_balance
        old_value = old_qty * balance.avg_unit_cost
        received_value = item["quantity_received"] * item["unit_rate"]
        balance.received_qty += item["quantity_received"]
        balance.current_balance += item["quantity_received"]
        if balance.current_balance > 0:
            balance.avg_unit_cost = (old_value + received_value) / balance.current_balance
        balance.last_movement_at = timezone.now()
        balance.save()
        _post_transaction(
            balance=balance,
            tx_type=InventoryTxType.RECEIPT,
            quantity=item["quantity_received"],
            unit_cost=item["unit_rate"],
            performed_by=user,
            reference_type="grn",
            reference_id=grn.id,
            requisition_item=po_item.material_requisition_item if po_item else None,
            batch_no=item.get("batch_no", ""),
            remarks=grn.remarks,
        )

    if all(line.quantity_received >= line.quantity_ordered for line in purchase_order.items.all()):
        purchase_order.status = RecordStatus.CLOSED
    else:
        purchase_order.status = RecordStatus.PARTIALLY_FULFILLED
    purchase_order.save(update_fields=["status", "updated_at"])
    return grn


@transaction.atomic
def create_bill(project_id, data, user):
    items = data.pop("items")
    purchase_order = data.get("purchase_order")
    grn = data.get("grn")
    if purchase_order and purchase_order.project_id != project_id:
        raise BusinessRuleViolation("Purchase order does not exist in this project.")
    if grn and grn.project_id != project_id:
        raise BusinessRuleViolation("GRN does not exist in this project.")

    line_total = sum(item["quantity"] * item["unit_rate"] for item in items)
    if line_total != data["total_amount"]:
        raise BusinessRuleViolation("Bill item total must match bill total amount.")

    bill = Bill.objects.create(project_id=project_id, submitted_by=user, **data)
    for item in items:
        BillItem.objects.create(bill=bill, **item)
    return bill


def verify_bill(bill, user):
    if bill.status not in (RecordStatus.DRAFT, RecordStatus.SUBMITTED, RecordStatus.PENDING_REVIEW):
        raise BusinessRuleViolation("Only unverified bills can be verified.")
    if bill.grn and bill.grn.status != RecordStatus.APPROVED:
        raise BusinessRuleViolation("Bill can only be verified against an approved GRN.")
    bill.status = RecordStatus.APPROVED
    bill.verified_by = user
    bill.verified_at = timezone.now()
    bill.save(update_fields=["status", "verified_by", "verified_at", "updated_at"])
    return bill


def _vendor_balance(project_id, vendor_id):
    last = PaymentLedger.objects.filter(
        project_id=project_id,
        vendor_id=vendor_id,
    ).order_by("-recorded_at").first()
    return last.balance_after if last else Decimal("0")


@transaction.atomic
def record_payment(project_id, data, user):
    money_requisition = data.get("money_requisition")
    bill = data.get("bill")
    vendor = data.get("vendor")
    amount = data["amount"]

    if money_requisition:
        if money_requisition.project_id != project_id:
            raise BusinessRuleViolation("Money requisition does not exist in this project.")
        if money_requisition.status != RecordStatus.APPROVED:
            raise BusinessRuleViolation("Payments require an approved money requisition.")
        paid_total = Payment.objects.filter(money_requisition=money_requisition).aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0")
        if paid_total + amount > money_requisition.amount_requested:
            raise BusinessRuleViolation("Payment exceeds approved money requisition amount.")

    if bill:
        if bill.project_id != project_id:
            raise BusinessRuleViolation("Bill does not exist in this project.")
        if bill.status != RecordStatus.APPROVED:
            raise BusinessRuleViolation("Bill payments require a verified bill.")
        paid_total = Payment.objects.filter(bill=bill).aggregate(total=Sum("amount"))[
            "total"
        ] or Decimal("0")
        if paid_total + amount > bill.total_amount:
            raise BusinessRuleViolation("Payment exceeds verified bill amount.")

    payment = Payment.objects.create(project_id=project_id, recorded_by=user, **data)
    vendor_id = vendor.id if vendor else None
    balance_after = _vendor_balance(project_id, vendor_id) - amount
    PaymentLedger.objects.create(
        project_id=project_id,
        vendor=vendor,
        entry_type="payment",
        amount=amount,
        balance_after=balance_after,
        reference_type=payment.payment_type or PaymentType.PARTIAL,
        reference_id=payment.id,
        recorded_by=user,
    )
    return payment


@transaction.atomic
def adjust_payment(project_id, data, user):
    payment = data["payment"]
    bill = data["bill"]
    amount = data["adjustment_amount"]
    if payment.project_id != project_id or bill.project_id != project_id:
        raise BusinessRuleViolation("Payment adjustment references another project.")
    if amount > payment.amount:
        raise BusinessRuleViolation("Adjustment cannot exceed payment amount.")

    adjustment = PaymentAdjustment.objects.create(
        project_id=project_id,
        adjusted_by=user,
        **data,
    )
    vendor = payment.vendor or bill.vendor
    balance_after = _vendor_balance(project_id, vendor.id) + amount
    PaymentLedger.objects.create(
        project_id=project_id,
        vendor=vendor,
        entry_type="adjustment",
        amount=amount,
        balance_after=balance_after,
        reference_type="payment_adjustment",
        reference_id=adjustment.id,
        recorded_by=user,
    )
    return adjustment
