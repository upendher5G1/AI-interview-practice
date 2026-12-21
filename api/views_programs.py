from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from interviews.models import InterviewProgram, InterviewRoundAttempt
from interviews.services.progression import retry_round, start_round
from interviews.services.round_engine import generate_round_questions, submit_round_answer, finalize_round
from interviews.models import RoundQuestion
from .serializers_rounds import RoundQuestionSerializer, SubmitRoundAnswerSerializer, RoundAnswerFeedbackSerializer
from .envelope import EnvelopeMixin, error_envelope, envelope
from .serializers_programs import (
    CreateInterviewProgramSerializer, InterviewProgramSerializer,
    InterviewRoundAttemptSerializer,
)


class InterviewProgramViewSet(EnvelopeMixin, viewsets.ModelViewSet):
    """Candidate-owned five-round interview programs."""
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post"]

    def get_queryset(self):
        return InterviewProgram.objects.filter(user=self.request.user).select_related("resume").prefetch_related("round_attempts")

    def get_serializer_class(self):
        if self.action == "create":
            return CreateInterviewProgramSerializer
        return InterviewProgramSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        program = serializer.save()
        return envelope(InterviewProgramSerializer(program).data, status_code=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="rounds/(?P<round_id>[^/.]+)/start")
    def start_round_action(self, request, pk=None, round_id=None):
        get_object_or_404(InterviewRoundAttempt, pk=round_id, program_id=pk, program__user=request.user)
        try:
            attempt = start_round(user=request.user, attempt_id=round_id)
        except InterviewRoundAttempt.DoesNotExist:
            return error_envelope("Round attempt not found.", status_code=404)
        except ValueError as exc:
            return error_envelope(str(exc), status_code=400)
        try:
            questions, used_ai = generate_round_questions(user=request.user, attempt_id=attempt.pk)
        except ValueError as exc:
            return error_envelope(str(exc), status_code=400)
        attempt.refresh_from_db()
        data = InterviewRoundAttemptSerializer(attempt).data
        data["questions"] = RoundQuestionSerializer(questions, many=True).data
        data["question_generation_used_ai"] = used_ai
        return envelope(data)


    @action(detail=True, methods=["get"], url_path="rounds/(?P<round_id>[^/.]+)/questions")
    def round_questions(self, request, pk=None, round_id=None):
        attempt = get_object_or_404(
            InterviewRoundAttempt, pk=round_id, program_id=pk, program__user=request.user
        )
        if attempt.status not in [InterviewRoundAttempt.Status.IN_PROGRESS, InterviewRoundAttempt.Status.PASSED, InterviewRoundAttempt.Status.FAILED]:
            return error_envelope("Start this round before viewing its questions.", status_code=400)
        return envelope(RoundQuestionSerializer(attempt.questions.all(), many=True).data)

    @action(detail=True, methods=["post"], url_path="rounds/(?P<round_id>[^/.]+)/questions/(?P<question_id>[^/.]+)/answer")
    def submit_round_answer_action(self, request, pk=None, round_id=None, question_id=None):
        get_object_or_404(
            RoundQuestion, pk=question_id, attempt_id=round_id,
            attempt__program_id=pk, attempt__program__user=request.user,
        )
        serializer = SubmitRoundAnswerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            answer = submit_round_answer(
                user=request.user, question_id=question_id,
                answer_text=serializer.validated_data["answer_text"],
            )
        except ValueError as exc:
            return error_envelope(str(exc), status_code=400)
        return envelope(RoundAnswerFeedbackSerializer(answer).data, status_code=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="rounds/(?P<round_id>[^/.]+)/complete")
    def complete_round_action(self, request, pk=None, round_id=None):
        get_object_or_404(
            InterviewRoundAttempt, pk=round_id, program_id=pk, program__user=request.user
        )
        try:
            attempt = finalize_round(user=request.user, attempt_id=round_id)
        except InterviewRoundAttempt.DoesNotExist:
            return error_envelope("Round attempt not found.", status_code=404)
        except ValueError as exc:
            return error_envelope(str(exc), status_code=400)
        data = InterviewRoundAttemptSerializer(attempt).data
        data["passed"] = attempt.status == InterviewRoundAttempt.Status.PASSED
        data["passing_score"] = attempt.program.passing_score
        data["program_completed"] = attempt.program.status == "completed"
        return envelope(data)

    @action(detail=True, methods=["get"], url_path="report")
    def final_report(self, request, pk=None):
        program = self.get_object()
        if program.status != InterviewProgram.Status.COMPLETED:
            return error_envelope("The final report is available after all five rounds are passed.", status_code=400)
        passed_attempts = list(
            program.round_attempts.filter(status=InterviewRoundAttempt.Status.PASSED)
            .order_by("round_number", "-attempt_number")
        )
        latest_by_round = {}
        for attempt in passed_attempts:
            latest_by_round.setdefault(attempt.round_number, attempt)
        round_rows = []
        for number in range(1, 6):
            attempt = latest_by_round.get(number)
            if not attempt:
                continue
            answers = list(attempt.questions.select_related("answer").all())
            scored = [q.answer for q in answers if hasattr(q, "answer")]
            round_rows.append({
                "round_number": number,
                "round_type": attempt.round_type,
                "round_name": attempt.get_round_type_display(),
                "attempt_number": attempt.attempt_number,
                "score": attempt.score,
                "question_count": attempt.question_count,
                "answered_count": len(scored),
                "strengths": [item for answer in scored for item in answer.what_was_good][:10],
                "improvement_areas": [item for answer in scored for item in (answer.what_was_wrong + answer.what_was_missing)][:10],
            })
        overall = round(sum(row["score"] for row in round_rows) / len(round_rows), 2) if round_rows else 0
        return envelope({
            "program_id": program.pk,
            "candidate": request.user.get_full_name() or request.user.get_username(),
            "job_category": program.job_category,
            "selected_roles": program.selected_roles,
            "overall_score": overall,
            "passing_score": program.passing_score,
            "result": "passed" if overall >= program.passing_score else "completed",
            "completed_at": program.completed_at,
            "rounds": round_rows,
        })

    @action(detail=True, methods=["post"], url_path="rounds/(?P<round_id>[^/.]+)/retry")
    def retry_round_action(self, request, pk=None, round_id=None):
        get_object_or_404(InterviewRoundAttempt, pk=round_id, program_id=pk, program__user=request.user)
        try:
            attempt = retry_round(user=request.user, attempt_id=round_id)
        except InterviewRoundAttempt.DoesNotExist:
            return error_envelope("Round attempt not found.", status_code=404)
        except ValueError as exc:
            return error_envelope(str(exc), status_code=400)
        return envelope(InterviewRoundAttemptSerializer(attempt).data, status_code=status.HTTP_201_CREATED)
