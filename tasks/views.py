import json
from datetime import date
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError
from django.core.paginator import EmptyPage, Paginator
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .forms import RegisterForm, SubtaskForm, TaskForm
from .models import Category, Subtask, Task, TaskHistory, User
from .query_params import (
    QueryParamError,
    bool_param,
    choice_param,
    date_param,
    int_param,
    ordering_param,
    text_param,
)
from .services import (
    ALLOWED_TRANSITIONS,
    add_subtask,
    change_task_status,
    create_task,
    delete_subtask,
    delete_task,
    get_reminders,
    get_statistics,
    set_subtask_status,
    update_task,
)

TASK_SORT_FIELDS = ("created_at", "deadline", "title", "status")
TASK_ORDERING = tuple(
    f"{prefix}{field}" for field in TASK_SORT_FIELDS for prefix in ("", "-")
)
SUBTASK_ORDERING = tuple(
    f"{prefix}{field}"
    for field in ("id", "due_date", "title")
    for prefix in ("", "-")
)
HISTORY_ORDERING = ("changed_at", "-changed_at")
CATEGORY_ORDERING = ("name", "-name")

FIELD_LABELS = {
    "title": "Наименование",
    "description": "Описание",
    "priority": "Приоритет",
    "deadline": "Дедлайн",
    "category_id": "Категория",
    "status": "Статус",
}

MONTHS_RU = [
    "янв",
    "фев",
    "мар",
    "апр",
    "май",
    "июн",
    "июл",
    "авг",
    "сен",
    "окт",
    "ноя",
    "дек",
]


class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def _error_field_response(errors):
    return JsonResponse(
        {"error": " ".join(errors.messages)},
        status=400,
    )


def _validation_message(exc):
    if isinstance(exc, ValidationError):
        return " ".join(str(message) for message in exc.messages)
    return str(exc)


class ApiLoginRequiredMixin:
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse(
                {"error": "Требуется авторизация"},
                status=401,
            )
        try:
            return super().dispatch(request, *args, **kwargs)
        except ValidationError as exc:
            return _error_field_response(exc)
        except QueryParamError as exc:
            return JsonResponse({"error": str(exc)}, status=400)
        except ApiError as exc:
            return JsonResponse({"error": str(exc)}, status=exc.status)

    def http_method_not_allowed(self, request, *args, **kwargs):
        return JsonResponse({"error": "Метод не поддерживается"}, status=405)


