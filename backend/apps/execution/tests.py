from datetime import date
from decimal import Decimal

from django.test import TestCase

from apps.accounts.models import User
from apps.estimations.models import Estimation, EstimationItem, EstimationItemMaterial
from apps.execution.models import (
    EstimationMismatchAlert,
    ExecutionRecordMaterial,
    VarianceSnapshot,
)
from apps.execution.services import create_execution_estimation, create_execution_record
from apps.inventory.models import MaterialIssue, MaterialIssueItem
from apps.masterdata.models import Material, MaterialCategory, StoreLocation, Unit
from apps.projects.models import Project
from apps.wbs.models import WbsNode
from common.choices import MismatchType, RecordStatus
from common.exceptions import BusinessRuleViolation


class ExecutionServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="engineer@example.com",
            password="Password123!",
            full_name="Engineer",
        )
        self.project = Project.objects.create(code="EXEC-001", name="Execution Project")
        self.unit = Unit.objects.create(code="m3", name="Cubic Meter", unit_type="volume")
        self.category = MaterialCategory.objects.create(code="concrete", name="Concrete")
        self.material = Material.objects.create(
            code="CONC",
            name="Concrete",
            category=self.category,
            default_unit=self.unit,
        )
        self.store = StoreLocation.objects.create(
            project=self.project,
            code="MAIN",
            name="Main Store",
        )
        self.wbs = WbsNode.objects.create(
            project=self.project,
            code="SLAB",
            name="Slab",
            level=1,
            status=RecordStatus.APPROVED,
            created_by=self.user,
        )
        self.estimation = Estimation.objects.create(
            project=self.project,
            wbs_node=self.wbs,
            title="Slab estimate",
            status=RecordStatus.APPROVED,
            created_by=self.user,
        )
        self.estimation_item = EstimationItem.objects.create(
            estimation=self.estimation,
            item_no=1,
            description="Pour concrete",
            unit=self.unit,
            quantity=Decimal("100.0000"),
            rate=Decimal("75.0000"),
        )
        EstimationItemMaterial.objects.create(
            estimation_item=self.estimation_item,
            material=self.material,
            quantity=Decimal("100.0000"),
            unit=self.unit,
            rate=Decimal("75.0000"),
        )
        self.issue = MaterialIssue.objects.create(
            project=self.project,
            issue_no="ISS-EXEC-001",
            store_location=self.store,
            wbs_node=self.wbs,
            status=RecordStatus.APPROVED,
            issued_by=self.user,
        )
        MaterialIssueItem.objects.create(
            material_issue=self.issue,
            material=self.material,
            quantity=Decimal("30.0000"),
            unit=self.unit,
            unit_cost=Decimal("75.0000"),
        )

    def test_execution_estimation_generates_quantity_and_rate_mismatches(self):
        execution_estimation = create_execution_estimation(
            self.project.id,
            {
                "wbs_node": self.wbs,
                "baseline_estimation": self.estimation,
                "version": 1,
                "items": [
                    {
                        "baseline_estimation_item": self.estimation_item,
                        "description": "Pour concrete",
                        "unit": self.unit,
                        "quantity": Decimal("110.0000"),
                        "rate": Decimal("80.0000"),
                    }
                ],
            },
            self.user,
        )

        alerts = EstimationMismatchAlert.objects.filter(
            execution_estimation=execution_estimation
        )
        self.assertEqual(alerts.count(), 2)
        self.assertTrue(alerts.filter(mismatch_type=MismatchType.QUANTITY).exists())
        self.assertTrue(alerts.filter(mismatch_type=MismatchType.RATE).exists())

    def test_execution_estimation_requires_approved_baseline(self):
        self.estimation.status = RecordStatus.DRAFT
        self.estimation.save(update_fields=["status"])

        with self.assertRaises(BusinessRuleViolation):
            create_execution_estimation(
                self.project.id,
                {
                    "wbs_node": self.wbs,
                    "baseline_estimation": self.estimation,
                    "items": [
                        {
                            "baseline_estimation_item": self.estimation_item,
                            "description": "Pour concrete",
                            "unit": self.unit,
                            "quantity": Decimal("100.0000"),
                            "rate": Decimal("75.0000"),
                        }
                    ],
                },
                self.user,
            )

    def test_execution_record_calculates_wastage_and_snapshot(self):
        record = create_execution_record(
            self.project.id,
            {
                "wbs_node": self.wbs,
                "material_issue": self.issue,
                "work_date": date.today(),
                "actual_quantity": Decimal("25.0000"),
                "actual_manpower_hours": Decimal("5.00"),
                "materials": [
                    {
                        "material": self.material,
                        "consumed_qty": Decimal("24.0000"),
                        "unit": self.unit,
                    }
                ],
            },
            self.user,
        )

        material_row = ExecutionRecordMaterial.objects.get(execution_record=record)
        snapshot = VarianceSnapshot.objects.get(project=self.project, wbs_node=self.wbs)
        self.assertEqual(record.productivity_rate, Decimal("5.0000"))
        self.assertEqual(record.wastage_quantity, Decimal("6.0000"))
        self.assertEqual(material_row.issued_qty, Decimal("30.0000"))
        self.assertEqual(material_row.estimated_qty, Decimal("100.0000"))
        self.assertEqual(material_row.wastage_qty, Decimal("6.0000"))
        self.assertEqual(snapshot.actual_material, Decimal("24.0000"))
