# Complete Project Development Blueprint

## AI Agent-Powered Executive Intelligence Dashboard for a Finance Company

**Development approach:** Entire project implemented using Claude Code\
**Project type:** Capstone project --- AI-powered internal executive
decision-support platform\
**Source:** Original problem statement dated 22 December 2026\
**Implementation owner:** Claude Code

------------------------------------------------------------------------

## 1. Master objective

Build a complete, working web application for a finance company. The
application gives the Managing Director (MD) a single, current view of
sales, telecalling, workforce, finance, marketing and publicity
performance.

The company's information currently exists across call logs, CRM
entries, campaign reports, attendance records and account ledgers. The
platform must consolidate this information, analyse it through six
specialised AI agents and present evidence-backed findings, alerts and
recommendations on one interactive MD dashboard.

This is an internal management system. It is **not** a stock-trading or
investment platform.

Claude Code is responsible for the entire solution: frontend, backend,
database, AI agents, chatbot, analytics, testing, deployment
configuration and documentation. Do not assume another developer or tool
will implement any part of the project.

## 2. Core objectives

1.  Bring sales, marketing, finance and workforce data into one
    database.
2.  Measure employee and team effectiveness with clear, fair metrics.
3.  Link marketing and publicity spend to leads, conversions and
    revenue.
4.  Recommend marketing strategy and budget changes by region and
    market.
5.  Let the MD explore figures by selecting a department or asking
    questions in plain English.
6.  Deliver reliable recommendations with traceable evidence and human
    approval.

## 3. Required technology stack

Use the stack specified in the problem statement:

  Layer                       Technology
  --------------------------- -----------------------------------
  Frontend                    Next.js, TypeScript, Tailwind CSS
  Charts                      Recharts
  Maps                        react-simple-maps
  Backend                     Python, FastAPI
  Live updates                WebSockets
  Database                    PostgreSQL
  Vector search               pgvector
  Cache and jobs              Redis
  Agent framework             LangGraph
  LLM                         Claude API or Gemini API
  Forecasting and analytics   pandas, scikit-learn, Prophet
  Authentication              JWT
  Authorization               Role-based access control (RBAC)
  Testing                     pytest, Playwright
  Containerization            Docker
  CI/CD                       GitHub Actions

Choose compatible stable versions, pin dependencies and document exact
versions in the repository. Keep API keys and credentials in environment
variables. Never hardcode secrets.

## 4. Six-agent architecture

Agents 1--5 analyse their respective business areas and return
structured results. Agent 6 combines their results for the executive
dashboard and MD queries.

### Agent 1 --- Sales and Calling Analysis

**Analyses:** Telecallers, cold calls, follow-ups, lead records, deals
closed.

**Delivers:** - Conversion funnel. - Team and individual performance. -
Stalled leads and follow-up gaps. - Calls, contacts, qualified leads and
conversions. - Company → team → employee drill-down metrics.

Use outcomes and context, not call counts alone, to assess performance.
Include metric definitions, period, filters and evidence.

### Agent 2 --- Workforce Effectiveness

**Analyses:** Headcount, attendance, tasks, workload and targets.

**Delivers:** - Productivity indicators. - Workload gaps. - Training
needs. - Hiring and capacity recommendations.

Use work-related data only. Recommendations must be proposals for a
manager to review, not automated HR decisions. Consider workload and
context rather than attendance or activity counts alone.

### Agent 3 --- Finance Analysis

**Analyses:** Income, expenses, budgets and payments.

**Delivers:** - Cash position. - Budget variance. - Unusual spending. -
Affordability checks for marketing and hiring proposals.

Reconcile dashboard totals with source records. Explain unusual-spending
flags. Never execute payments or modify financial records as an agent
action.

### Agent 4 --- Marketing Strategy

**Analyses:** Campaigns, channels, leads and regional market research.

**Delivers:** - Return on spend. - Channel mix. - Regional strategy. -
Campaign performance and conversion analysis.

Connect spend to leads, customers and revenue where the dataset supports
it. Document attribution assumptions and missing data.

### Agent 5 --- Publicity and Funding

**Analyses:** Brand reach, publicity needs and available budget.

**Delivers:** - Whether additional publicity is justified. - Suggested
publicity funding amount. - Expected impact and supporting rationale.

