from django.db import transaction

from apps.requisitions.models import MaterialRequisition
from common.choices import RecordStatus
from common.exceptions import BusinessRuleViolation

from .models import (
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseRequest,
    PurchaseRequestItem,
    Quotation,
    QuotationItem,
)


@transaction.atomic
def create_purchase_request_from_requisition(project_id, data, user):
    requisition = (
        MaterialRequisition.objects.filter(
            id=data["material_requisition"],
            project_id=project_id,
        )
        .prefetch_related("items")
        .first()
    )
    if not requisition:
        raise BusinessRuleViolation("Material requisition does not exist in this project.")
    if requisition.status != RecordStatus.APPROVED:
        raise BusinessRuleViolation("Purchase requests require an approved requisition.")

    purchase_request = PurchaseRequest.objects.create(
        project_id=project_id,
        pr_no=data["pr_no"],
        requested_by=user,
        required_date=data.get("required_date") or requisition.required_date,
        remarks=data.get("remarks", ""),
    )
    created_items = 0
    for item in requisition.items.all():
        approved_qty = item.quantity_approved or item.quantity_requested
        remaining_qty = approved_qty - item.quantity_issued
        if remaining_qty <= 0:
            continue
        PurchaseRequestItem.objects.create(
            purchase_request=purchase_request,
            material=item.material,
            material_requisition_item=item,
            quantity=remaining_qty,
            unit=item.unit,
        )
        created_items += 1
    if not created_items:
        raise BusinessRuleViolation("Requisition has no outstanding material quantity.")
    return purchase_request


@transaction.atomic
def create_quotation(project_id, data):
    items = data.pop("items")
    purchase_request = data["purchase_request"]
    if purchase_request.project_id != project_id:
        raise BusinessRuleViolation("Purchase request does not exist in this project.")
    quotation = Quotation.objects.create(project_id=project_id, **data)
    total = 0
    for item in items:
        line_total = item["quantity"] * item["unit_rate"]
        total += line_total
        QuotationItem.objects.create(quotation=quotation, **item)
    quotation.total_amount = total
    quotation.save(update_fields=["total_amount"])
    return quotation


def compare_quotations(purchase_request):
    quotations = purchase_request.quotations.prefetch_related("items", "vendor").all()
    return [
        {
            "quotation_id": quotation.id,
            "vendor_id": quotation.vendor_id,
            "vendor_name": quotation.vendor.name,
            "quotation_no": quotation.quotation_no,
            "total_amount": quotation.total_amount,
            "is_selected": quotation.is_selected,
            "items": [
                {
                    "material_id": item.material_id,
                    "quantity": item.quantity,
                    "unit_id": item.unit_id,
                    "unit_rate": item.unit_rate,
                    "line_total": item.quantity * item.unit_rate,
                }
                for item in quotation.items.all()
            ],
        }
        for quotation in quotations
    ]


@transaction.atomic
def select_quotation(project_id, quotation):
    if quotation.project_id != project_id:
        raise BusinessRuleViolation("Quotation does not exist in this project.")
    Quotation.objects.filter(purchase_request=quotation.purchase_request).update(
        is_selected=False
    )
    quotation.is_selected = True
    quotation.save(update_fields=["is_selected"])
    return quotation


@transaction.atomic
def create_purchase_order_from_quotation(project_id, data, user):
    quotation = (
        Quotation.objects.filter(id=data["quotation"], project_id=project_id)
        .select_related("purchase_request", "vendor")
        .prefetch_related("items")
        .first()
    )
    if not quotation:
        raise BusinessRuleViolation("Quotation does not exist in this project.")
    if not quotation.is_selected:
        raise BusinessRuleViolation("Purchase order requires a selected quotation.")

    purchase_order = PurchaseOrder.objects.create(
        project_id=project_id,
        po_no=data["po_no"],
        purchase_request=quotation.purchase_request,
        vendor=quotation.vendor,
        quotation=quotation,
        order_date=data["order_date"],
        expected_delivery=data.get("expected_delivery"),
        total_amount=quotation.total_amount,
        created_by=user,
    )
    for item in quotation.items.all():
        pr_item = PurchaseRequestItem.objects.filter(
            purchase_request=quotation.purchase_request,
            material=item.material,
        ).first()
        PurchaseOrderItem.objects.create(
            purchase_order=purchase_order,
            material=item.material,
            material_requisition_item=pr_item.material_requisition_item if pr_item else None,
            quantity_ordered=item.quantity,
            unit=item.unit,
            unit_rate=item.unit_rate,
        )
    return purchase_order
