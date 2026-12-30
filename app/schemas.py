from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.config import settings
from app.email_rules import DISPOSABLE_DOMAINS
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$" 

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def email_must_be_real(cls, value: str) -> str:
        domain = value.rsplit("@", 1)[1].lower()
        if domain in DISPOSABLE_DOMAINS:
            raise ValueError("Disposable email addresses are not allowed")
        if settings.check_email_deliverability:
            try:
                validate_email(value, check_deliverability=True)
            except EmailNotValidError:
                raise ValueError("This email domain cannot receive mail")
        return value


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    is_verified: bool
    is_demo: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"



class CategoryCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=50)


class CategoryUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=50)


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime

class ExpenseCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    category_id: int
    spent_on: date
    note: str | None = Field(default=None, max_length=500)

    @field_validator("spent_on")
    @classmethod
    def not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("Date cannot be in the future")
        return value

    @field_validator("note")
    @classmethod
    def empty_note_to_none(cls, value: str | None) -> str | None:
        return value or None


class CategoryBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str



class ExpenseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    amount: Decimal
    category: CategoryBrief
    spent_on: date
    note: str | None
    created_at: datetime


class ExpensePage(BaseModel):
    items: list[ExpenseOut]
    total: int
    page: int
    limit: int



class ExpenseUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    category_id: int | None = None
    spent_on: date | None = None
    note: str | None = Field(default=None, max_length=500)

    @field_validator("spent_on")
    @classmethod
    def not_in_future(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("Date cannot be in the future")
        return value

    @field_validator("note")
    @classmethod
    def empty_note_to_none(cls, value: str | None) -> str | None:
        return value or None


class MonthlySummary(BaseModel):
    month: str
    total: Decimal
    previous_month_total: Decimal
    change_percent: float | None
    expense_count: int

class CategorySpending(BaseModel):
    category_id: int
    name: str
    total: Decimal
    expense_count: int
    percent: float


class CategoryBreakdown(BaseModel):
    from_date: date
    to_date: date
    total: Decimal
    categories: list[CategorySpending]


class MonthTotal(BaseModel):
    month: str
    total: Decimal


class BudgetSet(BaseModel):
    category_id: int
    month: str = Field(pattern=MONTH_PATTERN, description="Format: YYYY-MM")
    limit_amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class BudgetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: CategoryBrief
    month: date
    limit_amount: Decimal



class BudgetStatus(BaseModel):
    budget_id: int
    category_id: int
    name: str
    limit_amount: Decimal
    spent: Decimal
    remaining: Decimal
    percent_used: float
    status: Literal["ok", "warning", "over_budget"]

class VerifyEmailRequest(BaseModel):
    email: EmailStr
    code: str = Field(pattern=r"^\d{6}$")


class ResendCodeRequest(BaseModel):
    email: EmailStr


class MessageOut(BaseModel):
    message: str




class AskRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=500)


class AskResponse(BaseModel):
    answer: str
    verified: bool
    tools_used: list[str]