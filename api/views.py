from django.contrib.auth import logout
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from ai.services.answer_evaluator import evaluate_answer
from ai.services.interview_generator import generate_questions
from ai.services.job_matcher import match_resume_to_job
from ai.services.project_question_generator import generate_project_questions
from ai.services.resume_analyzer import analyze_resume
from coding.models import CodingProblem, CodingSubmission
from coding.sandbox import run_against_test_cases
from interviews.models import InterviewAnswer, InterviewQuestion, InterviewSession
from jobs.models import JobDescription, JobMatch
from projects.models import Project, ProjectQuestion
from questions.models import Question
from resumes.models import Resume, ResumeAnalysis
from resumes.services import extract_text

from .envelope import EnvelopeMixin, envelope, error_envelope
from .serializers_coding import (
    CodingProblemDetailSerializer, CodingProblemListSerializer, CodingSubmissionSerializer,
)
from .serializers_interviews import (
    InterviewSessionSerializer, StartInterviewSerializer, SubmitAnswerSerializer,
)
from .serializers_jobs import JobMatchCreateSerializer, JobMatchSerializer
from .serializers_projects import ProjectSerializer
from .serializers_questions import QuestionSerializer
from .serializers_resumes import ResumeSerializer, ResumeUploadSerializer

QUESTIONS_PER_SESSION = 5


# ---------------------------------------------------------------------------
# Questions (read-only)
# ---------------------------------------------------------------------------
class QuestionViewSet(EnvelopeMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = QuestionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Question.objects.filter(is_active=True).select_related("category", "topic")
        for param, field in (("role", "job_role"), ("difficulty", "difficulty"), ("type", "interview_type")):
            value = self.request.query_params.get(param)
            if value:
                qs = qs.filter(**{field: value})
        return qs


# ---------------------------------------------------------------------------
# Resumes
# ---------------------------------------------------------------------------
class ResumeViewSet(EnvelopeMixin, viewsets.ModelViewSet):
    serializer_class = ResumeSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "delete"]

    def get_queryset(self):
        return Resume.objects.filter(user=self.request.user).select_related("analysis")

    def create(self, request, *args, **kwargs):
        upload_serializer = ResumeUploadSerializer(data=request.data)
        upload_serializer.is_valid(raise_exception=True)
        uploaded_file = upload_serializer.validated_data["file"]

        ext = uploaded_file.name.rsplit(".", 1)[-1].lower()
        resume = Resume.objects.create(
            user=request.user, file=uploaded_file, file_type=ext,
            original_filename=uploaded_file.name,
        )
        resume.file.open("rb")
        try:
            resume.extracted_text = extract_text(resume.file, ext)
        finally:
            resume.file.close()
        resume.save(update_fields=["extracted_text"])

        target_role = getattr(request.user.profile, "target_job_role", "")
        result = analyze_resume(resume.extracted_text, target_role=target_role)
        ResumeAnalysis.objects.update_or_create(
            resume=resume,
            defaults={
                "score": result.score, "ats_score": result.ats_score,
                "keyword_score": result.keyword_score, "strengths": result.strengths,
                "weaknesses": result.weaknesses, "recommendations": result.recommendations,
                "missing_keywords": result.missing_keywords, "detected_skills": result.detected_skills,
                "formatting_issues": result.formatting_issues, "raw_ai_response": result.raw,
            },
        )
        return envelope(ResumeSerializer(resume).data, status_code=status.HTTP_201_CREATED)


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------
class JobMatchViewSet(EnvelopeMixin, viewsets.ModelViewSet):
    serializer_class = JobMatchSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post"]

    def get_queryset(self):
        return JobMatch.objects.filter(resume__user=self.request.user).select_related(
            "resume", "job_description"
        )

    def create(self, request, *args, **kwargs):
        input_serializer = JobMatchCreateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        resume = get_object_or_404(Resume, pk=data["resume_id"], user=request.user)
        job_description = JobDescription.objects.create(
            user=request.user, title=data.get("title", ""), raw_text=data["raw_text"]
        )

        result = match_resume_to_job(resume.extracted_text, job_description.raw_text)
        job_description.parsed_skills = result.important_keywords
        job_description.save(update_fields=["parsed_skills"])

        job_match = JobMatch.objects.create(
            resume=resume, job_description=job_description,
            match_percentage=result.match_percentage, matching_skills=result.matching_skills,
            missing_skills=result.missing_skills, important_keywords=result.important_keywords,
            recommended_skills_to_learn=result.recommended_skills_to_learn,
            resume_improvements=result.resume_improvements, interview_topics=result.interview_topics,
            priority_high=result.priority_high, priority_medium=result.priority_medium,
            priority_low=result.priority_low, raw_ai_response=result.raw,
        )
        return envelope(JobMatchSerializer(job_match).data, status_code=status.HTTP_201_CREATED)


