from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    nickname = models.CharField("никнейм", max_length=100, blank=True)

    class Meta:
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    def __str__(self):
        return self.nickname or self.username


class Category(models.Model):
    name = models.CharField("название", max_length=100, unique=True)
    description = models.TextField("описание", blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "категория"
        verbose_name_plural = "категории"

    def __str__(self):
        return self.name


class Task(models.Model):
    class Priority(models.TextChoices):
        LOW = "low", "Низкий"
        MEDIUM = "medium", "Средний"
        HIGH = "high", "Высокий"

    class Status(models.TextChoices):
        NEW = "new", "Новая"
        IN_PROGRESS = "in_progress", "В работе"
        DONE = "done", "Выполнена"
        CANCELLED = "cancelled", "Отменена"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tasks",
        verbose_name="владелец",
    )
    title = models.CharField("наименование", max_length=200)
    description = models.TextField("описание", blank=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tasks",
        verbose_name="категория",
    )
    priority = models.CharField(
        "приоритет",
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    status = models.CharField(
        "статус",
        max_length=15,
        choices=Status.choices,
        default=Status.NEW,
    )
    created_at = models.DateTimeField("дата создания", auto_now_add=True)
    deadline = models.DateTimeField("дедлайн", null=True, blank=True)
    completed_at = models.DateTimeField("дата завершения", null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["user", "deadline"]),
            models.Index(fields=["priority"]),
        ]
        verbose_name = "задача"
        verbose_name_plural = "задачи"

    def __str__(self):
        return self.title

    @property
    def is_overdue(self):
        return bool(
            self.deadline
            and self.deadline < timezone.now()
            and self.status in (self.Status.NEW, self.Status.IN_PROGRESS)
        )

    @property
    def progress(self):
        total = self.subtasks.count()
        if total == 0:
            return 100 if self.status == self.Status.DONE else 0
        done = self.subtasks.filter(status=Subtask.Status.DONE).count()
        return round(done * 100 / total)


class Subtask(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Ожидает"
        DONE = "done", "Выполнена"

    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name="subtasks",
        verbose_name="задача",
    )
    title = models.CharField("наименование", max_length=200)
    status = models.CharField(
        "статус",
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    due_date = models.DateTimeField("срок", null=True, blank=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "подзадача"
        verbose_name_plural = "подзадачи"

    def __str__(self):
        return self.title


class TaskHistory(models.Model):
    class ChangeType(models.TextChoices):
        CREATED = "created", "Создана"
        UPDATED = "updated", "Изменена"
        STATUS_CHANGED = "status_changed", "Смена статуса"

    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name="history",
        verbose_name="задача",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="task_history",
        verbose_name="пользователь",
    )
    change_type = models.CharField(
        "тип изменения",
        max_length=20,
        choices=ChangeType.choices,
    )
    field_name = models.CharField("поле", max_length=50, blank=True)
    old_value = models.TextField("прежнее значение", blank=True)
    new_value = models.TextField("новое значение", blank=True)
    changed_at = models.DateTimeField("дата изменения", auto_now_add=True)

    class Meta:
        ordering = ["-changed_at"]
        verbose_name = "запись истории"
        verbose_name_plural = "история изменений"

    def __str__(self):
        return f"{self.task} — {self.get_change_type_display()}"
