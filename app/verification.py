import logging
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.email import send_email
from app.models import EmailCode, User
from app.security import hash_password, verify_password

logger = logging.getLogger(__name__)

VERIFY_EMAIL = "verify_email"
CODE_LIFETIME = timedelta(minutes=10)
MAX_ATTEMPTS = 5
RESEND_COOLDOWN = timedelta(seconds=60)


def generate_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def deliver_code(email: str, code: str) -> None:
    if not settings.brevo_api_key:
        logger.warning("Email not configured. Verification code for %s: %s", email, code)
        return
    send_email(
        email,
        "Your Expense Tracker verification code",
        f"<p>Your verification code is <strong>{code}</strong>.</p>"
        "<p>It expires in 10 minutes. If you didn't sign up, ignore this email.</p>",
    )


def issue_code(db: Session, user: User, purpose: str) -> None:
    now = datetime.now(timezone.utc)
    db.execute(
        update(EmailCode)
        .where(EmailCode.user_id == user.id, EmailCode.purpose == purpose, EmailCode.used_at.is_(None))
        .values(used_at=now)
    )
    code = generate_code()
    db.add(
        EmailCode(
            user_id=user.id,
            purpose=purpose,
            code_hash=hash_password(code),
            expires_at=now + CODE_LIFETIME,
        )
    )
    db.commit()
    deliver_code(user.email, code)


def latest_code(db: Session, user: User, purpose: str) -> EmailCode | None:
    return db.scalar(
        select(EmailCode)
        .where(EmailCode.user_id == user.id, EmailCode.purpose == purpose)
        .order_by(EmailCode.id.desc())
        .limit(1)
    )


def check_code(db: Session, user: User, purpose: str, code: str) -> bool:
    record = latest_code(db, user, purpose)
    now = datetime.now(timezone.utc)
    if (
        record is None
        or record.used_at is not None
        or record.expires_at < now
        or record.attempts >= MAX_ATTEMPTS
    ):
        return False
    if not verify_password(code, record.code_hash):
        record.attempts += 1
        db.commit()
        return False
    record.used_at = now
    db.commit()
    return True