Clearly separate observed results from estimates. Do not move or approve
money.

### Agent 6 --- Executive Orchestrator

**Analyses:** Structured outputs from Agents 1--5 and authorized MD
queries.

**Delivers:** - Executive summary. - Alerts. - Ranked recommendations. -
Answers to plain-English questions. - Cross-agent validation and
challenge results.

Preserve evidence, assumptions, confidence and limitations. Finance
should be able to challenge marketing and hiring proposals before the MD
sees them. Enforce access permissions before retrieving or returning
restricted data.

**Non-negotiable rule:** Agents recommend; authorized humans decide.
Agents must not move money or take action on employees.

## 5. Application modules and dashboard requirements

### 5.1 Authentication and access control

Build secure login and session handling using JWT and RBAC.

Suggested roles: - Managing Director. - Department Manager. - Finance
Manager. - Sales Manager. - Marketing Manager. - HR/Workforce Manager. -
Read-only or analyst user.

Define permissions explicitly. A user must not see employee or financial
details outside their permissions. Enforce authorization on the backend,
not only by hiding frontend elements.

### 5.2 MD Executive Overview

Display: - Revenue. - Total spend. - Active employees. - Calls made. -
Conversion rate. - Open alerts.

Include date filters, relevant comparisons, trends, department
summaries, recent alerts and ranked recommendations. Every metric must
have a consistent definition and reconcile with source data.

### 5.3 Department dashboards

Create dedicated views for:

**Sales and Calling** - Cold-calling employee count. - Calls per
person. - Follow-ups and conversions. - Conversion funnel. - Stalled
leads. - Company → team → employee drill-down.

**Workforce** - Headcount. - Attendance and workload context. - Task
completion and targets. - Productivity indicators. - Capacity, training
and hiring proposals.

**Finance** - Income and expenses. - Budgets and payments. - Cash
position. - Budget variance. - Unusual spending and affordability
checks.

**Marketing** - Budget and payments. - Spend share. - Campaign
results. - Leads, conversions and revenue. - Channel performance and
suggested strategy.

**Publicity and Funding** - Brand reach. - Publicity requirements. -
Available funding. - Proposed funding and supporting evidence.

### 5.4 Regional Intelligence

Create an interactive world map using `react-simple-maps`.

Show regional marketing performance, spend, leads, conversions, revenue
and opportunities where supported by the data. Selecting a region should
open a detail view with relevant metrics and recommendations. Do not
fabricate regional values.

### 5.5 What-if Simulator

Allow the MD to change a proposed budget and view the estimated effect
on leads and revenue.

Show: - Current budget. - Proposed budget. - Baseline results. -
Estimated scenario results. - Difference between baseline and
scenario. - Assumptions and limitations.

The backend must perform the scenario calculations. Clearly label
forecasts and scenario results as estimates, not actuals.

### 5.6 Navigator chatbot

Provide an LLM-powered chatbot on every dashboard screen.

Example commands: - "Sales" - "Show South region cold callers this
month." - "Why did conversions fall last month?"

The chatbot must: - Identify the user's intent. - Open the relevant
dashboard view. - Apply requested filters. - Answer follow-up
questions. - Explain charts. - Generate reports where supported. -
Respect the user's access rights.

Use LangGraph and the selected LLM provider. Do not let the LLM invent
business facts. Ground answers in database queries, agent outputs and
evidence. If data is missing, state that clearly.

### 5.7 Recommendations and approvals

Provide a review workflow for team/employee reviews, hiring, marketing,
publicity and budget recommendations.

Each recommendation must show: - Title and category. - Explanation and
priority. - Supporting metrics and evidence. - Assumptions and expected
impact. - Confidence or limitations. - Status: pending, approved,
rejected or deferred.

The MD or authorized manager must approve, reject or defer suggestions.
Record decisions in the audit log. After a decision, compare actual
outcomes with predicted results when data becomes available.

### 5.8 Agent Monitor

Show each agent's: - Current/latest status. - Run history. - Evidence
and output summary. - Confidence where available. - Errors. - LLM cost
where available.

Never invent status, confidence or cost values. Display timestamps and
meaningful error details.

### 5.9 Forecasting and anomaly alerts

Implement forecasts for sales and cash flow and alerts for sudden
changes, falling conversions and unusual spending.

