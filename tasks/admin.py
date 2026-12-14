from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Category, Subtask, Task, TaskHistory, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Профиль", {"fields": ("nickname",)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Профиль", {"fields": ("nickname",)}),
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    search_fields = ("name",)


class SubtaskInline(admin.TabularInline):
    model = Subtask
    extra = 0


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "user",
        "category",
        "priority",
        "status",
        "deadline",
        "created_at",
    )
    list_filter = ("status", "priority", "category")
    search_fields = ("title", "description")
    inlines = [SubtaskInline]


@admin.register(Subtask)
class SubtaskAdmin(admin.ModelAdmin):
    list_display = ("title", "task", "status", "due_date")
    list_filter = ("status",)


@admin.register(TaskHistory)
class TaskHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "task",
        "user",
        "change_type",
        "field_name",
        "changed_at",
    )
    list_filter = ("change_type", "field_name")
    readonly_fields = (
        "task",
        "user",
        "change_type",
        "field_name",
        "old_value",
        "new_value",
        "changed_at",
    )
