from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import MonthlySummary

router = APIRouter(prefix="/analytics", tags=["analytics"])

MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"


def month_bounds(month: str) -> tuple[date, date, date]:
    """Return (previous month start, this month start, next month start)."""
    year, mon = map(int, month.split("-"))
    start = date(year, mon, 1)
    next_start = date(year + (mon == 12), mon % 12 + 1, 1)
    prev_start = date(year - (mon == 1), (mon - 2) % 12 + 1, 1)
    return prev_start, start, next_start


@router.get("/summary", response_model=MonthlySummary)
def monthly_summary(
    month: str | None = Query(default=None, pattern=MONTH_PATTERN, description="Format: YYYY-MM"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    month = month or date.today().strftime("%Y-%m")
    prev_start, start, next_start = month_bounds(month)

    row = db.execute(
        text("""
            SELECT
                COALESCE(SUM(amount) FILTER (WHERE spent_on >= :start), 0) AS total,
                COALESCE(SUM(amount) FILTER (WHERE spent_on <  :start), 0) AS previous_total,
                COUNT(*)            FILTER (WHERE spent_on >= :start)      AS expense_count
            FROM expenses
            WHERE user_id = :user_id
              AND spent_on >= :prev_start
              AND spent_on <  :next_start
        """),
        {"user_id": current_user.id, "prev_start": prev_start, "start": start, "next_start": next_start},
    ).one()

    total, previous_total = Decimal(row.total), Decimal(row.previous_total)
    change = None if previous_total == 0 else round(float((total - previous_total) / previous_total * 100), 1)

    return MonthlySummary(
        month=month,
        total=total,
        previous_month_total=previous_total,
        change_percent=change,
        expense_count=row.expense_count,
    )