# ---------------------------------------------------------------------------
# Interviews
# ---------------------------------------------------------------------------
class InterviewSessionViewSet(EnvelopeMixin, viewsets.ModelViewSet):
    serializer_class = InterviewSessionSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post"]

    def get_queryset(self):
        return InterviewSession.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        input_serializer = StartInterviewSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        session = InterviewSession.objects.create(user=request.user, **data)
        questions, _ = generate_questions(
            session.job_role, session.experience_level, session.difficulty,
            session.interview_type, count=QUESTIONS_PER_SESSION,
        )
        InterviewQuestion.objects.create(session=session, question_text=questions[0], order=1)
        return envelope(InterviewSessionSerializer(session).data, status_code=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="answer")
    def answer(self, request, pk=None):
        session = get_object_or_404(InterviewSession, pk=pk, user=request.user)
        current_question = InterviewQuestion.objects.filter(
            session=session, answer__isnull=True
        ).order_by("order").first()
        if current_question is None:
            return error_envelope("This session has no pending question.", status_code=400)

        input_serializer = SubmitAnswerSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        answer_text = input_serializer.validated_data["answer_text"]

        result = evaluate_answer(
            current_question.question_text, answer_text,
            job_role=session.job_role, experience_level=session.experience_level,
        )
        InterviewAnswer.objects.create(
            interview_question=current_question, answer_text=answer_text,
            score=result.score, communication_score=result.communication_score,
            technical_score=result.technical_score, confidence_score=result.confidence_score,
            structure_score=result.structure_score, what_was_good=result.what_was_good,
            what_was_wrong=result.what_was_wrong, what_was_missing=result.what_was_missing,
            improved_answer=result.improved_answer, follow_up_question=result.follow_up_question,
            raw_ai_response=result.raw,
        )

        answered_count = InterviewQuestion.objects.filter(
            session=session, answer__isnull=False
        ).count()

        if answered_count >= QUESTIONS_PER_SESSION:
            from django.utils import timezone
            scores = list(
                InterviewAnswer.objects.filter(
                    interview_question__session=session
                ).values_list("score", flat=True)
            )
            session.overall_score = round(sum(scores) / len(scores), 2) if scores else 0
            session.status = InterviewSession.Status.COMPLETED
            session.ended_at = timezone.now()
            session.save(update_fields=["overall_score", "status", "ended_at"])
        else:
            next_text = result.follow_up_question
            if not next_text:
                questions, _ = generate_questions(
                    session.job_role, session.experience_level,
                    session.difficulty, session.interview_type, count=1,
                )
                next_text = questions[0]
            InterviewQuestion.objects.create(
                session=session, question_text=next_text, order=answered_count + 1
            )

        return envelope(InterviewSessionSerializer(session).data)


# ---------------------------------------------------------------------------
# Coding
# ---------------------------------------------------------------------------
class CodingProblemViewSet(EnvelopeMixin, viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated]
    queryset = CodingProblem.objects.filter(is_active=True)

    def get_serializer_class(self):
        return CodingProblemDetailSerializer if self.action == "retrieve" else CodingProblemListSerializer


class CodingSubmissionViewSet(EnvelopeMixin, viewsets.ModelViewSet):
    serializer_class = CodingSubmissionSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post"]

    def get_queryset(self):
        return CodingSubmission.objects.filter(user=self.request.user).select_related("problem")

    def create(self, request, *args, **kwargs):
        serializer = CodingSubmissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        problem = get_object_or_404(CodingProblem, pk=serializer.validated_data["problem"].pk)
        code = serializer.validated_data["code"]

        result = run_against_test_cases(code, problem.test_cases)
        submission = CodingSubmission.objects.create(
            user=request.user, problem=problem, code=code,
            passed=result["passed"], result=result,
        )
        return envelope(CodingSubmissionSerializer(submission).data, status_code=status.HTTP_201_CREATED)


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------
class ProjectViewSet(EnvelopeMixin, viewsets.ModelViewSet):
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Project.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="generate-questions")
    def generate_questions_action(self, request, pk=None):
        project = get_object_or_404(Project, pk=pk, user=request.user)
        questions, _ = generate_project_questions(project)
        ProjectQuestion.objects.filter(project=project).delete()
        ProjectQuestion.objects.bulk_create([
            ProjectQuestion(project=project, text=q) for q in questions
        ])
        return envelope(ProjectSerializer(project).data)


# ---------------------------------------------------------------------------
# Dashboard summary
# ---------------------------------------------------------------------------
class DashboardSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from dashboard.views import DashboardHomeView
        view = DashboardHomeView()
        view.request = request
        ctx = view.get_context_data()

        data = {
            "resume_score": ctx["resume_score"],
            "ats_score": ctx["ats_score"],
            "interview_readiness": ctx["interview_readiness"],
            "questions_practiced": ctx["questions_practiced"],
            "mock_interviews_completed": ctx["mock_interviews_completed"],
            "coding_submissions_count": ctx["coding_submissions_count"],
            "coding_passed_count": ctx["coding_passed_count"],
            "weak_areas": ctx["weak_areas"],
            "recommendations": ctx["recommendations"],
            "recent_activity": ctx["recent_activity"],
        }
        return envelope(data)


class SessionLogoutAPIView(APIView):
    """End the current browser session. CSRF protection remains enabled."""
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        logout(request)
        return envelope({"logged_out": True})
