from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Subtask, Task, TaskHistory, User
from .query_params import (
    QueryParamError,
    bool_param,
    date_param,
    int_param,
    ordering_param,
    text_param,
)
from .services import (
    add_subtask,
    change_task_status,
    create_task,
    get_statistics,
    set_subtask_status,
    update_task,
)


class BaseCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="student",
            password="secret123",
            nickname="Студент",
        )
        cls.category = Category.objects.create(name="Учёба")
        cls.future_deadline = (timezone.now() + timedelta(days=3)).strftime(
            "%Y-%m-%dT%H:%M"
        )

    def create_demo_task(self, title="Подготовить отчёт", **extra):
        data = {
            "title": title,
            "description": "Описание задачи",
            "category_id": self.category.pk,
            "priority": Task.Priority.MEDIUM,
            "deadline": self.future_deadline,
        }
        data.update(extra)
        return create_task(self.user, data)


class ModelAndServiceTests(BaseCase):
    def test_task_created_with_history_and_defaults(self):
        task = self.create_demo_task()
        self.assertEqual(task.status, Task.Status.NEW)
        self.assertEqual(task.user, self.user)
        self.assertTrue(
            TaskHistory.objects.filter(
                task=task,
                change_type=TaskHistory.ChangeType.CREATED,
            ).exists()
        )

    def test_overdue_and_progress_properties(self):
        task = self.create_demo_task()
        self.assertFalse(task.is_overdue)
        add_subtask(task, "Первый шаг")
        add_subtask(task, "Второй шаг")
        first = task.subtasks.order_by("id").first()
        set_subtask_status(first, Subtask.Status.DONE)
        self.assertEqual(task.progress, 50)
        Task.objects.filter(pk=task.pk).update(
            deadline=timezone.now() - timedelta(days=1)
        )
        task.refresh_from_db()
        self.assertTrue(task.is_overdue)

    def test_subtask_completion_controls_status_flow(self):
        task = self.create_demo_task()
        subtask = add_subtask(task, "Закончить часть")
        change_task_status(task, Task.Status.IN_PROGRESS)
        with self.assertRaises(ValidationError):
            change_task_status(task, Task.Status.DONE)
        set_subtask_status(subtask, Subtask.Status.DONE)
        task.refresh_from_db()
        self.assertEqual(task.status, Task.Status.DONE)
        self.assertIsNotNone(task.completed_at)
        change_task_status(task, Task.Status.IN_PROGRESS)
        task.refresh_from_db()
        self.assertIsNone(task.completed_at)

    def test_update_task_records_field_history(self):
        task = self.create_demo_task()
        update_task(task, {"title": "Новое название", "priority": Task.Priority.HIGH})
        task.refresh_from_db()
        self.assertEqual(task.title, "Новое название")
        history = TaskHistory.objects.filter(
            task=task, change_type=TaskHistory.ChangeType.UPDATED
        )
        self.assertEqual(set(history.values_list("field_name", flat=True)), {
            "title",
            "priority",
        })

    def test_statistics(self):
        self.create_demo_task("Задача 1")
        done = self.create_demo_task("Задача 2")
        change_task_status(done, Task.Status.DONE)
        stats = get_statistics(self.user)
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["done"], 1)
        self.assertEqual(stats["active"], 1)
        self.assertEqual(stats["completion_rate"], 50.0)


class QueryParamTests(TestCase):
    def test_int_and_bool_params(self):
        self.assertEqual(int_param({"page": "3"}, "page", min_value=1), 3)
        self.assertTrue(bool_param({"overdue": "TRUE"}, "overdue"))
        self.assertFalse(bool_param({"overdue": "0"}, "overdue"))
        with self.assertRaises(QueryParamError):
            int_param({"page": "abc"}, "page")
        with self.assertRaises(QueryParamError):
            int_param({"page": "0"}, "page", min_value=1)
        with self.assertRaises(QueryParamError):
            bool_param({"overdue": "maybe"}, "overdue")

    def test_date_text_and_ordering_params(self):
        self.assertEqual(str(date_param({"date_from": "2026-12-01"}, "date_from")),
                         "2026-12-01")
        with self.assertRaises(QueryParamError):
            date_param({"date_from": "01.12.2026"}, "date_from")
        self.assertIsNone(text_param({"search": "   "}, "search"))
        with self.assertRaises(QueryParamError):
            text_param({"search": "x" * 101}, "search", max_length=100)
        allowed = {"created_at", "-created_at", "title"}
        self.assertEqual(
            ordering_param({"ordering": "title,-created_at"}, "ordering", allowed, "-created_at"),
            ["title", "-created_at"],
        )
        with self.assertRaises(QueryParamError):
            ordering_param({"ordering": "password"}, "ordering", allowed, "-created_at")


