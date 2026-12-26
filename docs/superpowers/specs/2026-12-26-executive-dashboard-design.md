# Executive Intelligence Dashboard: design

Date: 26 December 2026. Status: approved on 26 December 2026.

The requirements are in [the blueprint](../../source/Complete_Project_Blueprint_Claude_Code_Only.md) and [the problem statement](../../source/MD_Dashboard_Problem_Statement.md). This document does not repeat them. It records the decisions they leave open. Items marked **(my call)** were not discussed and are the ones to check.

## Intent

A capstone project: a finance company's Managing Director (MD) gets one current, evidence-backed view of sales, workforce, finance, marketing and publicity. Six agents recommend; authorised humans decide.

## Goals

The six success criteria in section 11 of the problem statement, each with a test or a measurement that produces its evidence.

## Non-goals and anti-goals

- No trading, payment execution, payroll, automated HR decisions or live integrations.
- A failure even if it works: a number the AI made up, a total that does not reconcile, a restricted record visible to the wrong role, or an estimate shown as an actual.

## Constraints

- The stack in section 3 of the blueprint. The LLM is **Gemini**.
- Claude Code builds everything. This replaces the earlier two-person Claude Code and Antigravity plans.
- Synthetic data only. Secrets only in `.env`.
- Windows 11 development machine; PostgreSQL and Redis run in Docker.

## Approaches

| Approach | Trade-off |
|---|---|
| **The blueprint's 12 phases (chosen)** | Each layer is finished and tested before the next; screens arrive late, in Phase 7. |
| Thin slice first: one department from database to screen, then the rest | Something to show early; departs from the blueprint's order. |
| Backend and frontend in parallel | Faster with two builders; contracts drift with one. |

## Decisions

### Shape

One repository laid out as in section 8 of the blueprint. FastAPI is the only thing that touches the database. Next.js calls its `/api/v1` endpoints and a WebSocket. **(my call)** Frontend types are generated from the OpenAPI schema.

### Numbers and the AI

- SQL, pandas, scikit-learn and Prophet calculate every metric, forecast and scenario.
- Gemini interprets chat questions and writes explanations from retrieved evidence. It receives only data the signed-in user may see.
- **(my call)** The model name is an environment setting.
- **(my call)** Without a key, or when Gemini fails or rate-limits, dashboards and calculations still work, navigation commands use rule-based matching, and written explanations show "unavailable". Automated tests use a fake model; a separate run measures the real one.
- **(my call)** Agent results are stored and reused. Agents run on demand or on a schedule, never on page load, which protects the free-tier limit and the 15-second target.

### Agents

- LangGraph runs Agents 1–5, then a Finance challenge of marketing, publicity and hiring proposals, then Agent 6.
- Agents read data through read-only MCP tools. The same permission checks apply to these tools.
- Each finding stores its metrics, source record IDs, assumptions and limitations. **(my call)** Confidence comes from a documented rule about data coverage, not from the model's opinion; it is empty when the rule does not apply.
- **(my call)** pgvector searches synthetic market research notes and company policy documents.

### Data **(my call, except the regions and end date)**

- One company, about 60 employees, currency INR.
- 24 months of history, January 2025 to December 2026, from a fixed random seed.
- The "today" of the data is fixed at 26 December 2026, so "this month" is always December 2026.
- Regions: North, South, East and West India, plus the UAE, Singapore and the United Kingdom.
- The data includes planted patterns for the agents to find: a conversion drop in one region, an overspend, stalled leads and an overloaded team.

### Metric definitions **(my call)**

- **Conversion rate:** leads won ÷ leads closed (won or lost) in the period.
- **Attribution:** revenue and leads are credited to the campaign recorded as the lead's source. Leads with no campaign are shown as unattributed.
- **Stalled lead:** open, with no follow-up for 14 days.
- **Unusual spending:** a month's category spend far outside its recent history, with the baseline shown.

### Who can see what **(my call)**

| Role | Sees | Can approve or reject |
|---|---|---|
| MD | Everything, including the audit log | Everything |
| Finance Manager | Finance; campaign and publicity budgets | Nothing; records the affordability challenge |
| Sales Manager | Sales, including employees in Sales | Sales reviews |
| Marketing Manager | Marketing, publicity, regions | Campaign strategy, not budgets |
| HR/Workforce Manager | Workforce and all employee records, no finance | Workforce reviews and training |
| Department Manager | Their own department and its people | Their department's reviews |
| Analyst | Company and region totals; no names, no finance detail | Nothing |

Budget, publicity funding and hiring decisions are the MD's alone.

### Simulator and forecasts **(my call)**

- The simulator fits a diminishing-returns curve of leads against spend for each channel, then applies conversion rate and average revenue. It shows a range, its assumptions, and a warning when the budget is outside historical spend.
- Prophet forecasts monthly sales and cash flow six months ahead, with accuracy measured on held-back months and reported.

### Publicity funding, outcomes, reports and the chat test **(my call)**

- Agent 5 recommends more publicity only when brand reach is below its target or falling and Finance shows room in the budget. The suggested amount is the estimated cost of closing the reach gap, capped at that room.
- Predicted and actual results can only be compared once later data exists. The seed includes some past decisions with outcomes; new decisions show "awaiting data".
- Reports download as PDF and CSV.
- The chatbot is scored on a fixed set of 50 commands, separately for Gemini and for the rule-based fallback. Response time is measured on the same run.

### Privacy

Work-related data only, a monitoring notice document for employees, role restrictions, and audit entries for sign-in, access to employee and finance data, and every decision.

### Running it **(my call)**

Docker Compose on one machine. Production setup is documented, not deployed. Background jobs use Redis with the `arq` worker. CI is written for GitHub Actions; it cannot be confirmed until the code is on GitHub.

## Left to the builder

Table layouts, endpoint shapes, visual design, library versions (pinned and recorded), and test organisation.

## Needed from you

A Gemini API key from Google AI Studio, placed in `.env`, before the live AI parts are tested in Phases 6 and 8.
