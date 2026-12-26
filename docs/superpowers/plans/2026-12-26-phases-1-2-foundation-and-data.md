# Foundation and Data (Phases 1–2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A running FastAPI + Next.js + PostgreSQL + Redis project with a reproducible synthetic company whose headline totals reconcile exactly.

**Architecture:** One repository. FastAPI alone touches the database (SQLAlchemy 2, Alembic). A pure generator builds the dataset in memory, a loader writes it, and one metrics module defines every headline number.

**Tech Stack:** Python 3.13, FastAPI, SQLAlchemy 2, Alembic, pydantic-settings, psycopg 3, pytest, ruff; Next.js (App Router), TypeScript, Tailwind CSS, ESLint, Playwright; PostgreSQL 17 with pgvector, Redis 7, Docker Compose.

**Spec:** `docs/superpowers/specs/2026-12-26-executive-dashboard-design.md` (requirements: `docs/source/`)

## Global Constraints

- Secrets only in `.env`; `.env.example` holds names with no real values. LLM variables: `GEMINI_API_KEY`, `GEMINI_MODEL`.
- Currency INR, money as `Numeric(14,2)` / `Decimal`, never float.
- Data runs 2025-01-01 to 2026-12-26. As-of date `2026-12-26`. Seed `20261226`.
- Regions: North, South, East, West India, UAE, Singapore, United Kingdom.
- Synthetic data only. No real people or companies.
- Dates in periods are inclusive; calendar days are Asia/Kolkata.
- Pin exact versions (`backend/requirements.lock`, `frontend/package-lock.json`) and list them in `docs/versions.md`.
- Docker Desktop must be running from Task 3. Commits are local; nothing is pushed.
- Backend commands run from `backend/`, frontend commands from `frontend/`.

## Review Focus

1. A period with no closed leads: conversion rate is empty (`None`), not 0 and not a crash. (Task 9)
2. A period whose start is after its end: rejected with a clear error. (Task 9)
3. Seeding a database that already has data: same result, no duplicates. (Task 7)
4. Database or Redis down: readiness says which, without leaking the connection string. (Task 3)
5. Records on the first and last day of a period, including late-night calls: counted once, in the Kolkata date. (Task 9)

---

## Phase 1: repository and architecture

### Task 1: Backend skeleton

**Files:** Create `.gitignore`, `backend/pyproject.toml`, `backend/requirements.lock`, `backend/app/{__init__,main}.py`, `backend/app/core/config.py`, `backend/tests/test_health.py`

**Interfaces:** Produces `create_app() -> FastAPI`; `get_settings() -> Settings` with `database_url: str`, `redis_url: str`, `gemini_api_key: str | None`, `gemini_model: str | None`.

- [ ] Run `git init` at the root; ignore `.env`, `.venv`, `node_modules`, `.next`, `__pycache__`, test reports.
- [ ] Write the failing test:

```python
def test_live():
    r = TestClient(create_app()).get("/health/live")
    assert r.status_code == 200 and r.json() == {"status": "ok"}
```

- [ ] Create `.venv`, install, run `.venv\Scripts\python -m pytest`. Expected: FAIL, `create_app` not found.
- [ ] Implement settings and app; freeze to `requirements.lock`.
- [ ] Run pytest and `.venv\Scripts\python -m ruff check .`. Expected: both pass.
- [ ] Commit `feat: backend skeleton`.

### Task 2: Frontend skeleton

**Files:** Create `frontend/` with `create-next-app` (TypeScript, Tailwind, ESLint, App Router, `src/`), `frontend/src/lib/api.ts`, `frontend/playwright.config.ts`, `frontend/tests/smoke.spec.ts`

**Interfaces:** Produces `apiGet<T>(path: string): Promise<T>`, base URL from `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`), throwing `ApiError { status: number; message: string }`.

