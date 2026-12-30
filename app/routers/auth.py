import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.email import EmailError
from app.services.demo import DemoLimitReached, create_demo_user
from app.models import Category, User
from app.schemas import MessageOut, ResendCodeRequest, Token, UserCreate, UserOut, VerifyEmailRequest
from app.security import create_access_token, hash_password, verify_password
from app.verification import RESEND_COOLDOWN, VERIFY_EMAIL, check_code, issue_code, latest_code

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])

DEFAULT_CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Other"]


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: Session = Depends(get_db)):
    user = User(email=data.email.lower(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.flush()  # sends the INSERT so user.id exists, but doesn't commit yet
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    db.add_all([Category(user_id=user.id, name=name) for name in DEFAULT_CATEGORIES])
    db.commit()
    db.refresh(user)

    try:
        issue_code(db, user, VERIFY_EMAIL)
    except EmailError:
        logger.exception("Could not send verification email to %s", user.email)
    return user
    


@router.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == form.username.lower()))
    if user is None or not verify_password(form.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not verified",
        )
    return Token(access_token=create_access_token(user.id))


@router.post("/demo", response_model=Token, status_code=status.HTTP_201_CREATED)
def demo_login(db: Session = Depends(get_db)):
    """Create a private, temporary account filled with sample data."""
    if not settings.demo_enabled:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="The demo is not available")
    try:
        user = create_demo_user(db)
    except DemoLimitReached:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The demo is busy right now. Please try again later.",
        )
    return Token(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/verify-email", response_model=Token)
def verify_email(data: VerifyEmailRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if user is None or not check_code(db, user, VERIFY_EMAIL, data.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired code",
        )
    user.is_verified = True
    db.commit()
    return Token(access_token=create_access_token(user.id))


@router.post("/resend-code", response_model=MessageOut, status_code=status.HTTP_202_ACCEPTED)
def resend_code(data: ResendCodeRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if user is not None and not user.is_verified:
        last = latest_code(db, user, VERIFY_EMAIL)
        too_soon = last is not None and datetime.now(timezone.utc) - last.created_at < RESEND_COOLDOWN
        if not too_soon:
            try:
                issue_code(db, user, VERIFY_EMAIL)
            except EmailError:
                logger.exception("Could not resend verification email to %s", user.email)
    return MessageOut(message="If that account needs verifying, a new code has been sent.")