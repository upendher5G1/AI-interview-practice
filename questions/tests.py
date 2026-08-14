from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Category, Difficulty, InterviewType, Question, Topic

User = get_user_model()


class QuestionModelTests(TestCase):
    def test_str_truncates_long_text(self):
        category = Category.objects.create(name="Python", slug="python")
        question = Question.objects.create(
            category=category,
            text="x" * 200,
            difficulty=Difficulty.EASY,
        )
        self.assertEqual(len(str(question)), 80)

    def test_topic_belongs_to_category(self):
        category = Category.objects.create(name="Django", slug="django")
        topic = Topic.objects.create(category=category, name="ORM", slug="orm")
        self.assertEqual(topic.category, category)
        self.assertIn(topic, category.topics.all())


class SeedCommandTests(TestCase):
    def test_seed_creates_categories_and_questions(self):
        call_command("seed_questions")
        self.assertTrue(Category.objects.filter(name="Python").exists())
        self.assertTrue(Category.objects.filter(name="Django").exists())
        self.assertTrue(Category.objects.filter(name="SQL").exists())
        self.assertTrue(Category.objects.filter(name="HR").exists())
        self.assertGreaterEqual(Question.objects.count(), 20)

    def test_seed_is_idempotent(self):
        call_command("seed_questions")
        first_count = Question.objects.count()
        call_command("seed_questions")
        second_count = Question.objects.count()
        self.assertEqual(first_count, second_count)


class QuestionListViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="qbuser", email="qb@example.com", password="StrongPass123!"
        )
        self.client.login(username="qbuser", password="StrongPass123!")
        call_command("seed_questions")

    def test_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("questions:list"))
        self.assertEqual(response.status_code, 302)

    def test_list_view_loads(self):
        response = self.client.get(reverse("questions:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Question Bank")

    def test_filter_by_category(self):
        response = self.client.get(reverse("questions:list"), {"category": "sql"})
        self.assertEqual(response.status_code, 200)
        for q in response.context["questions"]:
            self.assertEqual(q.category.slug, "sql")

    def test_filter_by_difficulty(self):
        response = self.client.get(reverse("questions:list"), {"difficulty": "hard"})
        for q in response.context["questions"]:
            self.assertEqual(q.difficulty, "hard")

    def test_filter_by_interview_type(self):
        response = self.client.get(reverse("questions:list"), {"type": InterviewType.HR})
        for q in response.context["questions"]:
            self.assertEqual(q.interview_type, InterviewType.HR)

    def test_inactive_questions_excluded(self):
        Question.objects.filter(category__name="Python").update(is_active=False)
        response = self.client.get(reverse("questions:list"), {"category": "python"})
        self.assertEqual(len(response.context["questions"]), 0)