def parse_json_body(request):
    if not request.body:
        return {}
    try:
        data = json.loads(request.body.decode(request.encoding or "utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise ApiError("Некорректный JSON в теле запроса")
    if not isinstance(data, dict):
        raise ApiError("Ожидается JSON-объект")
    return data


def serialize_user(user):
    return {
        "id": user.pk,
        "username": user.username,
        "nickname": user.nickname,
        "email": user.email,
        "date_joined": user.date_joined.isoformat(),
    }


def serialize_task(task):
    category_name = task.category.name if task.category_id else None
    return {
        "id": task.pk,
        "title": task.title,
        "description": task.description,
        "category_id": task.category_id,
        "category_name": category_name,
        "priority": task.priority,
        "priority_display": task.get_priority_display(),
        "status": task.status,
        "status_display": task.get_status_display(),
        "created_at": task.created_at.isoformat(),
        "deadline": task.deadline.isoformat() if task.deadline else None,
        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
        "is_overdue": task.is_overdue,
        "progress": task.progress,
    }


def serialize_subtask(subtask):
    return {
        "id": subtask.pk,
        "task_id": subtask.task_id,
        "title": subtask.title,
        "status": subtask.status,
        "status_display": subtask.get_status_display(),
        "due_date": subtask.due_date.isoformat() if subtask.due_date else None,
    }


def serialize_history(entry):
    return {
        "id": entry.pk,
        "task_id": entry.task_id,
        "task_title": entry.task.title,
        "change_type": entry.change_type,
        "change_type_display": entry.get_change_type_display(),
        "field_name": entry.field_name,
        "old_value": entry.old_value,
        "new_value": entry.new_value,
        "changed_at": entry.changed_at.isoformat(),
    }


def serialize_category(category):
    return {
        "id": category.pk,
        "name": category.name,
        "description": category.description,
    }


def parse_task_filters(params):
    filters = {
        "status": choice_param(params, "status", set(Task.Status.values)),
        "priority": choice_param(params, "priority", set(Task.Priority.values)),
        "category": int_param(params, "category", min_value=1),
        "search": text_param(params, "search", max_length=100),
        "deadline_from": date_param(params, "deadline_from"),
        "deadline_to": date_param(params, "deadline_to"),
        "created_from": date_param(params, "created_from"),
        "created_to": date_param(params, "created_to"),
        "overdue": bool_param(params, "overdue"),
    }
    for start_name, end_name in (
        ("deadline_from", "deadline_to"),
        ("created_from", "created_to"),
    ):
        start = filters[start_name]
        end = filters[end_name]
        if start and end and start > end:
            raise QueryParamError(
                f"{start_name} не может быть позже {end_name}"
            )
    return filters


def apply_task_filters(queryset, filters):
    if filters.get("status"):
        queryset = queryset.filter(status=filters["status"])
    if filters.get("priority"):
        queryset = queryset.filter(priority=filters["priority"])
    if filters.get("category"):
        queryset = queryset.filter(category_id=filters["category"])
    if filters.get("search"):
        search = filters["search"]
        queryset = queryset.filter(
            Q(title__icontains=search) | Q(description__icontains=search)
        )
    if filters.get("deadline_from"):
        queryset = queryset.filter(
            deadline__date__gte=filters["deadline_from"]
        )
    if filters.get("deadline_to"):
        queryset = queryset.filter(deadline__date__lte=filters["deadline_to"])
    if filters.get("created_from"):
        queryset = queryset.filter(created_at__date__gte=filters["created_from"])
    if filters.get("created_to"):
        queryset = queryset.filter(created_at__date__lte=filters["created_to"])
    overdue = filters.get("overdue")
    if overdue is not None:
        overdue_q = Q(
            deadline__isnull=False,
            deadline__lt=timezone.now(),
            status__in=[Task.Status.NEW, Task.Status.IN_PROGRESS],
        )
        if overdue:
            queryset = queryset.filter(overdue_q)
        else:
            queryset = queryset.exclude(overdue_q)
    return queryset


def _pagination_params(params):
    return (
        int_param(params, "page", default=1, min_value=1),
        int_param(params, "page_size", default=20, min_value=1, max_value=100),
    )


def _paginated_response(queryset, page_number, page_size, serializer):
    paginator = Paginator(queryset, page_size)
    try:
        page = paginator.page(page_number)
    except EmptyPage:
        raise QueryParamError("Страница вне допустимого диапазона")
    return {
        "count": paginator.count,
        "page": page.number,
        "page_size": page_size,
        "pages": paginator.num_pages,
        "next": page.has_next(),
        "previous": page.has_previous(),
        "results": [serializer(item) for item in page.object_list],
    }


def _get_owned_task(request, pk):
    try:
        return Task.objects.select_related("category").get(
            pk=pk, user=request.user
        )
    except Task.DoesNotExist:
        raise ApiError("Задача не найдена", status=404)


def _get_owned_subtask(request, pk):
    try:
        return Subtask.objects.select_related("task").get(
            pk=pk, task__user=request.user
        )
    except Subtask.DoesNotExist:
        raise ApiError("Подзадача не найдена", status=404)


class TaskListCreateView(ApiLoginRequiredMixin, View):
    def get(self, request):
        filters = parse_task_filters(request.GET)
        ordering = ordering_param(
            request.GET, "ordering", TASK_ORDERING, default="-created_at"
        )
        page_number, page_size = _pagination_params(request.GET)
        queryset = (
            Task.objects.filter(user=request.user)
            .select_related("category")
        )
        queryset = apply_task_filters(queryset, filters).order_by(*ordering)
        return JsonResponse(
            _paginated_response(queryset, page_number, page_size, serialize_task)
        )

    def post(self, request):
        data = parse_json_body(request)
        task = create_task(request.user, data)
        return JsonResponse(serialize_task(task), status=201)


TaskListView = TaskListCreateView


class TaskDetailView(ApiLoginRequiredMixin, View):
    def get(self, request, pk):
        task = _get_owned_task(request, pk)
        return JsonResponse(serialize_task(task))

    def patch(self, request, pk):
        task = _get_owned_task(request, pk)
        data = parse_json_body(request)
        with transaction.atomic():
            edited_fields = {
                key
                for key in ("title", "description", "priority", "category", "deadline")
                if key in data
            }
            if edited_fields:
                update_task(task, {key: data[key] for key in edited_fields})
            if "status" in data:
                change_task_status(task, data["status"])
        task = _get_owned_task(request, pk)
        return JsonResponse(serialize_task(task))

    def delete(self, request, pk):
        task = _get_owned_task(request, pk)
        delete_task(task)
        return HttpResponse(status=204)


class TaskSubtasksView(ApiLoginRequiredMixin, View):
    def get(self, request, pk):
        task = _get_owned_task(request, pk)
        status = choice_param(
            request.GET, "status", set(Subtask.Status.values)
        )
        ordering = ordering_param(
            request.GET, "ordering", SUBTASK_ORDERING, default="id"
        )
        queryset = task.subtasks.all()
        if status:
            queryset = queryset.filter(status=status)
        queryset = queryset.order_by(*ordering)
        return JsonResponse({
            "task_id": task.pk,
            "count": queryset.count(),
            "results": [serialize_subtask(item) for item in queryset],
        })

    def post(self, request, pk):
        task = _get_owned_task(request, pk)
        data = parse_json_body(request)
        subtask = add_subtask(task, data.get("title"), data.get("due_date"))
        return JsonResponse(serialize_subtask(subtask), status=201)


class SubtaskDetailView(ApiLoginRequiredMixin, View):
    def patch(self, request, pk):
        subtask = _get_owned_subtask(request, pk)
        data = parse_json_body(request)
        if "status" not in data:
            raise ApiError("Поле status обязательно")
        set_subtask_status(subtask, data["status"])
        subtask.refresh_from_db()
        return JsonResponse(serialize_subtask(subtask))

    def delete(self, request, pk):
        subtask = _get_owned_subtask(request, pk)
        delete_subtask(subtask)
        return HttpResponse(status=204)


class CategoryListCreateView(ApiLoginRequiredMixin, View):
    def get(self, request):
        search = text_param(request.GET, "search", max_length=100)
        ordering = ordering_param(
            request.GET, "ordering", CATEGORY_ORDERING, default="name"
        )
        queryset = Category.objects.all()
        if search:
            queryset = queryset.filter(name__icontains=search)
        queryset = queryset.order_by(*ordering)
        return JsonResponse({
            "count": queryset.count(),
            "results": [serialize_category(item) for item in queryset],
        })

    def post(self, request):
        data = parse_json_body(request)
        name = (data.get("name") or "").strip()
        if not name or len(name) > 100:
            raise ValidationError("Название категории должно быть от 1 до 100 символов")
        if Category.objects.filter(name=name).exists():
            raise ValidationError("Категория с таким названием уже существует")
        description = data.get("description") or ""
        if not isinstance(description, str):
            raise ValidationError("Описание должно быть строкой")
        category = Category.objects.create(name=name, description=description)
        return JsonResponse(serialize_category(category), status=201)


class TaskHistoryView(ApiLoginRequiredMixin, View):
    def get(self, request):
        task_id = int_param(request.GET, "task", min_value=1)
        change_type = choice_param(
            request.GET, "change_type", set(TaskHistory.ChangeType.values)
        )
        date_from = date_param(request.GET, "date_from")
        date_to = date_param(request.GET, "date_to")
        if date_from and date_to and date_from > date_to:
            raise QueryParamError("date_from не может быть позже date_to")
        ordering = ordering_param(
            request.GET, "ordering", HISTORY_ORDERING, default="-changed_at"
        )
        page_number, page_size = _pagination_params(request.GET)
        queryset = TaskHistory.objects.filter(
            task__user=request.user
        ).select_related("task")
        if task_id:
            queryset = queryset.filter(task_id=task_id)
        if change_type:
            queryset = queryset.filter(change_type=change_type)
        if date_from:
            queryset = queryset.filter(changed_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(changed_at__date__lte=date_to)
        queryset = queryset.order_by(*ordering)
        return JsonResponse(
            _paginated_response(queryset, page_number, page_size, serialize_history)
        )


class StatisticsView(ApiLoginRequiredMixin, View):
    def get(self, request):
        date_from = date_param(request.GET, "date_from")
        date_to = date_param(request.GET, "date_to")
        if date_from and date_to and date_from > date_to:
            raise QueryParamError("date_from не может быть позже date_to")
        group_by = choice_param(
            request.GET, "group_by", {"day", "week", "month"}
        )
        result = get_statistics(
            request.user,
            date_from=date_from,
            date_to=date_to,
            group_by=group_by,
        )
        return JsonResponse(result)


class RemindersView(ApiLoginRequiredMixin, View):
    def get(self, request):
        days = int_param(request.GET, "days", default=7, min_value=1, max_value=30)
        queryset = get_reminders(request.user, days=days)
        results = [serialize_task(task) for task in queryset]
        return JsonResponse({
            "days": days,
            "count": len(results),
            "results": results,
        })


def _api_error_message(exc):
    return JsonResponse({"error": _validation_message(exc)}, status=400)


@require_GET
@ensure_csrf_cookie
def api_csrf(request):
    from django.middleware.csrf import get_token

    return JsonResponse({"csrf_token": get_token(request)})


@require_POST
def api_register(request):
    try:
        data = parse_json_body(request)
    except ApiError as exc:
        return JsonResponse({"error": str(exc)}, status=exc.status)
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    nickname = (data.get("nickname") or "").strip()
    if not username or len(username) > 150:
        return JsonResponse(
            {"error": "Логин должен быть от 1 до 150 символов"}, status=400
        )
    try:
        UnicodeUsernameValidator()(username)
    except ValidationError as exc:
        return _api_error_message(exc)
    if len(nickname) > 100:
        return JsonResponse(
            {"error": "Никнейм не должен быть длиннее 100 символов"}, status=400
        )
    if not isinstance(password, str) or len(password) < 6:
        return JsonResponse(
            {"error": "Пароль должен быть не короче 6 символов"}, status=400
        )
    password2 = data.get("password2")
    if password2 is not None and password2 != password:
        return JsonResponse({"error": "Пароли не совпадают"}, status=400)
    if User.objects.filter(username__iexact=username).exists():
        return JsonResponse(
            {"error": "Пользователь с таким логином уже существует"}, status=400
        )
    user = User.objects.create_user(
        username=username, password=password, nickname=nickname
    )
    login(request, user)
    return JsonResponse({"user": serialize_user(user)}, status=201)


@require_POST
def api_login(request):
    try:
        data = parse_json_body(request)
    except ApiError as exc:
        return JsonResponse({"error": str(exc)}, status=exc.status)
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    user = authenticate(request, username=username, password=password)
    if user is None:
        return JsonResponse({"error": "Неверный логин или пароль"}, status=401)
    login(request, user)
    return JsonResponse({"user": serialize_user(user)})


@require_POST
def api_logout(request):
    logout(request)
    return JsonResponse({"detail": "Выход выполнен"})


@login_required
def home(request):
    return redirect("task_list")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("task_list")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = User.objects.create_user(
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password"],
            nickname=form.cleaned_data.get("nickname") or "",
        )
        login(request, user)
        messages.success(request, "Аккаунт создан. Добро пожаловать!")
        return redirect("task_list")
    return render(request, "tasks/register.html", {"form": form})


def _ordering_options():
    return [
        ("-created_at", "Сначала новые"),
        ("created_at", "Сначала старые"),
        ("deadline", "Дедлайн: ближайшие"),
        ("-deadline", "Дедлайн: поздние"),
        ("title", "Название: А–Я"),
        ("-title", "Название: Я–А"),
        ("status", "Статус: по порядку"),
        ("-status", "Статус: обратный порядок"),
    ]


def _task_form_payload(form):
    category = form.cleaned_data.get("category")
    return {
        "title": form.cleaned_data.get("title"),
        "description": form.cleaned_data.get("description") or "",
        "category": category.pk if category else None,
        "priority": form.cleaned_data.get("priority"),
        "deadline": form.cleaned_data.get("deadline"),
    }


@login_required
def task_list_page(request):
    error = None
    filters = {}
    ordering = ["-created_at"]
    page_number = 1
    page_size = 20
    try:
        filters = parse_task_filters(request.GET)
        ordering = ordering_param(
            request.GET, "ordering", TASK_ORDERING, default="-created_at"
        )
        page_number, page_size = _pagination_params(request.GET)
    except QueryParamError as exc:
        error = str(exc)
    queryset = (
        Task.objects.filter(user=request.user)
        .select_related("category")
    )
    queryset = apply_task_filters(queryset, filters).order_by(*ordering)
    paginator = Paginator(queryset, page_size)
    try:
        page = paginator.page(page_number)
    except EmptyPage:
        if not error:
            error = "Страница вне допустимого диапазона"
        page = paginator.page(1)
    params = request.GET.copy()
    params.pop("page", None)
    context = {
        "page": page,
        "tasks": page.object_list,
        "paginator": paginator,
        "filters": filters,
        "current_ordering": ",".join(ordering),
        "ordering_options": _ordering_options(),
        "categories": Category.objects.order_by("name"),
        "summary": get_statistics(request.user),
        "query_without_page": params.urlencode(),
        "error": error,
    }
    return render(request, "tasks/task_list.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def task_create_view(request):
    form = TaskForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            task = create_task(request.user, _task_form_payload(form))
        except ValidationError as exc:
            form.add_error(None, _validation_message(exc))
        else:
            messages.success(request, "Задача создана")
            return redirect("task_detail", pk=task.pk)
    context = {
        "form": form,
        "mode": "create",
        "page_title": "Новая задача",
        "eyebrow": "Планирование",
        "submit_label": "Создать задачу",
        "cancel_url": reverse("task_list"),
    }
    return render(request, "tasks/task_form.html", context)


def _humanize_history_value(field, value):
    if value in (None, ""):
        return "—"
    if field == "status":
        return dict(Task.Status.choices).get(value, value)
    if field == "priority":
        return dict(Task.Priority.choices).get(value, value)
    if field == "deadline":
        parsed = parse_datetime(value)
        if parsed:
            return timezone.localtime(parsed).strftime("%d.%m.%Y %H:%M")
    return value


@login_required
def task_detail_page(request, pk):
    task = get_object_or_404(
        Task.objects.select_related("category").prefetch_related("subtasks", "history"),
        pk=pk,
        user=request.user,
    )
    subtasks = list(task.subtasks.all())
    done_count = sum(
        1 for subtask in subtasks if subtask.status == Subtask.Status.DONE
    )
    progress = (
        round(done_count * 100 / len(subtasks))
        if subtasks
        else (100 if task.status == Task.Status.DONE else 0)
    )
    history_items = []
    for entry in task.history.all():
        history_items.append({
            "id": entry.pk,
            "change_type": entry.change_type,
            "change_label": entry.get_change_type_display(),
            "field_name": entry.field_name,
            "field_label": FIELD_LABELS.get(
                entry.field_name, entry.field_name
            ),
            "old_value": _humanize_history_value(
                entry.field_name, entry.old_value
            ),
            "new_value": _humanize_history_value(
                entry.field_name, entry.new_value
            ),
            "changed_at": entry.changed_at,
        })
    status_labels = dict(Task.Status.choices)
    status_options = [
        {"value": value, "label": status_labels.get(value, value)}
        for value in ALLOWED_TRANSITIONS.get(task.status, set())
    ]
    context = {
        "task": task,
        "subtasks": subtasks,
        "subtask_form": SubtaskForm(),
        "subtask_total": len(subtasks),
        "subtask_done": done_count,
        "progress": progress,
        "history_items": history_items,
        "status_options": status_options,
    }
    return render(request, "tasks/task_detail.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def task_edit_view(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    form = TaskForm(request.POST or None, instance=task)
    if request.method == "POST" and form.is_valid():
        try:
            update_task(task, _task_form_payload(form))
        except ValidationError as exc:
            form.add_error(None, _validation_message(exc))
        else:
            messages.success(request, "Изменения сохранены")
            return redirect("task_detail", pk=task.pk)
    context = {
        "form": form,
        "task": task,
        "mode": "edit",
        "page_title": "Редактирование задачи",
        "eyebrow": f"Задача #{task.pk}",
        "submit_label": "Сохранить изменения",
        "cancel_url": reverse("task_detail", args=[task.pk]),
    }
    return render(request, "tasks/task_form.html", context)


@login_required
@require_POST
def task_delete_view(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    delete_task(task)
    messages.success(request, "Задача удалена")
    return redirect("task_list")


@login_required
@require_POST
def task_status_change_view(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    new_status = request.POST.get("status")
    try:
        change_task_status(task, new_status)
    except ValidationError as exc:
        messages.error(request, _validation_message(exc))
    else:
        messages.success(request, "Статус задачи обновлён")
    return redirect("task_detail", pk=task.pk)


@login_required
@require_POST
def subtask_add_view(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    form = SubtaskForm(request.POST)
    if form.is_valid():
        try:
            add_subtask(
                task,
                form.cleaned_data["title"],
                form.cleaned_data.get("due_date"),
            )
        except ValidationError as exc:
            messages.error(request, _validation_message(exc))
        else:
            messages.success(request, "Подзадача добавлена")
    else:
        errors = [
            message
            for field_errors in form.errors.values()
            for message in field_errors
        ]
        messages.error(request, " ".join(errors))
    return redirect("task_detail", pk=task.pk)


def _owned_subtask(request, pk):
    return get_object_or_404(
        Subtask.objects.select_related("task"),
        pk=pk,
        task__user=request.user,
    )


@login_required
@require_POST
def subtask_toggle_view(request, pk):
    subtask = _owned_subtask(request, pk)
    new_status = (
        Subtask.Status.PENDING
        if subtask.status == Subtask.Status.DONE
        else Subtask.Status.DONE
    )
    try:
        set_subtask_status(subtask, new_status)
    except ValidationError as exc:
        messages.error(request, _validation_message(exc))
    return redirect("task_detail", pk=subtask.task_id)


@login_required
@require_POST
def subtask_delete_view(request, pk):
    subtask = _owned_subtask(request, pk)
    task_id = subtask.task_id
    try:
        delete_subtask(subtask)
    except ValidationError as exc:
        messages.error(request, _validation_message(exc))
    else:
        messages.success(request, "Подзадача удалена")
    return redirect("task_detail", pk=task_id)


STATUS_META = [
    ("new", "Новые", "#3B82F6"),
    ("in_progress", "В работе", "#F59E0B"),
    ("done", "Выполнены", "#10B981"),
    ("cancelled", "Отменены", "#94A3B8"),
]
PRIORITY_META = [
    ("high", "Высокий", "#EF4444"),
    ("medium", "Средний", "#F59E0B"),
    ("low", "Низкий", "#38BDF8"),
]


def _percent(value, total):
    return round(value * 100 / total, 1) if total else 0


def _period_label(period, group_by):
    value = date.fromisoformat(period)
    if group_by == "month":
        return f"{MONTHS_RU[value.month - 1]} {value.year}"
    if group_by == "week":
        return f"нед. {value.strftime('%d.%m')}"
    return value.strftime("%d.%m")


@login_required
def statistics_page(request):
    error = None
    date_from = date_to = None
    group_by = "month"
    try:
        date_from = date_param(request.GET, "date_from")
        date_to = date_param(request.GET, "date_to")
        if date_from and date_to and date_from > date_to:
            raise QueryParamError("date_from не может быть позже date_to")
        group_by = choice_param(
            request.GET, "group_by", {"day", "week", "month"}, default="month"
        )
        stats = get_statistics(
            request.user,
            date_from=date_from,
            date_to=date_to,
            group_by=group_by,
        )
    except QueryParamError as exc:
        error = str(exc)
        date_from = date_to = None
        group_by = "month"
        stats = get_statistics(request.user, group_by="month")
    total = stats["total"]
    status_rows = [
        {
            "label": label,
            "count": stats["by_status"].get(code, 0),
            "pct": _percent(stats["by_status"].get(code, 0), total),
            "color": color,
        }
        for code, label, color in STATUS_META
    ]
    priority_rows = [
        {
            "label": label,
            "count": stats["by_priority"].get(code, 0),
            "pct": _percent(stats["by_priority"].get(code, 0), total),
            "color": color,
        }
        for code, label, color in PRIORITY_META
    ]
    category_rows = [
        {
            "category": row["category"],
            "count": row["count"],
            "pct": _percent(row["count"], total),
        }
        for row in stats["by_category"]
    ]
    dynamics_rows = []
    if stats.get("dynamics"):
        max_total = max(row["total"] for row in stats["dynamics"]) or 1
        for row in stats["dynamics"]:
            dynamics_rows.append({
                "label": _period_label(row["period"], group_by),
                "period": row["period"],
                "total": row["total"],
                "done": row["done"],
                "total_height": max(
                    6, round(row["total"] * 100 / max_total)
                ) if row["total"] else 0,
                "done_height": max(
                    6, round(row["done"] * 100 / max_total)
                ) if row["done"] else 0,
            })
    context = {
        "stats": stats,
        "status_rows": status_rows,
        "priority_rows": priority_rows,
        "category_rows": category_rows,
        "dynamics_rows": dynamics_rows,
        "date_from_value": date_from.isoformat() if date_from else "",
        "date_to_value": date_to.isoformat() if date_to else "",
        "group_by": group_by,
        "error": error,
    }
    return render(request, "tasks/statistics.html", context)
