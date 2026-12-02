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



6. Phase 1 — Project Setup (FastAPI + PostgreSQL in Docker)

Goal: get the API running and connected to the database. Verified with GET /health → 200 OK.

6.1 Project structure
expense-tracker/
├── app/
│   ├── __init__.py        ← makes "app" a Python package
│   ├── config.py          ← reads settings from .env
│   ├── database.py        ← DB engine, sessions, get_db()
│   └── main.py            ← FastAPI app + routes
├── .env                   ← real config/secrets — NEVER committed
├── .env.example           ← template of required keys — committed
├── docker-compose.yml     ← runs PostgreSQL
├── requirements.txt       ← Python dependencies
└── NOTES.md


6.2 Why a virtual environment (venv)?
Keeps this project's packages separate from other projects and from system Python.
Different projects can use different versions of the same library without conflicts.
requirements.txt lets anyone recreate the same environment: pip install -r requirements.txt.
On Windows PowerShell, activating may be blocked by the execution policy → fixed once with Set-ExecutionPolicy -Scope CurrentUser RemoteSigned.


6.3 Why run PostgreSQL in Docker instead of installing it?
One command (docker compose up -d) gives everyone the exact same Postgres version.
Nothing installed on my system; easy to delete and start fresh.
Same setup will be reused later for deployment (Phase 6).


6.4 .env vs .env.example
File	Used by	Committed?
.env	Docker Compose and the app actually read it	❌ Never — contains secrets
.env.example	Nobody at runtime — a template showing which keys are needed	✅ Yes
Python's .gitignore already excludes .env.
In real projects .env.example has placeholders (POSTGRES_PASSWORD=change_me), never real passwords.


6.5 Docker volumes — is my data safe?
volumes: pgdata stores the database files outside the container.
Container = laptop, volume = external hard drive.
docker compose down → removes the container, volume stays → data is safe.
docker compose down -v → also deletes the volume → data is gone permanently.
Only use -v when I deliberately want to wipe everything.


6.6 config.py — settings with pydantic-settings
BaseSettings loads values from environment variables / .env automatically.
database_url: str is required. If DATABASE_URL is missing, the app refuses to start (pydantic raises a ValidationError when Settings() is created).
This is fail fast — better to crash at startup with a clear error than fail on a user's request.
extra="ignore" → skip keys the app doesn't need (like POSTGRES_USER).
Why config outside code? Same code runs locally, in tests and in production — only .env changes.


6.7 database.py — engine, sessions, get_db()
Engine manages a connection pool — open connections that get reused, because opening a new connection for every request is slow.
pool_pre_ping=True → tests a connection before using it, so stale connections (e.g. after a DB restart) are replaced instead of causing errors.
Session = one unit of work with the database. SessionLocal is a factory that creates them.
get_db():
yield db hands the session to the endpoint and pauses get_db() while the request runs.
After the response, execution resumes and finally closes the session — even if the request crashed with an exception → no connection leaks.


6.8 main.py — FastAPI app and /health
@app.get("/health") → runs this function for GET /health.
Depends(get_db) = dependency injection: FastAPI calls get_db(), passes the session in, and cleans it up afterwards.
SELECT 1 = simplest possible query; if it works, the DB connection works.
Why /health? Deployment platforms and Docker ping it to check the app is alive and restart it if not.
uvicorn app.main:app --reload → "in app/main.py, run the object app"; --reload restarts on file save.


6.9 Things I noticed while running it
GET / → 404 because no route exists for / (correct behaviour).
GET /health. → 404 — routes match exactly; the extra dot makes it a different path.
Opening /docs also loads /openapi.json — FastAPI auto-generates an OpenAPI spec from my code, and the docs page is built from it.


6.10 Debugging story (good to tell in interviews)
Problem: docker compose up -d warned that POSTGRES_USER etc. were "not set", and docker ps showed nothing.
Investigation: docker ps -a showed the container had exited; docker logs expense_db showed Postgres refused to start without a password.
Cause: .env was empty — I had put the values only in .env.example.
Fix: filled .env, then docker compose down -v (to wipe the failed first-time setup) and docker compose up -d.
Lesson: read warnings carefully; docker ps -a and docker logs show why a container died.
6.11 Useful commands
powershell
docker compose up -d          # start containers in the background
docker compose down           # stop and remove containers (data kept)
docker compose down -v        # ...and delete volumes (data lost!)
docker ps                     # running containers
docker ps -a                  # all containers, including stopped
docker logs expense_db        # see a container's output/errors
uvicorn app.main:app --reload # run the API
git status                    # check .env and venv/ are NOT listed before committi