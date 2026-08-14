from django.contrib import admin

from .models import JobDescription, JobMatch


@admin.register(JobDescription)
class JobDescriptionAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "created_at")
    search_fields = ("title", "raw_text", "user__username")
    list_filter = ("created_at",)


@admin.register(JobMatch)
class JobMatchAdmin(admin.ModelAdmin):
    list_display = ("resume", "job_description", "match_percentage", "matched_at")
    list_filter = ("matched_at",)
    search_fields = ("resume__original_filename", "job_description__title")