Use pandas, scikit-learn and Prophet where appropriate. Document
training data, forecast horizon, assumptions and model limitations.
Distinguish historical actuals from predicted values.

### 5.10 Reports

Allow authorized users to generate and download relevant management
reports. Include the reporting period, filters, generation time and
source context.

## 6. Data strategy and database design

The initial project must use realistic synthetic data for one finance
company. Live integrations are a later phase.

Create relational data for: - Users, roles and departments. - Employees,
teams, attendance, tasks and targets. - Telecalling activity, leads,
follow-ups and deals. - Campaigns, channels, regions, marketing spend
and outcomes. - Publicity activity and brand reach. - Budgets, income,
expenses and payments. - Agent runs, findings, recommendations and
approval decisions. - Audit events.

Use PostgreSQL with primary keys, foreign keys, indexes and migrations.
Use pgvector only where document/vector retrieval is useful. Use Redis
for caching and background jobs where justified.

Requirements: - Use stable IDs and consistent relationships. - Define
currency, units, date ranges and calculation rules. - Seed reproducible
synthetic data. - Make dashboard totals exactly reconcilable to source
records. - Provide enough connected records for meaningful agent
analysis and regional comparisons. - Include data validation and
integrity checks.

Do not use real personal or company confidential data in the initial
synthetic-data phase.

## 7. Backend API design

Build versioned FastAPI endpoints. Suggested API groups:

  API group                   Responsibility
  --------------------------- --------------------------------------------
  `/api/v1/auth`              Login, token refresh, current user
  `/api/v1/overview`          Executive KPIs and alerts
  `/api/v1/sales`             Sales funnel, teams, employees and filters
  `/api/v1/workforce`         Headcount, attendance, tasks and capacity
  `/api/v1/finance`           Income, expenses, budgets and payments
  `/api/v1/marketing`         Campaigns, channels, leads and regions
  `/api/v1/publicity`         Reach, funding proposals and evidence
  `/api/v1/agents`            Agent status, runs, outputs and errors
  `/api/v1/recommendations`   Recommendations and approval workflow
  `/api/v1/simulator`         Budget scenario inputs and results
  `/api/v1/chat`              Navigator chatbot
  `/api/v1/reports`           Report generation and download
  `/api/v1/audit`             Authorized audit-log access

Publish accurate OpenAPI documentation. Use WebSockets for relevant live
agent status and dashboard updates.

Use consistent response formats, validation errors, pagination and
filtering. Include metric definitions and evidence metadata in responses
where applicable.

Example metric response:

``` json
{
  "value": 1250,
  "unit": "INR",
  "period": {
    "from": "2026-12-01",
    "to": "2026-12-31"
  },
  "filters": {},
  "definition": "Document the calculation used",
  "evidence": [
    {
      "source": "campaign_records",
      "record_ids": ["record-001"]
    }
  ],
  "generated_at": "ISO-8601 timestamp"
}
```

Example recommendation response:

``` json
{
  "id": "rec-001",
  "category": "marketing_budget",
  "title": "Review regional campaign allocation",
  "description": "Evidence-backed explanation",
  "priority": "medium",
  "supporting_metrics": [],
  "evidence": [],
  "assumptions": [],
  "confidence": null,
  "status": "pending",
  "requires_human_approval": true
}
```

These are illustrative contracts. Define the final schemas in code and
document them.

## 8. Suggested repository structure

``` text
executive-intelligence-dashboard/
  frontend/
    src/
      app/
      components/
      features/
      lib/
      types/
    public/
    tests/
    package.json
    Dockerfile
  backend/
    app/
      api/
        v1/
      agents/
        sales/
        workforce/
        finance/
        marketing/
        publicity/
        executive/
      core/
      db/
        models/
        migrations/
        seed/
      schemas/
      services/
        forecasting/
        simulator/
        recommendations/
        chatbot/
      security/
      websocket/
    tests/
    pyproject.toml
    Dockerfile
  docs/
    architecture.md
    database-design.md
    api-contracts.md
    agent-workflows.md
    testing-report.md
    user-guide.md
  infra/
    docker-compose.yml
  .github/
    workflows/
  .env.example
  README.md
```

You may adjust the structure if the repository already has a sound
architecture. Keep clear boundaries between frontend, backend, agents,
business services and database code.

## 9. Security, privacy and responsible AI

