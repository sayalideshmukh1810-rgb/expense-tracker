# Expense Tracker with Analytics

![tests](https://github.com/sayalideshmukh1810-rgb/expense-tracker/actions/workflows/tests.yml/badge.svg)

A full-stack personal finance app: log expenses, set monthly budgets, see where the money goes, and ask questions
about your spending in plain English.

**[Open the live app](https://expense-tracker-web-zjg9.onrender.com)** and choose **Try the demo**, no sign-up needed.
It runs on free hosting, so the first visit can take about a minute to wake up.
You can also browse the [API docs](https://expense-tracker-djaw.onrender.com/docs).

![Dashboard](docs/dashboard.png)

| Ask AI | Budgets |
|---|---|
| ![AI assistant](docs/assistant.png) | ![Budgets](docs/budgets.png) |

## Features

- **Expenses and categories:** add, edit, delete and filter, with default categories created at sign-up
- **Budgets:** a monthly limit per category, with a warning at 80% and an over-budget alert
- **Analytics:** month-on-month change, category breakdown and six-month trend, computed in SQL
- **AI assistant:** answers questions using your own data, and checks its numbers before replying
- **Accounts:** Argon2 password hashing, JWT login and email verification
- **Demo mode:** each visitor gets a private account with sample data, deleted after a day

## How the AI assistant avoids made-up numbers

```mermaid
flowchart LR
    Q[Question] --> A[LLM agent]
    A -->|needs data| T[SQL-backed tools]
    T --> A
    A -->|draft answer| V{Is every number<br/>in the tool results?}
    V -->|yes| R[Reply]
    V -->|no, up to 2 retries| A
    V -->|still no| F[Say it can't verify]
```

- The model never does arithmetic. Totals come from SQL, and it can only quote them.
- A verification step compares the numbers in the draft with the tool results. Whole numbers up to 12 are allowed
  without a source, so phrases like "top 3" work.
- The user's ID comes from the login token and is never a tool argument, so the model can't request another
  person's data.

## Tech stack

| Part | Tools |
|---|---|
| Backend | FastAPI, SQLAlchemy, Alembic, Pydantic |
| Database | PostgreSQL (Neon) |
| AI | LangGraph, LangChain, Gemini |
| Frontend | React, Vite, Recharts |
| Testing and delivery | pytest, GitHub Actions, Docker, Render |

## Run it locally

You need Docker and Node.js.

```bash
git clone https://github.com/sayalideshmukh1810-rgb/expense-tracker.git
cd expense-tracker
cp .env.example .env            # then set JWT_SECRET_KEY to a long random string
docker compose up --build       # API at http://localhost:8000/docs
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev                     # app at http://localhost:5173
```

The AI assistant needs a `GEMINI_API_KEY` in `.env`. Everything else works without it.

## Tests

The tests run against a real PostgreSQL database, both locally and on GitHub Actions.

```bash
docker compose up -d db
docker compose exec db createdb -U expense_user expense_test    # first time only
pip install -r requirements-dev.txt
pytest
```

## Design decisions

- **`NUMERIC` for money, not `FLOAT`,** so amounts stay exact.
- **An index on `(user_id, spent_on)`** for the most common query: one user's expenses in a date range.
- **A category with expenses can't be deleted,** which protects spending history.
- **Another user's record returns 404, not 403,** so the API doesn't reveal that it exists.

More detail is in [Notes.md](Notes.md).
