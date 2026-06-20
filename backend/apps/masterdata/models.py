from django.db import models

from common.models import TimeStampedModel, TimeStampedUpdatedModel, UUIDModel


class Unit(TimeStampedModel):
    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=128)
    unit_type = models.CharField(max_length=32)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "units"

    def __str__(self):
        return self.code


class UnitConversion(UUIDModel):
    from_unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name="conversions_from")
    to_unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name="conversions_to")
    conversion_factor = models.DecimalField(max_digits=18, decimal_places=8)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "unit_conversions"
        unique_together = [["from_unit", "to_unit"]]


class MaterialCategory(TimeStampedModel):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=128)
    parent = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="children"
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "material_categories"
        verbose_name_plural = "material categories"


class Material(TimeStampedUpdatedModel):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=255)
    specification = models.TextField(blank=True)
    category = models.ForeignKey(
        MaterialCategory, on_delete=models.SET_NULL, null=True, blank=True
    )
    default_unit = models.ForeignKey(Unit, on_delete=models.PROTECT)
    min_stock_level = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    barcode = models.CharField(max_length=128, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "materials"


class StoreLocation(TimeStampedModel):
    project = models.ForeignKey(
        "projects.Project", on_delete=models.CASCADE, related_name="store_locations"
    )
    code = models.CharField(max_length=64)
    name = models.CharField(max_length=128)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "store_locations"
        unique_together = [["project", "code"]]


class Vendor(TimeStampedUpdatedModel):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    tax_id = models.CharField(max_length=64, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "vendors"


class WorkerType(TimeStampedModel):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=128)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "worker_types"


class EquipmentType(TimeStampedModel):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=128)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "equipment_types"
