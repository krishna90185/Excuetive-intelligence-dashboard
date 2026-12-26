# Executive Intelligence Dashboard

A management dashboard for a finance company's Managing Director. All data is synthetic.
Requirements are in `docs/source/`, the design in `docs/superpowers/specs/`.

**Current state:** foundation and data (Phases 1–2). There are no dashboards or agents yet.

## Needs

Docker Desktop, Python 3.13, Node.js 24 or newer.

## Setup

1. Copy `.env.example` to `.env`. Choose a `POSTGRES_PASSWORD` and put it in `DATABASE_URL` too.
2. Start everything:

   ```powershell
   docker compose --env-file .env -f infra/docker-compose.yml up -d --build
   ```

3. Open http://localhost:3000. API documentation is at http://localhost:8000/docs.
   The database is on port 5440.

Data commands, from `backend/`:

```powershell
.venv\Scripts\alembic upgrade head
```

```powershell
.venv\Scripts\python -m app.db.seed
```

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
