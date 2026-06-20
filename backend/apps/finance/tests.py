from datetime import date
from decimal import Decimal

from django.test import TestCase

from apps.accounts.models import User
from apps.finance.models import Payment, PaymentLedger
from apps.finance.services import create_bill, create_grn, record_payment, verify_bill
from apps.inventory.models import InventoryBalance, InventoryTransaction
from apps.masterdata.models import Material, MaterialCategory, StoreLocation, Unit, Vendor
from apps.procurement.models import MoneyRequisition, PurchaseOrder, PurchaseOrderItem
from apps.projects.models import Project
from common.choices import InventoryTxType, PaymentMethod, PaymentType, RecordStatus
from common.exceptions import BusinessRuleViolation


class FinanceServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="accountant@example.com",
            password="Password123!",
            full_name="Accountant",
        )
        self.project = Project.objects.create(code="FIN-001", name="Finance Project")
        self.unit = Unit.objects.create(code="m", name="Meter", unit_type="length")
        self.category = MaterialCategory.objects.create(code="pipe", name="Pipe")
        self.material = Material.objects.create(
            code="PVC-25",
            name="PVC Pipe",
            category=self.category,
            default_unit=self.unit,
        )
        self.vendor = Vendor.objects.create(code="VN-001", name="Vendor One")
        self.store = StoreLocation.objects.create(
            project=self.project,
            code="MAIN",
            name="Main Store",
        )
        self.po = PurchaseOrder.objects.create(
            project=self.project,
            po_no="PO-FIN-001",
            vendor=self.vendor,
            status=RecordStatus.APPROVED,
            order_date=date.today(),
            total_amount=Decimal("500.00"),
            created_by=self.user,
        )
        self.po_item = PurchaseOrderItem.objects.create(
            purchase_order=self.po,
            material=self.material,
            quantity_ordered=Decimal("50.0000"),
            unit=self.unit,
            unit_rate=Decimal("10.0000"),
        )

    def test_grn_receipt_updates_inventory_and_purchase_order(self):
        grn = create_grn(
            self.project.id,
            {
                "grn_no": "GRN-001",
                "purchase_order": self.po,
                "vendor": self.vendor,
                "store_location": self.store,
                "items": [
                    {
                        "purchase_order_item": self.po_item,
                        "material": self.material,
                        "quantity_received": Decimal("50.0000"),
                        "unit": self.unit,
                        "unit_rate": Decimal("10.0000"),
                    }
                ],
            },
            self.user,
        )

        balance = InventoryBalance.objects.get(material=self.material)
        tx = InventoryTransaction.objects.get()
        self.po.refresh_from_db()
        self.po_item.refresh_from_db()
        self.assertEqual(grn.status, RecordStatus.APPROVED)
        self.assertEqual(balance.current_balance, Decimal("50.0000"))
        self.assertEqual(tx.transaction_type, InventoryTxType.RECEIPT)
        self.assertEqual(self.po_item.quantity_received, Decimal("50.0000"))
        self.assertEqual(self.po.status, RecordStatus.CLOSED)

    def test_bill_verification_and_payment_limits(self):
        grn = create_grn(
            self.project.id,
            {
                "grn_no": "GRN-002",
                "purchase_order": self.po,
                "vendor": self.vendor,
                "store_location": self.store,
                "items": [
                    {
                        "purchase_order_item": self.po_item,
                        "material": self.material,
                        "quantity_received": Decimal("50.0000"),
                        "unit": self.unit,
                        "unit_rate": Decimal("10.0000"),
                    }
                ],
            },
            self.user,
        )
        bill = create_bill(
            self.project.id,
            {
                "bill_no": "BILL-001",
                "vendor": self.vendor,
                "purchase_order": self.po,
                "grn": grn,
                "bill_date": date.today(),
                "total_amount": Decimal("500.00"),
                "items": [
                    {
                        "material": self.material,
                        "quantity": Decimal("50.0000"),
                        "unit": self.unit,
                        "unit_rate": Decimal("10.0000"),
                    }
                ],
            },
            self.user,
        )

        verified = verify_bill(bill, self.user)
        payment = record_payment(
            self.project.id,
            {
                "voucher_no": "PAY-001",
                "vendor": self.vendor,
                "paid_to": self.vendor.name,
                "payment_date": date.today(),
                "amount": Decimal("300.00"),
                "payment_method": PaymentMethod.BANK_TRANSFER,
                "payment_type": PaymentType.PARTIAL,
                "bill": verified,
            },
            self.user,
        )

        ledger = PaymentLedger.objects.get()
        self.assertEqual(verified.status, RecordStatus.APPROVED)
        self.assertEqual(payment.amount, Decimal("300.00"))
        self.assertEqual(ledger.entry_type, "payment")
        self.assertEqual(ledger.balance_after, Decimal("-300.00"))

        with self.assertRaises(BusinessRuleViolation):
            record_payment(
                self.project.id,
                {
                    "voucher_no": "PAY-002",
                    "vendor": self.vendor,
                    "paid_to": self.vendor.name,
                    "payment_date": date.today(),
                    "amount": Decimal("250.00"),
                    "payment_method": PaymentMethod.BANK_TRANSFER,
                    "payment_type": PaymentType.FINAL,
                    "bill": verified,
                },
                self.user,
            )

    def test_money_requisition_payment_requires_approval_and_amount_limit(self):
        money_requisition = MoneyRequisition.objects.create(
            project=self.project,
            mr_no="MR-FIN-001",
            purchase_order=self.po,
            amount_requested=Decimal("200.00"),
            status=RecordStatus.APPROVED,
            requested_by=self.user,
        )

        record_payment(
            self.project.id,
            {
                "voucher_no": "ADV-001",
                "vendor": self.vendor,
                "paid_to": self.vendor.name,
                "payment_date": date.today(),
                "amount": Decimal("150.00"),
                "payment_method": PaymentMethod.CASH,
                "payment_type": PaymentType.ADVANCE,
                "money_requisition": money_requisition,
            },
            self.user,
        )

        self.assertEqual(Payment.objects.count(), 1)
        with self.assertRaises(BusinessRuleViolation):
            record_payment(
                self.project.id,
                {
                    "voucher_no": "ADV-002",
                    "vendor": self.vendor,
                    "paid_to": self.vendor.name,
                    "payment_date": date.today(),
                    "amount": Decimal("60.00"),
                    "payment_method": PaymentMethod.CASH,
                    "payment_type": PaymentType.ADVANCE,
                    "money_requisition": money_requisition,
                },
                self.user,
            )
