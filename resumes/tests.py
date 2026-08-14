import io

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from ai.services.resume_analyzer import analyze_resume
from docx import Document

from .models import Resume, ResumeAnalysis
from .services import extract_text
from .validators import validate_resume_file

User = get_user_model()


def make_minimal_pdf_bytes(text="Python Django SQL Skills Experience"):
    """Builds a minimal, valid, single-page PDF with a text stream, so
    pypdf can actually extract text from it in tests."""
    content_stream = f"BT /F1 24 Tf 72 712 Td ({text}) Tj ET"
    content_bytes = content_stream.encode("latin-1")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >> "
        b"/MediaBox [0 0 612 792] /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(content_bytes)).encode() + b" >>\nstream\n"
        + content_bytes + b"\nendstream",
    ]

    pdf = b"%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"

    xref_offset = len(pdf)
    pdf += f"xref\n0 {len(objects) + 1}\n".encode()
    pdf += b"0000000000 65535 f \n"
    for off in offsets:
        pdf += f"{off:010d} 00000 n \n".encode()
    pdf += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF"
    ).encode()

    return pdf


def make_docx_bytes(text="Python Django SQL Skills Experience"):
    buf = io.BytesIO()
    doc = Document()
    doc.add_paragraph(text)
    doc.save(buf)
    return buf.getvalue()


class ValidatorTests(TestCase):
    def test_accepts_valid_pdf(self):
        f = SimpleUploadedFile("resume.pdf", make_minimal_pdf_bytes(), content_type="application/pdf")
        self.assertEqual(validate_resume_file(f), "pdf")

    def test_accepts_valid_docx(self):
        f = SimpleUploadedFile(
            "resume.docx", make_docx_bytes(),
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        self.assertEqual(validate_resume_file(f), "docx")

    def test_rejects_dangerous_extension(self):
        f = SimpleUploadedFile("resume.exe", b"MZ\x90\x00fake", content_type="application/octet-stream")
        with self.assertRaises(ValidationError):
            validate_resume_file(f)

    def test_rejects_disguised_executable(self):
        # .pdf extension but content doesn't match PDF magic bytes
        f = SimpleUploadedFile("resume.pdf", b"MZ\x90\x00fakeexe", content_type="application/pdf")
        with self.assertRaises(ValidationError):
            validate_resume_file(f)

    def test_rejects_oversized_file(self):
        big_content = make_minimal_pdf_bytes() + b"0" * (6 * 1024 * 1024)
        f = SimpleUploadedFile("resume.pdf", big_content, content_type="application/pdf")
        with self.assertRaises(ValidationError):
            validate_resume_file(f)

    def test_rejects_unsupported_extension(self):
        f = SimpleUploadedFile("resume.txt", b"plain text resume", content_type="text/plain")
        with self.assertRaises(ValidationError):
            validate_resume_file(f)


class ExtractionTests(TestCase):
    def test_extract_pdf_text(self):
        pdf_bytes = make_minimal_pdf_bytes("Python Django Developer")
        text = extract_text(io.BytesIO(pdf_bytes), "pdf")
        self.assertIn("Python", text)

    def test_extract_docx_text(self):
        docx_bytes = make_docx_bytes("Python Django Developer")
        text = extract_text(io.BytesIO(docx_bytes), "docx")
        self.assertIn("Python Django Developer", text)

    def test_extract_handles_garbage_gracefully(self):
        text = extract_text(io.BytesIO(b"not a real file"), "pdf")
        self.assertEqual(text, "")


class MockAnalysisTests(TestCase):
    """AI service has no API key configured in tests, so analyze_resume()
    must fall back to the deterministic mock analyzer without raising."""

    def test_analyze_resume_falls_back_without_api_key(self):
        result = analyze_resume("Experienced in Python, Django, SQL, Git, REST API.")
        self.assertFalse(result.used_ai)
        self.assertGreaterEqual(result.score, 0)
        self.assertLessEqual(result.score, 100)
        self.assertIn("python", [s.lower() for s in result.detected_skills])

    def test_analyze_resume_handles_empty_text(self):
        result = analyze_resume("")
        self.assertEqual(result.score, 0)
        self.assertIn("No text could be extracted", result.weaknesses[0])


class ResumeUploadViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="resumeuser", email="resume@example.com", password="StrongPass123!"
        )
        self.client.login(username="resumeuser", password="StrongPass123!")

    def test_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("resumes:upload"))
        self.assertEqual(response.status_code, 302)

    def test_upload_pdf_creates_resume_and_analysis(self):
        f = SimpleUploadedFile("my_resume.pdf", make_minimal_pdf_bytes(), content_type="application/pdf")
        response = self.client.post(reverse("resumes:upload"), {"file": f})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Resume.objects.filter(user=self.user).count(), 1)
        resume = Resume.objects.get(user=self.user)
        self.assertTrue(ResumeAnalysis.objects.filter(resume=resume).exists())

    def test_upload_rejects_bad_file(self):
        f = SimpleUploadedFile("virus.exe", b"MZ\x90\x00", content_type="application/octet-stream")
        response = self.client.post(reverse("resumes:upload"), {"file": f})
        self.assertEqual(response.status_code, 200)  # form re-rendered with error
        self.assertEqual(Resume.objects.filter(user=self.user).count(), 0)

    def test_resume_detail_is_owner_only(self):
        other = User.objects.create_user(username="other", email="other@example.com", password="pass12345")
        resume = Resume.objects.create(
            user=other, file=SimpleUploadedFile("x.pdf", make_minimal_pdf_bytes()),
            file_type="pdf", original_filename="x.pdf",
        )
        response = self.client.get(reverse("resumes:detail", kwargs={"pk": resume.pk}))
        self.assertEqual(response.status_code, 404)

    def test_resume_list_shows_only_own_resumes(self):
        other = User.objects.create_user(username="other2", email="other2@example.com", password="pass12345")
        Resume.objects.create(
            user=other, file=SimpleUploadedFile("x.pdf", make_minimal_pdf_bytes()),
            file_type="pdf", original_filename="x.pdf",
        )
        response = self.client.get(reverse("resumes:list"))
        self.assertEqual(len(response.context["resumes"]), 0)
