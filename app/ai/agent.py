import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from sqlalchemy.orm import Session

from app.ai.tools import build_tools
from app.config import settings

MAX_RETRIES = 2
SMALL_NUMBER_LIMIT = 12  # counts like "top 3" are allowed without a source
NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")
class AssistantNotConfigured(Exception):
    pass
FALLBACK_ANSWER = (
    "Sorry, I couldn't produce an answer I could verify against your data. "
    "Try asking about a specific month or category."
)

SYSTEM_PROMPT = """You are a spending assistant inside an expense tracker app.
Today is {today}. The current month is {month}. Amounts are in Indian rupees (₹).

Rules:
- Use the tools to get data. Never guess or invent numbers.
- Every number in your answer must be copied exactly from a tool result.
  Do not do your own arithmetic, rounding or estimating.
- If the tools don't provide the data needed, say so plainly.
- Only answer questions about the user's own spending, categories and budgets.
- Keep answers short: 1-4 sentences."""


class AgentState(MessagesState):
    retries: int
    unsupported: list[str]


# ---------- verification (pure functions, easy to test) ----------

def extract_numbers(text: str) -> set[Decimal]:
    numbers = set()
    for match in NUMBER_RE.findall(text):
        try:
            numbers.add(Decimal(match.replace(",", "")))
        except InvalidOperation:
            pass
    return numbers


def unsupported_numbers(answer: str, sources: list[str]) -> list[str]:
    """Numbers in the answer that appear in none of the sources."""
    allowed: set[Decimal] = set()
    for source in sources:
        allowed |= extract_numbers(source)

    bad = [
        n for n in extract_numbers(answer)
        if n not in allowed and not (n == n.to_integral_value() and n <= SMALL_NUMBER_LIMIT)
    ]
    return sorted(str(n) for n in bad)


# ---------- the graph ----------

def build_graph(db: Session, user_id: int):
    tools = build_tools(db, user_id)
    llm = ChatGoogleGenerativeAI(model=settings.gemini_model, api_key=settings.gemini_api_key)
    llm_with_tools = llm.bind_tools(tools)

    today = date.today()
    system = SystemMessage(SYSTEM_PROMPT.format(today=today.isoformat(), month=today.strftime("%Y-%m")))

    def agent(state: AgentState):
        return {"messages": [llm_with_tools.invoke([system, *state["messages"]])]}

    def verify(state: AgentState):
        answer = state["messages"][-1].text
        sources = [m.text for m in state["messages"] if isinstance(m, ToolMessage)]
        sources.append(state["messages"][0].text)  # the user's original question
        return {"unsupported": unsupported_numbers(answer, sources)}

    def route_after_verify(state: AgentState) -> Literal["done", "retry", "fallback"]:
        if not state["unsupported"]:
            return "done"
        if state["retries"] < MAX_RETRIES:
            return "retry"
        return "fallback"

    def retry(state: AgentState):
        feedback = HumanMessage(
            "Your answer used numbers that are not in any tool result: "
            f"{', '.join(state['unsupported'])}. Rewrite it using only numbers copied "
            "exactly from tool results. Call a tool if you need more data."
        )
        return {"messages": [feedback], "retries": state["retries"] + 1}

    def fallback(state: AgentState):
        return {"messages": [AIMessage(FALLBACK_ANSWER)]}

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(tools))
    graph.add_node("verify", verify)
    graph.add_node("retry", retry)
    graph.add_node("fallback", fallback)

    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: "verify"})
    graph.add_edge("tools", "agent")
    graph.add_conditional_edges(
        "verify", route_after_verify, {"done": END, "retry": "retry", "fallback": "fallback"}
    )
    graph.add_edge("retry", "agent")
    graph.add_edge("fallback", END)
    return graph.compile()


def ask(db: Session, user_id: int, question: str) -> dict:
    if not settings.gemini_api_key:
        raise AssistantNotConfigured("GEMINI_API_KEY is not set")

    final = build_graph(db, user_id).invoke(
        {"messages": [HumanMessage(question)], "retries": 0, "unsupported": []},
        {"recursion_limit": 25},
    )
    return {
        "answer": final["messages"][-1].text,
        "verified": not final["unsupported"],
        "retries": final["retries"],
        "tools_used": [m.name for m in final["messages"] if isinstance(m, ToolMessage)],
    }