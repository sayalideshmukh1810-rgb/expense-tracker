import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.agent import AssistantNotConfigured, ask
from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import AskRequest, AskResponse
from app.services.demo import demo_quota

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/ask", response_model=AskResponse)
def ask_assistant(
    body: AskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.is_demo and not demo_quota.allow(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="You've reached the demo limit for AI questions. Create a free account to ask more.",
        )
    try:
        return ask(db, current_user.id, body.question)
    except AssistantNotConfigured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The assistant is not configured.",
        )
    except Exception:
        logger.exception("Assistant failed for user %s", current_user.id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The assistant is unavailable right now. Please try again in a minute.",
        )