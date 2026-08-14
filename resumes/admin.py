from django.contrib import admin

from .models import Resume, ResumeAnalysis


class ResumeAnalysisInline(admin.StackedInline):
    model = ResumeAnalysis
    can_delete = False
    readonly_fields = ("analyzed_at",)


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ("original_filename", "user", "file_type", "uploaded_at")
    list_filter = ("file_type", "uploaded_at")
    search_fields = ("original_filename", "user__username", "user__email")
    inlines = [ResumeAnalysisInline]
    list_per_page = 25


@admin.register(ResumeAnalysis)
class ResumeAnalysisAdmin(admin.ModelAdmin):
    list_display = ("resume", "score", "ats_score", "keyword_score", "analyzed_at")
    list_filter = ("analyzed_at",)
    search_fields = ("resume__original_filename", "resume__user__username")
