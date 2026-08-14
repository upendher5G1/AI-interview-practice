from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from coding.models import CodingProblem, CodingSubmission, ProblemCategory
from interviews.models import InterviewAnswer, InterviewQuestion, InterviewSession
from questions.models import Difficulty, InterviewType, JobRole
from resumes.models import Resume, ResumeAnalysis
from resumes.tests import make_minimal_pdf_bytes

User = get_user_model()


class DashboardViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="dashuser", email="dash@example.com", password="StrongPass123!"
        )
        self.client.login(username="dashuser", password="StrongPass123!")

    def test_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.status_code, 302)

    def test_empty_state_loads_without_error(self):
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context["resume_score"])

    def test_shows_latest_resume_score(self):
        resume = Resume.objects.create(
            user=self.user, file=SimpleUploadedFile("r.pdf", make_minimal_pdf_bytes()),
            file_type="pdf", original_filename="r.pdf",
        )
        ResumeAnalysis.objects.create(resume=resume, score=82, ats_score=75)
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.context["resume_score"], 82)
        self.assertEqual(response.context["ats_score"], 75)

    def test_shows_interview_readiness_from_completed_sessions(self):
        session = InterviewSession.objects.create(
            user=self.user, job_role=JobRole.PYTHON_DEVELOPER, experience_level="fresher",
            difficulty=Difficulty.EASY, interview_type=InterviewType.TECHNICAL,
            status=InterviewSession.Status.COMPLETED, overall_score=7.5,
        )
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.context["interview_readiness"], 7.5)
        self.assertEqual(response.context["mock_interviews_completed"], 1)

    def test_coding_stats_aggregated(self):
        problem = CodingProblem.objects.create(
            title="Test Problem", slug="test-problem", category=ProblemCategory.BEGINNER,
            statement="stmt", test_cases=[],
        )
        CodingSubmission.objects.create(user=self.user, problem=problem, code="pass", passed=True)
        CodingSubmission.objects.create(user=self.user, problem=problem, code="pass", passed=False)
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.context["coding_submissions_count"], 2)
        self.assertEqual(response.context["coding_passed_count"], 1)

    def test_weak_areas_only_shows_own_data(self):
        other = User.objects.create_user(username="other9", email="other9@example.com", password="pass12345")
        session = InterviewSession.objects.create(
            user=other, job_role=JobRole.PYTHON_DEVELOPER, experience_level="fresher",
            difficulty=Difficulty.EASY, interview_type=InterviewType.HR,
        )
        iq = InterviewQuestion.objects.create(session=session, question_text="Q", order=1)
        InterviewAnswer.objects.create(interview_question=iq, answer_text="A", score=2.0)

        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.context["weak_areas"], [])