Implement: - JWT authentication. - Backend-enforced RBAC and data access
restrictions. - Audit logs for access and approval events. - Secure
secret handling through environment variables. - Input validation and
safe error handling. - Protection against unauthorized employee and
finance data access. - Tests for permission boundaries.

Follow the problem statement: - Track work-related activity only. -
Inform employees about relevant monitoring. - Restrict access by role. -
Maintain audit logs. - Design with India's Digital Personal Data
Protection Act, 2023 in mind. - Evaluate employees on outcomes and
context, not call counts alone.

Out of scope: - Stock trading. - Payment execution. - Payroll
processing. - Automated HR decisions.

## 10. Testing strategy

### Backend tests

Use pytest for: - Database models and relationships. - Business
calculations and reconciliation. - Each specialist agent. - Executive
orchestration. - API validation and error handling. - Authentication and
RBAC. - Recommendation approval workflow. - Simulator calculations. -
Chatbot intent/view routing. - Forecasting and anomaly services.

### Frontend tests

Use Playwright for: - Login and role-specific navigation. - Dashboard
loading and filters. - Department views. - Sales drill-down. - Regional
map interaction. - Simulator input and result display. - Chatbot
navigation and filter application. - Recommendation review actions. -
Agent monitor. - Error, empty and permission states.

### Integration tests

Verify: - All six agents run end to end. - Agent outputs appear
correctly on the dashboard. - Dashboard totals match source data
exactly. - Frontend and backend schemas agree. - Unauthorized roles
cannot access restricted records. - Approval decisions are persisted and
audited.

Do not report tests as passing unless they were actually executed and
passed.

## 11. Deployment and developer experience

Provide: - Dockerfiles for frontend and backend. - Docker Compose for
local services, including PostgreSQL and Redis. - Database migration and
seed commands. - `.env.example` with variable names but no real
secrets. - GitHub Actions workflow for linting and tests. - Clear local
setup and run instructions. - Health-check endpoints. - Production
configuration guidance.

A new developer should be able to clone the repository, configure
environment variables, start the services, seed the synthetic dataset
and use the application by following the README.

## 12. Implementation phases

Work in these phases. Complete and validate each phase before moving to
the next.

### Phase 1 --- Repository and architecture

-   Inspect the existing repository before changing it.
-   Document architecture and module boundaries.
-   Set up frontend and backend applications.
-   Configure environment management and linting.
-   Create initial Docker and developer setup.

### Phase 2 --- Database and synthetic data

-   Design schema and migrations.
-   Create reproducible synthetic data.
-   Add integrity and reconciliation checks.
-   Verify data relationships and dashboard metric definitions.

### Phase 3 --- Authentication and core APIs

-   Implement JWT and RBAC.
-   Build overview and department APIs.
-   Publish OpenAPI schemas.
-   Add API tests.

### Phase 4 --- Agents 1--3

-   Implement Sales, Workforce and Finance agents.
-   Add structured outputs, evidence and tests.
-   Validate calculations against source records.

### Phase 5 --- Agents 4--5

-   Implement Marketing and Publicity agents.
-   Add regional/channel analysis and funding proposals.
-   Include assumptions and evidence.

### Phase 6 --- Agent 6 and cross-agent validation

-   Implement executive orchestration with LangGraph.
-   Combine agent results.
-   Add cross-agent challenge and validation.
-   Add alerts and ranked recommendations.

### Phase 7 --- Complete frontend dashboards

-   Build executive overview.
-   Build all department screens.
-   Implement sales drill-down.
-   Add regional map and charts.
-   Add responsive states and filters.

### Phase 8 --- Chatbot and simulator

-   Implement Navigator backend and frontend.
-   Support plain-English navigation and questions.
-   Implement budget what-if service and interface.
-   Show assumptions and evidence.

### Phase 9 --- Governance and monitoring

-   Add recommendation approvals.
-   Add audit logs.
-   Add agent monitor.
-   Add role-specific views and restrictions.

### Phase 10 --- Forecasting, reports and live updates

-   Add sales and cash-flow forecasting.
-   Add anomaly alerts.
-   Add report generation.
-   Add WebSocket updates where appropriate.

### Phase 11 --- Full integration and quality assurance

-   Run backend, frontend and integration tests.
-   Validate dashboard totals.
-   Validate chatbot command success rate.
-   Validate permissions.
-   Fix defects and document known limitations.

