import csv
from decimal import Decimal

from django.db.models import Count, F, Sum
from django.http import HttpResponse

from apps.audit.models import AuditLog
from apps.execution.models import ExecutionRecord, ExecutionRecordMaterial, VarianceSnapshot
from apps.finance.models import Bill, Payment
from apps.inventory.models import InventoryBalance
from apps.procurement.models import PurchaseOrder
from apps.requisitions.models import MaterialRequisition
from apps.workflows.models import WorkflowInstance
from common.choices import RecordStatus


def parse_report_filters(request):
    return {
        "date_from": request.query_params.get("date_from"),
        "date_to": request.query_params.get("date_to"),
        "status": request.query_params.get("status"),
        "material_id": request.query_params.get("material_id"),
        "vendor_id": request.query_params.get("vendor_id"),
        "wbs_node_id": request.query_params.get("wbs_node_id"),
        "format": request.query_params.get("format", "json").lower(),
    }


def _apply_date(qs, field, filters):
    if filters["date_from"]:
        qs = qs.filter(**{f"{field}__gte": filters["date_from"]})
    if filters["date_to"]:
        qs = qs.filter(**{f"{field}__lte": filters["date_to"]})
    return qs


def decimal_or_zero(value):
    return value or Decimal("0")


def maybe_csv(report_name, rows, filters):
    if filters["format"] != "csv":
        return None
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{report_name}.csv"'
    writer = csv.writer(response)
    if not rows:
        writer.writerow(["no_results"])
        return response
    headers = list(rows[0].keys())
    writer.writerow(headers)
    for row in rows:
        writer.writerow([row.get(header, "") for header in headers])
    return response


def dashboard_summary(project):
    pending = WorkflowInstance.objects.filter(
        project=project,
        status__in=[RecordStatus.SUBMITTED, RecordStatus.PENDING_REVIEW],
    ).count()
    low_stock = InventoryBalance.objects.filter(
        project=project,
        current_balance__lte=F("min_stock_level"),
        min_stock_level__gt=0,
    ).count()
    open_reqs = MaterialRequisition.objects.filter(
        project=project,
        status__in=[
            RecordStatus.DRAFT,
            RecordStatus.SUBMITTED,
            RecordStatus.PENDING_REVIEW,
            RecordStatus.APPROVED,
            RecordStatus.PARTIALLY_FULFILLED,
        ],
    ).count()
    active_pos = PurchaseOrder.objects.filter(
        project=project,
        status__in=[
            RecordStatus.DRAFT,
            RecordStatus.SUBMITTED,
            RecordStatus.PENDING_REVIEW,
            RecordStatus.APPROVED,
            RecordStatus.PARTIALLY_FULFILLED,
        ],
    ).count()
    estimated_cost = decimal_or_zero(
        VarianceSnapshot.objects.filter(project=project).aggregate(
            total=Sum("estimated_cost")
        )["total"]
    )
    actual_cost = decimal_or_zero(
        VarianceSnapshot.objects.filter(project=project).aggregate(total=Sum("actual_cost"))[
            "total"
        ]
    )
    budget_utilization_pct = (
        float((actual_cost / estimated_cost) * Decimal("100")) if estimated_cost else 0
    )
    recent_activities = [
        {
            "action_type": log.action_type,
            "entity_type": log.entity_type,
            "entity_id": str(log.entity_id) if log.entity_id else None,
            "created_at": log.created_at,
        }
        for log in AuditLog.objects.filter(project=project).order_by("-created_at")[:10]
    ]
    return {
        "project_id": str(project.id),
        "pending_approvals": pending,
        "low_stock_items": low_stock,
        "open_requisitions": open_reqs,
        "active_pos": active_pos,
        "budget_utilization_pct": round(budget_utilization_pct, 2),
        "recent_activities": recent_activities,
    }


def inventory_report(project, filters):
    qs = InventoryBalance.objects.filter(project=project).select_related(
        "material", "store_location", "unit", "material__category"
    )
    if filters["material_id"]:
        qs = qs.filter(material_id=filters["material_id"])
    return [
        {
            "material_code": balance.material.code,
            "material_name": balance.material.name,
            "category": balance.material.category.name if balance.material.category else "",
            "store_location": balance.store_location.code,
            "unit": balance.unit.code,
            "opening_stock": balance.opening_stock,
            "received_qty": balance.received_qty,
            "issued_qty": balance.issued_qty,
            "returned_qty": balance.returned_qty,
            "adjusted_qty": balance.adjusted_qty,
            "current_balance": balance.current_balance,
            "min_stock_level": balance.min_stock_level,
            "is_low_stock": balance.min_stock_level > 0
            and balance.current_balance <= balance.min_stock_level,
        }
        for balance in qs.order_by("material__code", "store_location__code")
    ]


def material_consumption_report(project, filters):
    qs = ExecutionRecordMaterial.objects.filter(execution_record__project=project).select_related(
        "material", "unit", "execution_record__wbs_node"
    )
    qs = _apply_date(qs, "execution_record__work_date", filters)
    if filters["material_id"]:
        qs = qs.filter(material_id=filters["material_id"])
    if filters["wbs_node_id"]:
        qs = qs.filter(execution_record__wbs_node_id=filters["wbs_node_id"])
    return list(
        qs.values(
            "material__code",
            "material__name",
            "unit__code",
            "execution_record__wbs_node__code",
            "execution_record__wbs_node__name",
        ).annotate(
            estimated_qty=Sum("estimated_qty"),
            issued_qty=Sum("issued_qty"),
            consumed_qty=Sum("consumed_qty"),
            wastage_qty=Sum("wastage_qty"),
        )
    )


