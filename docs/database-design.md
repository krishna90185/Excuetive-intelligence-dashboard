# Database design

PostgreSQL 17 with pgvector. Schema is defined in `backend/app/db/models/` and created by Alembic.
Every table has an integer `id`; money is `NUMERIC(14,2)` in INR.

| Area | Tables |
|---|---|
| Organisation | departments, teams, employees, users, attendance, tasks, targets |
| Sales and marketing | regions, channels, campaigns, leads, calls, follow_ups, deals |
| Money | company, budgets, expenses, payments, income, marketing_spend |
| Publicity and documents | publicity_activities, brand_reach, documents |
| Governance | agent_runs, findings, recommendations, decisions, audit_events |

Links that make totals traceable: `deals.lead_id → leads` (one deal per won lead),
`income.deal_id → deals`, `marketing_spend` and `publicity_activities` → `expenses`,
`payments.expense_id → expenses`, `leads.campaign_id → campaigns`.

## Metric definitions (`backend/app/services/metrics.py`)

Periods are inclusive Asia/Kolkata calendar days.

| Metric | Definition |
|---|---|
| Revenue | Sum of deal amounts won in the period |
| Total spend | Sum of expenses dated in the period |
| Active employees | Hired on or before the period end and not yet left |
| Calls made | Calls placed in the period |
| Conversion rate | Leads won ÷ leads closed (won or lost); empty when none closed |
| Cash position | Opening balance + income received − payments made |

`python -m app.services.reconcile` checks that these agree with the source records.

## Synthetic data

Built from seed 20261226, January 2025 to 26 December 2026. Planted patterns: a South India
conversion drop in November 2026, an events overspend that month, stalled leads concentrated in
the East team, and an overloaded West team.
