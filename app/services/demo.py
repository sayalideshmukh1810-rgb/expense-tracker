"""Temporary demo accounts, so visitors can try the app without signing up.

Each visitor gets their own account, so one person's edits never affect another's.
"""
import random
import secrets
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import DEMO_EMAIL_SUFFIX, Budget, Category, Expense, User
from app.security import hash_password
from app.services.analytics import shift_month

DEMO_LIFETIME = timedelta(hours=24)
MAX_DEMO_USERS = 200
MONTHS_OF_DATA = 6

# category: (expenses per month, lowest ₹, highest ₹, notes)
SAMPLE_SPENDING = {
    "Food": (9, 120, 900, ["Groceries", "Lunch with friends", "Chai and snacks", "Dinner out"]),
    "Transport": (6, 60, 450, ["Auto", "Metro card", "Cab home", "Petrol"]),
    "Shopping": (2, 500, 2800, ["Clothes", "Headphones", "Books"]),
    "Bills": (3, 350, 1600, ["Electricity", "Mobile recharge", "Wi-Fi"]),
    "Entertainment": (2, 199, 900, ["Movie", "Streaming subscription", "Concert"]),
    "Health": (1, 250, 1200, ["Pharmacy", "Gym"]),
    "Other": (1, 100, 700, ["Gift", "Stationery"]),
}


class DemoLimitReached(Exception):
    pass


class DemoQuota:
    """Caps AI questions from demo users, because each one costs an LLM call.

    Counts are kept in memory: enough for one server process, and reset on restart.
    """

    def __init__(self, per_user: int = 8, per_day: int = 100):
        self.per_user = per_user
        self.per_day = per_day
        self._day: date | None = None
        self._counts: dict[int, int] = defaultdict(int)

    def allow(self, user_id: int) -> bool:
        today = date.today()
        if self._day != today:
            self._day = today
            self._counts.clear()
        if self._counts[user_id] >= self.per_user or sum(self._counts.values()) >= self.per_day:
            return False
        self._counts[user_id] += 1
        return True


demo_quota = DemoQuota()


def delete_expired_demo_users(db: Session) -> None:
    cutoff = datetime.now(timezone.utc) - DEMO_LIFETIME
    db.execute(
        delete(User).where(User.email.endswith(DEMO_EMAIL_SUFFIX), User.created_at < cutoff)
    )


def sample_expenses(user_id: int, category_ids: dict[str, int], today: date) -> list[Expense]:
    rng = random.Random(7)  # fixed seed: every demo starts with the same data
    expenses = []
    for offset in range(MONTHS_OF_DATA):
        start = shift_month(today, -offset)
        days = (shift_month(start, 1) - start).days
        for name, (count, low, high, notes) in SAMPLE_SPENDING.items():
            for _ in range(count):
                spent_on = start + timedelta(days=rng.randrange(days))
                amount = Decimal(rng.randint(low, high))
                note = rng.choice(notes)
                if spent_on <= today:
                    expenses.append(Expense(
                        user_id=user_id, category_id=category_ids[name],
                        amount=amount, spent_on=spent_on, note=note,
                    ))
    # Early in a month the random days may all be in the future. Keep the dashboard non-empty.
    expenses.append(Expense(
        user_id=user_id, category_id=category_ids["Food"],
        amount=Decimal("240"), spent_on=today, note="Breakfast",
    ))
    return expenses


def sample_budgets(
    user_id: int, category_ids: dict[str, int], expenses: list[Expense], today: date
) -> list[Budget]:
    """Budgets sized so the demo shows an over-budget, a warning and an ok status."""
    month = today.replace(day=1)
    budgets = []
    for name, used in {"Food": Decimal("0.88"), "Transport": Decimal("0.55"), "Shopping": Decimal("1.15")}.items():
        spent = sum(
            (e.amount for e in expenses if e.category_id == category_ids[name] and e.spent_on >= month),
            Decimal("0"),
        )
        limit = max((spent / used).quantize(Decimal("1")), Decimal("500"))
        budgets.append(Budget(
            user_id=user_id, category_id=category_ids[name], month=month, limit_amount=limit,
        ))
    return budgets


def create_demo_user(db: Session, today: date | None = None) -> User:
    today = today or date.today()
    delete_expired_demo_users(db)
    active = db.scalar(
        select(func.count()).select_from(User).where(User.email.endswith(DEMO_EMAIL_SUFFIX))
    )
    if active >= MAX_DEMO_USERS:
        db.commit()
        raise DemoLimitReached

    user = User(
        email=f"demo-{secrets.token_hex(8)}{DEMO_EMAIL_SUFFIX}",
        password_hash=hash_password(secrets.token_urlsafe(32)),  # nobody knows it: token access only
        is_verified=True,
    )
    db.add(user)
    db.flush()

    categories = [Category(user_id=user.id, name=name) for name in SAMPLE_SPENDING]
    db.add_all(categories)
    db.flush()
    category_ids = {c.name: c.id for c in categories}

    expenses = sample_expenses(user.id, category_ids, today)
    db.add_all(expenses)
    db.add_all(sample_budgets(user.id, category_ids, expenses, today))
    db.commit()
    return user
