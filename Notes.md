Expense Tracker — Project Notes

My design decisions and learnings while building this project. For each decision I note: what it is, why I chose it, and what the alternative was.

1. Project Goal

A personal expense tracker where users can log expenses, set monthly budgets per category, and see analytics (monthly totals, category breakdown, trends). Later: ask questions in plain English like "How much did I spend on food in November?" using an LLM with tool calling.

Stack: FastAPI (Python) · PostgreSQL · SQLAlchemy + Alembic · Docker · GitHub Actions · React

2. MVP Features
Register / login / logout
Add, edit, delete, list expenses (amount, category, date, note)
Filter expenses by date range and category
Monthly summary — total spent, top categories
Monthly budget per category, with a warning at 80% usage
3. Data Model
users
  id (PK), email (unique), password_hash, created_at

categories
  id (PK), user_id (FK → users), name, created_at
  UNIQUE(user_id, name)

expenses
  id (PK), user_id (FK → users), category_id (FK → categories),
  amount NUMERIC(12,2), spent_on DATE, note TEXT, created_at
  INDEX(user_id, spent_on)

budgets
  id (PK), user_id (FK), category_id (FK), month DATE, limit_amount NUMERIC(12,2)
  UNIQUE(user_id, category_id, month)


4. Design Decisions
4.1 Why NUMERIC for money, not FLOAT?
FLOAT stores numbers in binary, and many decimals (like 0.1) can't be stored exactly. Example: in Python, 0.1 + 0.2 = 0.30000000000000004.
When adding thousands of expenses, these small errors add up.
NUMERIC(12,2) stores exact decimal values — up to 12 digits, 2 after the decimal point.
Alternative: store amounts as integers in paise (₹10.50 → 1050). Also exact, but less readable.


4.2 Why do categories have a user_id?
Each user can create their own categories ("Chai", "Gym") without affecting other users.
A global list would mean either nobody can add custom categories, or everyone sees everyone's.
UNIQUE(user_id, name) → one user can't create "Food" twice, but two users can both have "Food".
Trade-off: every new user needs default categories → create them automatically at signup.


4.3 Why an index on (user_id, spent_on)?
Without an index, Postgres scans every row to find matches (slow on large tables).
An index lets it jump directly to the right rows — like the index at the back of a book.
The most common query in the app is "my expenses in this date range": WHERE user_id = ? AND spent_on BETWEEN ? AND ? → this index makes it fast.
Column order matters (leftmost prefix rule): like a phone book sorted by last name, then first name.
Works for: user_id alone, or user_id + spent_on
Doesn't help: spent_on alone


4.4 What happens on delete? (CASCADE vs RESTRICT vs SET NULL)
CASCADE — deleting the parent also deletes all child rows.
RESTRICT — blocks the delete if child rows exist.
SET NULL — keeps child rows but sets the foreign key to NULL.

My choices:

Deleting a category → RESTRICT. Cascading would silently wipe out financial history. The API should say "this category has N expenses — move them first."
Deleting a user → CASCADE. If the account is gone, their data should go too (privacy).
5. API Design

REST rules I'm following:

URLs are nouns, HTTP methods are the verbs → POST /expenses, not /add-expense
GET read · POST create · PATCH partial update · PUT create-or-replace · DELETE remove
Status codes: 200 OK · 201 Created · 204 Deleted · 401 Not logged in · 404 Not found · 422 Invalid input
If a user asks for someone else's expense → return 404, not 403 (403 would reveal that the record exists)
AUTH
POST   /auth/register
POST   /auth/login
POST   /auth/logout
GET    /auth/me

CATEGORIES
GET    /categories
POST   /categories
PATCH  /categories/{id}
DELETE /categories/{id}          ← RESTRICT if it has expenses

EXPENSES
GET    /expenses?from=&to=&category_id=&page=&limit=
POST   /expenses
GET    /expenses/{id}
PATCH  /expenses/{id}
DELETE /expenses/{id}

BUDGETS
GET    /budgets?month=2026-12
PUT    /budgets                  ← create-or-update for a category + month
DELETE /budgets/{id}

ANALYTICS
GET    /analytics/summary?month=2026-12
GET    /analytics/by-category?from=&to=
GET    /analytics/trend?months=6
GET    /analytics/budget-status?month=2026-12

Why pagination? A user with 5,000 expenses shouldn't get all of them in one response — slow for the server, the network and the browser.