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
git status                    # check .env and venv/ are NOT listed before committing
7. Phase 2 — SQLAlchemy Models + Alembic Migrations

Goal: turn the data model into real PostgreSQL tables, with constraints, managed by migrations.

7.1 ORM (SQLAlchemy)
An ORM maps Python classes to tables and Python objects to rows. Instead of INSERT INTO expenses ..., I write db.add(Expense(amount=250, ...)).
Pros: less repetitive SQL, parameterised queries (protection from SQL injection), type hints.
Con: it hides the SQL, so it's easy to write slow queries (e.g. many small queries in a loop) without noticing. That's why analytics (Phase 4) will use hand-written SQL.
7.2 Model details (app/models.py)
class Base(DeclarativeBase) → every model inherits from it; Base.metadata holds all tables (Alembic reads it).
Mapped[int] → Python type of the column; SQLAlchemy chooses the SQL type.
Mapped[str | None] → column is nullable. Without | None it's NOT NULL. Only note is nullable.
Decimal (Python) ↔ Numeric(12, 2) (SQL) → exact money values.
server_default=func.now() → Postgres fills in the timestamp, not Python — correct no matter how the row is inserted.
DateTime(timezone=True) → timestamps store their timezone (no IST/UTC mix-ups on a server).
unique=True on email → no duplicate accounts; Postgres auto-creates an index for UNIQUE columns.
CheckConstraint("amount > 0") → the database itself rejects bad data. The API validates too, but the DB is the last line of defence.
Named constraints (uq_..., ck_..., ix_...) → readable error messages, and Alembic can find them later.
7.3 NO ACTION vs RESTRICT (expenses.category_id)
Both block deleting a category that still has expenses.
RESTRICT checks immediately. NO ACTION (Postgres default) checks at the end of the statement.
Why it matters: deleting a user cascades to their categories and expenses. With RESTRICT, Postgres might try to delete a category before its expenses are gone → error. With NO ACTION the check runs after everything is deleted → passes.
So category_id has no ondelete → defaults to NO ACTION.
7.4 Migrations (Alembic)
What: a migration is a versioned script that changes the database schema (create a table, add a column, add an index). Version control for the database.
Why not just drop and recreate tables? That deletes all real data. Migrations change the schema in place, keep the data, can be reverted (downgrade), and make every developer's / server's database identical.
Setup: alembic init alembic, then in alembic/env.py:
config.set_main_option("sqlalchemy.url", settings.database_url) → URL from .env, password never in alembic.ini
target_metadata = Base.metadata → Alembic knows what the tables should look like
alembic revision --autogenerate -m "..." → compares models with the DB and writes a migration script. Always review it — autogenerate misses some things (e.g. renamed columns look like drop + add).
alembic upgrade head → apply all migrations up to the latest. alembic downgrade -1 → undo the last one.
alembic_version table → stores the current revision ID, so upgrade head only runs newer migrations.
down_revision → links each migration to the previous one (a chain, like Git commits). First migration = None.
Tables are created in dependency order (users → categories → budgets/expenses) and dropped in reverse.
7.5 PostgreSQL things I learned
id uses nextval('expenses_id_seq') → a sequence generates auto-increment IDs.
Default index type is B-tree — sorted, which is why the leftmost prefix rule applies.
Postgres auto-indexes PRIMARY KEY and UNIQUE columns, but NOT foreign keys.
categories.user_id, budgets.user_id, expenses.user_id are covered by other indexes that start with them.
expenses.category_id has no index → add it in Phase 4 as a second migration.
Tested constraints by hand in psql: duplicate email ❌, negative amount ❌, deleting a category with expenses ❌, deleting a user cascaded everything ✅.
7.6 Tools
psql: docker exec -it expense_db psql -U expense_user -d expense_db
\dt list tables · \d expenses describe table · \q quit
Long output opens a pager (less) → press q to exit. \pset pager off disables it.
LF vs CRLF: Linux ends lines with \n, Windows with \r\n. Git warned it would convert. .gitattributes with * text=auto eol=lf keeps everything LF (important since the app will run on Linux in Docker).
8. Phase 3A — Schemas + Authentication (register, login, /auth/me)