### Phase 12 --- Deployment and final documentation

-   Finalize Docker and CI workflows.
-   Prepare architecture and database documentation.
-   Prepare user guide and test report.
-   Verify clean setup from the README.
-   Demonstrate the complete application end to end.

## 13. Required project success criteria

The completed project must satisfy the exact success criteria in the
source problem statement:

1.  All six agents run end to end and their results appear on the
    dashboard.
2.  Dashboard totals match the source data exactly.
3.  The chatbot opens the correct view for at least 90% of a fixed set
    of test commands.
4.  Every review, hiring or budget suggestion shows its evidence and
    waits for human approval.
5.  A typical plain-English query is answered within 15 seconds.
6.  Users without the right role cannot see employee or financial
    details.

Create a repeatable test set for chatbot commands and report the
measured success rate. Measure query response time rather than assuming
it meets the target.

## 14. Instructions for Claude Code --- how to execute this blueprint

You are the primary and sole development agent for this project. You
must implement the complete solution, including frontend, backend,
database, six AI agents, chatbot, simulator, security, tests, deployment
and documentation.

### First action: inspect, do not overwrite

1.  Inspect the complete existing repository.
2.  Identify existing code, working features, tests and gaps.
3.  Read this blueprint and the original capstone problem statement.
4.  Produce a phased implementation plan based on the actual repository
    state.
5.  Identify assumptions, risks and any missing decisions.
6.  Preserve working code unless a change is necessary and justified.

### Development rules

-   Implement in small, verifiable phases.
-   Do not generate the entire application as one untested code dump.
-   Create and maintain a clear README.
-   Keep frontend and backend contracts synchronized.
-   Use synthetic data for the initial scope.
-   Use deterministic business calculations wherever possible.
-   Ground LLM answers in actual retrieved data and evidence.
-   Do not fabricate metrics, records, forecasts or test results.
-   Do not hardcode API keys or passwords.
-   Enforce security on the backend.
-   Add tests with every meaningful feature.
-   Run the relevant tests before declaring a phase complete.
-   Document deviations from the supplied problem statement and explain
    why they are necessary.
-   Do not add unrelated features that distract from the stated capstone
    scope.

### End-of-phase report

At the end of every phase, provide: - Summary of completed work. - Files
and modules created or modified. - APIs, database changes and agents
implemented. - Commands executed. - Tests run and actual results. -
Known bugs and limitations. - Security considerations. - Next phase and
dependencies.

### Final delivery checklist

Before declaring the project complete, verify that: - \[ \] Frontend
starts successfully. - \[ \] Backend starts successfully. - \[ \]
PostgreSQL migrations and synthetic seed process work. - \[ \]
Redis-dependent features work where configured. - \[ \] All six agents
execute and return structured results. - \[ \] Agent 6 produces an
evidence-backed executive summary. - \[ \] All dashboard sections load
real backend data. - \[ \] Dashboard totals reconcile exactly with
source records. - \[ \] Sales drill-down and regional map work. - \[ \]
Navigator chatbot routes and answers supported queries. - \[ \] Chatbot
test set achieves at least 90% correct view routing. - \[ \] What-if
simulator displays estimates and assumptions. - \[ \] Recommendations
require human approval. - \[ \] Agent monitor displays actual agent run
information. - \[ \] JWT and RBAC restrictions are enforced and
tested. - \[ \] Audit events are recorded. - \[ \] Forecasts and alerts
distinguish estimates from actuals. - \[ \] pytest and Playwright test
reports are generated. - \[ \] Docker setup and GitHub Actions workflow
are documented. - \[ \] README allows a new developer to run the
complete application. - \[ \] Architecture, database, API, agent and
user documentation are complete.

**Definition of done:** A fully integrated, tested and documented
executive intelligence web application that meets the problem
statement's scope and measurable success criteria.

------------------------------------------------------------------------

## 15. Important scope boundary

The initial release uses realistic synthetic data for one finance
company. Live integrations with CRM, telecalling, attendance, campaign
or accounting platforms are future enhancements and must not be
represented as implemented unless they are actually integrated and
tested.

The MD remains the final decision-maker. The system provides
intelligence and recommendations; it does not execute payments, process
payroll, trade securities or make automated HR decisions.
