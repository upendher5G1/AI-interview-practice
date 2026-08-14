from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from ai.services.job_matcher import match_resume_to_job
from resumes.models import Resume
from resumes.tests import make_minimal_pdf_bytes

from .models import JobDescription, JobMatch

User = get_user_model()


class JobMatcherServiceTests(TestCase):
    def test_match_falls_back_without_api_key(self):
        result = match_resume_to_job(
            "Experienced in Python, Django, SQL, Git.",
            "Looking for a Python Django developer with Docker and AWS experience.",
        )
        self.assertFalse(result.used_ai)
        self.assertIn("python", result.matching_skills)
        self.assertIn("django", result.matching_skills)
        self.assertIn("docker", result.missing_skills)
        self.assertGreater(result.match_percentage, 0)

    def test_match_handles_empty_input(self):
        result = match_resume_to_job("", "some JD")
        self.assertEqual(result.match_percentage, 0)

    def test_perfect_match_scores_100(self):
        result = match_resume_to_job(
            "Python Django SQL",
            "We need Python and Django skills.",
        )
        self.assertEqual(result.match_percentage, 100)


class JobMatchViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="jobuser", email="job@example.com", password="StrongPass123!"
        )
        self.client.login(username="jobuser", password="StrongPass123!")
        self.resume = Resume.objects.create(
            user=self.user,
            file=SimpleUploadedFile("resume.pdf", make_minimal_pdf_bytes("Python Django SQL Git")),
            file_type="pdf",
            original_filename="resume.pdf",
            extracted_text="Python Django SQL Git",
        )

    def test_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("jobs:analyze"))
        self.assertEqual(response.status_code, 302)

    def test_analyze_creates_job_description_and_match(self):
        response = self.client.post(reverse("jobs:analyze"), {
            "resume": self.resume.pk,
            "title": "Python Developer",
            "raw_text": "Looking for Python Django Docker AWS skills.",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(JobDescription.objects.count(), 1)
        self.assertEqual(JobMatch.objects.count(), 1)
        match = JobMatch.objects.first()
        self.assertIn("python", match.matching_skills)
        self.assertIn("docker", match.missing_skills)

    def test_resume_field_scoped_to_user(self):
        other = User.objects.create_user(username="other3", email="other3@example.com", password="pass12345")
        other_resume = Resume.objects.create(
            user=other, file=SimpleUploadedFile("x.pdf", make_minimal_pdf_bytes()),
            file_type="pdf", original_filename="x.pdf",
        )
        response = self.client.get(reverse("jobs:analyze"))
        resume_ids = list(response.context["form"].fields["resume"].queryset.values_list("id", flat=True))
        self.assertIn(self.resume.id, resume_ids)
        self.assertNotIn(other_resume.id, resume_ids)

    def test_match_detail_is_owner_only(self):
        other = User.objects.create_user(username="other4", email="other4@example.com", password="pass12345")
        other_resume = Resume.objects.create(
            user=other, file=SimpleUploadedFile("x.pdf", make_minimal_pdf_bytes()),
            file_type="pdf", original_filename="x.pdf", extracted_text="Java Spring",
        )
        jd = JobDescription.objects.create(user=other, title="Java Role", raw_text="Java Spring Boot")
        match = JobMatch.objects.create(resume=other_resume, job_description=jd, match_percentage=50)

        response = self.client.get(reverse("jobs:detail", kwargs={"pk": match.pk}))
        self.assertEqual(response.status_code, 404)

    def test_match_list_shows_only_own_matches(self):
        other = User.objects.create_user(username="other5", email="other5@example.com", password="pass12345")
        other_resume = Resume.objects.create(
            user=other, file=SimpleUploadedFile("x.pdf", make_minimal_pdf_bytes()),
            file_type="pdf", original_filename="x.pdf",
        )
        jd = JobDescription.objects.create(user=other, title="Other Role", raw_text="text")
        JobMatch.objects.create(resume=other_resume, job_description=jd, match_percentage=10)

        response = self.client.get(reverse("jobs:list"))
        self.assertEqual(len(response.context["matches"]), 0)
