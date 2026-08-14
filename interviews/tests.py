from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from ai.services.answer_evaluator import evaluate_answer
from ai.services.interview_generator import generate_questions
from questions.models import Difficulty, InterviewType, JobRole

from .models import Certificate, InterviewAnswer, InterviewQuestion, InterviewSession

User = get_user_model()


class InterviewGeneratorTests(TestCase):
    def setUp(self):
        call_command("seed_questions")

    def test_generate_falls_back_to_question_bank(self):
        questions, used_ai = generate_questions(
            JobRole.PYTHON_DEVELOPER, "fresher", Difficulty.EASY, InterviewType.TECHNICAL, count=3
        )
        self.assertFalse(used_ai)
        self.assertGreater(len(questions), 0)

    def test_generate_returns_fallback_question_when_bank_empty(self):
        from questions.models import Question
        Question.objects.all().delete()
        questions, used_ai = generate_questions("", "", "", "", count=3)
        self.assertFalse(used_ai)
        self.assertEqual(len(questions), 1)


class AnswerEvaluatorTests(TestCase):
    def test_evaluate_falls_back_without_api_key(self):
        result = evaluate_answer(
            "Tell me about yourself.",
            "I am a Python developer with experience building Django REST APIs on a college project.",
        )
        self.assertFalse(result.used_ai)
        self.assertGreaterEqual(result.score, 0)
        self.assertLessEqual(result.score, 10)

    def test_evaluate_handles_empty_answer(self):
        result = evaluate_answer("Tell me about yourself.", "")
        self.assertEqual(result.score, 0)
        self.assertIn("No answer was provided.", result.what_was_wrong)

    def test_short_answer_scores_lower_than_detailed(self):
        short = evaluate_answer("Tell me about yourself.", "I am a developer.")
        long = evaluate_answer(
            "Tell me about yourself.",
            "I am a Python and Django developer. I built a project using REST APIs and "
            "PostgreSQL, worked on authentication, and deployed it with Docker. I enjoy "
            "solving backend problems and learning new frameworks through hands-on projects.",
        )
        self.assertLess(short.score, long.score)


