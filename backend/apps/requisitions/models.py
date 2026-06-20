from django.conf import settings
from django.db import models

from common.choices import PriorityLevel, RecordStatus
from common.models import TimeStampedUpdatedModel, UUIDModel


class MaterialRequisition(TimeStampedUpdatedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    requisition_no = models.CharField(max_length=64)
    wbs_node = models.ForeignKey(
        "wbs.WbsNode", on_delete=models.SET_NULL, null=True, blank=True
    )
    estimation = models.ForeignKey(
        "estimations.Estimation", on_delete=models.SET_NULL, null=True, blank=True
    )
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )
    priority = models.CharField(
        max_length=16, choices=PriorityLevel.choices, default=PriorityLevel.NORMAL
    )
    required_date = models.DateField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "material_requisitions"
        unique_together = [["project", "requisition_no"]]


class MaterialRequisitionItem(UUIDModel):
    material_requisition = models.ForeignKey(
        MaterialRequisition, on_delete=models.CASCADE, related_name="items"
    )
    material = models.ForeignKey("masterdata.Material", on_delete=models.PROTECT)
    specification = models.TextField(blank=True)
    quantity_requested = models.DecimalField(max_digits=18, decimal_places=4)
    quantity_approved = models.DecimalField(
        max_digits=18, decimal_places=4, null=True, blank=True
    )
    quantity_issued = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    quantity_fulfilled = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    required_date = models.DateField(null=True, blank=True)
    priority = models.CharField(
        max_length=16, choices=PriorityLevel.choices, default=PriorityLevel.NORMAL
    )
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )

    class Meta:
        db_table = "material_requisition_items"


class ManpowerRequisition(TimeStampedUpdatedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE)
    requisition_no = models.CharField(max_length=64)
    wbs_node = models.ForeignKey(
        "wbs.WbsNode", on_delete=models.SET_NULL, null=True, blank=True
    )
    estimation = models.ForeignKey(
        "estimations.Estimation", on_delete=models.SET_NULL, null=True, blank=True
    )
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )
    required_date = models.DateField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )

    class Meta:
        db_table = "manpower_requisitions"
        unique_together = [["project", "requisition_no"]]


class ManpowerRequisitionItem(UUIDModel):
    manpower_requisition = models.ForeignKey(
        ManpowerRequisition, on_delete=models.CASCADE, related_name="items"
    )
    worker_type = models.ForeignKey("masterdata.WorkerType", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    duration_days = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    shift = models.CharField(max_length=32, blank=True)
    supervisor_name = models.CharField(max_length=255, blank=True)
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )

    class Meta:
        db_table = "manpower_requisition_items"