Goal: users can sign up, log in, and the API knows who is making each request. Tested in /docs: register → 201, duplicate email → 409, short password → 422, /auth/me with token → 200, without → 401.

8.1 New files
app/
├── schemas.py        ← Pydantic request/response shapes
├── security.py       ← password hashing + JWT create/decode
├── deps.py           ← get_current_user dependency
└── routers/
    ├── __init__.py
    └── auth.py       ← /auth/register, /auth/login, /auth/me

New packages: pyjwt, pwdlib[argon2], python-multipart (login form), pydantic[email] (EmailStr). New setting: JWT_SECRET_KEY in .env (placeholder change_me in .env.example).

8.2 Schemas vs models
Model (models.py) = shape of the database table.
Schema (schemas.py) = shape of the API request/response.
They differ on purpose: the table has password_hash (never sent out); signup takes password (never stored).
UserCreate (input) → validates email format and password length (8–128). Bad input → 422 before my code runs.
UserOut (output) has no password field, so it can't leak. response_model=UserOut filters every response.
from_attributes=True → Pydantic reads values directly from a SQLAlchemy object.
8.3 Password hashing (Argon2)
Never store passwords — store a one-way hash. At login, verify the attempt against the hash.
Argon2 ($argon2id$... in the DB) is the current recommended algorithm. It's deliberately slow and memory-heavy, so brute-forcing a leaked database is impractical.
The hash includes a random salt, so two users with the same password get different hashes.
8.4 JWT (JSON Web Token)
After login the server returns a signed token with {"sub": "<user_id>", "exp": <expiry>}.
The client sends it on every request: Authorization: Bearer <token>.
The server verifies the signature with JWT_SECRET_KEY. Change one character of the token → signature fails → 401.
exp → tokens expire (60 min); jwt.decode rejects expired tokens automatically.
algorithms=["HS256"] → only accept that algorithm (blocks attacks that change the algorithm in the token header).
A JWT is signed, not encrypted — anyone can read its contents, so never put secrets in it.
Any bad token (tampered/expired/garbage) → decode_access_token returns None → 401, no crash.
8.5 get_current_user — protecting endpoints
OAuth2PasswordBearer reads the Bearer token from the header (missing → 401 automatically).
get_current_user depends on get_db → dependencies can chain.
Also looks the user up in the DB, so a valid token for a deleted user is rejected.
Any endpoint becomes protected with one parameter: current_user: User = Depends(get_current_user).
8.6 Design decisions in /auth/register and /auth/login
409 Conflict for duplicate email (not 400).
Duplicates caught by the DB UNIQUE constraint (IntegrityError), not a "check first" query. Check-then-insert has a race condition: two signups at the same moment could both pass the check. The database constraint is the real guarantee.
flush() vs commit(): flush sends the INSERT so user.id exists, but nothing is permanent; commit saves the user and the 7 default categories in one transaction — all or nothing.
Emails lower-cased → Me@Test.com and me@test.com can't become two accounts.
Same error for wrong email and wrong password ("Incorrect email or password") → prevents user enumeration (an attacker finding out which emails are registered).
Login uses OAuth2PasswordRequestForm → the field is called username by the OAuth2 standard; users type their email.
Bearer header vs HttpOnly cookie: Bearer works with the /docs Authorize button and is simple for APIs. Cookies (what I used in DocuChat) are safer against XSS stealing the token in a browser app, but need CSRF protection. Could switch when building the React frontend.
8B. Phase 3B — Categories CRUD

Goal: users can list, create, rename and delete their own categories — and never touch anyone else's. Tested: list → 7 defaults alphabetically, create → 201, duplicate → 409, blank name → 422, rename → 200, delete → 204, user 2 editing user 1's category → 404, deleting a category with expenses → 409.

