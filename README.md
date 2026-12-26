# Executive Intelligence Dashboard

A management dashboard for a finance company's Managing Director. All data is synthetic.
Requirements are in `docs/source/`, the design in `docs/superpowers/specs/`.

It covers sales, workforce, finance, marketing, publicity and regions, with agents that propose
actions for a person to decide, a navigator chat, a what-if simulator, forecasts and reports.

See the [user guide](docs/user-guide.md), [architecture](docs/architecture.md),
[API contracts](docs/api-contracts.md), [agent workflows](docs/agent-workflows.md) and
[testing report](docs/testing-report.md). Status and limits: [completion report](docs/completion-report.md).

## Needs

Docker Desktop, Python 3.13, Node.js 24 or newer.

## Setup

1. Copy `.env.example` to `.env`. Choose a `POSTGRES_PASSWORD` (put it in `DATABASE_URL` too), a
   `JWT_SECRET` of at least 32 random characters and a `SEED_PASSWORD` for the demo accounts.
   `GEMINI_API_KEY` is optional; without it explanations are rule-based.
2. Start everything:

   ```powershell
   docker compose --env-file .env -f infra/docker-compose.yml up -d --build
   ```

3. The first start creates the data and runs the agents. Open http://localhost:3000. API documentation is at http://localhost:8000/docs.
   The database is on port 5440.

Data commands, from `backend/`:

```powershell
.venv\Scripts\alembic upgrade head
```

```powershell
.venv\Scripts\python -m app.db.seed
```

Seeding an already loaded database is refused. `--reset` erases everything, decisions and audit log
included, and loads it again.

```powershell
.venv\Scripts\python -m app.services.reconcile
```

## Development

Backend, from `backend/`:

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -c requirements.lock -e ".[dev]"
```

```powershell
.venv\Scripts\python -m pytest
```

Frontend, from `frontend/`:

```powershell
npm ci
```

```powershell
npx playwright install chromium
```

```powershell
npm test
```

The browser tests need the `db` and `redis` containers running; they create a throwaway
`eid_e2e` database and use ports 8100 and 3100.
