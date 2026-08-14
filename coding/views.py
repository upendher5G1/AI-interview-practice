from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.views.generic import ListView

from .forms import CodeSubmissionForm
from .models import CodingProblem, CodingSubmission, ProblemCategory
from .sandbox import run_against_test_cases


class CodingProblemListView(LoginRequiredMixin, ListView):
    model = CodingProblem
    template_name = "coding/list.html"
    context_object_name = "problems"

    def get_queryset(self):
        qs = CodingProblem.objects.filter(is_active=True)
        category = self.request.GET.get("category")
        if category:
            qs = qs.filter(category=category)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["categories"] = ProblemCategory.choices
        ctx["selected_category"] = self.request.GET.get("category", "")
        return ctx


class CodingProblemDetailView(LoginRequiredMixin, View):
    template_name = "coding/detail.html"

    def get(self, request, slug):
        problem = get_object_or_404(CodingProblem, slug=slug, is_active=True)
        form = CodeSubmissionForm(initial={"code": problem.starter_code})
        last_submission = CodingSubmission.objects.filter(
            user=request.user, problem=problem
        ).first()
        return render(request, self.template_name, {
            "problem": problem, "form": form, "last_submission": last_submission,
        })

    def post(self, request, slug):
        problem = get_object_or_404(CodingProblem, slug=slug, is_active=True)
        form = CodeSubmissionForm(request.POST)

        if not form.is_valid():
            return render(request, self.template_name, {"problem": problem, "form": form})

        code = form.cleaned_data["code"]
        result = run_against_test_cases(code, problem.test_cases)

        submission = CodingSubmission.objects.create(
            user=request.user,
            problem=problem,
            code=code,
            passed=result["passed"],
            result=result,
        )

        return render(request, self.template_name, {
            "problem": problem, "form": form, "last_submission": submission,
        })


class MySubmissionsView(LoginRequiredMixin, ListView):
    model = CodingSubmission
    template_name = "coding/submissions.html"
    context_object_name = "submissions"
    paginate_by = 20

    def get_queryset(self):
        return CodingSubmission.objects.filter(user=self.request.user).select_related("problem")
