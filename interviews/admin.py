from django.contrib import admin

from .models import Certificate, InterviewAnswer, InterviewQuestion, InterviewSession


class InterviewQuestionInline(admin.TabularInline):
    model = InterviewQuestion
    extra = 0
    show_change_link = True


@admin.register(InterviewSession)
class InterviewSessionAdmin(admin.ModelAdmin):
    list_display = ("user", "job_role", "interview_type", "difficulty", "status", "overall_score", "started_at")
    list_filter = ("status", "job_role", "interview_type", "difficulty")
    search_fields = ("user__username", "user__email")
    inlines = [InterviewQuestionInline]
    list_per_page = 25


@admin.register(InterviewQuestion)
class InterviewQuestionAdmin(admin.ModelAdmin):
    list_display = ("short_text", "session", "order")
    search_fields = ("question_text",)

    @admin.display(description="Question")
    def short_text(self, obj):
        return obj.question_text[:80]


@admin.register(InterviewAnswer)
class InterviewAnswerAdmin(admin.ModelAdmin):
    list_display = ("interview_question", "score", "submitted_at")
    search_fields = ("answer_text",)


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ("candidate_name", "job_role", "overall_score", "issued_at", "verification_id")
    search_fields = ("candidate_name", "verification_id")
    list_filter = ("job_role", "interview_type")
