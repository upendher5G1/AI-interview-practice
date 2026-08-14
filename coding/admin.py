from django.contrib import admin

from .models import CodingProblem, CodingSubmission


@admin.register(CodingProblem)
class CodingProblemAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "difficulty", "is_active")
    list_filter = ("category", "difficulty", "is_active")
    search_fields = ("title", "statement")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(CodingSubmission)
class CodingSubmissionAdmin(admin.ModelAdmin):
    list_display = ("user", "problem", "passed", "submitted_at")
    list_filter = ("passed", "submitted_at")
    search_fields = ("user__username", "problem__title")
