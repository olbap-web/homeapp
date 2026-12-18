from django.contrib import admin

from .models import (
    Feature,
    FeatureComment,
    Project,
    ProjectCharge,
    Sprint,
    SprintTask,
    Task,
    TaskComment,
)


class SprintTaskInline(admin.TabularInline):
    model = SprintTask
    extra = 0
    autocomplete_fields = ("task",)
    ordering = ("order", "created_at")


class TaskCommentInline(admin.TabularInline):
    model = TaskComment
    extra = 0
    readonly_fields = ("created_at",)
    fields = ("author", "is_iteration", "comment", "created_at")


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "owner",
        "project_manager",
        "family_group",
        "client_name",
        "status",
        "deadline",
        "created_at",
    )
    list_filter = ("status", "family_group", "owner", "created_at")
    search_fields = (
        "title",
        "client_name",
        "owner__username",
        "owner__email",
        "project_manager__username",
        "project_manager__first_name",
    )
    ordering = ("-created_at",)


@admin.register(Feature)
class FeatureAdmin(admin.ModelAdmin):
    list_display = ("title", "project", "priority", "is_completed")
    list_filter = ("is_completed", "priority", "project__title")
    search_fields = ("title", "description", "project__title")


@admin.register(FeatureComment)
class FeatureCommentAdmin(admin.ModelAdmin):
    list_display = ("feature", "created_at")
    list_filter = ("created_at", "feature__project__title")
    search_fields = ("comment", "feature__title")


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "feature",
        "assignee",
        "priority",
        "is_completed",
        "is_incomplete",
        "estimated_hours",
        "created_at",
    )
    list_filter = (
        "is_completed",
        "is_incomplete",
        "priority",
        "feature__project",
        "assignee",
    )
    search_fields = (
        "title",
        "description",
        "feature__title",
        "feature__project__title",
        "assignee__username",
        "assignee__first_name",
    )
    inlines = (TaskCommentInline,)
    ordering = ("is_completed", "is_incomplete", "priority", "-created_at")


@admin.register(TaskComment)
class TaskCommentAdmin(admin.ModelAdmin):
    list_display = ("task", "author", "is_iteration", "created_at")
    list_filter = ("is_iteration", "created_at", "task__feature__project")
    search_fields = ("comment", "task__title", "author__username", "author__first_name")
    ordering = ("-created_at",)


@admin.register(Sprint)
class SprintAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "project",
        "is_active",
        "start_date",
        "end_date",
        "created_at",
    )
    list_filter = ("is_active", "project", "start_date", "end_date")
    search_fields = ("name", "goal", "project__title")
    inlines = (SprintTaskInline,)
    ordering = ("-is_active", "-created_at")


@admin.register(SprintTask)
class SprintTaskAdmin(admin.ModelAdmin):
    list_display = ("sprint", "task", "order", "created_at")
    list_filter = ("sprint__project", "sprint", "task__is_completed", "task__is_incomplete")
    search_fields = ("sprint__name", "task__title", "sprint__project__title")
    ordering = ("sprint", "order", "created_at")


@admin.register(ProjectCharge)
class ProjectChargeAdmin(admin.ModelAdmin):
    list_display = ("concept", "project", "amount", "due_date", "charge_type", "is_paid")
    list_filter = ("is_paid", "charge_type", "is_recurrent", "due_date")
    search_fields = ("concept", "project__title")
    ordering = ("due_date",)
