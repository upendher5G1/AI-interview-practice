from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from coding.models import CodingProblem
from interviews.models import InterviewSession
from questions.models import Difficulty, InterviewType, JobRole
from resumes.models import Resume
from resumes.tests import make_minimal_pdf_bytes

User = get_user_model()


class APITestBase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="apiuser", email="api@example.com", password="StrongPass123!"
        )
        self.token = Token.objects.create(user=self.user)
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")


class AuthTests(APITestBase):
    def test_session_logout_endpoint(self):
        response = self.client.post("/api/v1/auth/logout/", {}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["success"])
        self.assertTrue(response.data["data"]["logged_out"])

    def test_unauthenticated_request_rejected(self):
        client = APIClient()  # no credentials
        response = client.get("/api/v1/questions/")
        self.assertIn(response.status_code, (401, 403))

    def test_authenticated_request_succeeds(self):
        response = self.client.get("/api/v1/questions/")
        self.assertEqual(response.status_code, 200)


class EnvelopeShapeTests(APITestBase):
    def test_list_response_has_envelope_shape(self):
        response = self.client.get("/api/v1/questions/")
        self.assertIn("success", response.data)
        self.assertIn("data", response.data)
        self.assertIn("message", response.data)
        self.assertTrue(response.data["success"])


class QuestionAPITests(APITestBase):
    def setUp(self):
        super().setUp()
        call_command("seed_questions")

    def test_list_questions(self):
        response = self.client.get("/api/v1/questions/")
        self.assertEqual(response.status_code, 200)
        self.assertGreater(len(response.data["data"]["results"]), 0)

    def test_filter_by_type(self):
        response = self.client.get("/api/v1/questions/", {"type": InterviewType.HR})
        for q in response.data["data"]["results"]:
            self.assertEqual(q["interview_type"], InterviewType.HR)


class ResumeAPITests(APITestBase):
    def test_upload_resume(self):
        f = SimpleUploadedFile("resume.pdf", make_minimal_pdf_bytes("Python Django SQL"), content_type="application/pdf")
        response = self.client.post("/api/v1/resumes/", {"file": f}, format="multipart")
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["success"])
        self.assertIn("analysis", response.data["data"])

    def test_list_only_own_resumes(self):
        other = User.objects.create_user(username="apiother", email="apiother@example.com", password="pass12345")
        Resume.objects.create(
            user=other, file=SimpleUploadedFile("x.pdf", make_minimal_pdf_bytes()),
            file_type="pdf", original_filename="x.pdf",
        )
        response = self.client.get("/api/v1/resumes/")
        self.assertEqual(len(response.data["data"]["results"]), 0)


class JobMatchAPITests(APITestBase):
    def setUp(self):
        super().setUp()
        self.resume = Resume.objects.create(
            user=self.user, file=SimpleUploadedFile("r.pdf", make_minimal_pdf_bytes("Python Django SQL")),
            file_type="pdf", original_filename="r.pdf", extracted_text="Python Django SQL",
        )

    def test_create_job_match(self):
        response = self.client.post("/api/v1/jobs/matches/", {
            "resume_id": self.resume.id,
            "title": "Backend Dev",
            "raw_text": "Looking for Python Django Docker skills.",
        })
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["success"])
        self.assertIn("match_percentage", response.data["data"])

    def test_cannot_match_others_resume(self):
        other = User.objects.create_user(username="apiother2", email="apiother2@example.com", password="pass12345")
        other_resume = Resume.objects.create(
            user=other, file=SimpleUploadedFile("x.pdf", make_minimal_pdf_bytes()),
            file_type="pdf", original_filename="x.pdf",
        )
        response = self.client.post("/api/v1/jobs/matches/", {
            "resume_id": other_resume.id, "raw_text": "Some JD",
        })
        self.assertEqual(response.status_code, 404)


class InterviewAPITests(APITestBase):
    def setUp(self):
        super().setUp()
        call_command("seed_questions")

    def test_start_session_and_answer(self):
        response = self.client.post("/api/v1/interviews/sessions/", {
            "job_role": JobRole.PYTHON_DEVELOPER, "experience_level": "fresher",
            "difficulty": Difficulty.EASY, "interview_type": InterviewType.TECHNICAL,
        })
        self.assertEqual(response.status_code, 201)
        session_id = response.data["data"]["id"]

        answer_response = self.client.post(
            f"/api/v1/interviews/sessions/{session_id}/answer/",
            {"answer_text": "I am a Python and Django developer with project experience."},
        )
        self.assertEqual(answer_response.status_code, 200)
        self.assertTrue(answer_response.data["success"])

    def test_cannot_access_others_session(self):
        other = User.objects.create_user(username="apiother3", email="apiother3@example.com", password="pass12345")
        session = InterviewSession.objects.create(
            user=other, job_role=JobRole.PYTHON_DEVELOPER, experience_level="fresher",
            difficulty=Difficulty.EASY, interview_type=InterviewType.TECHNICAL,
        )
        response = self.client.get(f"/api/v1/interviews/sessions/{session.id}/")
        self.assertEqual(response.status_code, 404)


@override_settings(CODE_EXECUTION_ENABLED=True)
class CodingAPITests(APITestBase):
    def setUp(self):
        super().setUp()
        call_command("seed_coding_problems")

    def test_list_problems(self):
        response = self.client.get("/api/v1/coding/problems/")
        self.assertEqual(response.status_code, 200)
        self.assertGreater(len(response.data["data"]["results"]), 0)

    def test_submit_correct_solution(self):
        problem = CodingProblem.objects.get(title="Factorial")
        code = "n = int(input())\nresult = 1\nfor i in range(1, n + 1):\n    result *= i\nprint(result)"
        response = self.client.post("/api/v1/coding/submissions/", {
            "problem": problem.id, "code": code,
        })
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["data"]["passed"])

    def test_submit_dangerous_code_fails_safely(self):
        problem = CodingProblem.objects.get(title="Factorial")
        response = self.client.post("/api/v1/coding/submissions/", {
            "problem": problem.id, "code": "import os\nos.system('echo pwned')",
        })
        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.data["data"]["passed"])


class ProjectAPITests(APITestBase):
    def test_create_and_generate_questions(self):
        response = self.client.post("/api/v1/projects/", {
            "name": "PrepDeck", "description": "Interview prep app",
            "technologies": "Django, PostgreSQL",
        })
        self.assertEqual(response.status_code, 201)
        project_id = response.data["data"]["id"]

        gen_response = self.client.post(f"/api/v1/projects/{project_id}/generate-questions/")
        self.assertEqual(gen_response.status_code, 200)
        self.assertGreater(len(gen_response.data["data"]["generated_questions"]), 0)


class DashboardSummaryAPITests(APITestBase):
    def test_summary_returns_envelope(self):
        response = self.client.get("/api/v1/dashboard/summary/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["success"])
        self.assertIn("resume_score", response.data["data"])