class InterviewFlowTests(TestCase):
    def setUp(self):
        call_command("seed_questions")
        self.user = User.objects.create_user(
            username="interviewuser", email="interview@example.com", password="StrongPass123!"
        )
        self.client.login(username="interviewuser", password="StrongPass123!")

    def test_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("interviews:start"))
        self.assertEqual(response.status_code, 302)

    def test_start_interview_creates_session_and_first_question(self):
        response = self.client.post(reverse("interviews:start"), {
            "job_role": JobRole.PYTHON_DEVELOPER,
            "experience_level": "fresher",
            "difficulty": Difficulty.EASY,
            "interview_type": InterviewType.TECHNICAL,
        })
        self.assertEqual(response.status_code, 302)
        session = InterviewSession.objects.get(user=self.user)
        self.assertEqual(session.status, InterviewSession.Status.IN_PROGRESS)
        self.assertEqual(InterviewQuestion.objects.filter(session=session).count(), 1)

    def test_submit_answer_records_evaluation_and_advances(self):
        session = InterviewSession.objects.create(
            user=self.user, job_role=JobRole.PYTHON_DEVELOPER, experience_level="fresher",
            difficulty=Difficulty.EASY, interview_type=InterviewType.TECHNICAL,
        )
        InterviewQuestion.objects.create(session=session, question_text="Tell me about yourself.", order=1)

        response = self.client.post(
            reverse("interviews:submit_answer", kwargs={"pk": session.pk}),
            {"answer_text": "I am a Python developer with Django project experience."},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(InterviewAnswer.objects.filter(interview_question__session=session).count(), 1)
        # A second question should now exist since the session isn't complete yet.
        self.assertEqual(InterviewQuestion.objects.filter(session=session).count(), 2)

    def test_session_completes_after_five_questions(self):
        session = InterviewSession.objects.create(
            user=self.user, job_role=JobRole.PYTHON_DEVELOPER, experience_level="fresher",
            difficulty=Difficulty.EASY, interview_type=InterviewType.TECHNICAL,
        )
        InterviewQuestion.objects.create(session=session, question_text="Q1", order=1)

        for _ in range(5):
            self.client.post(
                reverse("interviews:submit_answer", kwargs={"pk": session.pk}),
                {"answer_text": "A reasonably detailed answer with a project example included."},
            )

        session.refresh_from_db()
        self.assertEqual(session.status, InterviewSession.Status.COMPLETED)
        self.assertIsNotNone(session.overall_score)

    def test_session_detail_is_owner_only(self):
        other = User.objects.create_user(username="other6", email="other6@example.com", password="pass12345")
        session = InterviewSession.objects.create(
            user=other, job_role=JobRole.PYTHON_DEVELOPER, experience_level="fresher",
            difficulty=Difficulty.EASY, interview_type=InterviewType.TECHNICAL,
        )
        response = self.client.get(reverse("interviews:session", kwargs={"pk": session.pk}))
        self.assertEqual(response.status_code, 404)


class CertificateTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="certuser", email="cert@example.com", password="StrongPass123!"
        )
        self.client.login(username="certuser", password="StrongPass123!")

    def _completed_session(self, user=None):
        return InterviewSession.objects.create(
            user=user or self.user, job_role=JobRole.PYTHON_DEVELOPER, experience_level="fresher",
            difficulty=Difficulty.EASY, interview_type=InterviewType.TECHNICAL,
            status=InterviewSession.Status.COMPLETED, overall_score=8.2,
        )

    def test_requires_login(self):
        self.client.logout()
        session = self._completed_session()
        response = self.client.get(reverse("interviews:download_certificate", kwargs={"pk": session.pk}))
        self.assertEqual(response.status_code, 302)

    def test_download_returns_pdf_and_creates_certificate(self):
        session = self._completed_session()
        response = self.client.get(reverse("interviews:download_certificate", kwargs={"pk": session.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.assertTrue(Certificate.objects.filter(session=session).exists())

    def test_download_is_idempotent_same_verification_id(self):
        session = self._completed_session()
        r1 = self.client.get(reverse("interviews:download_certificate", kwargs={"pk": session.pk}))
        r2 = self.client.get(reverse("interviews:download_certificate", kwargs={"pk": session.pk}))
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(Certificate.objects.filter(session=session).count(), 1)

    def test_cannot_download_certificate_for_incomplete_session(self):
        session = InterviewSession.objects.create(
            user=self.user, job_role=JobRole.PYTHON_DEVELOPER, experience_level="fresher",
            difficulty=Difficulty.EASY, interview_type=InterviewType.TECHNICAL,
        )  # still in_progress
        response = self.client.get(reverse("interviews:download_certificate", kwargs={"pk": session.pk}))
        self.assertEqual(response.status_code, 404)

    def test_cannot_download_others_certificate(self):
        other = User.objects.create_user(username="certother", email="certother@example.com", password="pass12345")
        session = self._completed_session(user=other)
        response = self.client.get(reverse("interviews:download_certificate", kwargs={"pk": session.pk}))
        self.assertEqual(response.status_code, 404)

    def test_public_verification_valid_certificate(self):
        session = self._completed_session()
        self.client.get(reverse("interviews:download_certificate", kwargs={"pk": session.pk}))
        certificate = Certificate.objects.get(session=session)

        self.client.logout()  # verification page must work without auth
        response = self.client.get(reverse("verify_certificate", kwargs={"verification_id": certificate.verification_id}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Valid Certificate")
        self.assertContains(response, str(certificate.overall_score)[:3])

    def test_public_verification_unknown_id_shows_not_found(self):
        import uuid
        self.client.logout()
        response = self.client.get(reverse("verify_certificate", kwargs={"verification_id": uuid.uuid4()}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Certificate Not Found")
