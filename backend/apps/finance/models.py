from django.conf import settings
from django.db import models

from common.choices import PaymentMethod, PaymentType, RecordStatus
from common.models import TimeStampedModel, TimeStampedUpdatedModel, UUIDModel


class GoodsReceiptNote(TimeStampedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    grn_no = models.CharField(max_length=64)
    purchase_order = models.ForeignKey(
        "procurement.PurchaseOrder", on_delete=models.SET_NULL, null=True, blank=True
    )
    vendor = models.ForeignKey("masterdata.Vendor", on_delete=models.PROTECT)
    store_location = models.ForeignKey("masterdata.StoreLocation", on_delete=models.CASCADE)
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="grns_received",
    )
    received_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="grns_verified",
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    remarks = models.TextField(blank=True)

    class Meta:
        db_table = "goods_receipt_notes"
        unique_together = [["project", "grn_no"]]


class GrnItem(UUIDModel):
    grn = models.ForeignKey(GoodsReceiptNote, on_delete=models.CASCADE, related_name="items")
    purchase_order_item = models.ForeignKey(
        "procurement.PurchaseOrderItem",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    material = models.ForeignKey("masterdata.Material", on_delete=models.PROTECT)
    quantity_received = models.DecimalField(max_digits=18, decimal_places=4)
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    unit_rate = models.DecimalField(max_digits=18, decimal_places=4)
    batch_no = models.CharField(max_length=64, blank=True)

    class Meta:
        db_table = "grn_items"


class Bill(TimeStampedUpdatedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    bill_no = models.CharField(max_length=64)
    vendor = models.ForeignKey("masterdata.Vendor", on_delete=models.PROTECT)
    purchase_order = models.ForeignKey(
        "procurement.PurchaseOrder", on_delete=models.SET_NULL, null=True, blank=True
    )
    grn = models.ForeignKey(
        GoodsReceiptNote, on_delete=models.SET_NULL, null=True, blank=True
    )
    bill_date = models.DateField()
    total_amount = models.DecimalField(max_digits=18, decimal_places=2)
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="bills_submitted",
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bills_verified",
    )
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "bills"
        unique_together = [["project", "bill_no"]]


class BillItem(UUIDModel):
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name="items")
    material = models.ForeignKey("masterdata.Material", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    unit_rate = models.DecimalField(max_digits=18, decimal_places=4)

    class Meta:
        db_table = "bill_items"


class Payment(TimeStampedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    voucher_no = models.CharField(max_length=64)
    vendor = models.ForeignKey(
        "masterdata.Vendor", on_delete=models.SET_NULL, null=True, blank=True
    )
    paid_to = models.CharField(max_length=255)
    payment_date = models.DateField()
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    payment_method = models.CharField(max_length=32, choices=PaymentMethod.choices)
    payment_type = models.CharField(max_length=32, choices=PaymentType.choices)
    reference_type = models.CharField(max_length=64, blank=True)
    reference_id = models.UUIDField(null=True, blank=True)
    money_requisition = models.ForeignKey(
        "procurement.MoneyRequisition",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    bill = models.ForeignKey(Bill, on_delete=models.SET_NULL, null=True, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    remarks = models.TextField(blank=True)

    class Meta:
        db_table = "payments"
        unique_together = [["project", "voucher_no"]]


class PaymentAdjustment(UUIDModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE)
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE)
    adjustment_amount = models.DecimalField(max_digits=18, decimal_places=2)
    adjusted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    adjusted_at = models.DateTimeField(auto_now_add=True)
    remarks = models.TextField(blank=True)

    class Meta:
        db_table = "payment_adjustments"


class PaymentLedger(UUIDModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    vendor = models.ForeignKey(
        "masterdata.Vendor", on_delete=models.SET_NULL, null=True, blank=True
    )
    entry_type = models.CharField(max_length=16)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    balance_after = models.DecimalField(max_digits=18, decimal_places=2)
    reference_type = models.CharField(max_length=64)
    reference_id = models.UUIDField()
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payment_ledger"
        ordering = ["-recorded_at"]
