from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .services import (
    create_audit_log,
    serialize_instance,
    should_audit_model,
)


@receiver(pre_save)
def capture_previous_value(sender, instance, **kwargs):
    if not should_audit_model(sender) or not getattr(instance, "pk", None):
        return
    try:
        previous = sender.objects.get(pk=instance.pk)
    except sender.DoesNotExist:
        return
    instance._audit_previous_value = serialize_instance(previous)


@receiver(post_save)
def audit_save(sender, instance, created, **kwargs):
    if not should_audit_model(sender):
        return
    previous_value = getattr(instance, "_audit_previous_value", None)
    create_audit_log(
        action_type="create" if created else "update",
        instance=instance,
        previous_value=previous_value,
        new_value=serialize_instance(instance),
    )


@receiver(post_delete)
def audit_delete(sender, instance, **kwargs):
    if not should_audit_model(sender):
        return
    create_audit_log(
        action_type="delete",
        instance=instance,
        previous_value=serialize_instance(instance),
        new_value=None,
    )
