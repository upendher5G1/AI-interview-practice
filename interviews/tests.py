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


class MultiRoundProgressionTests(TestCase):
    def setUp(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from resumes.tests import make_minimal_pdf_bytes
        from resumes.models import Resume
        from interviews.services.progression import create_program
        self.user = User.objects.create_user(
            username="rounduser", email="rounduser@example.com", password="StrongPass123!"
        )
        self.resume = Resume.objects.create(
            user=self.user,
            file=SimpleUploadedFile("resume.pdf", make_minimal_pdf_bytes("Python Django")),
            file_type="pdf",
            original_filename="resume.pdf",
        )
        self.program = create_program(
            user=self.user,
            resume=self.resume,
            job_category="it",
            selected_roles=[JobRole.PYTHON_DEVELOPER, JobRole.BACKEND_DEVELOPER],
            experience_level="fresher",
            difficulty=Difficulty.MEDIUM,
        )

    def test_program_creates_exactly_five_rounds_and_locks_later_rounds(self):
        from interviews.models import InterviewRoundAttempt
        rounds = list(self.program.round_attempts.all())
        self.assertEqual(len(rounds), 5)
        self.assertEqual(rounds[0].status, InterviewRoundAttempt.Status.AVAILABLE)
        self.assertTrue(all(r.status == InterviewRoundAttempt.Status.LOCKED for r in rounds[1:]))

    def test_passing_round_unlocks_only_the_next_round(self):
        from interviews.models import InterviewRoundAttempt
        from interviews.services.progression import complete_round, start_round
        first = self.program.round_attempts.get(round_number=1, attempt_number=1)
        start_round(user=self.user, attempt_id=first.pk)
        complete_round(user=self.user, attempt_id=first.pk, score=70)
        first.refresh_from_db()
        second = self.program.round_attempts.get(round_number=2, attempt_number=1)
        second.refresh_from_db()
        third = self.program.round_attempts.get(round_number=3, attempt_number=1)
        third.refresh_from_db()
        self.assertEqual(first.status, InterviewRoundAttempt.Status.PASSED)
        self.assertEqual(second.status, InterviewRoundAttempt.Status.AVAILABLE)
        self.assertEqual(third.status, InterviewRoundAttempt.Status.LOCKED)

    def test_failed_round_can_be_retried_without_unlocking_next_round(self):
        from interviews.models import InterviewRoundAttempt
        from interviews.services.progression import complete_round, retry_round, start_round
        first = self.program.round_attempts.get(round_number=1, attempt_number=1)
        start_round(user=self.user, attempt_id=first.pk)
        complete_round(user=self.user, attempt_id=first.pk, score=69)
        retry = retry_round(user=self.user, attempt_id=first.pk)
        self.assertEqual(retry.attempt_number, 2)
        self.assertEqual(retry.status, InterviewRoundAttempt.Status.AVAILABLE)
        self.assertEqual(
            self.program.round_attempts.get(round_number=2, attempt_number=1).status,
            InterviewRoundAttempt.Status.LOCKED,
        )

    def test_round_cannot_be_started_before_previous_round_is_passed(self):
        from interviews.services.progression import start_round
        second = self.program.round_attempts.get(round_number=2, attempt_number=1)
        with self.assertRaises(ValueError):
            start_round(user=self.user, attempt_id=second.pk)

    def test_program_creation_requires_user_owned_resume_and_multiple_roles(self):
        from rest_framework.authtoken.models import Token
        from rest_framework.test import APIClient
        client = APIClient()
        token = Token.objects.create(user=self.user)
        client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = client.post("/api/v1/interviews/programs/", {
            "resume_id": self.resume.pk,
            "job_category": "it",
            "selected_roles": ["python_developer", "backend_developer"],
            "experience_level": "fresher",
            "difficulty": "medium",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(response.data["data"]["rounds"]), 5)

    def test_category_and_role_must_match(self):
        from rest_framework.authtoken.models import Token
        from rest_framework.test import APIClient
        client = APIClient()
        token = Token.objects.create(user=self.user)
        client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = client.post("/api/v1/interviews/programs/", {
            "resume_id": self.resume.pk,
            "job_category": "non_it",
            "selected_roles": ["python_developer"],
            "experience_level": "fresher",
            "difficulty": "medium",
        }, format="json")
        self.assertEqual(response.status_code, 400)
    def test_custom_passing_score_is_saved(self):
        from interviews.services.progression import create_program
        program = create_program(
            user=self.user,
            resume=self.resume,
            job_category="it",
            selected_roles=[JobRole.PYTHON_DEVELOPER],
            experience_level="fresher",
            difficulty=Difficulty.EASY,
            passing_score=80,
        )
        self.assertEqual(program.passing_score, 80)

    def test_passing_all_five_rounds_completes_program(self):
        from interviews.models import InterviewProgram, InterviewRoundAttempt
        from interviews.services.progression import complete_round, start_round
        for round_number in range(1, 6):
            attempt = self.program.round_attempts.get(round_number=round_number, attempt_number=1)
            start_round(user=self.user, attempt_id=attempt.pk)
            complete_round(user=self.user, attempt_id=attempt.pk, score=85)
        self.program.refresh_from_db()
        self.assertEqual(self.program.status, InterviewProgram.Status.COMPLETED)
        self.assertIsNotNone(self.program.completed_at)
        self.assertEqual(
            self.program.round_attempts.filter(status=InterviewRoundAttempt.Status.PASSED).count(), 5
        )



class RoundEngineTests(TestCase):
    def setUp(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from resumes.tests import make_minimal_pdf_bytes
        from resumes.models import Resume
        from interviews.services.progression import create_program
        self.user = User.objects.create_user(
            username="engineuser", email="engine@example.com", password="StrongPass123!"
        )
        self.resume = Resume.objects.create(
            user=self.user,
            file=SimpleUploadedFile("engine-resume.pdf", make_minimal_pdf_bytes("Python Django React PostgreSQL project")),
            file_type="pdf", original_filename="engine-resume.pdf",
            extracted_text="Python Django React PostgreSQL. Built a job portal project.",
        )
        self.program = create_program(
            user=self.user, resume=self.resume, job_category="it",
            selected_roles=["python_developer", "backend_developer"],
            experience_level="fresher", difficulty="medium",
        )

    def test_start_generates_resume_questions_in_approved_range(self):
        from interviews.services.progression import start_round
        from interviews.services.round_engine import generate_round_questions
        attempt = self.program.round_attempts.get(round_number=1, attempt_number=1)
        start_round(user=self.user, attempt_id=attempt.pk)
        questions, used_ai = generate_round_questions(user=self.user, attempt_id=attempt.pk)
        self.assertGreaterEqual(len(questions), 5)
        self.assertLessEqual(len(questions), 10)
        self.assertEqual(attempt.questions.count(), len(questions))
        self.assertFalse(used_ai)

    def test_answers_generate_feedback_and_round_completion_unlocks_next(self):
        from interviews.services.progression import start_round
        from interviews.services.round_engine import generate_round_questions, submit_round_answer, finalize_round
        from interviews.models import InterviewRoundAttempt
        attempt = self.program.round_attempts.get(round_number=1, attempt_number=1)
        start_round(user=self.user, attempt_id=attempt.pk)
        questions, _ = generate_round_questions(user=self.user, attempt_id=attempt.pk)
        response = (
            "In my project I built a Python Django application with PostgreSQL. I planned the API, "
            "implemented the backend, tested the main user flows, fixed bugs, and documented the "
            "decisions. I would improve it by adding monitoring and more automated tests."
        )
        for question in questions:
            answer = submit_round_answer(user=self.user, question_id=question.pk, answer_text=response)
            self.assertGreaterEqual(answer.score, 0)
            self.assertTrue(answer.improved_answer)
        result = finalize_round(user=self.user, attempt_id=attempt.pk)
        self.assertEqual(result.status, InterviewRoundAttempt.Status.PASSED)
        next_attempt = self.program.round_attempts.get(round_number=2, attempt_number=1)
        next_attempt.refresh_from_db()
        self.assertEqual(next_attempt.status, InterviewRoundAttempt.Status.AVAILABLE)

    def test_cannot_complete_until_all_questions_are_answered(self):
        from interviews.services.progression import start_round
        from interviews.services.round_engine import generate_round_questions, finalize_round
        attempt = self.program.round_attempts.get(round_number=1, attempt_number=1)
        start_round(user=self.user, attempt_id=attempt.pk)
        generate_round_questions(user=self.user, attempt_id=attempt.pk)
        with self.assertRaises(ValueError):
            finalize_round(user=self.user, attempt_id=attempt.pk)

    def test_retry_generates_a_different_question_set(self):
        from interviews.services.progression import start_round, complete_round, retry_round
        from interviews.services.round_engine import generate_round_questions
        attempt = self.program.round_attempts.get(round_number=1, attempt_number=1)
        start_round(user=self.user, attempt_id=attempt.pk)
        first_questions, _ = generate_round_questions(user=self.user, attempt_id=attempt.pk)
        complete_round(user=self.user, attempt_id=attempt.pk, score=10)
        retry = retry_round(user=self.user, attempt_id=attempt.pk)
        start_round(user=self.user, attempt_id=retry.pk)
        second_questions, _ = generate_round_questions(user=self.user, attempt_id=retry.pk)
        self.assertTrue(set(q.text for q in first_questions).isdisjoint(set(q.text for q in second_questions)))

    def test_round_question_counts_use_the_minimum_of_each_allowed_range(self):
        from interviews.services.round_engine import question_count_for_round
        from interviews.models import InterviewRoundAttempt
        self.assertEqual(question_count_for_round(InterviewRoundAttempt.RoundType.RESUME), 5)
        self.assertEqual(question_count_for_round(InterviewRoundAttempt.RoundType.TECHNICAL), 10)
        self.assertEqual(question_count_for_round(InterviewRoundAttempt.RoundType.CODING), 5)
        self.assertEqual(question_count_for_round(InterviewRoundAttempt.RoundType.HR), 10)
        self.assertEqual(question_count_for_round(InterviewRoundAttempt.RoundType.MANAGER), 10)
