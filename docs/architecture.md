# Architecture

```
Browser ── Next.js (frontend) ── HTTP /api/v1 and WebSocket ── FastAPI (backend)
                                                                 ├── PostgreSQL + pgvector
                                                                 ├── Redis (cache, jobs)
                                                                 └── Agents (LangGraph, MCP tools, Gemini)
```

A `worker` container runs the agents daily at 07:00 IST. Live agent status travels over a WebSocket
from the single backend process, so worker runs do not push live updates.

## Module boundaries

| Path | Responsibility | May depend on |
|---|---|---|
| `backend/app/api` | HTTP routes, request and response shapes | services, core |
| `backend/app/services` | Business calculations; the only definition of each metric | db, core |
| `backend/app/db` | Models, migrations, synthetic data | core |
| `backend/app/core` | Settings | nothing |
| `frontend/src` | Screens. Reaches data only through the backend API | backend over HTTP |

Only the backend touches the database. Numbers are calculated by code, never by the language model.
