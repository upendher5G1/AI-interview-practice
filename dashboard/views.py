from pathlib import Path

from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg
from django.views.generic import TemplateView
from django.http import HttpResponse
from django.views.decorators.csrf import ensure_csrf_cookie

from coding.models import CodingSubmission
from interviews.models import InterviewSession
from jobs.models import JobMatch
from resumes.models import Resume, ResumeAnalysis

from .models import Recommendation


class DashboardHomeView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user

        latest_resume = Resume.objects.filter(user=user).select_related("analysis").first()
        latest_analysis = getattr(latest_resume, "analysis", None)

        completed_sessions = InterviewSession.objects.filter(
            user=user, status=InterviewSession.Status.COMPLETED
        )
        interview_readiness = completed_sessions.aggregate(avg=Avg("overall_score"))["avg"]

        questions_practiced = sum(
            s.question_count for s in InterviewSession.objects.filter(user=user)
        )
        mock_interviews_completed = completed_sessions.count()

        coding_submissions = CodingSubmission.objects.filter(user=user)
        coding_passed = coding_submissions.filter(passed=True).count()

        latest_job_match = JobMatch.objects.filter(resume__user=user).first()

        # Weak areas: categories where the average interview answer score is lowest.
        weak_areas = self._compute_weak_areas(user)

        recommendations = list(
            Recommendation.objects.filter(user=user).values_list("text", flat=True)[:5]
        )
        if not recommendations and latest_analysis:
            recommendations = latest_analysis.recommendations[:5]

        recent_activity = self._recent_activity(user)

        ctx.update({
            "resume_score": latest_analysis.score if latest_analysis else None,
            "ats_score": latest_analysis.ats_score if latest_analysis else None,
            "interview_readiness": round(interview_readiness, 1) if interview_readiness else None,
            "questions_practiced": questions_practiced,
            "mock_interviews_completed": mock_interviews_completed,
            "coding_submissions_count": coding_submissions.count(),
            "coding_passed_count": coding_passed,
            "latest_job_match": latest_job_match,
            "weak_areas": weak_areas,
            "recommendations": recommendations,
            "recent_activity": recent_activity,
        })
        return ctx

    def _compute_weak_areas(self, user):
        from interviews.models import InterviewAnswer

        answers = InterviewAnswer.objects.filter(
            interview_question__session__user=user
        ).select_related("interview_question__session")

        by_type = {}
        for answer in answers:
            itype = answer.interview_question.session.get_interview_type_display()
            by_type.setdefault(itype, []).append(answer.score or 0)

        averaged = {k: sum(v) / len(v) for k, v in by_type.items() if v}
        weak = sorted(averaged.items(), key=lambda kv: kv[1])[:3]
        return [f"{name} ({round(score, 1)}/10)" for name, score in weak]

    def _recent_activity(self, user):
        activity = []

        for resume in Resume.objects.filter(user=user)[:3]:
            activity.append((resume.uploaded_at, f"Uploaded resume: {resume.original_filename}"))

        for session in InterviewSession.objects.filter(user=user)[:3]:
            activity.append((session.started_at, f"Started {session.get_interview_type_display()} interview"))

        for submission in CodingSubmission.objects.filter(user=user)[:3]:
            status = "passed" if submission.passed else "attempted"
            activity.append((submission.submitted_at, f"{status.title()} coding problem: {submission.problem.title}"))

        activity.sort(key=lambda item: item[0], reverse=True)
        return [text for _, text in activity[:5]]


@ensure_csrf_cookie
def frontend_app(request):
    """Serve the compiled React app when present; keep the legacy dashboard as a dev fallback."""
    index_file = Path(settings.BASE_DIR) / "static" / "frontend" / "index.html"
    if not index_file.exists():
        return DashboardHomeView.as_view()(request)
    return HttpResponse(index_file.read_text(encoding="utf-8"), content_type="text/html; charset=utf-8")