def purchases_report(project, filters):
    qs = PurchaseOrder.objects.filter(project=project).select_related("vendor")
    qs = _apply_date(qs, "order_date", filters)
    if filters["status"]:
        qs = qs.filter(status=filters["status"])
    if filters["vendor_id"]:
        qs = qs.filter(vendor_id=filters["vendor_id"])
    return [
        {
            "po_no": po.po_no,
            "vendor": po.vendor.name,
            "status": po.status,
            "order_date": po.order_date,
            "expected_delivery": po.expected_delivery,
            "total_amount": po.total_amount,
            "items": po.items.count(),
        }
        for po in qs.prefetch_related("items").order_by("-order_date", "-created_at")
    ]


def budget_vs_actual_report(project, filters):
    qs = VarianceSnapshot.objects.filter(project=project).select_related("wbs_node")
    qs = _apply_date(qs, "snapshot_date", filters)
    if filters["wbs_node_id"]:
        qs = qs.filter(wbs_node_id=filters["wbs_node_id"])
    return [
        {
            "snapshot_date": row.snapshot_date,
            "wbs_code": row.wbs_node.code,
            "wbs_name": row.wbs_node.name,
            "estimated_cost": row.estimated_cost,
            "actual_cost": row.actual_cost,
            "cost_variance": row.actual_cost - row.estimated_cost,
            "estimated_material": row.estimated_material,
            "actual_material": row.actual_material,
            "material_variance": row.actual_material - row.estimated_material,
        }
        for row in qs.order_by("-snapshot_date")
    ]


def project_progress_report(project, filters):
    qs = ExecutionRecord.objects.filter(project=project).select_related("wbs_node")
    qs = _apply_date(qs, "work_date", filters)
    if filters["wbs_node_id"]:
        qs = qs.filter(wbs_node_id=filters["wbs_node_id"])
    return list(
        qs.values("wbs_node__code", "wbs_node__name").annotate(
            records=Count("id"),
            actual_quantity=Sum("actual_quantity"),
            manpower_hours=Sum("actual_manpower_hours"),
            equipment_hours=Sum("actual_equipment_hours"),
            wastage_quantity=Sum("wastage_quantity"),
        )
    )


def vendors_report(project, filters):
    po_qs = PurchaseOrder.objects.filter(project=project).select_related("vendor")
    payment_qs = Payment.objects.filter(project=project).select_related("vendor")
    bill_qs = Bill.objects.filter(project=project).select_related("vendor")
    if filters["vendor_id"]:
        po_qs = po_qs.filter(vendor_id=filters["vendor_id"])
        payment_qs = payment_qs.filter(vendor_id=filters["vendor_id"])
        bill_qs = bill_qs.filter(vendor_id=filters["vendor_id"])
    vendor_ids = set(po_qs.values_list("vendor_id", flat=True)) | set(
        payment_qs.values_list("vendor_id", flat=True)
    ) | set(bill_qs.values_list("vendor_id", flat=True))
    rows = []
    for vendor_id in vendor_ids:
        po_vendor_qs = po_qs.filter(vendor_id=vendor_id)
        vendor = po_vendor_qs.first().vendor if po_vendor_qs.exists() else None
        if vendor is None:
            payment = payment_qs.filter(vendor_id=vendor_id).first()
            vendor = payment.vendor if payment else bill_qs.filter(vendor_id=vendor_id).first().vendor
        rows.append(
            {
                "vendor_id": str(vendor_id),
                "vendor_name": vendor.name,
                "po_count": po_vendor_qs.count(),
                "po_total": decimal_or_zero(po_vendor_qs.aggregate(total=Sum("total_amount"))["total"]),
                "bill_total": decimal_or_zero(
                    bill_qs.filter(vendor_id=vendor_id).aggregate(total=Sum("total_amount"))["total"]
                ),
                "payment_total": decimal_or_zero(
                    payment_qs.filter(vendor_id=vendor_id).aggregate(total=Sum("amount"))["total"]
                ),
            }
        )
    return rows


def manpower_utilization_report(project, filters):
    qs = ExecutionRecord.objects.filter(project=project).select_related("wbs_node")
    qs = _apply_date(qs, "work_date", filters)
    if filters["wbs_node_id"]:
        qs = qs.filter(wbs_node_id=filters["wbs_node_id"])
    return list(
        qs.values("wbs_node__code", "wbs_node__name").annotate(
            actual_quantity=Sum("actual_quantity"),
            manpower_hours=Sum("actual_manpower_hours"),
            productivity_total=Sum("productivity_rate"),
        )
    )


def audit_trail_report(project, filters):
    qs = AuditLog.objects.filter(project=project).select_related("user")
    qs = _apply_date(qs, "created_at", filters)
    if filters["status"]:
        qs = qs.filter(action_type=filters["status"])
    return [
        {
            "created_at": log.created_at,
            "user": log.user.email if log.user else "",
            "action_type": log.action_type,
            "entity_type": log.entity_type,
            "entity_id": str(log.entity_id) if log.entity_id else "",
            "ip_address": log.ip_address,
        }
        for log in qs.order_by("-created_at")[:500]
    ]
