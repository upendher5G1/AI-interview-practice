from django.contrib import admin

from .models import Project, ProjectQuestion


class ProjectQuestionInline(admin.TabularInline):
    model = ProjectQuestion
    extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "created_at")
    search_fields = ("name", "user__username", "technologies")
    inlines = [ProjectQuestionInline]


@admin.register(ProjectQuestion)
class ProjectQuestionAdmin(admin.ModelAdmin):
    list_display = ("short_text", "project")
    search_fields = ("text",)

    @admin.display(description="Question")
    def short_text(self, obj):
        return obj.text[:80]
