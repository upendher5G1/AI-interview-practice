from django.contrib import admin

from .models import (
    Certificate, InterviewAnswer, InterviewProgram, InterviewQuestion,
    InterviewRoundAttempt, InterviewSession,
)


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


class InterviewRoundAttemptInline(admin.TabularInline):
    model = InterviewRoundAttempt
    extra = 0
    readonly_fields = ("attempt_number", "status", "score", "started_at", "completed_at")


@admin.register(InterviewProgram)
class InterviewProgramAdmin(admin.ModelAdmin):
    list_display = ("user", "job_category", "status", "passing_score", "created_at")
    list_filter = ("job_category", "status", "difficulty")
    search_fields = ("user__username", "user__email")
    readonly_fields = ("created_at", "completed_at")
    inlines = [InterviewRoundAttemptInline]


@admin.register(InterviewRoundAttempt)
class InterviewRoundAttemptAdmin(admin.ModelAdmin):
    list_display = ("program", "round_number", "round_type", "attempt_number", "status", "score")
    list_filter = ("round_type", "status")
    search_fields = ("program__user__username",)

from .models import RoundAnswer, RoundQuestion


class RoundAnswerInline(admin.StackedInline):
    model = RoundAnswer
    extra = 0
    readonly_fields = ("score", "communication_score", "technical_score", "confidence_score", "structure_score", "used_ai", "submitted_at")


@admin.register(RoundQuestion)
class RoundQuestionAdmin(admin.ModelAdmin):
    list_display = ("attempt", "order", "competency")
    search_fields = ("text",)
    inlines = [RoundAnswerInline]


@admin.register(RoundAnswer)
class RoundAnswerAdmin(admin.ModelAdmin):
    list_display = ("question", "score", "used_ai", "submitted_at")
    list_filter = ("used_ai",)
    search_fields = ("answer_text",)
