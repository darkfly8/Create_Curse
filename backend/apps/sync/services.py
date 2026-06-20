from django.apps import apps
from django.db import transaction
from django.utils import timezone

from apps.projects.models import UserProjectRole
from common.choices import ConflictResolution, SyncStatus
from common.exceptions import BusinessRuleViolation, ProjectAccessDenied

from .models import SyncConflict, SyncQueue


ENTITY_MODEL_MAP = {
    "material_requisition": ("requisitions", "MaterialRequisition"),
    "execution_record": ("execution", "ExecutionRecord"),
    "material_issue": ("inventory", "MaterialIssue"),
    "material_return": ("inventory", "MaterialReturn"),
}


def _has_project_access(user, project_id):
    if getattr(user, "is_system_admin", False):
        return True
    return UserProjectRole.objects.filter(
        user=user, project_id=project_id, is_active=True
    ).exists()


def _model_for_entity(entity_type):
    model_path = ENTITY_MODEL_MAP.get(entity_type)
    if not model_path:
        return None
    return apps.get_model(*model_path)


def _serialize_server_object(obj):
    if obj is None:
        return None
    data = {}
    for field in obj._meta.fields:
        value = getattr(obj, field.name)
        if hasattr(value, "isoformat"):
            value = value.isoformat()
        elif value is not None and not isinstance(value, (str, int, float, bool)):
            value = str(value)
        data[field.name] = value
    return data


def _find_server_object(entity_type, entity_id, project_id):
    model = _model_for_entity(entity_type)
    if not model or not entity_id:
        return None
    qs = model.objects.filter(id=entity_id)
    if any(field.name == "project" for field in model._meta.fields):
        qs = qs.filter(project_id=project_id)
    return qs.first()


def _has_stale_version(server_obj, base_updated_at):
    if not server_obj or not base_updated_at or not hasattr(server_obj, "updated_at"):
        return False
    server_updated_at = server_obj.updated_at
    return abs((server_updated_at - base_updated_at).total_seconds()) > 1


def _apply_material_requisition_create(project_id, payload, user):
    from apps.requisitions.serializers import MaterialRequisitionCreateSerializer
    from apps.requisitions.services import create_material_requisition

    serializer = MaterialRequisitionCreateSerializer(data=payload)
    serializer.is_valid(raise_exception=True)
    return create_material_requisition(project_id, serializer.validated_data, user)


def _apply_material_requisition_update(server_obj, payload):
    from common.choices import RecordStatus

    if server_obj.status not in (RecordStatus.DRAFT, RecordStatus.REVISED):
        raise BusinessRuleViolation("Only draft or revised requisitions can be updated offline.")
    allowed_fields = {"priority", "required_date", "remarks"}
    update_fields = []
    for field in allowed_fields:
        if field in payload:
            setattr(server_obj, field, payload[field])
            update_fields.append(field)
    if update_fields:
        update_fields.append("updated_at")
        server_obj.save(update_fields=update_fields)
    return server_obj


def _apply_execution_record_create(project_id, payload, user):
    from apps.execution.serializers import ExecutionRecordCreateSerializer
    from apps.execution.services import create_execution_record

    serializer = ExecutionRecordCreateSerializer(data=payload)
    serializer.is_valid(raise_exception=True)
    return create_execution_record(project_id, serializer.validated_data, user)


def apply_transaction(queue):
    payload = queue.payload.get("data", {})
    if queue.operation == "create" and queue.entity_type == "material_requisition":
        return _apply_material_requisition_create(queue.project_id, payload, queue.user)
    if queue.operation == "update" and queue.entity_type == "material_requisition":
        server_obj = _find_server_object(queue.entity_type, queue.entity_id, queue.project_id)
        if not server_obj:
            raise BusinessRuleViolation("Server record was not found.")
        return _apply_material_requisition_update(server_obj, payload)
    if queue.operation == "create" and queue.entity_type == "execution_record":
        return _apply_execution_record_create(queue.project_id, payload, queue.user)
    raise BusinessRuleViolation(
        f"Offline operation is not supported for {queue.entity_type}:{queue.operation}."
    )


