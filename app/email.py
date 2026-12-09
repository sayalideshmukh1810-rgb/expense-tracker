import httpx

from app.config import settings

BREVO_SEND_URL = "https://api.brevo.com/v3/smtp/email"


class EmailError(Exception):
    pass


def send_email(to: str, subject: str, html: str) -> None:
    if not settings.brevo_api_key or not settings.email_sender:
        raise EmailError("Email sending is not configured")

    try:
        response = httpx.post(
            BREVO_SEND_URL,
            headers={
                "api-key": settings.brevo_api_key,
                "accept": "application/json",
                "content-type": "application/json",
            },
            json={
                "sender": {"name": settings.email_sender_name, "email": settings.email_sender},
                "to": [{"email": to}],
                "subject": subject,
                "htmlContent": html,
            },
            timeout=10,
        )
    except httpx.HTTPError as exc:
        raise EmailError(f"Could not reach the email service: {exc}") from exc

    if response.status_code >= 400:
        raise EmailError(f"Brevo error {response.status_code}: {response.text}")

 