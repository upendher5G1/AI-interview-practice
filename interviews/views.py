from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View
from django.views.generic import DetailView, FormView, ListView

from ai.services.answer_evaluator import evaluate_answer
from ai.services.interview_generator import generate_questions

from .certificates import generate_certificate_pdf
from .forms import AnswerForm, StartInterviewForm
from .models import Certificate, InterviewAnswer, InterviewQuestion, InterviewSession

QUESTIONS_PER_SESSION = 5


class StartInterviewView(LoginRequiredMixin, FormView):
    form_class = StartInterviewForm
    template_name = "interviews/start.html"

    def form_valid(self, form):
        session = InterviewSession.objects.create(
            user=self.request.user,
            job_role=form.cleaned_data["job_role"],
            experience_level=form.cleaned_data["experience_level"],
            difficulty=form.cleaned_data["difficulty"],
            interview_type=form.cleaned_data["interview_type"],
        )

        questions, used_ai = generate_questions(
            session.job_role, session.experience_level,
            session.difficulty, session.interview_type,
            count=QUESTIONS_PER_SESSION,
        )

        InterviewQuestion.objects.create(
            session=session, question_text=questions[0], order=1
        )

        # Stash the rest of the generated batch on the session's cache-friendly
        # attribute isn't persisted; simplest robust approach is to regenerate
        # per-question in AnswerQuestionView instead. Keeping first question only here.
        if not used_ai:
            messages.info(
                self.request,
                "Interview started using the question bank "
                "(AI generation is unavailable — check your ANTHROPIC_API_KEY).",
            )

        self._session_id = session.id
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("interviews:session", kwargs={"pk": self._session_id})


class SessionDetailView(LoginRequiredMixin, DetailView):
    """Shows the current unanswered question, or the full transcript if complete."""
    model = InterviewSession
    template_name = "interviews/session.html"
    context_object_name = "session"

    def get_queryset(self):
        return InterviewSession.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        session = self.object
        answered = InterviewQuestion.objects.filter(
            session=session, answer__isnull=False
        ).select_related("answer")
        current = InterviewQuestion.objects.filter(
            session=session, answer__isnull=True
        ).order_by("order").first()

        ctx["answered_questions"] = answered.order_by("order")
        ctx["current_question"] = current
        ctx["answer_form"] = AnswerForm()
        return ctx


class SubmitAnswerView(LoginRequiredMixin, View):
    def post(self, request, pk):
        session = get_object_or_404(InterviewSession, pk=pk, user=request.user)
        current_question = get_object_or_404(
            InterviewQuestion, session=session, answer__isnull=True
        )

        form = AnswerForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Please enter an answer before submitting.")
            return redirect("interviews:session", pk=session.pk)

        answer_text = form.cleaned_data["answer_text"]
        result = evaluate_answer(
            current_question.question_text, answer_text,
            job_role=session.job_role, experience_level=session.experience_level,
        )

        InterviewAnswer.objects.create(
            interview_question=current_question,
            answer_text=answer_text,
            score=result.score,
            communication_score=result.communication_score,
            technical_score=result.technical_score,
            confidence_score=result.confidence_score,
            structure_score=result.structure_score,
            what_was_good=result.what_was_good,
            what_was_wrong=result.what_was_wrong,
            what_was_missing=result.what_was_missing,
            improved_answer=result.improved_answer,
            follow_up_question=result.follow_up_question,
            raw_ai_response=result.raw,
        )

        answered_count = InterviewQuestion.objects.filter(
            session=session, answer__isnull=False
        ).count()

        if answered_count >= QUESTIONS_PER_SESSION:
            self._complete_session(session)
        else:
            # Ask the next question: prefer the AI's suggested follow-up,
            # otherwise generate a fresh batch and take the next one.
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

        return redirect("interviews:session", pk=session.pk)

    def _complete_session(self, session):
        scores = list(
            InterviewAnswer.objects.filter(
                interview_question__session=session
            ).values_list("score", flat=True)
        )
        session.overall_score = round(sum(scores) / len(scores), 2) if scores else 0
        session.status = InterviewSession.Status.COMPLETED
        session.ended_at = timezone.now()
        session.save(update_fields=["overall_score", "status", "ended_at"])


class SessionListView(LoginRequiredMixin, ListView):
    model = InterviewSession
    template_name = "interviews/list.html"
    context_object_name = "sessions"
    paginate_by = 10

    def get_queryset(self):
        return InterviewSession.objects.filter(user=self.request.user)


class DownloadCertificateView(LoginRequiredMixin, View):
    """Generates (first time) or re-downloads (later) the PDF certificate
    for one of the requesting user's own completed sessions."""

    def get(self, request, pk):
        session = get_object_or_404(
            InterviewSession, pk=pk, user=request.user,
            status=InterviewSession.Status.COMPLETED,
        )

        candidate_name = (
            getattr(request.user.profile, "full_name", "") or request.user.username
        )

        certificate, _ = Certificate.objects.get_or_create(
            session=session,
            defaults={
                "candidate_name": candidate_name,
                "job_role": session.job_role,
                "interview_type": session.interview_type,
                "overall_score": session.overall_score or 0,
            },
        )

        pdf_bytes = generate_certificate_pdf(certificate)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="certificate-{certificate.verification_id}.pdf"'
        )
        return response


class VerifyCertificateView(View):
    """Public verification page — no login required, so anyone with the
    link (e.g. a recruiter) can confirm a certificate is genuine."""
    template_name = "interviews/verify_certificate.html"

    def get(self, request, verification_id):
        certificate = Certificate.objects.filter(verification_id=verification_id).first()
        return render(request, self.template_name, {"certificate": certificate})