class PageTests(BaseCase):
    def test_login_register_and_required_auth(self):
        login_page = self.client.get(reverse("login"))
        self.assertEqual(login_page.status_code, 200)
        self.assertTemplateUsed(login_page, "tasks/login.html")

        response = self.client.post(
            reverse("register"),
            {
                "username": "new_user",
                "nickname": "Новый пользователь",
                "password": "password123",
                "password2": "password123",
            },
        )
        self.assertRedirects(response, reverse("task_list"))
        self.assertTrue(User.objects.filter(username="new_user").exists())

        self.client.logout()
        protected = self.client.get(reverse("task_list"))
        self.assertEqual(protected.status_code, 302)
        self.assertIn(reverse("login"), protected["Location"])

    def test_task_list_filters_and_ordering(self):
        done_task = self.create_demo_task("Готовая задача")
        change_task_status(done_task, Task.Status.DONE)
        self.create_demo_task("Текущая задача")
        self.client.force_login(self.user)

        response = self.client.get(reverse("task_list") + "?status=done&ordering=title")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["tasks"]), [done_task])
        self.assertEqual(response.context["filters"]["status"], "done")
        self.assertEqual(response.context["summary"]["total"], 2)

        search = self.client.get(reverse("task_list") + "?search=Готовая")
        self.assertEqual(list(search.context["tasks"]), [done_task])

        error_page = self.client.get(reverse("task_list") + "?ordering=password")
        self.assertEqual(error_page.status_code, 200)
        self.assertIn("сортировки", error_page.context["error"])

    def test_task_detail_context(self):
        task = self.create_demo_task()
        add_subtask(task, "Шаг")
        self.client.force_login(self.user)
        response = self.client.get(reverse("task_detail", args=[task.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/task_detail.html")
        self.assertEqual(response.context["task"], task)
        self.assertEqual(response.context["subtask_total"], 1)
        self.assertEqual(response.context["subtask_done"], 0)
        self.assertEqual(response.context["progress"], 0)
        self.assertIn(
            "in_progress",
            [item["value"] for item in response.context["status_options"]],
        )

    def test_foreign_task_returns_404(self):
        other = User.objects.create_user(username="other", password="password123")
        other_task = Task.objects.create(user=other, title="Чужая задача")
        self.client.force_login(self.user)
        response = self.client.get(reverse("task_detail", args=[other_task.pk]))
        self.assertEqual(response.status_code, 404)

    def test_task_create_form(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("task_create"),
            {
                "title": "Задача из формы",
                "description": "Создана через HTML-форму",
                "category": self.category.pk,
                "priority": Task.Priority.HIGH,
                "deadline": self.future_deadline,
            },
        )
        task = Task.objects.get(title="Задача из формы")
        self.assertRedirects(response, reverse("task_detail", args=[task.pk]))
        self.assertEqual(task.priority, Task.Priority.HIGH)

    def test_statistics_page(self):
        self.create_demo_task()
        self.client.force_login(self.user)
        response = self.client.get(reverse("statistics"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/statistics.html")
        self.assertEqual(response.context["stats"]["total"], 1)


class ApiTests(BaseCase):
    def test_api_requires_auth_and_crud(self):
        self.assertEqual(self.client.get("/api/tasks/").status_code, 401)
        self.client.force_login(self.user)
        response = self.client.post(
            "/api/tasks/",
            data='{"title": "API задача", "deadline": "%s"}' % self.future_deadline,
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        task_id = response.json()["id"]

        detail = self.client.patch(
            f"/api/tasks/{task_id}/",
            data='{"status": "in_progress"}',
            content_type="application/json",
        )
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["status"], "in_progress")

        listed = self.client.get("/api/tasks/?status=in_progress&ordering=title")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()["count"], 1)
        self.assertEqual(self.client.delete(f"/api/tasks/{task_id}/").status_code, 204)

    def test_api_rejects_invalid_query_params(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/api/tasks/?page=0").status_code, 400)
        self.assertEqual(
            self.client.get("/api/tasks/?deadline_from=2026-12-20&deadline_to=2026-12-10").status_code,
            400,
        )
