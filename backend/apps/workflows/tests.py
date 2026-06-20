from django.test import TestCase

from apps.accounts.models import Role, User
from apps.projects.models import Project
from apps.requisitions.models import MaterialRequisition
from apps.workflows.models import WorkflowDefinition, WorkflowStep
from apps.workflows.services import approve_step, reject_step, start_workflow
from common.choices import RecordStatus


class WorkflowStatusPropagationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="pm@example.com",
            password="Password123!",
            full_name="Project Manager",
        )
        self.project = Project.objects.create(code="WF-001", name="Workflow Project")
        role = Role.objects.create(code="project_manager", name="Project Manager")
        self.workflow = WorkflowDefinition.objects.create(
            code="material_requisition_approval",
            name="Material Requisition Approval",
            module="requisition",
        )
        WorkflowStep.objects.create(
            workflow_definition=self.workflow,
            step_order=1,
            role=role,
            step_name="Final Approval",
            is_final=True,
        )

    def test_final_approval_updates_entity_status(self):
        requisition = MaterialRequisition.objects.create(
            project=self.project,
            requisition_no="MR-WF-001",
            status=RecordStatus.PENDING_REVIEW,
            created_by=self.user,
        )
        instance = start_workflow(
            workflow_code=self.workflow.code,
            project=self.project,
            entity_type="material_requisition",
            entity_id=requisition.id,
            user=self.user,
        )

        approve_step(instance=instance, user=self.user, comments="Approved")

        requisition.refresh_from_db()
        self.assertEqual(requisition.status, RecordStatus.APPROVED)
        self.assertIsNotNone(requisition.approved_at)

    def test_rejection_updates_entity_status(self):
        requisition = MaterialRequisition.objects.create(
            project=self.project,
            requisition_no="MR-WF-002",
            status=RecordStatus.PENDING_REVIEW,
            created_by=self.user,
        )
        instance = start_workflow(
            workflow_code=self.workflow.code,
            project=self.project,
            entity_type="material_requisition",
            entity_id=requisition.id,
            user=self.user,
        )

        reject_step(instance=instance, user=self.user, comments="Revise quantities")

        requisition.refresh_from_db()
        self.assertEqual(requisition.status, RecordStatus.REJECTED)