8B.1 Ownership checks (the most important idea)
Every query is scoped to the current user: WHERE id = :id AND user_id = :current_user_id.
Another user's category simply "doesn't exist" → 404, which also hides that it exists.
The bug this prevents is IDOR (Insecure Direct Object Reference) — fetching by id only and forgetting to check the owner. One of the most common real API security holes.
Written once in get_owned_category() and reused by PATCH and DELETE.
8B.2 Schema details
str_strip_whitespace=True → "  Food  " becomes "Food"; "   " becomes empty and fails min_length=1 → 422.
max_length=50 matches String(50) in the model → clear 422 instead of a database error.
Separate CategoryCreate / CategoryUpdate even though identical now → each can change independently later.
8B.3 Endpoint details
@router.get("") with prefix="/categories" → URL is /categories (avoids a redirect to /categories/).
response_model=list[CategoryOut] → each item in the list is filtered through the schema.
Duplicate names → UNIQUE (user_id, name) → IntegrityError → 409 (same race-condition idea as register).
DELETE → 204 No Content (no response body).
Deleting a category with expenses → the NO ACTION foreign key from Phase 2 blocks it → 409 with a helpful message. My schema design shows up as API behaviour.
Deleting a category cascades to its budgets (a budget for a deleted category is meaningless).
db.rollback() after IntegrityError is required — a failed commit leaves the session broken until rolled back.
8B.4 Debugging note
New endpoints didn't appear in /docs → the router wasn't registered. Saving a router file isn't enough: main.py must import it and call app.include_router(categories.router).
Also check the uvicorn terminal for import errors, and hard-refresh /docs (Ctrl+Shift+R).
8B.5 Fix: case-insensitive category names ("Food" = "food")
Problem: UNIQUE compares text exactly, so "Food" and "food" were both allowed.
Fix: replaced the constraint with a functional unique index on (user_id, lower(name)).
Lower-casing happens only inside the index — the name is still stored and shown as typed.
"food", "FOOD", "Food" all collide → IntegrityError → existing code returns 409. No API change needed.
In the model, the Index(...) sits outside the class because it refers to Category.name, which only exists once the class is defined.
Hand-written migration (alembic revision -m ..., no --autogenerate): autogenerate doesn't handle expression indexes like lower(name) well.
upgrade(): drop_constraint("uq_categories_user_name") → create_index(..., ["user_id", sa.text("lower(name)")], unique=True)
downgrade(): the exact reverse. Every migration should be reversible — tested with downgrade -1 then upgrade head.
Naming constraints in Phase 2 paid off: I could drop the old one by name.
Checked for existing duplicates first (GROUP BY user_id, lower(name) HAVING count(*) > 1), or the index would fail to build.
down_revision of the new migration = c32c34bc9577 → the migration chain.
8B.6 Fix: reject fake and throwaway emails at signup
Decided against an allowlist (only Gmail/Yahoo) — it would block college (@kiit.ac.in), work and other real emails.
Layers of email checking:
Format — EmailStr (already there)
Disposable blocklist — DISPOSABLE_DOMAINS set in app/email_rules.py (mailinator, yopmail, ...). A set gives instant lookups. Real products use a maintained list (e.g. disposable-email-domains package).
Deliverability — validate_email(..., check_deliverability=True) does a DNS lookup for MX records (does a mail server exist for this domain?).
(Future) Email verification via link/OTP — the only real proof the inbox exists.
Implemented with @field_validator("email") on UserCreate; runs after EmailStr; ValueError → 422 with my message.
rsplit("@", 1) → split at the last @ to get the domain safely.
Setting check_email_deliverability (default True) → can switch the DNS check off for tests/offline without code changes.
Existing accounts unaffected — only new registrations are checked.
8C. Phase 3C — Expenses CRUD

Goal: add, view, list (with filters + pagination), edit and delete expenses — only your own.