- [ ] Write the failing test: `/` shows the heading `Executive Intelligence Dashboard` and, with no backend running, the text `Backend unavailable`.
- [ ] Run `npx playwright test`. Expected: FAIL.
- [ ] Implement the page: it calls `/health/live` and shows `Backend connected` or `Backend unavailable`.
- [ ] Run `npx playwright test`, `npm run lint`, `npm run build`. Expected: all pass.
- [ ] Commit `feat: frontend skeleton`.

### Task 3: Services, readiness, CI and setup docs

**Files:** Create `infra/docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`, `.env.example`, `.github/workflows/ci.yml`, `README.md`, `docs/architecture.md`, `docs/versions.md`, `backend/app/api/health.py`; modify `main.py`, `test_health.py`

**Interfaces:** Produces `GET /health/ready` → `{"status": "ok"|"degraded", "checks": {"database": bool, "redis": bool}}`, HTTP 200 or 503. Compose services `db` (image `pgvector/pgvector:pg17`, host port 5433), `redis` (`redis:7-alpine`, 6379), `backend` (8000), `frontend` (3000). Databases `eid` and `eid_test`. CORS allows `http://localhost:3000`.

- [ ] Write the failing test:

```python
def test_ready_reports_down_database(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:s3cret@localhost:1/x")
    get_settings.cache_clear()
    r = TestClient(create_app()).get("/health/ready")
    assert r.status_code == 503 and r.json()["checks"]["database"] is False
    assert "s3cret" not in r.text
```

- [ ] Run pytest. Expected: FAIL with 404.
- [ ] Implement the route (2-second connect timeouts) and the files above. CI runs ruff, pytest (with `db` and `redis` services), lint, build and Playwright.
- [ ] Run `docker compose --env-file .env -f infra/docker-compose.yml up -d --build`. Expected: `/health/ready` returns 200 and `http://localhost:3000` shows `Backend connected`.
- [ ] Run pytest. Expected: PASS. Commit `feat: compose, readiness and CI`.
- [ ] Write the Phase 1 report (the items under "End-of-phase report" in the blueprint) to `docs/reports/phase-1.md`.

## Phase 2: database and synthetic data

All tables have an integer `id` primary key, assigned by the generator so IDs are stable. `*_id` columns are indexed foreign keys. Date columns used in period filters are indexed. Status columns have CHECK constraints.

### Task 4: Organisation schema

**Files:** Create `backend/app/db/{base,session}.py`, `backend/app/db/models/org.py`, `backend/app/db/migrations/`, `backend/tests/{conftest,test_schema_org}.py`

**Interfaces:** Produces `Base`, `get_session() -> Iterator[Session]`, a pytest fixture `db: Session` on a freshly migrated `eid_test`, and:

| Table | Columns |
|---|---|
| `departments` | code (unique), name |
| `teams` | department_id, region_id (nullable, added in Task 5), name |
| `employees` | department_id, team_id (nullable), code (unique), name, job_title, hired_on, left_on (nullable), monthly_cost |
| `users` | email (unique), password_hash (nullable until Phase 3), role, employee_id (nullable), department_id (nullable), active |
| `attendance` | employee_id, day, status (`present`, `absent`, `leave`), hours; unique (employee_id, day) |
| `tasks` | employee_id, title, assigned_on, due_on, completed_on (nullable), effort_hours |
| `targets` | employee_id, month, metric (`calls`, `wins`, `revenue`), value; unique (employee_id, month, metric) |

`role` is one of `md`, `finance_manager`, `sales_manager`, `marketing_manager`, `hr_manager`, `department_manager`, `analyst`.

- [ ] Write failing tests: a duplicate attendance day raises `IntegrityError`; an employee with an unknown department raises `IntegrityError`.
- [ ] Run them. Expected: FAIL on import.
- [ ] Implement models and the first Alembic migration.
- [ ] Run pytest, then `alembic downgrade base` and `alembic upgrade head`. Expected: all succeed. Commit `feat: organisation schema`.

### Task 5: Sales and marketing schema

