from django.contrib import admin

from .models import Project, UserProjectRole


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "status", "client_name", "created_at")
    list_filter = ("status",)
    search_fields = ("code", "name")


@admin.register(UserProjectRole)
class UserProjectRoleAdmin(admin.ModelAdmin):
    list_display = ("user", "project", "role", "is_active")
    list_filter = ("is_active",)