8C.1 Validation (ExpenseCreate / ExpenseUpdate)
amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2) → matches Numeric(12,2); rejects 0, negatives, 10.999 → 422.
spent_on can't be in the future (@field_validator). Edge case: date.today() uses the server's date — a server on UTC could reject an IST user's expense just after midnight.
Blank note → None (value or None after whitespace stripping).
Amounts come back as strings ("250.50"): Pydantic serialises Decimal as a string because JSON numbers are floats in many languages — that would reintroduce rounding errors.
8C.2 Security
user_id always comes from the token, never from the request body.
The category must also belong to the user → reuse get_owned_category() (404 otherwise).
get_owned_expense() → filter by id AND user_id (same IDOR protection as categories).
8C.3 IDs vs names
Users never type IDs — the frontend shows a dropdown of names (from GET /categories) and sends the ID.
IDs are stable (renaming doesn't break anything), exact and fast to look up.
Responses include the name: "category": {"id": 3, "name": "Food"} via a SQLAlchemy relationship (category: Mapped["Category"] = relationship()) + nested schema CategoryBrief. A relationship is Python-only → no migration needed.
8C.4 Listing: GET /expenses?from=&to=&category_id=&page=&limit=
Pagination: OFFSET (page-1)*limit LIMIT limit; limit capped at 100; response includes total so the frontend can show "page 2 of N".
alias="from" → from is a Python keyword, so the variable is from_date.
Filters built as a list, always starting with Expense.user_id == current_user.id; *filters unpacks into .where().
Uses the (user_id, spent_on) index designed in Phase 0.
Stable sort: ORDER BY spent_on DESC, id DESC — without the id tiebreaker, rows with the same date could come back in different orders and appear on two pages or none.
Two queries: one COUNT(*) for total, one for the page.
from > to → 422.
8C.5 The N+1 problem (common interview question)
Listing 20 expenses and loading each one's category separately = 1 + 20 = 21 queries.
options(joinedload(Expense.category)) → 1 query with a JOIN.
Matters little at 20 rows, hugely at 1,000.
8C.6 PATCH — "not sent" vs "sent as null"
data.model_dump(exclude_unset=True) → only the fields the client actually sent.
{"amount": 300} → change only the amount.
{"note": null} → clear the note.
amount, category_id, spent_on can't be null → 422 (otherwise the DB's NOT NULL would cause a 500).
If category_id changes, check the new category is owned too.
setattr(expense, field, value) → update whichever fields were sent.
8C.7 Debugging note
ImportError: cannot import name 'ExpenseCreate' from 'app.schemas' → the classes weren't saved in schemas.py.
Read tracebacks bottom-up: last line = the error; lines just above = where in my code it happened. Check: file saved → spelling → indentation (a class indented inside another class isn't top-level).
8D. Phase 4 — Analytics (raw SQL) + Budgets

Goal: dashboard data — monthly summary, spending by category, monthly trend, budgets and budget status. All analytics use hand-written SQL with text() and bind parameters (:user_id) → values are sent separately from the SQL, so user input can never run as SQL (SQL injection protection).

8D.1 Index on expenses.category_id
Postgres doesn't auto-index foreign keys; analytics group/filter by category constantly.
mapped_column(ForeignKey(...), index=True) → autogenerated migration → reviewed it and removed any lines touching the lower(name) index (autogenerate gets confused by expression indexes).
Commit prefix perf: for performance changes.
8D.2 GET /analytics/summary?month=YYYY-MM — this month vs last month
SUM(amount) FILTER (WHERE ...) → two totals in one query, one pass over the rows.
COALESCE(x, 0) → SUM of zero rows is NULL, not 0.
Half-open ranges: spent_on >= 1 Dec AND spent_on < 1 Jan → no need to know if a month has 28/30/31 days.
Outer WHERE user_id AND spent_on range → uses the (user_id, spent_on) index.
pattern=MONTH_PATTERN (regex) → 2026-13 → 422. Shared constant in schemas.py.
month_bounds() → (prev start, this start, next start); handles Jan→Dec of previous year and Dec→Jan of next year.
change_percent = None when last month was 0 (no dividing by zero).
.one() → aggregate queries always return exactly one row.
Tested by working out the expected numbers first, then comparing.
8D.3 GET /analytics/by-category?from=&to= — pie chart data
JOIN categories → get the name; GROUP BY c.id, c.name → one row per category; SUM, COUNT.
Window function: SUM(SUM(e.amount)) OVER () → the grand total on every row without collapsing rows → percentage = category total × 100.0 / grand total. OVER () = window is all rows (OVER (PARTITION BY ...) would split it into groups).
* 100.0 → forces decimal division. Table aliases e, c. ORDER BY total DESC → biggest first.
Defaults: 1st of this month → today. Categories with no spending don't appear (inner JOIN); a LEFT JOIN would show them at 0.
8D.4 GET /analytics/trend?months=6 — line chart data
Problem: plain GROUP BY month skips months with no spending → the chart would jump over them.
generate_series(start, end, interval '1 month') → Postgres generates every month.
CTE (WITH months AS (...)) → names a sub-result so the main query is readable.
LEFT JOIN expenses + COALESCE(SUM(...), 0) → every month kept, empty ones = 0.
⚠️ LEFT JOIN trap: filters on the right table (e.user_id = :user_id) go in ON, not WHERE. In WHERE they remove the NULL rows after the join → behaves like an inner JOIN → empty months vanish.
shift_month() → month arithmetic via year * 12 + month, handles year boundaries.
to_char(month_start, 'YYYY-MM') → chart labels. months limited to 1–24.
8D.5 Budgets — PUT /budgets (upsert), GET /budgets?month=, DELETE /budgets/{id}
One budget per (user, category, month) — enforced by uq_budgets_user_cat_month from Phase 2.
Upsert: INSERT ... ON CONFLICT (...) DO UPDATE SET limit_amount = EXCLUDED.limit_amount
pg_insert (Postgres-specific insert) + on_conflict_do_update(constraint="uq_budgets_user_cat_month")
excluded = the row I tried to insert. .returning(Budget.id) → get the ID in the same statement.
One atomic statement → no race condition (vs "check if exists, then insert or update").
PUT, not POST → PUT is idempotent: sending the same request twice gives the same result (setting 1000 → 1200 updates the same budget, same ID). POST twice could create two records.
Client sends "2026-12"; DB stores the first of the month (2026-12-01).
Category ownership check, joinedload for the name, user_id in every query — same patterns as before.
8D.6 GET /analytics/budget-status?month= — "₹950 of ₹1200 used"
Aggregate first, then join: CTE spent = one total per category for the month, then budgets JOIN categories LEFT JOIN spent.
Joining raw expense rows first and grouping later is harder to read and risks fan-out (rows multiplying when more "many" tables are joined → totals counted twice).
LEFT JOIN spent → budgets with no spending still appear at 0%.
Status: over_budget if spent > limit (compared on amounts, not the rounded %), warning if ≥ 80%, else ok.
WARNING_THRESHOLD = 80 → a named constant, not a magic number.
Literal["ok", "warning", "over_budget"] → status can only be one of those strings.
No division-by-zero risk: the CHECK constraint limit_amount > 0 guarantees it.
remaining goes negative when over budget. ORDER BY percent_used DESC → closest to the limit first.
Tested the boundary (exactly 80.0% → warning) — boundaries are where bugs hide.
9. Interview Answers (practise saying these aloud)

"Walk me through a request to GET /health."

Uvicorn receives the request; FastAPI matches the path /health to my health() function.
The function has db: Session = Depends(get_db), so FastAPI first calls get_db().
get_db() creates a session from the connection pool and yields it — the session is passed into health() as db, and get_db() pauses.
health() runs SELECT 1; if it works, it returns {"status": "ok"} and FastAPI sends a 200 response.
Then get_db() resumes and the finally block closes the session — even if health() had raised an error.

"What is a database migration? Why not just recreate the tables?" A migration is a versioned script that changes the schema step by step — version control for the database. Recreating tables would delete all existing data. Migrations change the schema in place, keep the data, can be rolled back, and make sure every environment has the same schema. I used Alembic: autogenerate a script from my models, review it, then upgrade head. Alembic tracks the current version in alembic_version.

"Tell me about a bug you debugged."

Problem: docker compose up printed warnings that POSTGRES_USER etc. were "not set", and docker ps showed no running container.
Investigation: docker ps -a showed the container had exited. docker logs expense_db showed Postgres refused to start without a password.
Cause: I'd put the values in .env.example (the committed template), but .env — the file Docker actually reads — was empty.
Fix: filled .env, ran docker compose down -v to wipe the failed first-time setup, then up -d again.
Lesson: read warnings carefully, and use docker ps -a + docker logs to find out why a container died.

"What is an ORM? One advantage, one disadvantage." An ORM maps Python classes to database tables and objects to rows, so I work with Python objects instead of writing SQL by hand. Advantage: less repetitive code, and parameterised queries protect against SQL injection. Disadvantage: it hides the SQL, so it's easy to write inefficient queries without noticing — for heavy analytics I'd write the SQL myself.

"How does authentication work in your project?" Passwords are hashed with Argon2 — I never store the real password. On login, I verify the password against the hash and return a JWT signed with a secret key, containing the user ID and an expiry time. The client sends it as a Bearer token on every request. A FastAPI dependency, get_current_user, verifies the signature and expiry, loads the user from the database, and returns 401 if anything is wrong — so protecting an endpoint is one line. I also return the same error for a wrong email or wrong password to prevent user enumeration, and rely on the database's UNIQUE constraint for duplicate emails to avoid a race condition.

"What's the most interesting SQL you wrote in this project?" The monthly trend. A plain GROUP BY skips months with no spending, so the chart would jump over them. I used generate_series in a CTE to generate every month, then LEFT JOINed expenses and used COALESCE to turn empty months into zero. The catch is that the user filter has to go in the ON clause — if you put it in WHERE, it removes the empty months again and the LEFT JOIN behaves like an inner join. I also used a window function, SUM(SUM(amount)) OVER (), to get each category's percentage of the total in a single query.

"What's the difference between PUT and POST?" POST creates a new resource, and sending it twice can create two. PUT means "make it so" — it's idempotent, so sending the same request twice gives the same result. I used PUT for budgets, backed by a Postgres upsert (INSERT ... ON CONFLICT DO UPDATE) on the unique (user, category, month) constraint, which is atomic, so there's no race condition.

10. Open Questions (to decide later)
Logout with JWT: tokens are stateless, so "logout" today just means the client deletes the token. To invalidate a token server-side I'd need a denylist or short-lived access tokens + refresh tokens.
Should deleting a category offer "move expenses to another category" in one step?
11. Learning Log
Date	What I learned
2026-12-02	Data model design, indexes, FK delete rules, REST API conventions
2026-12-02	Docker Compose, .env config, SQLAlchemy engine/sessions, dependency injection, debugged empty .env with docker logs
2026-12-02	SQLAlchemy models, constraints, NO ACTION vs RESTRICT, Alembic migrations, psql, LF vs CRLF
2026-12-03	Revision test: quiz 90%. To re-practise aloud: the /health request flow and the debugging story
2026-12-03	Phase 3A: Pydantic schemas, Argon2 hashing, JWT, get_current_user, 409 vs race conditions, flush vs commit, user enumeration
2026-12-03	Phase 3B: categories CRUD, ownership checks / IDOR, 204, rollback after IntegrityError, router registration
2026-12-03	Fixes: case-insensitive unique index + hand-written reversible migration; disposable/MX email checks
2026-12-04	Phase 3C: expense validation, relationships + nested schemas, pagination, stable sort, N+1 + joinedload, PATCH with exclude_unset
2026-12-08	Phase 4: category_id index, FILTER, COALESCE, window functions, CTEs, generate_series, LEFT JOIN trap, upsert/idempotency, aggregate-then-join