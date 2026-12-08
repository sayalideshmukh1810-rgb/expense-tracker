from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import MonthlySummary
from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.schemas import CategoryBreakdown, CategorySpending, MonthlySummary, MonthTotal
from app.schemas import MONTH_PATTERN, CategoryBreakdown, CategorySpending, MonthlySummary, MonthTotal
from app.schemas import (
    MONTH_PATTERN, BudgetStatus, CategoryBreakdown, CategorySpending, MonthlySummary, MonthTotal,
)

WARNING_THRESHOLD = 80
router = APIRouter(prefix="/analytics", tags=["analytics"])




def month_bounds(month: str) -> tuple[date, date, date]:
    """Return (previous month start, this month start, next month start)."""
    year, mon = map(int, month.split("-"))
    start = date(year, mon, 1)
    next_start = date(year + (mon == 12), mon % 12 + 1, 1)
    prev_start = date(year - (mon == 1), (mon - 2) % 12 + 1, 1)
    return prev_start, start, next_start

def shift_month(d: date, months: int) -> date:
    """First day of the month that is `months` away from d's month (negative = past)."""
    index = d.year * 12 + (d.month - 1) + months
    return date(index // 12, index % 12 + 1, 1)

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


@router.get("/by-category", response_model=CategoryBreakdown)
def spending_by_category(
    from_date: date | None = Query(default=None, alias="from"),
    to_date: date | None = Query(default=None, alias="to"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    from_date = from_date or today.replace(day=1)
    to_date = to_date or today
    if from_date > to_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="'from' must be on or before 'to'",
        )

    rows = db.execute(
        text("""
            SELECT
                c.id                AS category_id,
                c.name              AS name,
                SUM(e.amount)       AS total,
                COUNT(*)            AS expense_count,
                ROUND(SUM(e.amount) * 100.0 / SUM(SUM(e.amount)) OVER (), 1) AS percent
            FROM expenses e
            JOIN categories c ON c.id = e.category_id
            WHERE e.user_id = :user_id
              AND e.spent_on >= :from_date
              AND e.spent_on <= :to_date
            GROUP BY c.id, c.name
            ORDER BY total DESC
        """),
        {"user_id": current_user.id, "from_date": from_date, "to_date": to_date},
    ).all()

    categories = [
        CategorySpending(
            category_id=r.category_id,
            name=r.name,
            total=r.total,
            expense_count=r.expense_count,
            percent=float(r.percent),
        )
        for r in rows
    ]
    grand_total = sum((c.total for c in categories), Decimal("0"))

    return CategoryBreakdown(
        from_date=from_date, to_date=to_date, total=grand_total, categories=categories
    )



@router.get("/trend", response_model=list[MonthTotal])
def spending_trend(
    months: int = Query(default=6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    end = shift_month(date.today(), 0)             # first day of this month
    start = shift_month(date.today(), -(months - 1))

    rows = db.execute(
        text("""
            WITH months AS (
                SELECT generate_series(
                    CAST(:start AS date),
                    CAST(:end AS date),
                    interval '1 month'
                )::date AS month_start
            )
            SELECT
                to_char(m.month_start, 'YYYY-MM') AS month,
                COALESCE(SUM(e.amount), 0)        AS total
            FROM months m
            LEFT JOIN expenses e
              ON e.user_id = :user_id
             AND e.spent_on >= m.month_start
             AND e.spent_on <  m.month_start + interval '1 month'
            GROUP BY m.month_start
            ORDER BY m.month_start
        """),
        {"user_id": current_user.id, "start": start, "end": end},
    ).all()

    return [MonthTotal(month=r.month, total=r.total) for r in rows]




@router.get("/budget-status", response_model=list[BudgetStatus])
def budget_status(
    month: str | None = Query(default=None, pattern=MONTH_PATTERN, description="Format: YYYY-MM"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    month = month or date.today().strftime("%Y-%m")
    _, start, next_start = month_bounds(month)

    rows = db.execute(
        text("""
            WITH spent AS (
                SELECT category_id, SUM(amount) AS spent
                FROM expenses
                WHERE user_id = :user_id
                  AND spent_on >= :start
                  AND spent_on <  :next_start
                GROUP BY category_id
            )
            SELECT
                b.id                                        AS budget_id,
                c.id                                        AS category_id,
                c.name                                      AS name,
                b.limit_amount                              AS limit_amount,
                COALESCE(s.spent, 0)                        AS spent,
                b.limit_amount - COALESCE(s.spent, 0)       AS remaining,
                ROUND(COALESCE(s.spent, 0) * 100.0 / b.limit_amount, 1) AS percent_used
            FROM budgets b
            JOIN categories c ON c.id = b.category_id
            LEFT JOIN spent s ON s.category_id = b.category_id
            WHERE b.user_id = :user_id
              AND b.month = :start
            ORDER BY percent_used DESC
        """),
        {"user_id": current_user.id, "start": start, "next_start": next_start},
    ).all()

    result = []
    for r in rows:
        percent = float(r.percent_used)
        if r.spent > r.limit_amount:
            status_label = "over_budget"
        elif percent >= WARNING_THRESHOLD:
            status_label = "warning"
        else:
            status_label = "ok"
        result.append(
            BudgetStatus(
                budget_id=r.budget_id,
                category_id=r.category_id,
                name=r.name,
                limit_amount=r.limit_amount,
                spent=r.spent,
                remaining=r.remaining,
                percent_used=percent,
                status=status_label,
            )
        )
    return result