from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from ai.services.project_question_generator import generate_project_questions

from .forms import ProjectForm
from .models import Project, ProjectQuestion


class ProjectListView(LoginRequiredMixin, ListView):
    model = Project
    template_name = "projects/list.html"
    context_object_name = "projects"

    def get_queryset(self):
        return Project.objects.filter(user=self.request.user)


class ProjectCreateView(LoginRequiredMixin, CreateView):
    model = Project
    form_class = ProjectForm
    template_name = "projects/form.html"

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, "Project added.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("projects:detail", kwargs={"pk": self.object.pk})


class ProjectUpdateView(LoginRequiredMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = "projects/form.html"

    def get_queryset(self):
        return Project.objects.filter(user=self.request.user)

    def get_success_url(self):
        return reverse("projects:detail", kwargs={"pk": self.object.pk})


class ProjectDeleteView(LoginRequiredMixin, DeleteView):
    model = Project
    template_name = "projects/confirm_delete.html"
    success_url = reverse_lazy("projects:list")

    def get_queryset(self):
        return Project.objects.filter(user=self.request.user)


class ProjectDetailView(LoginRequiredMixin, DetailView):
    model = Project
    template_name = "projects/detail.html"
    context_object_name = "project"

    def get_queryset(self):
        return Project.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["generated_questions"] = self.object.generated_questions.all()
        return ctx


class GenerateProjectQuestionsView(LoginRequiredMixin, View):
    def post(self, request, pk):
        project = Project.objects.filter(user=request.user, pk=pk).first()
        if project is None:
            messages.error(request, "Project not found.")
            return redirect("projects:list")

        questions, used_ai = generate_project_questions(project)
        # Avoid duplicate generation pile-up: clear previous generated set.
        ProjectQuestion.objects.filter(project=project).delete()
        ProjectQuestion.objects.bulk_create([
            ProjectQuestion(project=project, text=q) for q in questions
        ])

        if not used_ai:
            messages.info(
                request,
                "Questions generated from templates "
                "(AI generation is unavailable — check your ANTHROPIC_API_KEY).",
            )
        else:
            messages.success(request, "Project-specific interview questions generated.")

        return redirect("projects:detail", pk=project.pk)
