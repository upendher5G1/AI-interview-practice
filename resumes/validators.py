import os

from django.conf import settings
from django.core.exceptions import ValidationError

# Magic bytes for the file types we actually accept.
PDF_MAGIC = b"%PDF-"
DOCX_MAGIC = b"PK\x03\x04"  # DOCX is a zip container

# Extensions we explicitly refuse, even if someone renames them.
DANGEROUS_EXTENSIONS = {
    ".exe", ".bat", ".sh", ".cmd", ".msi", ".com", ".scr",
    ".js", ".vbs", ".ps1", ".jar", ".py", ".php",
}


def validate_resume_file(uploaded_file):
    """
    Validates a resume upload:
      - extension is .pdf or .docx (and not on the dangerous list)
      - size under settings.RESUME_MAX_UPLOAD_SIZE_MB
      - file content actually matches the claimed type (content-sniffing)
    Raises ValidationError on any failure.
    """
    filename = uploaded_file.name
    ext = os.path.splitext(filename)[1].lower()

    if ext in DANGEROUS_EXTENSIONS:
        raise ValidationError("Executable or script files are not allowed.")

    allowed = getattr(settings, "RESUME_ALLOWED_EXTENSIONS", [".pdf", ".docx"])
    if ext not in allowed:
        raise ValidationError(f"Unsupported file type '{ext}'. Allowed: {', '.join(allowed)}.")

    max_size_mb = getattr(settings, "RESUME_MAX_UPLOAD_SIZE_MB", 5)
    if uploaded_file.size > max_size_mb * 1024 * 1024:
        raise ValidationError(f"File too large. Maximum size is {max_size_mb}MB.")

    # Content-sniff: read the header bytes and confirm they match the extension,
    # so a disguised executable can't slip through by having a .pdf name.
    uploaded_file.seek(0)
    header = uploaded_file.read(8)
    uploaded_file.seek(0)

    if ext == ".pdf" and not header.startswith(PDF_MAGIC):
        raise ValidationError("File does not appear to be a valid PDF.")
    if ext == ".docx" and not header.startswith(DOCX_MAGIC):
        raise ValidationError("File does not appear to be a valid DOCX.")

    return ext.lstrip(".")