@transaction.atomic
def push_transactions(user, transactions):
    results = []
    accepted = conflicts = failed = 0
    for tx in transactions:
        if not _has_project_access(user, tx["project_id"]):
            failed += 1
            results.append(
                {
                    "client_tx_uuid": str(tx["client_tx_uuid"]),
                    "status": SyncStatus.FAILED,
                    "error": "Project access denied.",
                }
            )
            continue

        existing = SyncQueue.objects.filter(
            client_tx_uuid=tx["client_tx_uuid"]
        ).first()
        if existing:
            results.append(
                {
                    "client_tx_uuid": str(existing.client_tx_uuid),
                    "status": existing.status,
                    "duplicate": True,
                }
            )
            if existing.status == SyncStatus.CONFLICT:
                conflicts += 1
            elif existing.status == SyncStatus.FAILED:
                failed += 1
            else:
                accepted += 1
            continue

        server_obj = _find_server_object(
            tx["entity_type"], tx.get("entity_id"), tx["project_id"]
        )
        status = SyncStatus.SYNCED
        error_message = ""
        if tx["operation"] in ("update", "delete") and not server_obj:
            status = SyncStatus.FAILED
            error_message = "Server record was not found."
        elif _has_stale_version(server_obj, tx.get("base_updated_at")):
            status = SyncStatus.CONFLICT

        queue = SyncQueue.objects.create(
            client_tx_uuid=tx["client_tx_uuid"],
            user=user,
            project_id=tx["project_id"],
            entity_type=tx["entity_type"],
            entity_id=tx.get("entity_id"),
            operation=tx["operation"],
            payload={
                "data": tx.get("payload", {}),
                "base_updated_at": tx.get("base_updated_at").isoformat()
                if tx.get("base_updated_at")
                else None,
            },
            status=status,
            error_message=error_message,
            synced_at=None,
        )
        if status == SyncStatus.CONFLICT:
            SyncConflict.objects.create(
                sync_queue=queue,
                entity_type=tx["entity_type"],
                entity_id=tx["entity_id"],
                server_version=_serialize_server_object(server_obj),
                client_version=tx.get("payload", {}),
            )
            conflicts += 1
        elif status == SyncStatus.FAILED:
            failed += 1
        else:
            try:
                applied_obj = apply_transaction(queue)
                queue.entity_id = getattr(applied_obj, "id", queue.entity_id)
                queue.status = SyncStatus.SYNCED
                queue.synced_at = timezone.now()
                queue.save(update_fields=["entity_id", "status", "synced_at"])
                accepted += 1
            except Exception as exc:
                queue.status = SyncStatus.FAILED
                queue.error_message = str(exc)
                queue.save(update_fields=["status", "error_message"])
                failed += 1
        results.append(
            {
                "client_tx_uuid": str(queue.client_tx_uuid),
                "status": queue.status,
                "created": True,
                "entity_id": str(queue.entity_id) if queue.entity_id else None,
                "error": queue.error_message,
            }
        )
    return {
        "accepted": accepted,
        "conflicts": conflicts,
        "failed": failed,
        "results": results,
    }


def resolve_conflict(conflict, user, resolution, merged_version=None):
    queue = conflict.sync_queue
    if not _has_project_access(user, queue.project_id):
        raise ProjectAccessDenied()
    if conflict.resolution != ConflictResolution.PENDING:
        raise BusinessRuleViolation("Conflict has already been resolved.")
    conflict.resolution = resolution
    if merged_version:
        conflict.client_version = merged_version
    conflict.resolved_by = user
    conflict.resolved_at = timezone.now()
    conflict.save(update_fields=["resolution", "client_version", "resolved_by", "resolved_at"])
    queue.status = SyncStatus.SYNCED
    queue.synced_at = timezone.now()
    queue.error_message = ""
    queue.save(update_fields=["status", "synced_at", "error_message"])
    return conflict
