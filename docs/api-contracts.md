# API contracts

Base path `/api/v1`. All calls except sign-in need `Authorization: Bearer <access token>`.
Request schemas are served at `http://localhost:8000/docs`. Most responses are plain objects, so
`/docs` does not describe them and the frontend types are written by hand.

`from` and `to` are ISO dates; without them the period is the month of the latest data
(1–26 December 2026). Every metric is returned as
`{value, unit, definition, evidence: [{source, record_count, record_ids}]}`.

| Method and path | Returns | Needs area |
|---|---|---|
| POST `/auth/login` `{email,password}` | access and refresh tokens; 429 after five failures | — |
| POST `/auth/refresh` `{refresh_token}` | new tokens | — |
| GET `/auth/me` | id, email, role, areas | signed in |
| GET `/overview` | KPIs with comparison, departments, alerts, trend, regions, recommendations | overview |
| GET `/sales/summary?region` | KPIs, funnel, teams, regions, loss reasons | sales |
| GET `/sales/teams/{id}/employees` | people in a team | sales_people |
| GET `/sales/employees/{id}` | one person and their stalled leads | sales_people |
| GET `/sales/stalled?region&limit&offset` | open leads without recent follow-up | sales_people |
| GET `/workforce/summary`, `/workforce/employees` | attendance, hours, tasks, workload | workforce |
| GET `/finance/summary` | income, spend, cash, budget variance, unusual spending | finance |
| GET `/marketing/summary?region` | channel and campaign results; spend for roles that may see it | marketing |
| GET `/marketing/regions`, `/marketing/regions/{code}` | results by market | marketing |
| GET `/publicity/summary` | brand reach, budget, activity | publicity |
| GET `/recommendations?status&category` | proposals with evidence, review and outcome | signed in; filtered by category |
| POST `/recommendations/{id}/decision` `{decision,note}` | approved, rejected or deferred | deciding role for the category |
| GET `/agents`, `/agents/runs`, `/agents/runs/{id}` | status and findings | agents |
| POST `/agents/run` | 202 started, 409 already running | MD |
| WS `/ws` | send the access token first; then run events | agents |
| GET `/simulator/channels`, POST `/simulator` | what-if estimate | marketing_spend |
| GET `/forecasts/sales`, `/forecasts/cash` | actual, six-month estimate, backtest error | sales or finance |
| POST `/chat` `{message,context}` | view to open, filters, answer, evidence | signed in |
| GET `/reports/{kind}?format=csv\|pdf&from&to` | file download | the kind's area |
| GET `/audit?limit&offset&action` | recorded events | audit |

`/health/live` and `/health/ready` need no sign-in.
