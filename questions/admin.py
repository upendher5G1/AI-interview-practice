from django.contrib import admin

from .models import Category, Question, Topic


class TopicInline(admin.TabularInline):
    model = Topic
    extra = 1
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    inlines = [TopicInline]


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("name", "category")
    list_filter = ("category",)
    search_fields = ("name", "category__name")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = (
        "short_text", "category", "topic", "job_role",
        "interview_type", "difficulty", "is_active",
    )
    list_filter = ("category", "difficulty", "interview_type", "job_role", "is_active")
    search_fields = ("text", "expected_answer")
    list_per_page = 25
    autocomplete_fields = ("topic",)

    @admin.display(description="Question")
    def short_text(self, obj):
        return obj.text[:80]
