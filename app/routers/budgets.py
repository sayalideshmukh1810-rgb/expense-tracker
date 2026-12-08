from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import get_current_user
from app.models import Budget, User
from app.routers.categories import get_owned_category
from app.schemas import MONTH_PATTERN, BudgetOut, BudgetSet

router = APIRouter(prefix="/budgets", tags=["budgets"])


def month_to_date(month: str) -> date:
    year, mon = map(int, month.split("-"))
    return date(year, mon, 1)


@router.put("", response_model=BudgetOut)
def set_budget(
    data: BudgetSet,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_owned_category(db, data.category_id, current_user)

    stmt = pg_insert(Budget).values(
        user_id=current_user.id,
        category_id=data.category_id,
        month=month_to_date(data.month),
        limit_amount=data.limit_amount,
    )
    stmt = stmt.on_conflict_do_update(
        constraint="uq_budgets_user_cat_month",
        set_={"limit_amount": stmt.excluded.limit_amount},
    ).returning(Budget.id)

    budget_id = db.scalar(stmt)
    db.commit()
    return db.scalar(
        select(Budget).options(joinedload(Budget.category)).where(Budget.id == budget_id)
    )


@router.get("", response_model=list[BudgetOut])
def list_budgets(
    month: str | None = Query(default=None, pattern=MONTH_PATTERN),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    month_start = month_to_date(month) if month else date.today().replace(day=1)
    return db.scalars(
        select(Budget)
        .options(joinedload(Budget.category))
        .where(Budget.user_id == current_user.id, Budget.month == month_start)
        .order_by(Budget.id)
    ).all()


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(
    budget_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    budget = db.scalar(
        select(Budget).where(Budget.id == budget_id, Budget.user_id == current_user.id)
    )
    if budget is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found")
    db.delete(budget)
    db.commit()