from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from ai.services.project_question_generator import generate_project_questions

from .models import Project, ProjectQuestion

User = get_user_model()


class ProjectQuestionGeneratorTests(TestCase):
    def test_generates_fallback_questions_without_api_key(self):
        project = Project(
            name="PrepDeck", description="Interview prep app",
            technologies="Django, PostgreSQL, REST API",
            apis="REST API",
        )
        questions, used_ai = generate_project_questions(project)
        self.assertFalse(used_ai)
        self.assertGreater(len(questions), 0)
        self.assertTrue(any("PrepDeck" in q for q in questions))


class ProjectCRUDTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="projuser", email="proj@example.com", password="StrongPass123!"
        )
        self.client.login(username="projuser", password="StrongPass123!")

    def test_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("projects:list"))
        self.assertEqual(response.status_code, 302)

    def test_create_project(self):
        response = self.client.post(reverse("projects:add"), {
            "name": "PrepDeck AI",
            "description": "An interview prep platform.",
            "technologies": "Django, PostgreSQL",
            "features": "Mock interviews, resume review",
            "role": "Solo developer",
            "challenges": "Sandboxed code execution",
            "database": "PostgreSQL",
            "apis": "REST API",
            "github_url": "https://github.com/example/prepdeck",
            "deployment_url": "",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Project.objects.filter(user=self.user, name="PrepDeck AI").exists())

    def test_update_project(self):
        project = Project.objects.create(
            user=self.user, name="Old Name", description="desc", technologies="Django"
        )
        response = self.client.post(reverse("projects:edit", kwargs={"pk": project.pk}), {
            "name": "New Name", "description": "desc", "technologies": "Django",
            "features": "", "role": "", "challenges": "", "database": "", "apis": "",
            "github_url": "", "deployment_url": "",
        })
        self.assertEqual(response.status_code, 302)
        project.refresh_from_db()
        self.assertEqual(project.name, "New Name")

    def test_delete_project(self):
        project = Project.objects.create(
            user=self.user, name="To Delete", description="desc", technologies="Django"
        )
        response = self.client.post(reverse("projects:delete", kwargs={"pk": project.pk}))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Project.objects.filter(pk=project.pk).exists())

    def test_project_detail_is_owner_only(self):
        other = User.objects.create_user(username="other7", email="other7@example.com", password="pass12345")
        project = Project.objects.create(
            user=other, name="Other Project", description="desc", technologies="Java"
        )
        response = self.client.get(reverse("projects:detail", kwargs={"pk": project.pk}))
        self.assertEqual(response.status_code, 404)

    def test_generate_questions_for_own_project(self):
        project = Project.objects.create(
            user=self.user, name="PrepDeck", description="desc",
            technologies="Django, PostgreSQL", apis="REST API",
        )
        response = self.client.post(reverse("projects:generate_questions", kwargs={"pk": project.pk}))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(ProjectQuestion.objects.filter(project=project).exists())

    def test_cannot_generate_questions_for_others_project(self):
        other = User.objects.create_user(username="other8", email="other8@example.com", password="pass12345")
        project = Project.objects.create(
            user=other, name="Other Project", description="desc", technologies="Java"
        )
        response = self.client.post(reverse("projects:generate_questions", kwargs={"pk": project.pk}))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(ProjectQuestion.objects.filter(project=project).exists())
