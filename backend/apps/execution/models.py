from django.conf import settings
from django.db import models

from common.choices import MismatchType, RecordStatus
from common.models import TimeStampedModel, TimeStampedUpdatedModel, UUIDModel


class ExecutionEstimation(TimeStampedUpdatedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    wbs_node = models.ForeignKey("wbs.WbsNode", on_delete=models.CASCADE)
    baseline_estimation = models.ForeignKey(
        "estimations.Estimation", on_delete=models.CASCADE
    )
    version = models.IntegerField(default=1)
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )
    total_cost = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    remarks = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="exec_est_approved",
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "execution_estimations"
        unique_together = [["project", "wbs_node", "version"]]


class ExecutionEstimationItem(UUIDModel):
    execution_estimation = models.ForeignKey(
        ExecutionEstimation, on_delete=models.CASCADE, related_name="items"
    )
    baseline_estimation_item = models.ForeignKey(
        "estimations.EstimationItem",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    description = models.TextField()
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    rate = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    remarks = models.TextField(blank=True)

    class Meta:
        db_table = "execution_estimation_items"


class EstimationMismatchAlert(TimeStampedModel):
    execution_estimation = models.ForeignKey(
        ExecutionEstimation, on_delete=models.CASCADE, related_name="mismatches"
    )
    baseline_estimation = models.ForeignKey("estimations.Estimation", on_delete=models.CASCADE)
    mismatch_type = models.CharField(max_length=32, choices=MismatchType.choices)
    field_name = models.CharField(max_length=128, blank=True)
    baseline_value = models.TextField(blank=True)
    execution_value = models.TextField(blank=True)
    is_resolved = models.BooleanField(default=False)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "estimation_mismatch_alerts"


class ExecutionRecord(TimeStampedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    wbs_node = models.ForeignKey("wbs.WbsNode", on_delete=models.CASCADE)
    execution_estimation = models.ForeignKey(
        ExecutionEstimation, on_delete=models.SET_NULL, null=True, blank=True
    )
    material_issue = models.ForeignKey(
        "inventory.MaterialIssue", on_delete=models.SET_NULL, null=True, blank=True
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    work_date = models.DateField()
    actual_quantity = models.DecimalField(
        max_digits=18, decimal_places=4, null=True, blank=True
    )
    actual_manpower_hours = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    actual_equipment_hours = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    wastage_quantity = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    productivity_rate = models.DecimalField(
        max_digits=18, decimal_places=4, null=True, blank=True
    )
    remarks = models.TextField(blank=True)

    class Meta:
        db_table = "execution_records"


class ExecutionRecordMaterial(UUIDModel):
    execution_record = models.ForeignKey(
        ExecutionRecord, on_delete=models.CASCADE, related_name="materials"
    )
    material = models.ForeignKey("masterdata.Material", on_delete=models.PROTECT)
    estimated_qty = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    issued_qty = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    consumed_qty = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    wastage_qty = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)

    class Meta:
        db_table = "execution_record_materials"


class VarianceSnapshot(UUIDModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    wbs_node = models.ForeignKey("wbs.WbsNode", on_delete=models.CASCADE)
    snapshot_date = models.DateField()
    estimated_cost = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    actual_cost = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    estimated_material = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    actual_material = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "variance_snapshots"
