from decimal import Decimal

from django.test import TestCase

from apps.accounts.models import User
from apps.estimations.models import Estimation, EstimationItem, EstimationItemMaterial
from apps.masterdata.models import Material, MaterialCategory, Unit
from apps.projects.models import Project
from apps.requisitions.models import MaterialRequisitionItem
from apps.requisitions.services import (
    generate_material_requisition_from_estimation,
)
from apps.wbs.models import WbsNode
from common.choices import RecordStatus
from common.exceptions import BusinessRuleViolation


class MaterialRequisitionServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="engineer@example.com",
            password="Password123!",
            full_name="Project Engineer",
        )
        self.project = Project.objects.create(code="P-REQ", name="Req Project")
        self.unit = Unit.objects.create(code="bag", name="Bag", unit_type="count")
        self.category = MaterialCategory.objects.create(code="cement", name="Cement")
        self.material = Material.objects.create(
            code="CEM-50",
            name="Cement 50kg",
            specification="OPC",
            category=self.category,
            default_unit=self.unit,
        )
        self.wbs = WbsNode.objects.create(
            project=self.project,
            code="FOUND",
            name="Foundation",
            level=1,
            created_by=self.user,
            status=RecordStatus.APPROVED,
        )
        self.estimation = Estimation.objects.create(
            project=self.project,
            wbs_node=self.wbs,
            title="Foundation Estimate",
            status=RecordStatus.APPROVED,
            created_by=self.user,
        )
        self.estimation_item = EstimationItem.objects.create(
            estimation=self.estimation,
            item_no=1,
            description="Concrete work",
            unit=self.unit,
            quantity=Decimal("1.0000"),
            rate=Decimal("1.0000"),
        )
        EstimationItemMaterial.objects.create(
            estimation_item=self.estimation_item,
            material=self.material,
            quantity=Decimal("25.0000"),
            unit=self.unit,
        )

    def test_generate_material_requisition_from_approved_estimation(self):
        requisition = generate_material_requisition_from_estimation(
            self.project.id,
            {
                "estimation": self.estimation.id,
                "requisition_no": "MR-100",
            },
            self.user,
        )

        item = MaterialRequisitionItem.objects.get(material_requisition=requisition)
        self.assertEqual(requisition.wbs_node, self.wbs)
        self.assertEqual(requisition.estimation, self.estimation)
        self.assertEqual(item.material, self.material)
        self.assertEqual(item.quantity_requested, Decimal("25.0000"))
        self.assertEqual(item.quantity_approved, Decimal("25.0000"))

    def test_duplicate_open_requisition_is_blocked(self):
        generate_material_requisition_from_estimation(
            self.project.id,
            {
                "estimation": self.estimation.id,
                "requisition_no": "MR-101",
            },
            self.user,
        )

        with self.assertRaises(BusinessRuleViolation):
            generate_material_requisition_from_estimation(
                self.project.id,
                {
                    "estimation": self.estimation.id,
                    "requisition_no": "MR-102",
                },
                self.user,
            )

    def test_draft_estimation_cannot_generate_requisition(self):
        self.estimation.status = RecordStatus.DRAFT
        self.estimation.save(update_fields=["status"])

        with self.assertRaises(BusinessRuleViolation):
            generate_material_requisition_from_estimation(
                self.project.id,
                {
                    "estimation": self.estimation.id,
                    "requisition_no": "MR-103",
                },
                self.user,
            )
