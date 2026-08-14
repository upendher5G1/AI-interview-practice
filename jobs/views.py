from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse
from django.views.generic import DetailView, FormView, ListView

from ai.services.job_matcher import match_resume_to_job

from .forms import JobDescriptionForm
from .models import JobDescription, JobMatch


class JobMatchCreateView(LoginRequiredMixin, FormView):
    form_class = JobDescriptionForm
    template_name = "jobs/analyze.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        job_description = JobDescription.objects.create(
            user=self.request.user,
            title=form.cleaned_data.get("title", ""),
            raw_text=form.cleaned_data["raw_text"],
        )
        resume = form.cleaned_data["resume"]

        result = match_resume_to_job(resume.extracted_text, job_description.raw_text)
        job_description.parsed_skills = result.important_keywords
        job_description.save(update_fields=["parsed_skills"])

        job_match = JobMatch.objects.create(
            resume=resume,
            job_description=job_description,
            match_percentage=result.match_percentage,
            matching_skills=result.matching_skills,
            missing_skills=result.missing_skills,
            important_keywords=result.important_keywords,
            recommended_skills_to_learn=result.recommended_skills_to_learn,
            resume_improvements=result.resume_improvements,
            interview_topics=result.interview_topics,
            priority_high=result.priority_high,
            priority_medium=result.priority_medium,
            priority_low=result.priority_low,
            raw_ai_response=result.raw,
        )

        if not result.used_ai:
            messages.info(
                self.request,
                "Job match analyzed using local keyword matching "
                "(AI analysis is unavailable — check your ANTHROPIC_API_KEY).",
            )
        else:
            messages.success(self.request, "Job match analysis complete.")

        self._match_id = job_match.id
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("jobs:detail", kwargs={"pk": self._match_id})


class JobMatchListView(LoginRequiredMixin, ListView):
    model = JobMatch
    template_name = "jobs/list.html"
    context_object_name = "matches"
    paginate_by = 10

    def get_queryset(self):
        return JobMatch.objects.filter(resume__user=self.request.user).select_related(
            "resume", "job_description"
        )


class JobMatchDetailView(LoginRequiredMixin, DetailView):
    model = JobMatch
    template_name = "jobs/detail.html"
    context_object_name = "match"

    def get_queryset(self):
        # Ownership enforced via the related resume's user.
        return JobMatch.objects.filter(resume__user=self.request.user).select_related(
            "resume", "job_description"
        )