**Files:** Create `backend/app/db/models/sales.py`, a migration, `backend/tests/test_schema_sales.py`

| Table | Columns |
|---|---|
| `regions` | code (unique: `NORTH`, `SOUTH`, `EAST`, `WEST`, `AE`, `SG`, `GB`), name, country_iso_numeric |
| `channels` | code (unique), name |
| `campaigns` | channel_id, region_id, name, starts_on, ends_on, budget |
| `leads` | region_id, campaign_id (nullable), owner_employee_id, created_on, status (`open`, `won`, `lost`), qualified_on (nullable), closed_on (nullable), lost_reason (nullable) |
| `calls` | lead_id, employee_id, called_at (timestamptz), connected, duration_seconds, outcome, is_cold |
| `follow_ups` | lead_id, employee_id, due_on, done_on (nullable), note |
| `deals` | lead_id (unique), employee_id, won_on, amount |

- [ ] Write failing tests: a `won` lead without `closed_on` is rejected; a second deal for one lead is rejected; an `open` lead with `closed_on` is rejected.
- [ ] Run (FAIL), implement models and migration, run (PASS).
- [ ] Commit `feat: sales and marketing schema`.

### Task 6: Finance, publicity and governance schema

**Files:** Create `backend/app/db/models/{finance,publicity,governance}.py`, a migration (runs `CREATE EXTENSION IF NOT EXISTS vector`), `backend/tests/test_schema_finance.py`

| Table | Columns |
|---|---|
| `company` | name, currency, opening_balance, opening_date, as_of_date (one row) |
| `budgets` | department_id, category, month, amount; unique (department_id, category, month) |
| `expenses` | department_id, category, expense_date, amount, description |
| `payments` | expense_id, paid_on, amount |
| `income` | received_on, category, amount, deal_id (nullable, unique) |
| `marketing_spend` | campaign_id, expense_id (unique) |
| `publicity_activities` | region_id, expense_id (nullable, unique), name, activity_date |
| `brand_reach` | region_id, month, reach, target_reach; unique (region_id, month) |
| `documents` | kind, region_id (nullable), title, body, embedding `vector` (nullable until Phase 5) |
| `agent_runs` | agent, status, started_at, finished_at, error, llm_cost (nullable) |
| `findings` | run_id, title, payload (JSONB) |
| `recommendations` | run_id (nullable), category, title, description, priority, payload (JSONB), confidence (nullable), status (`pending`, `approved`, `rejected`, `deferred`) |
| `decisions` | recommendation_id, user_id, decision, note, decided_at |
| `audit_events` | user_id (nullable), action, entity, entity_id, at, detail (JSONB) |

- [ ] Write failing tests: a negative expense amount is rejected; a recommendation with status `done` is rejected; a new recommendation defaults to `pending`.
- [ ] Run (FAIL), implement, run (PASS), check downgrade and upgrade.
- [ ] Commit `feat: finance, publicity and governance schema`.

### Task 7: Reproducible generator and loader

**Files:** Create `backend/app/db/seed/{__main__,generate,load}.py`, `backend/tests/test_seed.py`

**Interfaces:** Produces `generate(seed: int = 20261226) -> Dataset` where `Dataset = dict[str, list[dict]]` keyed by table name (no database access); `load(session: Session, data: Dataset) -> None` (truncates, then inserts, in one transaction); command `python -m app.db.seed`.

Volumes: 60 employees (Sales 30 in five teams of six: North, South, East, West, International; Marketing 8; Finance 6; HR 4; Publicity 4; Operations 8), 7 regions, 6 channels, about 8,000 leads and 40,000 calls. Sundays have no attendance or calls.

Consistency rules: every won lead has exactly one deal and one `sales_revenue` income row of the same amount; every marketing spend and paid publicity activity has an expense row; payments never exceed their expense; nothing is dated after the as-of date. Department managers are employees of their department. Users are seeded in Phase 3.

- [ ] Write failing tests:

```python
def test_same_seed_same_data():
    assert generate(20261226) == generate(20261226)

def test_no_future_records():
    d = generate()
    assert max(x["won_on"] for x in d["deals"]) <= date(2026, 12, 26)
    assert len(d["employees"]) == 60 and len(d["regions"]) == 7

def test_loading_twice_does_not_duplicate(db):
    data = generate()
    load(db, data); load(db, data)
    assert db.scalar(select(func.count(Lead.id))) == len(data["leads"])
```

- [ ] Run (FAIL), implement with `random.Random(seed)` only (no `Faker`, no clock), run (PASS).
- [ ] Commit `feat: synthetic data generator`.

### Task 8: Planted patterns

**Files:** Modify `generate.py`; test `backend/tests/test_seed_patterns.py`

- [ ] Write one failing test for each, computed from `generate()`:
  - South win rate for November 2026 is at most 0.6 × its January–October 2026 rate.
  - `events` expense in November 2026 is at least 2.5 × the mean of May–October 2026.
  - At least 40 open leads have no follow-up in the 14 days before the as-of date, over half of them in the East team.
  - Open tasks per person in the West team are at least 1.8 × the company mean.
- [ ] Run (FAIL), adjust the generator, run all seed tests (PASS).
- [ ] Commit `feat: planted patterns in synthetic data`.

### Task 9: Metric definitions and reconciliation

**Files:** Create `backend/app/services/{metrics,reconcile}.py`, `backend/tests/{test_metrics,test_reconcile}.py`, `docs/database-design.md`

**Interfaces:** Produces, in `metrics.py`:

```python
Period(start: date, end: date)                      # ValueError if start > end
Evidence(source: str, record_ids: list[int])
MetricResult(value: Decimal | None, unit: str, period: Period,
             filters: dict[str, int], definition: str, evidence: list[Evidence])
revenue(db, period, region_id: int | None = None) -> MetricResult        # deals won
total_spend(db, period, department_id: int | None = None) -> MetricResult  # expenses
active_employees(db, period, department_id: int | None = None) -> MetricResult  # employed on period.end
calls_made(db, period, team_id: int | None = None) -> MetricResult
conversion_rate(db, period, region_id: int | None = None) -> MetricResult  # won / (won + lost), by closed_on
cash_position(db, as_of: date) -> MetricResult      # opening + income - payments
```

and `reconcile.run_checks(db) -> list[str]` (empty means consistent), runnable as `python -m app.services.reconcile` (exit 1 on any failure).

- [ ] Write failing tests on a small hand-built fixture with known totals: each metric equals its hand-calculated value; evidence IDs are exactly the contributing rows; no closed leads gives `value is None`; `Period(date(2026,2,1), date(2026,1,1))` raises `ValueError`; a call at `2026-11-30T23:45+05:30` counts in November only; records on both boundary days are included.
- [ ] Write failing reconciliation tests: the seeded database gives `[]`; changing one deal's amount gives a failure naming that deal; so does a payment above its expense.
- [ ] Run (FAIL), implement, run (PASS).
- [ ] Run `alembic upgrade head`, `python -m app.db.seed`, `python -m app.services.reconcile` against the `eid` database. Expected: exit 0.
- [ ] Document tables and metric definitions in `docs/database-design.md`, add the three commands to the README, write `docs/reports/phase-2.md`.
- [ ] Commit `feat: metric definitions and reconciliation`.

---

## Later plans

Each is written when the one before it is finished and reported.

| Plan | Phases | Delivers |
|---|---|---|
| 2 | 3 | JWT, roles, overview and department APIs, audit of access |
| 3 | 4–6 | Six agents, MCP tools, LangGraph orchestration, Finance challenge |
| 4 | 7 | All dashboards, drill-down, regional map |
| 5 | 8–9 | Chatbot, simulator, approvals, agent monitor |
| 6 | 10–12 | Forecasts, alerts, reports, live updates, full QA and documentation |
