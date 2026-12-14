from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Task, TaskHistory

HISTORY_FIELDS = (
    "title",
    "description",
    "priority",
    "deadline",
    "category_id",
    "status",
)


@receiver(pre_save, sender=Task)
def task_pre_save(sender, instance, **kwargs):
    if not instance.pk:
        instance._old_state = None
        return
    try:
        old = sender.objects.get(pk=instance.pk)
    except sender.DoesNotExist:
        instance._old_state = None
        return
    instance._old_state = {
        field: getattr(old, field) for field in HISTORY_FIELDS
    }


@receiver(post_save, sender=Task)
def task_post_save(sender, instance, created, **kwargs):
    if created:
        TaskHistory.objects.create(
            task=instance,
            user=instance.user,
            change_type=TaskHistory.ChangeType.CREATED,
            new_value=instance.title,
        )
        return
    old_state = getattr(instance, "_old_state", None)
    if not old_state:
        return
    for field in HISTORY_FIELDS:
        old_value = old_state.get(field)
        new_value = getattr(instance, field)
        if old_value == new_value:
            continue
        if field == "status":
            change_type = TaskHistory.ChangeType.STATUS_CHANGED
        else:
            change_type = TaskHistory.ChangeType.UPDATED
        TaskHistory.objects.create(
            task=instance,
            user=instance.user,
            change_type=change_type,
            field_name=field,
            old_value="" if old_value is None else str(old_value),
            new_value="" if new_value is None else str(new_value),
        )
