from datetime import datetime, timedelta, timezone as dt_timezone

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q
from django.db.models.functions import TruncDay, TruncMonth, TruncWeek
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .models import Category, Subtask, Task

ALLOWED_TRANSITIONS = {
    Task.Status.NEW: {
        Task.Status.IN_PROGRESS,
        Task.Status.DONE,
        Task.Status.CANCELLED,
    },
    Task.Status.IN_PROGRESS: {Task.Status.DONE, Task.Status.CANCELLED},
    Task.Status.DONE: {Task.Status.IN_PROGRESS},
    Task.Status.CANCELLED: {Task.Status.NEW},
}


def transition_allowed(current, target):
    return target in ALLOWED_TRANSITIONS.get(current, set())


def _validate_title(value):
    title = (value or "").strip()
    if not title or len(title) > 200:
        raise ValidationError("Наименование должно быть от 1 до 200 символов")
    return title


def _validate_deadline(value, *, require_future):
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, str):
        parsed = parse_datetime(value.strip())
        if parsed is None:
            raise ValidationError(
                "Некорректный формат дедлайна: ожидается YYYY-MM-DDTHH:MM"
            )
    elif isinstance(value, datetime):
        parsed = value
    else:
        raise ValidationError("Некорректный формат дедлайна")
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, dt_timezone.utc)
    else:
        parsed = parsed.astimezone(dt_timezone.utc)
    if require_future and parsed <= timezone.now():
        raise ValidationError("Дедлайн должен быть в будущем")
    return parsed


def _validate_category_id(value):
    if value is None or value == "":
        return None
    try:
        category_id = int(value)
    except (TypeError, ValueError):
        raise ValidationError("Категория не найдена")
    if not Category.objects.filter(pk=category_id).exists():
        raise ValidationError("Категория не найдена")
    return category_id


@transaction.atomic
def create_task(user, data):
    title = _validate_title(data.get("title"))
    priority = data.get("priority") or Task.Priority.MEDIUM
    if priority not in Task.Priority.values:
        raise ValidationError("Недопустимое значение приоритета")
    category_id = _validate_category_id(data.get("category"))
    deadline = _validate_deadline(data.get("deadline"), require_future=True)
    description = data.get("description") or ""
    if not isinstance(description, str):
        raise ValidationError("Описание должно быть строкой")
    return Task.objects.create(
        user=user,
        title=title,
        description=description,
        category_id=category_id,
        priority=priority,
        deadline=deadline,
    )


@transaction.atomic
def update_task(task, data):
    touched = False
    if "title" in data:
        task.title = _validate_title(data.get("title"))
        touched = True
    if "description" in data:
        description = data.get("description") or ""
        if not isinstance(description, str):
            raise ValidationError("Описание должно быть строкой")
        task.description = description
        touched = True
    if "priority" in data:
        priority = data.get("priority")
        if priority not in Task.Priority.values:
            raise ValidationError("Недопустимое значение приоритета")
        task.priority = priority
        touched = True
    if "category" in data:
        task.category_id = _validate_category_id(data.get("category"))
        touched = True
    if "deadline" in data:
        task.deadline = _validate_deadline(data.get("deadline"), require_future=False)
        touched = True
    if touched:
        task.save()
    return task


@transaction.atomic
def change_task_status(task, new_status):
    if new_status not in Task.Status.values:
        raise ValidationError("Недопустимый статус задачи")
    if new_status == task.status:
        return task
    if new_status not in ALLOWED_TRANSITIONS.get(task.status, set()):
        raise ValidationError("Недопустимый переход статуса")
    if new_status == Task.Status.DONE:
        if task.subtasks.exclude(status=Subtask.Status.DONE).exists():
            raise ValidationError("Не все подзадачи выполнены")
        task.completed_at = timezone.now()
    elif task.status == Task.Status.DONE:
        task.completed_at = None
    task.status = new_status
    task.save()
    return task


@transaction.atomic
def delete_task(task):
    task.delete()


