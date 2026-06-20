from django.test import TestCase

from apps.accounts.models import Role, User
from apps.audit.context import audit_context
from apps.audit.models import AuditLog
from apps.projects.models import Project, UserProjectRole
from apps.requisitions.models import MaterialRequisition
from apps.workflows.models import WorkflowDefinition, WorkflowStep
from apps.workflows.services import approve_step, start_workflow
from common.choices import RecordStatus
from rest_framework.test import APIClient


class AuditLoggingTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="auditor@example.com",
            password="Password123!",
            full_name="Auditor",
        )
        AuditLog.objects.all().delete()

    def test_create_update_delete_are_logged_with_context(self):
        with audit_context(
            user=self.user,
            ip_address="127.0.0.1",
            user_agent="test-agent",
        ):
            project = Project.objects.create(code="AUD-001", name="Audit Project")
            project.name = "Updated Audit Project"
            project.save(update_fields=["name"])
            project_id = project.id
            project.delete()

        create_log = AuditLog.objects.get(action_type="create", entity_id=project_id)
        update_log = AuditLog.objects.get(action_type="update", entity_id=project_id)
        delete_log = AuditLog.objects.get(action_type="delete", entity_id=project_id)

        self.assertEqual(create_log.user, self.user)
        self.assertEqual(create_log.ip_address, "127.0.0.1")
        self.assertEqual(create_log.user_agent, "test-agent")
        self.assertEqual(create_log.new_value["code"], "AUD-001")
        self.assertEqual(update_log.previous_value["name"], "Audit Project")
        self.assertEqual(update_log.new_value["name"], "Updated Audit Project")
        self.assertIsNone(delete_log.new_value)

    def test_workflow_final_approval_creates_approve_audit_log(self):
        role = Role.objects.create(code="project_manager", name="Project Manager")
        project = Project.objects.create(code="AUD-002", name="Workflow Audit")
        workflow = WorkflowDefinition.objects.create(
            code="material_requisition_approval",
            name="Material Requisition Approval",
            module="requisition",
        )
        WorkflowStep.objects.create(
            workflow_definition=workflow,
            step_order=1,
            role=role,
            step_name="Final Approval",
            is_final=True,
        )
        requisition = MaterialRequisition.objects.create(
            project=project,
            requisition_no="REQ-AUD-001",
            status=RecordStatus.PENDING_REVIEW,
            created_by=self.user,
        )
        AuditLog.objects.all().delete()

        with audit_context(user=self.user):
            instance = start_workflow(
                workflow_code=workflow.code,
                project=project,
                entity_type="material_requisition",
                entity_id=requisition.id,
                user=self.user,
            )
            approve_step(instance=instance, user=self.user, comments="Approved")

        approve_log = AuditLog.objects.get(
            action_type="approve",
            entity_type="requisitions.materialrequisition",
            entity_id=requisition.id,
        )
        self.assertEqual(approve_log.user, self.user)
        self.assertEqual(approve_log.project, project)
        self.assertEqual(approve_log.previous_value["status"], RecordStatus.PENDING_REVIEW)
        self.assertEqual(approve_log.new_value["status"], RecordStatus.APPROVED)

    def test_project_user_sees_only_assigned_project_audit_logs(self):
        role = Role.objects.create(code="project_engineer", name="Project Engineer")
        project = Project.objects.create(code="AUD-003", name="Assigned")
        other_project = Project.objects.create(code="AUD-004", name="Other")
        UserProjectRole.objects.create(user=self.user, project=project, role=role)
        AuditLog.objects.create(
            project=project,
            user=self.user,
            action_type="create",
            entity_type="projects.project",
            entity_id=project.id,
        )
        AuditLog.objects.create(
            project=other_project,
            user=self.user,
            action_type="create",
            entity_type="projects.project",
            entity_id=other_project.id,
        )

        client = APIClient()
        client.force_authenticate(self.user)
        response = client.get("/api/v1/audit-logs/", {"entity_type": "projects.project"})

        self.assertEqual(response.status_code, 200)
        ids = {row["entity_id"] for row in response.data["results"]}
        self.assertEqual(ids, {str(project.id)})
