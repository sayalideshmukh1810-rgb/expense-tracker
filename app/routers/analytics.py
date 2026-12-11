from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import MONTH_PATTERN, BudgetStatus, CategoryBreakdown, MonthlySummary, MonthTotal
from app.services import analytics as service

router = APIRouter(prefix="/analytics", tags=["analytics"])


def current_month() -> str:
    return date.today().strftime("%Y-%m")


@router.get("/summary", response_model=MonthlySummary)
def monthly_summary(
    month: str | None = Query(default=None, pattern=MONTH_PATTERN, description="Format: YYYY-MM"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.get_monthly_summary(db, current_user.id, month or current_month())


@router.get("/by-category", response_model=CategoryBreakdown)
def spending_by_category(
    from_date: date | None = Query(default=None, alias="from"),
    to_date: date | None = Query(default=None, alias="to"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    try:
        return service.get_spending_by_category(
            db, current_user.id, from_date or today.replace(day=1), to_date or today
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))


@router.get("/trend", response_model=list[MonthTotal])
def spending_trend(
    months: int = Query(default=6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.get_spending_trend(db, current_user.id, months)


@router.get("/budget-status", response_model=list[BudgetStatus])
def budget_status(
    month: str | None = Query(default=None, pattern=MONTH_PATTERN, description="Format: YYYY-MM"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.get_budget_status(db, current_user.id, month or current_month())