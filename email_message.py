"""Build every outgoing Gmail message with the current resume attached."""
from email.message import EmailMessage

from ai_agent import _get_resume
from email_validation import validate_email


def build_email_message(subject: str, body: str, recipient: str = "") -> EmailMessage:
    validate_email(subject, body, recipient, False)
    # Fetch before any Gmail operation. Failure must never send an attachment-less email.
    resume = _get_resume()
    if not isinstance(resume, str) or not resume.strip():
        raise ValueError("A nonempty resume is required before saving or sending email.")
    message = EmailMessage()
    message["Subject"] = subject
    if recipient:
        message["To"] = recipient
    message.set_content(body)
    message.add_attachment(resume.encode("utf-8"), maintype="text", subtype="plain",
                           filename="resume.txt", params={"charset": "utf-8"})
    return message
