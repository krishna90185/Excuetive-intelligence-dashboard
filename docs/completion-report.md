# Completion report — 27 December 2026

## Status
The application runs end to end on synthetic data and every check in the
[testing report](testing-report.md) passed. It is **not complete against the blueprint in full**:
see "Missing or partial". Work is on branch `feat/foundation-and-data`, committed locally, not
merged into `main` and not pushed.

## Built
| Phase | What exists |
|---|---|
| 1 Foundation | Next.js, FastAPI, PostgreSQL + pgvector, Redis, Docker Compose, CI file |
| 2 Data | Schema and migrations, synthetic company, reconciliation checks |
| 3 Security | Sign-in, seven roles, backend permission checks, audit log, login throttle |
| 4–6 Department services | Sales, workforce, finance, marketing, publicity figures and alerts |
| 7 Dashboards | Twelve screens, drill-down, world map |
| 8 Agents | Six agents over MCP tools with LangGraph, approvals, scheduled run, live monitor |
| 9 Navigator | Chat that opens filtered screens, explains them, offers reports |
| 10 Simulator, forecasts, reports | What-if, six-month estimates, CSV and PDF |
| 11–12 Quality and delivery | Tests, review and fixes, containers, documentation |
| Interface upgrade | Home page, light and dark themes, a dashboard per role, command bar, briefing, notifications, drill-down, table search and export, scenario comparison |

The interface upgrade was reviewed by its author only, not by a separate reviewer. Its table
export is made in the browser from rows already on screen and is not written to the audit log.

## Missing or partial
- Outcome comparison works for sales-conversion and brand-reach proposals only. It stays "awaiting"
  until a full month of data exists after approval, and the synthetic data ends on 26 December 2026.
- Frontend types are written by hand; the design says generated from OpenAPI.
- The finance manager cannot record a challenge by hand; only the automatic check exists.
- Document search matches wording, not meaning (local hashed vectors, no embedding model).
- Live agent updates do not include runs made by the worker.

## Needs you
1. **Gemini key** (optional): put `GEMINI_API_KEY` in `.env`, never in chat, then
   `docker compose --env-file .env -f infra/docker-compose.yml up -d`. Model wording is untested.
2. **GitHub** (optional): create a repository and push to run CI.
3. **Merge**: decide whether to merge the branch into `main`.
4. Before any real data or real users: HTTPS, real accounts, a privacy and retention review, and
   moving sign-in tokens out of browser storage. None of this is done.

## Decisions taken on your behalf
| Decision | Cost if wrong |
|---|---|
| Database on port 5440, because another project's container holds 5433 | a port edit |
| Backends of phases 8 and 10 built before the screens | none |
| Analysts see company and region totals, no team rows (design table) | one condition to relax |
| Unusual spending is not judged without six months of history | early-2025 spikes go unflagged |
| A decision on a proposal covers its month; a later month may raise it again | repeat proposals |
| Proposals an agent stops making are removed if still pending | they leave no history |
| Hand-written types kept rather than adding response schemas to every endpoint | types can drift |
| Seeding a loaded database needs `--reset` | one extra flag |

## Known minor issues (not fixed)
1. Very large ids or a NUL character in some inputs return 500.
2. With the database down, the browser reports the backend as unreachable.
3. "Why did sales fall in January 2025" says nothing fell, though there is no earlier data.
4. The publicity screen and report ignore the chosen dates.
5. Marketing "not yet paid" is overstated for a part month.
6. The agent monitor does not reconnect its live feed.
7. Sidebar links drop the chosen dates.
8. The simulator warns at 0.5–1.5 times current budget, not against past spend.
9. Forecast ranges are calculated but not drawn.
10. Language model cost is never recorded.
11. Some reads of reviews and finance totals are not audited.
12. Five wrong passwords from anyone lock that account, the MD's included, for 15 minutes.
13. If the first agent run fails, a restart does not repeat it; run it from the Agents screen.
14. Two model calls in one chat question could exceed 15 seconds.