@transaction.atomic
def add_subtask(task, title, due_date=None):
    title = _validate_title(title)
    if task.status == Task.Status.CANCELLED:
        raise ValidationError("Нельзя изменять подзадачи отменённой задачи")
    due_date = _validate_deadline(due_date, require_future=False)
    if due_date and task.deadline and due_date > task.deadline:
        raise ValidationError(
            "Срок подзадачи не может быть позже дедлайна задачи"
        )
    subtask = Subtask.objects.create(task=task, title=title, due_date=due_date)
    _sync_task_by_subtasks(task)
    return subtask


@transaction.atomic
def set_subtask_status(subtask, new_status):
    if new_status not in Subtask.Status.values:
        raise ValidationError("Недопустимый статус подзадачи")
    task = subtask.task
    if task.status == Task.Status.CANCELLED:
        raise ValidationError("Нельзя изменять подзадачи отменённой задачи")
    subtask.status = new_status
    subtask.save(update_fields=["status"])
    _sync_task_by_subtasks(task)
    return subtask


@transaction.atomic
def delete_subtask(subtask):
    task = subtask.task
    if task.status == Task.Status.CANCELLED:
        raise ValidationError("Нельзя изменять подзадачи отменённой задачи")
    subtask.delete()
    _sync_task_by_subtasks(task)


def _sync_task_by_subtasks(task):
    all_done = not task.subtasks.exclude(status=Subtask.Status.DONE).exists()
    if all_done and task.status in (Task.Status.NEW, Task.Status.IN_PROGRESS):
        task.status = Task.Status.DONE
        task.completed_at = timezone.now()
        task.save(update_fields=["status", "completed_at"])
    elif not all_done and task.status == Task.Status.DONE:
        task.status = Task.Status.IN_PROGRESS
        task.completed_at = None
        task.save(update_fields=["status", "completed_at"])


def get_statistics(user, date_from=None, date_to=None, group_by=None):
    queryset = Task.objects.filter(user=user)
    if date_from:
        queryset = queryset.filter(created_at__date__gte=date_from)
    if date_to:
        queryset = queryset.filter(created_at__date__lte=date_to)
    overdue_q = Q(
        deadline__isnull=False,
        deadline__lt=timezone.now(),
        status__in=[Task.Status.NEW, Task.Status.IN_PROGRESS],
    )
    result = queryset.aggregate(
        total=Count("id"),
        done=Count("id", filter=Q(status=Task.Status.DONE)),
        cancelled=Count("id", filter=Q(status=Task.Status.CANCELLED)),
        active=Count(
            "id", filter=Q(status__in=[Task.Status.NEW, Task.Status.IN_PROGRESS])
        ),
        overdue=Count("id", filter=overdue_q),
    )
    total = result["total"]
    result["completion_rate"] = (
        round(result["done"] * 100 / total, 2) if total else 0.0
    )
    result["by_status"] = {
        row["status"]: row["n"]
        for row in queryset.values("status").annotate(n=Count("id"))
    }
    result["by_priority"] = {
        row["priority"]: row["n"]
        for row in queryset.values("priority").annotate(n=Count("id"))
    }
    result["by_category"] = [
        {"category": row["category__name"] or "Без категории", "count": row["n"]}
        for row in queryset.values("category__name")
        .annotate(n=Count("id"))
        .order_by("-n")
    ]
    if group_by:
        truncators = {
            "day": TruncDay,
            "week": TruncWeek,
            "month": TruncMonth,
        }
        if group_by not in truncators:
            raise ValidationError("Недопустимая группировка")
        trunc = truncators[group_by]
        dynamics = (
            queryset.annotate(period=trunc("created_at"))
            .values("period")
            .annotate(
                total=Count("id"),
                done=Count("id", filter=Q(status=Task.Status.DONE)),
            )
            .order_by("period")
        )
        result["dynamics"] = [
            {
                "period": row["period"].date().isoformat(),
                "total": row["total"],
                "done": row["done"],
            }
            for row in dynamics
        ]
    return result


def get_reminders(user, days=7):
    now = timezone.now()
    return (
        Task.objects.filter(
            user=user,
            status__in=[Task.Status.NEW, Task.Status.IN_PROGRESS],
            deadline__isnull=False,
            deadline__gte=now,
            deadline__lte=now + timedelta(days=days),
        )
        .select_related("category")
        .order_by("deadline")
    )
