from django.core.management.base import BaseCommand

from apps.accounts.models import Permission, Role, RolePermission, User
from apps.workflows.models import WorkflowDefinition, WorkflowStep


ROLES = [
    ("sys_admin", "System Administrator"),
    ("project_manager", "Project Manager"),
    ("head_estimator", "Head Estimator"),
    ("construction_manager", "Construction Manager"),
    ("estimator", "Estimator"),
    ("project_engineer", "Project Engineer"),
    ("purchase_officer", "Purchase Officer"),
    ("admin_officer", "Admin Officer"),
    ("accountant", "Project Accountant"),
    ("store_incharge", "Store In-Charge"),
    ("management", "Company Management"),
]

PERMISSIONS = [
    ("projects.create", "projects", "create"),
    ("projects.read", "projects", "read"),
    ("projects.update", "projects", "update"),
    ("users.create", "users", "create"),
    ("users.read", "users", "read"),
    ("users.update", "users", "update"),
    ("wbs.create", "wbs", "create"),
    ("wbs.read", "wbs", "read"),
    ("wbs.update", "wbs", "update"),
    ("wbs.approve", "wbs", "approve"),
    ("estimation.create", "estimation", "create"),
    ("estimation.read", "estimation", "read"),
    ("estimation.update", "estimation", "update"),
    ("estimation.approve", "estimation", "approve"),
    ("inventory.read", "inventory", "read"),
    ("inventory.issue", "inventory", "issue"),
    ("requisition.create", "requisition", "create"),
    ("requisition.read", "requisition", "read"),
    ("requisition.update", "requisition", "update"),
    ("requisition.approve", "requisition", "approve"),
    ("procurement.create", "procurement", "create"),
    ("finance.create", "finance", "create"),
    ("masterdata.create", "masterdata", "create"),
    ("audit.read", "audit", "read"),
]

WORKFLOWS = [
    ("wbs_approval", "WBS Approval", "wbs", [
        ("estimator", "Estimator Submit", False),
        ("head_estimator", "Head Estimator Review", False),
        ("project_manager", "Project Manager Approval", True),
    ]),
    ("estimation_approval", "Estimation Approval", "estimation", [
        ("estimator", "Estimator Submit", False),
        ("head_estimator", "Head Estimator Review", False),
        ("project_manager", "Project Manager Approval", True),
    ]),
    ("material_requisition_approval", "Material Requisition Approval", "requisition", [
        ("project_engineer", "Engineer Submit", False),
        ("head_estimator", "Head Estimator Review", False),
        ("project_manager", "Project Manager Approval", True),
    ]),
]


class Command(BaseCommand):
    help = "Seed roles, permissions, workflows, and optional admin user"

    def add_arguments(self, parser):
        parser.add_argument(
            "--admin-email",
            default="admin@construction-erp.local",
        )
        parser.add_argument(
            "--admin-password",
            default="Admin123!",
        )

    def handle(self, *args, **options):
        for code, name in ROLES:
            Role.objects.get_or_create(code=code, defaults={"name": name})

        for code, module, action in PERMISSIONS:
            Permission.objects.get_or_create(
                code=code, defaults={"module": module, "action": action}
            )

        pm_role = Role.objects.get(code="project_manager")
        for perm in Permission.objects.all():
            RolePermission.objects.get_or_create(role=pm_role, permission=perm)

        for wf_code, wf_name, module, steps in WORKFLOWS:
            wf, _ = WorkflowDefinition.objects.get_or_create(
                code=wf_code,
                defaults={"name": wf_name, "module": module},
            )
            if wf.steps.exists():
                continue
            for i, (role_code, step_name, is_final) in enumerate(steps, start=1):
                role = Role.objects.get(code=role_code)
                WorkflowStep.objects.create(
                    workflow_definition=wf,
                    step_order=i,
                    role=role,
                    step_name=step_name,
                    is_final=is_final,
                )

        email = options["admin_email"]
        password = options["admin_password"]
        if not User.objects.filter(email=email).exists():
            User.objects.create_superuser(
                email=email,
                password=password,
                full_name="System Administrator",
            )
            self.stdout.write(self.style.SUCCESS(f"Admin user created: {email}"))
        else:
            self.stdout.write(f"Admin user already exists: {email}")

        self.stdout.write(self.style.SUCCESS("Seed completed."))
