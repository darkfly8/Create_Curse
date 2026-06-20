from datetime import date
from decimal import Decimal

from django.test import TestCase

from apps.accounts.models import User
from apps.masterdata.models import Material, MaterialCategory, Unit, Vendor
from apps.procurement.models import PurchaseOrder, PurchaseRequest, Quotation
from apps.procurement.services import (
    compare_quotations,
    create_purchase_order_from_quotation,
    create_purchase_request_from_requisition,
    create_quotation,
    select_quotation,
)
from apps.projects.models import Project
from apps.requisitions.models import MaterialRequisition, MaterialRequisitionItem
from common.choices import RecordStatus
from common.exceptions import BusinessRuleViolation


class ProcurementServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="purchase@example.com",
            password="Password123!",
            full_name="Purchase Officer",
        )
        self.project = Project.objects.create(code="P-PO", name="Procurement Project")
        self.unit = Unit.objects.create(code="pcs", name="Pieces", unit_type="count")
        self.category = MaterialCategory.objects.create(code="electrical", name="Electrical")
        self.material = Material.objects.create(
            code="WIRE",
            name="Copper Wire",
            category=self.category,
            default_unit=self.unit,
        )
        self.vendor = Vendor.objects.create(code="V-001", name="Best Supplier")
        self.requisition = MaterialRequisition.objects.create(
            project=self.project,
            requisition_no="MR-PO-001",
            status=RecordStatus.APPROVED,
            created_by=self.user,
        )
        self.req_item = MaterialRequisitionItem.objects.create(
            material_requisition=self.requisition,
            material=self.material,
            quantity_requested=Decimal("100.0000"),
            quantity_approved=Decimal("80.0000"),
            quantity_issued=Decimal("20.0000"),
            unit=self.unit,
        )

    def test_create_purchase_request_from_approved_requisition(self):
        purchase_request = create_purchase_request_from_requisition(
            self.project.id,
            {
                "material_requisition": self.requisition.id,
                "pr_no": "PR-001",
            },
            self.user,
        )

        item = purchase_request.items.get()
        self.assertEqual(item.material, self.material)
        self.assertEqual(item.quantity, Decimal("60.0000"))
        self.assertEqual(item.material_requisition_item, self.req_item)

    def test_draft_requisition_cannot_create_purchase_request(self):
        self.requisition.status = RecordStatus.DRAFT
        self.requisition.save(update_fields=["status"])

        with self.assertRaises(BusinessRuleViolation):
            create_purchase_request_from_requisition(
                self.project.id,
                {
                    "material_requisition": self.requisition.id,
                    "pr_no": "PR-002",
                },
                self.user,
            )

    def test_select_quote_and_generate_purchase_order(self):
        purchase_request = create_purchase_request_from_requisition(
            self.project.id,
            {
                "material_requisition": self.requisition.id,
                "pr_no": "PR-003",
            },
            self.user,
        )
        quotation = create_quotation(
            self.project.id,
            {
                "purchase_request": purchase_request,
                "vendor": self.vendor,
                "quotation_no": "Q-001",
                "items": [
                    {
                        "material": self.material,
                        "quantity": Decimal("60.0000"),
                        "unit": self.unit,
                        "unit_rate": Decimal("12.5000"),
                    }
                ],
            },
        )

        selected = select_quotation(self.project.id, quotation)
        comparison = compare_quotations(purchase_request)
        purchase_order = create_purchase_order_from_quotation(
            self.project.id,
            {
                "quotation": selected.id,
                "po_no": "PO-001",
                "order_date": date.today(),
            },
            self.user,
        )

        self.assertTrue(Quotation.objects.get(id=quotation.id).is_selected)
        self.assertEqual(comparison[0]["total_amount"], Decimal("750.00000000"))
        self.assertEqual(PurchaseOrder.objects.count(), 1)
        self.assertEqual(purchase_order.total_amount, Decimal("750.00000000"))
        self.assertEqual(purchase_order.items.get().material_requisition_item, self.req_item)
