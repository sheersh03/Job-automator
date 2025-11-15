import logging
import smtplib
from email.mime.text import MIMEText
from email.utils import formatdate
from typing import Sequence

from app.core.config import get_settings
from app.models import ApplicationLog

logger = logging.getLogger(__name__)
settings = get_settings()


def _should_notify(log: ApplicationLog) -> bool:
    if not settings.EMAIL_NOTIFICATIONS_ENABLED:
        return False
    if log.status.lower() != "submitted":
        return False
    if not settings.EMAIL_TO_ADDRESSES:
        logger.info("Email notifications enabled but EMAIL_TO_ADDRESSES is empty.")
        return False
    if not settings.EMAIL_SMTP_HOST:
        logger.warning("Email notifications enabled but SMTP host is not configured.")
        return False
    return True


def _build_message(log: ApplicationLog) -> MIMEText:
    subject = f"Job submitted: {log.job_title or 'Untitled'} @ {log.company or log.portal}"
    body = (
        "A job application has been submitted successfully.\n\n"
        f"Portal: {log.portal}\n"
        f"Title: {log.job_title}\n"
        f"Company: {log.company}\n"
        f"Location: {log.location}\n"
        f"Job ID: {log.job_id}\n"
        f"Job URL: {log.job_url or 'N/A'}\n"
        f"Submitted at: {log.created_at}\n"
        f"Status: {log.status}\n"
        f"Message: {log.message or 'N/A'}\n"
    )
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = settings.EMAIL_FROM_ADDRESS or settings.EMAIL_SMTP_USERNAME or "jobagent@localhost"
    msg["To"] = ", ".join(settings.EMAIL_TO_ADDRESSES)
    msg["Date"] = formatdate(localtime=True)
    return msg


def _send_email(msg: MIMEText, recipients: Sequence[str]) -> None:
    host = settings.EMAIL_SMTP_HOST
    port = settings.EMAIL_SMTP_PORT
    username = settings.EMAIL_SMTP_USERNAME or None
    password = settings.EMAIL_SMTP_PASSWORD or None
    use_tls = settings.EMAIL_USE_TLS

    if use_tls:
        server = smtplib.SMTP(host, port, timeout=20)
        server.starttls()
    else:
        server = smtplib.SMTP(host, port, timeout=20)

    try:
        if username and password:
            server.login(username, password)
        server.sendmail(msg["From"], list(recipients), msg.as_string())
    finally:
        server.quit()


def notify_submission_via_email(log: ApplicationLog) -> None:
    if not _should_notify(log):
        return

    try:
        message = _build_message(log)
        _send_email(message, settings.EMAIL_TO_ADDRESSES)
        logger.info(
            "Sent submission email for job_id=%s to %s",
            log.job_id,
            settings.EMAIL_TO_ADDRESSES,
        )
    except Exception as exc:
        logger.exception("Failed to send submission email: %s", exc)
