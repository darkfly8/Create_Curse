from decimal import Decimal

from django.test import TestCase

from apps.accounts.models import User
from apps.inventory.models import InventoryBalance, InventoryTransaction
from apps.inventory.services import confirm_issue, set_opening_stock
from apps.masterdata.models import Material, MaterialCategory, StoreLocation, Unit
from apps.projects.models import Project
from apps.requisitions.models import MaterialRequisition, MaterialRequisitionItem
from common.choices import InventoryTxType, RecordStatus
from common.exceptions import BusinessRuleViolation


class InventoryServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="store@example.com",
            password="Password123!",
            full_name="Store User",
        )
        self.project = Project.objects.create(code="P-001", name="Tower")
        self.unit = Unit.objects.create(code="kg", name="Kilogram", unit_type="weight")
        self.category = MaterialCategory.objects.create(code="steel", name="Steel")
        self.material = Material.objects.create(
            code="RB-16",
            name="16mm Rebar",
            category=self.category,
            default_unit=self.unit,
        )
        self.store = StoreLocation.objects.create(
            project=self.project,
            code="MAIN",
            name="Main Store",
        )

    def test_opening_stock_posts_balance_and_ledger(self):
        balance = set_opening_stock(
            self.project.id,
            {
                "store_location": self.store.id,
                "material": self.material.id,
                "quantity": Decimal("100.0000"),
                "unit_cost": Decimal("75.5000"),
                "min_stock_level": Decimal("10.0000"),
                "remarks": "Initial count",
            },
            self.user,
        )

        self.assertEqual(balance.current_balance, Decimal("100.0000"))
        self.assertEqual(balance.opening_stock, Decimal("100.0000"))
        tx = InventoryTransaction.objects.get()
        self.assertEqual(tx.transaction_type, InventoryTxType.OPENING)
        self.assertEqual(tx.balance_after, Decimal("100.0000"))

    def test_issue_decrements_stock_and_blocks_over_issuance(self):
        set_opening_stock(
            self.project.id,
            {
                "store_location": self.store.id,
                "material": self.material.id,
                "quantity": Decimal("50.0000"),
                "unit_cost": Decimal("1.0000"),
            },
            self.user,
        )
        requisition = MaterialRequisition.objects.create(
            project=self.project,
            requisition_no="MR-001",
            status=RecordStatus.APPROVED,
            created_by=self.user,
        )
        req_item = MaterialRequisitionItem.objects.create(
            material_requisition=requisition,
            material=self.material,
            quantity_requested=Decimal("20.0000"),
            quantity_approved=Decimal("20.0000"),
            unit=self.unit,
        )

        issue = confirm_issue(
            self.project.id,
            {
                "issue_no": "ISS-001",
                "material_requisition": requisition.id,
                "store_location": self.store.id,
                "items": [
                    {
                        "material_requisition_item": req_item.id,
                        "material": self.material.id,
                        "quantity": Decimal("15.0000"),
                        "unit": self.unit.id,
                    }
                ],
            },
            self.user,
        )

        balance = InventoryBalance.objects.get(id=InventoryBalance.objects.get().id)
        req_item.refresh_from_db()
        self.assertEqual(issue.items.count(), 1)
        self.assertEqual(balance.current_balance, Decimal("35.0000"))
        self.assertEqual(req_item.quantity_issued, Decimal("15.0000"))
        self.assertEqual(
            InventoryTransaction.objects.filter(
                transaction_type=InventoryTxType.ISSUE
            ).count(),
            1,
        )

        with self.assertRaises(BusinessRuleViolation):
            confirm_issue(
                self.project.id,
                {
                    "issue_no": "ISS-002",
                    "material_requisition": requisition.id,
                    "store_location": self.store.id,
                    "items": [
                        {
                            "material_requisition_item": req_item.id,
                            "material": self.material.id,
                            "quantity": Decimal("6.0000"),
                            "unit": self.unit.id,
                        }
                    ],
                },
                self.user,
            )
