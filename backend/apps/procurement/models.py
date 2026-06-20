from django.conf import settings
from django.db import models

from common.choices import RecordStatus
from common.models import TimeStampedModel, TimeStampedUpdatedModel, UUIDModel


class PurchaseRequest(TimeStampedUpdatedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    pr_no = models.CharField(max_length=64)
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    required_date = models.DateField(null=True, blank=True)
    remarks = models.TextField(blank=True)

    class Meta:
        db_table = "purchase_requests"
        unique_together = [["project", "pr_no"]]


class PurchaseRequestItem(UUIDModel):
    purchase_request = models.ForeignKey(
        PurchaseRequest, on_delete=models.CASCADE, related_name="items"
    )
    material = models.ForeignKey("masterdata.Material", on_delete=models.PROTECT)
    material_requisition_item = models.ForeignKey(
        "requisitions.MaterialRequisitionItem",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    estimated_rate = models.DecimalField(
        max_digits=18, decimal_places=4, null=True, blank=True
    )
    remarks = models.TextField(blank=True)

    class Meta:
        db_table = "purchase_request_items"


class Quotation(UUIDModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    purchase_request = models.ForeignKey(
        PurchaseRequest, on_delete=models.CASCADE, related_name="quotations"
    )
    vendor = models.ForeignKey("masterdata.Vendor", on_delete=models.PROTECT)
    quotation_no = models.CharField(max_length=64, blank=True)
    quotation_date = models.DateField(null=True, blank=True)
    valid_until = models.DateField(null=True, blank=True)
    total_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    is_selected = models.BooleanField(default=False)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "quotations"


class QuotationItem(UUIDModel):
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name="items")
    material = models.ForeignKey("masterdata.Material", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    unit_rate = models.DecimalField(max_digits=18, decimal_places=4)

    class Meta:
        db_table = "quotation_items"


class PurchaseOrder(TimeStampedUpdatedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    po_no = models.CharField(max_length=64)
    purchase_request = models.ForeignKey(
        PurchaseRequest, on_delete=models.SET_NULL, null=True, blank=True
    )
    vendor = models.ForeignKey("masterdata.Vendor", on_delete=models.PROTECT)
    quotation = models.ForeignKey(
        Quotation, on_delete=models.SET_NULL, null=True, blank=True
    )
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )
    order_date = models.DateField()
    expected_delivery = models.DateField(null=True, blank=True)
    total_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pos_approved",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="pos_created",
    )

    class Meta:
        db_table = "purchase_orders"
        unique_together = [["project", "po_no"]]


class PurchaseOrderItem(UUIDModel):
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.CASCADE, related_name="items"
    )
    material = models.ForeignKey("masterdata.Material", on_delete=models.PROTECT)
    material_requisition_item = models.ForeignKey(
        "requisitions.MaterialRequisitionItem",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    quantity_ordered = models.DecimalField(max_digits=18, decimal_places=4)
    quantity_received = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    unit_rate = models.DecimalField(max_digits=18, decimal_places=4)

    class Meta:
        db_table = "purchase_order_items"


class MoneyRequisition(TimeStampedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    mr_no = models.CharField(max_length=64)
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.SET_NULL, null=True, blank=True
    )
    amount_requested = models.DecimalField(max_digits=18, decimal_places=2)
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="money_req_approved",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "money_requisitions"
        unique_together = [["project", "mr_no"]]
