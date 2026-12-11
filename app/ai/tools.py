import re
from datetime import date

from langchain_core.tools import BaseTool, tool
from sqlalchemy.orm import Session

from app.schemas import MONTH_PATTERN
from app.services import analytics as service


def _bad_month(month: str) -> dict | None:
    if not re.fullmatch(MONTH_PATTERN, month):
        return {"error": f"Invalid month {month!r}. Use YYYY-MM, e.g. 2026-11."}
    return None


def build_tools(db: Session, user_id: int) -> list[BaseTool]:
    """Create the AI tools for ONE user.

    user_id is captured here from the authenticated request.
    It is never a tool argument, so the LLM cannot see or change it.
    """

    @tool(parse_docstring=True)
    def spending_summary(month: str) -> dict:
        """Get total spending for one month, the previous month's total,
        the percent change, and the number of expenses.

        Args:
            month: Month in YYYY-MM format, e.g. "2026-11".
        """
        if error := _bad_month(month):
            return error
        return service.get_monthly_summary(db, user_id, month).model_dump(mode="json")

    @tool(parse_docstring=True)
    def spending_by_category(from_date: str, to_date: str) -> dict:
        """Get spending per category between two dates (inclusive),
        with each category's total, expense count and percent of the total.

        Args:
            from_date: Start date in YYYY-MM-DD format.
            to_date: End date in YYYY-MM-DD format.
        """
        try:
            start, end = date.fromisoformat(from_date), date.fromisoformat(to_date)
            return service.get_spending_by_category(db, user_id, start, end).model_dump(mode="json")
        except ValueError as exc:
            return {"error": str(exc)}

    @tool(parse_docstring=True)
    def budget_status(month: str) -> dict:
        """Get every budget for one month: the limit, amount spent, amount remaining,
        percent used, and status (ok, warning, or over_budget).

        Args:
            month: Month in YYYY-MM format, e.g. "2026-11".
        """
        if error := _bad_month(month):
            return error
        budgets = service.get_budget_status(db, user_id, month)
        return {"month": month, "budgets": [b.model_dump(mode="json") for b in budgets]}

    return [spending_summary, spending_by_category, budget_status]