# Testing report — 27 December 2026

Run on Windows 11 with Docker Desktop, against the synthetic data set.

## Results
| Check | Result |
|---|---|
| Backend tests (`pytest`, real PostgreSQL with pgvector) | 137 passed |
| Lint (`ruff check .`, `npm run lint`) | clean |
| Frontend production build | succeeded |
| Browser tests (Playwright, real backend and data) | 13 passed |
| Clean start with `docker compose up` on an empty volume | database, redis, backend, worker, frontend up |
| Reconciliation on the running database | all checks passed |
| `npm audit` | 0 vulnerabilities |

Warnings: Prophet prints that plotly is not installed (interactive Prophet plots are not used).

## Measured on the running containers
- API reads and reports: median 0.01–0.10 s, worst 0.11 s (five calls each, one user).
- Navigator chat: 50 of 50 test commands routed correctly, slowest 0.07 s, without a language model.
- All six agents: about 3 s.
- Use `127.0.0.1`, not `localhost`, when scripting against the API on Windows: `localhost` tries IPv6
  first and added 2 s per call. The browser was not affected (12–81 ms).

The 50 commands were written by the same author as the rules, so they show consistency, not how well
unseen phrasing is understood. Timings are for one user; no load test was done.

## Independent review
A separate reviewer read the whole branch and reported 2 critical, 21 important and 15 minor findings.
The critical and important ones were addressed, each with a test in
`backend/tests/test_review_findings.py` (frontend ones in `frontend/tests/app.spec.ts` or by lint and
build). The fixes were not reviewed a second time.

## Not tested
- Gemini: no API key was available. Only the rule-based paths and a stand-in model ran.
- GitHub Actions: the code has not been pushed, so the workflow has never run.
- Python dependency vulnerability scan, load, and browsers other than Chromium.
