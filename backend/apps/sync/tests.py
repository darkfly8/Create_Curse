from datetime import timedelta
from uuid import uuid4

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.execution.models import ExecutionRecord
from apps.masterdata.models import Material, MaterialCategory, Unit
from apps.projects.models import Project, UserProjectRole
from apps.requisitions.models import MaterialRequisition
from apps.sync.models import SyncConflict, SyncQueue
from apps.wbs.models import WbsNode
from common.choices import ConflictResolution, RecordStatus, SyncStatus


class SyncApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="sync@example.com",
            password="Password123!",
            full_name="Sync User",
        )
        self.other_user = User.objects.create_user(
            email="other@example.com",
            password="Password123!",
            full_name="Other User",
        )
        self.role = Role.objects.create(code="project_engineer", name="Project Engineer")
        self.project = Project.objects.create(code="SYNC-001", name="Sync Project")
        self.other_project = Project.objects.create(code="SYNC-002", name="Other Project")
        UserProjectRole.objects.create(user=self.user, project=self.project, role=self.role)
        self.unit = Unit.objects.create(code="kg", name="Kilogram", unit_type="weight")
        self.category = MaterialCategory.objects.create(code="cement", name="Cement")
        self.material = Material.objects.create(
            code="CEM",
            name="Cement",
            category=self.category,
            default_unit=self.unit,
        )
        self.wbs = WbsNode.objects.create(
            project=self.project,
            code="WBS-SYNC",
            name="Sync WBS",
            level=1,
            status=RecordStatus.APPROVED,
            created_by=self.user,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_push_is_idempotent_by_client_transaction_uuid(self):
        tx_uuid = uuid4()
        payload = {
            "transactions": [
                {
                    "client_tx_uuid": str(tx_uuid),
                    "project_id": str(self.project.id),
                    "entity_type": "material_requisition",
                    "operation": "create",
                    "payload": {
                        "requisition_no": "OFF-001",
                        "wbs_node": str(self.wbs.id),
                        "remarks": "Offline draft",
                        "items": [
                            {
                                "material": str(self.material.id),
                                "quantity_requested": "5.0000",
                                "unit": str(self.unit.id),
                            }
                        ],
                    },
                }
            ]
        }

        first = self.client.post("/api/v1/sync/push/", payload, format="json")
        second = self.client.post("/api/v1/sync/push/", payload, format="json")

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(SyncQueue.objects.filter(client_tx_uuid=tx_uuid).count(), 1)
        self.assertEqual(MaterialRequisition.objects.filter(requisition_no="OFF-001").count(), 1)
        self.assertTrue(second.data["results"][0]["duplicate"])

    def test_push_denies_unassigned_project(self):
        response = self.client.post(
            "/api/v1/sync/push/",
            {
                "transactions": [
                    {
                        "client_tx_uuid": str(uuid4()),
                        "project_id": str(self.other_project.id),
                        "entity_type": "material_requisition",
                        "operation": "create",
                        "payload": {},
                    }
                ]
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["failed"], 1)
        self.assertEqual(SyncQueue.objects.count(), 0)

    def test_push_applies_execution_record_create(self):
        tx_uuid = uuid4()

        response = self.client.post(
            "/api/v1/sync/push/",
            {
                "transactions": [
                    {
                        "client_tx_uuid": str(tx_uuid),
                        "project_id": str(self.project.id),
                        "entity_type": "execution_record",
                        "operation": "create",
                        "payload": {
                            "wbs_node": str(self.wbs.id),
                            "work_date": timezone.now().date().isoformat(),
                            "actual_quantity": "10.0000",
                            "actual_manpower_hours": "2.00",
                            "materials": [
                                {
                                    "material": str(self.material.id),
                                    "consumed_qty": "3.0000",
                                    "unit": str(self.unit.id),
                                }
                            ],
                        },
                    }
                ]
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["accepted"], 1)
        queue = SyncQueue.objects.get(client_tx_uuid=tx_uuid)
        self.assertEqual(queue.status, SyncStatus.SYNCED)
        self.assertEqual(ExecutionRecord.objects.count(), 1)
        self.assertEqual(queue.entity_id, ExecutionRecord.objects.get().id)

    def test_stale_update_creates_conflict_and_can_resolve(self):
        requisition = MaterialRequisition.objects.create(
            project=self.project,
            requisition_no="REQ-SYNC-001",
            status=RecordStatus.DRAFT,
            created_by=self.user,
        )
        stale_time = requisition.updated_at - timedelta(minutes=5)

        response = self.client.post(
            "/api/v1/sync/push/",
            {
                "transactions": [
                    {
                        "client_tx_uuid": str(uuid4()),
                        "project_id": str(self.project.id),
                        "entity_type": "material_requisition",
                        "entity_id": str(requisition.id),
                        "operation": "update",
                        "base_updated_at": stale_time.isoformat().replace("+00:00", "Z"),
                        "payload": {"requisition_no": "REQ-SYNC-001", "remarks": "Offline edit"},
                    }
                ]
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["conflicts"], 1)
        conflict = SyncConflict.objects.get()
        self.assertEqual(conflict.resolution, ConflictResolution.PENDING)
        self.assertEqual(conflict.sync_queue.status, SyncStatus.CONFLICT)

        resolve_response = self.client.post(
            f"/api/v1/sync/conflicts/{conflict.id}/resolve/",
            {"resolution": ConflictResolution.SERVER_WINS},
            format="json",
        )

        conflict.refresh_from_db()
        conflict.sync_queue.refresh_from_db()
        self.assertEqual(resolve_response.status_code, 200)
        self.assertEqual(conflict.resolution, ConflictResolution.SERVER_WINS)
        self.assertEqual(conflict.sync_queue.status, SyncStatus.SYNCED)

    def test_status_counts_user_transactions(self):
        SyncQueue.objects.create(
            client_tx_uuid=uuid4(),
            user=self.user,
            project=self.project,
            entity_type="material_requisition",
            operation="create",
            payload={},
            status=SyncStatus.SYNCED,
            synced_at=timezone.now(),
        )
        SyncQueue.objects.create(
            client_tx_uuid=uuid4(),
            user=self.other_user,
            project=self.project,
            entity_type="material_requisition",
            operation="create",
            payload={},
            status=SyncStatus.FAILED,
        )

        response = self.client.get("/api/v1/sync/status/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["synced"], 1)
        self.assertEqual(response.data["failed"], 0)
