from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView

from .models import Category, Difficulty, InterviewType, JobRole, Question


class QuestionListView(LoginRequiredMixin, ListView):
    model = Question
    template_name = "questions/list.html"
    context_object_name = "questions"
    paginate_by = 20

    def get_queryset(self):
        qs = Question.objects.filter(is_active=True).select_related("category", "topic")

        role = self.request.GET.get("role")
        category = self.request.GET.get("category")
        difficulty = self.request.GET.get("difficulty")
        interview_type = self.request.GET.get("type")

        if role:
            qs = qs.filter(job_role=role)
        if category:
            qs = qs.filter(category__slug=category)
        if difficulty:
            qs = qs.filter(difficulty=difficulty)
        if interview_type:
            qs = qs.filter(interview_type=interview_type)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["categories"] = Category.objects.all()
        ctx["job_roles"] = JobRole.choices
        ctx["difficulties"] = Difficulty.choices
        ctx["interview_types"] = InterviewType.choices
        ctx["selected"] = {
            "role": self.request.GET.get("role", ""),
            "category": self.request.GET.get("category", ""),
            "difficulty": self.request.GET.get("difficulty", ""),
            "type": self.request.GET.get("type", ""),
        }
        return ctx
