from datetime import date
from sqlalchemy.orm import Session, joinedload





from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func

from app.database import get_db
from app.deps import get_current_user
from app.models import Expense, User
from app.routers.categories import get_owned_category
from app.schemas import ExpenseCreate, ExpenseOut, ExpensePage, ExpenseUpdate

router = APIRouter(prefix="/expenses", tags=["expenses"])


def get_owned_expense(db: Session, expense_id: int, user: User) -> Expense:
    expense = db.scalar(
        select(Expense).where(Expense.id == expense_id, Expense.user_id == user.id)
    )
    if expense is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found")
    return expense


@router.post("", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def create_expense(
    data: ExpenseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_owned_category(db, data.category_id, current_user)
    expense = Expense(user_id=current_user.id, **data.model_dump())
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense


@router.get("/{expense_id}", response_model=ExpenseOut)
def get_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_owned_expense(db, expense_id, current_user)


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    expense = get_owned_expense(db, expense_id, current_user)
    db.delete(expense)
    db.commit()




@router.get("", response_model=ExpensePage)
def list_expenses(
    from_date: date | None = Query(default=None, alias="from"),
    to_date: date | None = Query(default=None, alias="to"),
    category_id: int | None = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if from_date and to_date and from_date > to_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="'from' must be on or before 'to'",
        )

    filters = [Expense.user_id == current_user.id]
    if from_date:
        filters.append(Expense.spent_on >= from_date)
    if to_date:
        filters.append(Expense.spent_on <= to_date)
    if category_id is not None:
        filters.append(Expense.category_id == category_id)

    total = db.scalar(select(func.count()).select_from(Expense).where(*filters))

    items = db.scalars(
        select(Expense)
        .where(*filters)
        .options(joinedload(Expense.category))
        .order_by(Expense.spent_on.desc(), Expense.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()

    return {"items": items, "total": total, "page": page, "limit": limit}



@router.patch("/{expense_id}", response_model=ExpenseOut)
def update_expense(
    expense_id: int,
    data: ExpenseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    expense = get_owned_expense(db, expense_id, current_user)
    updates = data.model_dump(exclude_unset=True)

    for field in ("amount", "category_id", "spent_on"):
        if field in updates and updates[field] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"{field} cannot be null",
            )

    if "category_id" in updates:
        get_owned_category(db, updates["category_id"], current_user)

    for field, value in updates.items():
        setattr(expense, field, value)

    db.commit()
    db.refresh(expense)
    return expense