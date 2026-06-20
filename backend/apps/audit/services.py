from decimal import Decimal
from uuid import UUID

from django.db import OperationalError, ProgrammingError
from django.forms.models import model_to_dict

from .context import get_audit_context
from .models import AuditLog


SKIPPED_MODELS = {
    "audit.auditlog",
    "contenttypes.contenttype",
    "admin.logentry",
    "sessions.session",
    "token_blacklist.outstandingtoken",
    "token_blacklist.blacklistedtoken",
    "migrations.migration",
}


def serialize_value(value):
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, Decimal):
        return str(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def serialize_instance(instance):
    data = model_to_dict(instance)
    for key, value in list(data.items()):
        if isinstance(value, list):
            data[key] = [serialize_value(item) for item in value]
        else:
            data[key] = serialize_value(value)
    return data


def entity_type_for(instance_or_model):
    meta = instance_or_model._meta
    return f"{meta.app_label}.{meta.model_name}"


def should_audit_model(model):
    return entity_type_for(model) not in SKIPPED_MODELS


def infer_project(instance):
    if hasattr(instance, "project_id"):
        return getattr(instance, "project", None)
    parent_paths = (
        "material_requisition",
        "manpower_requisition",
        "purchase_request",
        "purchase_order",
        "quotation",
        "grn",
        "bill",
        "payment",
        "material_issue",
        "material_return",
        "execution_record",
        "execution_estimation",
        "estimation",
        "estimation_item",
        "wbs_node",
        "workflow_instance",
    )
    for attr in parent_paths:
        parent = getattr(instance, attr, None)
        if parent is not None:
            project = infer_project(parent)
            if project is not None:
                return project
    return None


def current_audit_user():
    user = get_audit_context()["user"]
    if user is not None and getattr(user, "is_authenticated", False):
        return user
    return None


def create_audit_log(
    *,
    action_type,
    instance,
    previous_value=None,
    new_value=None,
    user=None,
    project=None,
):
    context = get_audit_context()
    actor = user if user is not None else current_audit_user()
    try:
        AuditLog.objects.create(
            project=project if project is not None else infer_project(instance),
            user=actor,
            action_type=action_type,
            entity_type=entity_type_for(instance),
            entity_id=getattr(instance, "id", None),
            previous_value=previous_value,
            new_value=new_value,
            ip_address=context["ip_address"],
            user_agent=context["user_agent"],
        )
    except (OperationalError, ProgrammingError):
        # During initial migrations the signal registry is already active while
        # the audit table may not exist yet. Missing audit at migration time is expected.
        return


def create_action_audit(action_type, instance, user=None, previous_value=None):
    create_audit_log(
        action_type=action_type,
        instance=instance,
        previous_value=previous_value,
        new_value=serialize_instance(instance),
        user=user,
    )


def create_security_audit(
    *,
    action_type,
    user=None,
    ip_address=None,
    user_agent="",
    metadata=None,
):
    AuditLog.objects.create(
        project=None,
        user=user if user is not None and getattr(user, "is_authenticated", True) else None,
        action_type=action_type,
        entity_type="security.auth",
        entity_id=getattr(user, "id", None),
        previous_value=None,
        new_value=metadata or {},
        ip_address=ip_address,
        user_agent=user_agent or "",
    )
