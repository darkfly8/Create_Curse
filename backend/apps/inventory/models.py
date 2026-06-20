from django.conf import settings
from django.db import models

from common.choices import InventoryTxType, RecordStatus
from common.models import TimeStampedModel, UUIDModel


class InventoryBalance(UUIDModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    store_location = models.ForeignKey("masterdata.StoreLocation", on_delete=models.CASCADE)
    material = models.ForeignKey("masterdata.Material", on_delete=models.CASCADE)
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    opening_stock = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    received_qty = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    issued_qty = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    returned_qty = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    adjusted_qty = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    current_balance = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    avg_unit_cost = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    min_stock_level = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    last_movement_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "inventory_balances"
        unique_together = [["project", "store_location", "material"]]


class InventoryTransaction(UUIDModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    store_location = models.ForeignKey("masterdata.StoreLocation", on_delete=models.CASCADE)
    material = models.ForeignKey("masterdata.Material", on_delete=models.CASCADE)
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    transaction_type = models.CharField(max_length=32, choices=InventoryTxType.choices)
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    unit_cost = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    balance_after = models.DecimalField(max_digits=18, decimal_places=4)
    reference_type = models.CharField(max_length=64, blank=True)
    reference_id = models.UUIDField(null=True, blank=True)
    batch_no = models.CharField(max_length=64, blank=True)
    wbs_node = models.ForeignKey(
        "wbs.WbsNode", on_delete=models.SET_NULL, null=True, blank=True
    )
    requisition_item = models.ForeignKey(
        "requisitions.MaterialRequisitionItem",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    remarks = models.TextField(blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    transaction_at = models.DateTimeField(auto_now_add=True)
    client_tx_uuid = models.UUIDField(null=True, blank=True, unique=True)

    class Meta:
        db_table = "inventory_transactions"
        ordering = ["-transaction_at"]


class MaterialBatch(TimeStampedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    material = models.ForeignKey("masterdata.Material", on_delete=models.CASCADE)
    batch_no = models.CharField(max_length=64)
    store_location = models.ForeignKey("masterdata.StoreLocation", on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    unit_cost = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    received_at = models.DateTimeField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "material_batches"
        unique_together = [["project", "material", "batch_no", "store_location"]]


class MaterialIssue(TimeStampedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    issue_no = models.CharField(max_length=64)
    material_requisition = models.ForeignKey(
        "requisitions.MaterialRequisition",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    store_location = models.ForeignKey("masterdata.StoreLocation", on_delete=models.CASCADE)
    issued_to_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="materials_received",
    )
    wbs_node = models.ForeignKey(
        "wbs.WbsNode", on_delete=models.SET_NULL, null=True, blank=True
    )
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="materials_issued",
    )
    issued_at = models.DateTimeField(null=True, blank=True)
    remarks = models.TextField(blank=True)

    class Meta:
        db_table = "material_issues"
        unique_together = [["project", "issue_no"]]


class MaterialIssueItem(UUIDModel):
    material_issue = models.ForeignKey(
        MaterialIssue, on_delete=models.CASCADE, related_name="items"
    )
    material_requisition_item = models.ForeignKey(
        "requisitions.MaterialRequisitionItem",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    material = models.ForeignKey("masterdata.Material", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    unit_cost = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    batch_no = models.CharField(max_length=64, blank=True)

    class Meta:
        db_table = "material_issue_items"


class MaterialReturn(TimeStampedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    return_no = models.CharField(max_length=64)
    material_issue = models.ForeignKey(
        MaterialIssue, on_delete=models.SET_NULL, null=True, blank=True
    )
    store_location = models.ForeignKey("masterdata.StoreLocation", on_delete=models.CASCADE)
    returned_by_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="materials_returned",
    )
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )
    returned_at = models.DateTimeField(null=True, blank=True)
    remarks = models.TextField(blank=True)

    class Meta:
        db_table = "material_returns"
        unique_together = [["project", "return_no"]]


class MaterialReturnItem(UUIDModel):
    material_return = models.ForeignKey(
        MaterialReturn, on_delete=models.CASCADE, related_name="items"
    )
    material = models.ForeignKey("masterdata.Material", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    batch_no = models.CharField(max_length=64, blank=True)
    condition_notes = models.TextField(blank=True)

    class Meta:
        db_table = "material_return_items"
