from django.conf import settings
from django.db import models

from common.choices import RecordStatus
from common.models import TimeStampedModel, TimeStampedUpdatedModel, UUIDModel


class Estimation(TimeStampedUpdatedModel):
    project = models.ForeignKey(
        "projects.Project", on_delete=models.CASCADE, related_name="estimations"
    )
    wbs_node = models.ForeignKey(
        "wbs.WbsNode", on_delete=models.CASCADE, related_name="estimations"
    )
    title = models.CharField(max_length=255)
    version = models.IntegerField(default=1)
    status = models.CharField(
        max_length=32, choices=RecordStatus.choices, default=RecordStatus.DRAFT
    )
    total_cost = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    remarks = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="estimations_created",
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="estimations_approved",
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "estimations"
        unique_together = [["project", "wbs_node", "version"]]


class EstimationItem(TimeStampedUpdatedModel):
    estimation = models.ForeignKey(
        Estimation, on_delete=models.CASCADE, related_name="items"
    )
    item_no = models.IntegerField()
    description = models.TextField()
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    rate = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    production_rate = models.DecimalField(
        max_digits=18, decimal_places=4, null=True, blank=True
    )
    work_duration_days = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    boq_reference = models.CharField(max_length=128, blank=True)
    calculation_type = models.CharField(max_length=64, blank=True)
    calculation_inputs = models.JSONField(default=dict, blank=True)
    remarks = models.TextField(blank=True)

    class Meta:
        db_table = "estimation_items"
        unique_together = [["estimation", "item_no"]]

    @property
    def total_cost(self):
        return self.quantity * self.rate


class EstimationItemMaterial(UUIDModel):
    estimation_item = models.ForeignKey(
        EstimationItem, on_delete=models.CASCADE, related_name="materials"
    )
    material = models.ForeignKey("masterdata.Material", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    rate = models.DecimalField(max_digits=18, decimal_places=4, default=0)

    class Meta:
        db_table = "estimation_item_materials"


class EstimationItemManpower(UUIDModel):
    estimation_item = models.ForeignKey(
        EstimationItem, on_delete=models.CASCADE, related_name="manpower"
    )
    worker_type = models.ForeignKey("masterdata.WorkerType", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    duration_days = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    rate = models.DecimalField(max_digits=18, decimal_places=4, default=0)

    class Meta:
        db_table = "estimation_item_manpower"


class EstimationItemEquipment(UUIDModel):
    estimation_item = models.ForeignKey(
        EstimationItem, on_delete=models.CASCADE, related_name="equipment"
    )
    equipment_type = models.ForeignKey("masterdata.EquipmentType", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    duration_days = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    rate = models.DecimalField(max_digits=18, decimal_places=4, default=0)

    class Meta:
        db_table = "estimation_item_equipment"


class EstimationItemConsumable(UUIDModel):
    estimation_item = models.ForeignKey(
        EstimationItem, on_delete=models.CASCADE, related_name="consumables"
    )
    name = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    unit = models.ForeignKey("masterdata.Unit", on_delete=models.PROTECT)
    rate = models.DecimalField(max_digits=18, decimal_places=4, default=0)

    class Meta:
        db_table = "estimation_item_consumables"


class EstimationItemTool(UUIDModel):
    estimation_item = models.ForeignKey(
        EstimationItem, on_delete=models.CASCADE, related_name="tools"
    )
    name = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    rate = models.DecimalField(max_digits=18, decimal_places=4, default=0)

    class Meta:
        db_table = "estimation_item_tools"
