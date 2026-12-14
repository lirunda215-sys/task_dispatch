from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import LoginForm

urlpatterns = [
    path("", views.home, name="home"),
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="tasks/login.html",
            authentication_form=LoginForm,
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("register/", views.register_view, name="register"),
    path(
        "logout/",
        auth_views.LogoutView.as_view(next_page="login"),
        name="logout",
    ),
    path("tasks/", views.task_list_page, name="task_list"),
    path("tasks/create/", views.task_create_view, name="task_create"),
    path("tasks/statistics/", views.statistics_page, name="statistics"),
    path("tasks/<int:pk>/", views.task_detail_page, name="task_detail"),
    path("tasks/<int:pk>/edit/", views.task_edit_view, name="task_edit"),
    path("tasks/<int:pk>/status/", views.task_status_change_view, name="task_status_change"),
    path("tasks/<int:pk>/delete/", views.task_delete_view, name="task_delete"),
    path(
        "tasks/<int:pk>/subtasks/add/",
        views.subtask_add_view,
        name="subtask_add",
    ),
    path(
        "subtasks/<int:pk>/toggle/",
        views.subtask_toggle_view,
        name="subtask_toggle",
    ),
    path(
        "subtasks/<int:pk>/delete/",
        views.subtask_delete_view,
        name="subtask_delete",
    ),
    path("api/csrf/", views.api_csrf, name="api_csrf"),
    path("api/register/", views.api_register, name="api_register"),
    path("api/login/", views.api_login, name="api_login"),
    path("api/logout/", views.api_logout, name="api_logout"),
    path(
        "api/tasks/",
        views.TaskListCreateView.as_view(),
        name="api_tasks",
    ),
    path(
        "api/tasks/<int:pk>/",
        views.TaskDetailView.as_view(),
        name="api_task_detail",
    ),
    path(
        "api/tasks/<int:pk>/subtasks/",
        views.TaskSubtasksView.as_view(),
        name="api_task_subtasks",
    ),
    path(
        "api/subtasks/<int:pk>/",
        views.SubtaskDetailView.as_view(),
        name="api_subtask_detail",
    ),
    path(
        "api/categories/",
        views.CategoryListCreateView.as_view(),
        name="api_categories",
    ),
    path("api/history/", views.TaskHistoryView.as_view(), name="api_history"),
    path("api/statistics/", views.StatisticsView.as_view(), name="api_statistics"),
    path("api/reminders/", views.RemindersView.as_view(), name="api_reminders"),
]
