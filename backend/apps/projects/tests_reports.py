from datetime import date
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.execution.models import ExecutionRecord, ExecutionRecordMaterial, VarianceSnapshot
from apps.inventory.models import InventoryBalance
from apps.masterdata.models import Material, MaterialCategory, StoreLocation, Unit, Vendor
from apps.projects.models import Project
from apps.procurement.models import PurchaseOrder
from apps.requisitions.models import MaterialRequisition
from apps.wbs.models import WbsNode
from common.choices import RecordStatus


class ProjectReportsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(
            email="admin@example.com",
            password="Password123!",
            full_name="Admin",
        )
        self.project = Project.objects.create(code="REP-001", name="Reports Project")
        self.unit = Unit.objects.create(code="kg", name="Kilogram", unit_type="weight")
        self.category = MaterialCategory.objects.create(code="steel", name="Steel")
        self.material = Material.objects.create(
            code="STL",
            name="Steel",
            category=self.category,
            default_unit=self.unit,
        )
        self.store = StoreLocation.objects.create(
            project=self.project,
            code="MAIN",
            name="Main Store",
        )
        self.vendor = Vendor.objects.create(code="VEN", name="Vendor")
        InventoryBalance.objects.create(
            project=self.project,
            store_location=self.store,
            material=self.material,
            unit=self.unit,
            opening_stock=Decimal("10.0000"),
            current_balance=Decimal("2.0000"),
            min_stock_level=Decimal("5.0000"),
        )
        self.wbs = WbsNode.objects.create(
            project=self.project,
            code="WBS-1",
            name="Foundation",
            level=1,
            created_by=self.user,
        )
        record = ExecutionRecord.objects.create(
            project=self.project,
            wbs_node=self.wbs,
            recorded_by=self.user,
            work_date=date.today(),
            actual_quantity=Decimal("20.0000"),
            actual_manpower_hours=Decimal("4.00"),
            productivity_rate=Decimal("5.0000"),
        )
        ExecutionRecordMaterial.objects.create(
            execution_record=record,
            material=self.material,
            estimated_qty=Decimal("30.0000"),
            issued_qty=Decimal("25.0000"),
            consumed_qty=Decimal("20.0000"),
            wastage_qty=Decimal("5.0000"),
            unit=self.unit,
        )
        VarianceSnapshot.objects.create(
            project=self.project,
            wbs_node=self.wbs,
            snapshot_date=date.today(),
            estimated_cost=Decimal("1000.00"),
            actual_cost=Decimal("400.00"),
            estimated_material=Decimal("30.0000"),
            actual_material=Decimal("20.0000"),
        )
        MaterialRequisition.objects.create(
            project=self.project,
            requisition_no="REQ-001",
            status=RecordStatus.APPROVED,
            created_by=self.user,
        )
        PurchaseOrder.objects.create(
            project=self.project,
            po_no="PO-001",
            vendor=self.vendor,
            status=RecordStatus.APPROVED,
            order_date=date.today(),
            total_amount=Decimal("500.00"),
            created_by=self.user,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_dashboard_uses_real_project_counts(self):
        response = self.client.get(f"/api/v1/projects/{self.project.id}/dashboard/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["low_stock_items"], 1)
        self.assertEqual(response.data["open_requisitions"], 1)
        self.assertEqual(response.data["active_pos"], 1)
        self.assertEqual(response.data["budget_utilization_pct"], 40.0)

    def test_inventory_report_returns_stock_rows(self):
        response = self.client.get(f"/api/v1/projects/{self.project.id}/reports/inventory/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["material_code"], "STL")
        self.assertTrue(response.data["results"][0]["is_low_stock"])

    def test_material_consumption_report_groups_by_wbs_and_material(self):
        response = self.client.get(
            f"/api/v1/projects/{self.project.id}/reports/material-consumption/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["material__code"], "STL")
        self.assertEqual(response.data["results"][0]["consumed_qty"], Decimal("20.0000"))
