from datetime import datetime

from django.core.management.base import BaseCommand
from django.utils import timezone

from tasks.models import Category, Subtask, Task, TaskHistory, User


def aware(year, month, day, hour=12, minute=0):
    return timezone.make_aware(datetime(year, month, day, hour, minute))


class Command(BaseCommand):
    help = "Создаёт демонстрационного пользователя, категории, задачи и подзадачи"

    def handle(self, *args, **options):
        user, _ = User.objects.get_or_create(
            username="li_zhunda",
            defaults={
                "nickname": "Ли Жуньда",
                "email": "li.zhunda@example.com",
            },
        )
        user.nickname = "Ли Жуньда"
        user.email = "li.zhunda@example.com"
        user.set_password("demo12345")
        user.save()

        Task.objects.filter(user=user).delete()

        categories = {
            "study": Category.objects.get_or_create(
                name="Учёба",
                defaults={"description": "Дисциплины, лабораторные и курсовые работы"},
            )[0],
            "projects": Category.objects.get_or_create(
                name="Проекты",
                defaults={"description": "Учебные и личные проекты, разработка"},
            )[0],
            "work": Category.objects.get_or_create(
                name="Работа",
                defaults={"description": "Командные задачи и рабочие встречи"},
            )[0],
            "personal": Category.objects.get_or_create(
                name="Личное",
                defaults={"description": "Планы, саморазвитие и домашние дела"},
            )[0],
        }

        # Главная демонстрационная задача: с историей, подзадачами и прогрессом.
        main_task = Task.objects.create(
            user=user,
            category=categories["projects"],
            title="Подготовить курсовой проект по Django",
            description="",
            priority=Task.Priority.MEDIUM,
            status=Task.Status.NEW,
            deadline=aware(2026, 12, 20, 18, 0),
        )
        Task.objects.filter(pk=main_task.pk).update(
            created_at=aware(2026, 9, 8, 9, 30)
        )
        TaskHistory.objects.filter(
            task=main_task, change_type=TaskHistory.ChangeType.CREATED
        ).update(changed_at=aware(2026, 9, 8, 9, 30))
        main_task.refresh_from_db()
        main_task.description = (
            "Разработать веб-приложение для диспетчеризации задач: "
            "модели, REST API, HTML-шаблоны и пояснительную записку."
        )
        main_task.priority = Task.Priority.HIGH
        main_task.save(update_fields=["description", "priority"])
        main_task.status = Task.Status.IN_PROGRESS
        main_task.save(update_fields=["status"])

        for title, status, due_date in [
            ("Спроектировать модели приложения", Subtask.Status.DONE, aware(2026, 10, 5, 18, 0)),
            ("Реализовать REST API", Subtask.Status.DONE, aware(2026, 11, 10, 18, 0)),
            ("Добавить HTML-шаблоны и стили", Subtask.Status.PENDING, aware(2026, 12, 12, 18, 0)),
            ("Оформить пояснительную записку", Subtask.Status.PENDING, aware(2026, 12, 19, 18, 0)),
        ]:
            Subtask.objects.create(
                task=main_task,
                title=title,
                status=status,
                due_date=due_date,
            )

        def create_task(
            title,
            description,
            category,
            priority,
            status,
            created_at,
            deadline=None,
            completed_at=None,
            subtasks=(),
            cancelled=False,
        ):
            task = Task.objects.create(
                user=user,
                category=category,
                title=title,
                description=description,
                priority=priority,
                status=Task.Status.NEW,
                deadline=deadline,
            )
            Task.objects.filter(pk=task.pk).update(created_at=created_at)
            TaskHistory.objects.filter(
                task=task, change_type=TaskHistory.ChangeType.CREATED
            ).update(changed_at=created_at)
            task.refresh_from_db()
            if status != Task.Status.NEW:
                task.status = status
                task.completed_at = completed_at
                task.save(update_fields=["status", "completed_at"])
            for sub_title, sub_status, due_date in subtasks:
                Subtask.objects.create(
                    task=task,
                    title=sub_title,
                    status=sub_status,
                    due_date=due_date,
                )
            return task

        create_task(
            "Сдать лабораторную работу №4",
            "Оформить отчёт, приложить код и подготовить ответы на контрольные вопросы.",
            categories["study"],
            Task.Priority.HIGH,
            Task.Status.DONE,
            aware(2026, 12, 1, 10, 0),
            deadline=aware(2026, 12, 8, 18, 0),
            completed_at=aware(2026, 12, 7, 16, 20),
            subtasks=[
                ("Написать программную часть", Subtask.Status.DONE, aware(2026, 12, 5, 18, 0)),
                ("Оформить отчёт", Subtask.Status.DONE, aware(2026, 12, 8, 12, 0)),
            ],
        )

        create_task(
            "Подготовить презентацию к защите",
            "Собрать ключевые слайды по архитектуре проекта, моделям и демонстрации интерфейса.",
            categories["projects"],
            Task.Priority.MEDIUM,
            Task.Status.IN_PROGRESS,
            aware(2026, 12, 10, 11, 0),
            deadline=aware(2026, 12, 18, 15, 0),
            subtasks=[
                ("Структура презентации", Subtask.Status.DONE, aware(2026, 12, 13, 18, 0)),
                ("Подготовить скриншоты интерфейса", Subtask.Status.PENDING, aware(2026, 12, 16, 18, 0)),
                ("Отрепетировать выступление", Subtask.Status.PENDING, aware(2026, 12, 18, 12, 0)),
            ],
        )

        create_task(
            "Обновить портфолио",
            "Добавить описание курсового проекта и ссылку на репозиторий.",
            categories["personal"],
            Task.Priority.LOW,
            Task.Status.NEW,
            aware(2026, 12, 12, 19, 0),
            deadline=aware(2026, 12, 28, 18, 0),
        )

        create_task(
            "Сдать отчёт по практике",
            "Проверить титульный лист, подписи и приложения перед отправкой руководителю.",
            categories["study"],
            Task.Priority.HIGH,
            Task.Status.NEW,
            aware(2026, 12, 5, 9, 0),
            deadline=aware(2026, 12, 10, 18, 0),
            subtasks=[
                ("Проверить оформление", Subtask.Status.PENDING, aware(2026, 12, 9, 18, 0)),
            ],
        )

        create_task(
            "Провести код-ревью проекта",
            "Проверить обработку query-параметров и покрытие основных сценариев тестами.",
            categories["work"],
            Task.Priority.MEDIUM,
            Task.Status.IN_PROGRESS,
            aware(2026, 11, 24, 14, 0),
            deadline=aware(2026, 11, 30, 18, 0),
            subtasks=[
                ("Проверить представления", Subtask.Status.DONE, aware(2026, 11, 27, 18, 0)),
                ("Проверить тесты", Subtask.Status.PENDING, aware(2026, 11, 30, 12, 0)),
            ],
        )

        create_task(
            "Оформить README проекта",
            "Описать установку, запуск и основные эндпоинты приложения.",
            categories["projects"],
            Task.Priority.MEDIUM,
            Task.Status.DONE,
            aware(2026, 11, 15, 10, 0),
            deadline=aware(2026, 11, 22, 18, 0),
            completed_at=aware(2026, 11, 21, 17, 0),
        )

        create_task(
            "Составить план на семестр",
            "Распределить учебные проекты, лабораторные работы и сроки сдачи.",
            categories["study"],
            Task.Priority.LOW,
            Task.Status.DONE,
            aware(2026, 9, 2, 9, 0),
            deadline=aware(2026, 9, 5, 18, 0),
            completed_at=aware(2026, 9, 4, 13, 0),
        )

        create_task(
            "Организовать встречу команды",
            "Согласовать время и подготовить короткий план обсуждения.",
            categories["work"],
            Task.Priority.MEDIUM,
            Task.Status.CANCELLED,
            aware(2026, 10, 10, 12, 0),
            deadline=aware(2026, 10, 15, 18, 0),
        )

        create_task(
            "Изучить Django Channels",
            "Пройти вводный материал и попробовать небольшой пример с WebSocket.",
            categories["personal"],
            Task.Priority.LOW,
            Task.Status.NEW,
            aware(2026, 10, 20, 20, 0),
            deadline=aware(2026, 12, 30, 18, 0),
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Демо-данные созданы: пользователь li_zhunda, пароль demo12345."
            )
        )
