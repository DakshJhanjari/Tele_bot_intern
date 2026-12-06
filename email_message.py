"""Build Gmail messages with the owner's configured PDF resume attached."""
import base64
import os
from pathlib import Path
from email.message import EmailMessage

from email_validation import validate_email

MAX_RESUME_BYTES = 10 * 1024 * 1024
RESUME_FILENAME = "Daksh Jhanjari - Resume.pdf"


def _get_resume_pdf() -> bytes:
    """Read the private deployed PDF, or a local PDF configured for development."""
    pdf_path = os.environ.get("RESUME_PDF_PATH")
    if pdf_path:
        with Path(pdf_path).open("rb") as source:
            content = source.read(MAX_RESUME_BYTES + 1)
    else:
        encoded_path = Path(os.environ.get("RESUME_PDF_BASE64_FILE", "/etc/secrets/resume.pdf.b64"))
        with encoded_path.open("rb") as source:
            encoded = source.read(4 * ((MAX_RESUME_BYTES + 2) // 3) + 1)
        content = base64.b64decode(encoded, validate=True)
    if (not content.startswith(b"%PDF-") or b"%%EOF" not in content[-1024:]
            or len(content) > MAX_RESUME_BYTES):
        raise ValueError("A valid resume PDF of at most 10 MB is required.")
    return content


def build_email_message(subject: str, body: str, recipient: str = "") -> EmailMessage:
    validate_email(subject, body, recipient, False)
    # Load before Gmail writes; never silently send without the requested PDF.
    resume = _get_resume_pdf()
    message = EmailMessage()
    message["Subject"] = subject
    if recipient:
        message["To"] = recipient
    message.set_content(body)
    message.add_attachment(resume, maintype="application", subtype="pdf",
                           filename=RESUME_FILENAME)
    return message
