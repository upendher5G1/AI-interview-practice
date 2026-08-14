import logging

from docx import Document
from pypdf import PdfReader

logger = logging.getLogger("ai")


def extract_text(file_obj, file_type):
    """
    Extracts plain text from an uploaded resume file object.
    file_type is 'pdf' or 'docx' (as validated by validators.validate_resume_file).
    Never raises — returns an empty string and logs on failure, so a bad
    extraction doesn't block the rest of the upload flow.
    """
    file_obj.seek(0)
    try:
        if file_type == "pdf":
            return _extract_pdf_text(file_obj)
        if file_type == "docx":
            return _extract_docx_text(file_obj)
    except Exception:
        logger.exception("Resume text extraction failed for file_type=%s", file_type)
        return ""
    return ""


def _extract_pdf_text(file_obj):
    reader = PdfReader(file_obj)
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        pages.append(text)
    return "\n".join(pages).strip()


def _extract_docx_text(file_obj):
    document = Document(file_obj)
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]

    # Also pull text out of tables, since resumes sometimes use them for layout.
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    paragraphs.append(cell.text.strip())

    return "\n".join(paragraphs).strip()
