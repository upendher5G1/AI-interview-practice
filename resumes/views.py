from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import DetailView, FormView, ListView

from ai.services.resume_analyzer import analyze_resume

from .forms import ResumeUploadForm
from .models import Resume, ResumeAnalysis
from .services import extract_text


class ResumeUploadView(LoginRequiredMixin, FormView):
    form_class = ResumeUploadForm
    template_name = "resumes/upload.html"

    def form_valid(self, form):
        uploaded_file = form.cleaned_data["file"]
        ext = form.cleaned_data["_detected_ext"]

        resume = Resume.objects.create(
            user=self.request.user,
            file=uploaded_file,
            file_type=ext,
            original_filename=uploaded_file.name,
        )

        # Extract text right after save so we read from the stored file handle.
        resume.file.open("rb")
        try:
            resume.extracted_text = extract_text(resume.file, ext)
        finally:
            resume.file.close()
        resume.save(update_fields=["extracted_text"])

        target_role = getattr(self.request.user.profile, "target_job_role", "")
        result = analyze_resume(resume.extracted_text, target_role=target_role)

        ResumeAnalysis.objects.update_or_create(
            resume=resume,
            defaults={
                "score": result.score,
                "ats_score": result.ats_score,
                "keyword_score": result.keyword_score,
                "strengths": result.strengths,
                "weaknesses": result.weaknesses,
                "recommendations": result.recommendations,
                "missing_keywords": result.missing_keywords,
                "detected_skills": result.detected_skills,
                "formatting_issues": result.formatting_issues,
                "raw_ai_response": result.raw,
            },
        )

        if not result.used_ai:
            messages.info(
                self.request,
                "Resume uploaded and analyzed using local heuristics "
                "(AI analysis is unavailable — check your ANTHROPIC_API_KEY).",
            )
        else:
            messages.success(self.request, "Resume uploaded and analyzed successfully.")

        self._resume_id = resume.id
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("resumes:detail", kwargs={"pk": self._resume_id})


class ResumeListView(LoginRequiredMixin, ListView):
    model = Resume
    template_name = "resumes/list.html"
    context_object_name = "resumes"
    paginate_by = 10

    def get_queryset(self):
        return Resume.objects.filter(user=self.request.user).select_related("analysis")


class ResumeDetailView(LoginRequiredMixin, DetailView):
    model = Resume
    template_name = "resumes/detail.html"
    context_object_name = "resume"

    def get_queryset(self):
        # Ownership enforced at the queryset level so users can't view others' resumes.
        return Resume.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["analysis"] = getattr(self.object, "analysis", None)
        return ctx
