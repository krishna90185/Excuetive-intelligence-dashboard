# AI Agent-Powered Executive Intelligence Dashboard for a Finance Company

**Capstone project problem statement · 22 December 2026**

## 1. Background

A finance company runs sales, telecalling, marketing and finance as separate functions. Their data sits in call logs, CRM entries, campaign reports, attendance records and account ledgers. The Managing Director (MD) depends on manual reports that arrive late and rarely connect with each other.

## 2. Problem Statement

The MD has no single, current view of how employees are working, how money is being spent and whether marketing is producing results. As a result:

- Sales and cold-calling performance cannot be compared across teams or individuals.
- Marketing spend is hard to trace to leads, customers and revenue.
- Budget and publicity funding decisions rest on judgement more than evidence.
- Problems such as falling conversions or overspending are noticed after the damage.

The project is to design and build a **multi-agent AI platform** that collects this data, analyses it with six specialised agents and presents findings and recommendations on one interactive MD dashboard. It is an internal management system, not a stock trading or investment platform.

## 3. Objectives

1. Bring sales, marketing, finance and workforce data into one database.
2. Measure employee and team effectiveness with clear, fair metrics.
3. Link marketing and publicity spend to leads, conversions and revenue.
4. Recommend marketing strategy and budget changes by region and market.
5. Let the MD explore any figure by selecting a department or asking in plain English.

## 4. Proposed System: Six Agents

Agents 1–5 each analyse one area and pass structured output to Agent 6, which combines it for the dashboard.

| Agent | What it analyses | What it delivers |
|---|---|---|
| **1. Sales and calling** | Telecallers, cold calls, follow-ups, deals closed | Conversion funnel, team performance, stalled leads |
| **2. Workforce effectiveness** | Headcount, attendance, tasks, targets | Productivity, workload gaps, training and hiring needs |
| **3. Finance** | Income, expenses, budgets, payments | Cash position, budget variance, unusual spending |
| **4. Marketing strategy** | Campaigns, channels, leads, regional market research | Return on spend, channel mix, regional strategy |
| **5. Publicity and funding** | Brand reach, publicity needs, available budget | Whether more publicity is justified, and how much to fund |
| **6. Executive orchestrator** | Outputs of Agents 1–5 | Summary, alerts, ranked recommendations, answers to MD queries |

Every recommendation must show the data behind it. The MD makes the final decision; agents do not move money or take action on employees.

## 5. Managing Director Dashboard

- **Overview:** revenue, spend, active employees, calls made, conversion rate and open alerts.
- **Department view:** selecting Marketing shows budget, payments, spend share, campaign results and suggested strategy.
- **Sales view:** number of cold-call employees, calls per person, conversions, drilling from company to team to employee.
- **Regional view:** a world map of markets with marketing performance and opportunities.
- **What-if simulator:** change a budget and see the estimated effect on leads and revenue, with assumptions shown.
- **Ask the dashboard:** for example, “Why did conversions fall last month?”

## 6. Navigator Chatbot

An LLM-powered chatbot sits on every screen and drives the dashboard. Typing “sales” opens the Sales view. “Show South region cold callers this month” opens it with those filters applied. It also answers follow-up questions, explains charts and generates reports, within the user's access rights.

## 7. Advanced Capabilities

- **Review suggestions:** agents propose team and employee reviews with strengths, gaps and next actions, for a manager to approve.
- **Hiring recommendations:** when workload exceeds capacity, the system suggests role, headcount, cost and expected impact. Agent 2 finds the gap, Agent 3 checks affordability, Agent 6 presents it.
- **Cross-agent challenge:** Finance tests Marketing and hiring proposals before the MD sees them.
- **Forecasting and anomaly alerts:** predict sales and cash flow, and flag sudden changes.
- **Approval and follow-up:** the MD approves, rejects or defers each suggestion; the system later compares actual with predicted results.
- **Agent monitor:** shows each agent’s status, evidence, confidence, errors and LLM cost.

## 8. Scope, Data and Privacy

- **In scope:** web dashboard, six agents, role-based login, alerts and downloadable reports.
- **Out of scope:** trading, payment execution, payroll processing and automated HR decisions.
- **Data:** realistic synthetic data for one company; live integrations are a later phase.
- **Privacy:** track only work-related activity, inform employees, restrict access by role and keep audit logs. Design with India’s Digital Personal Data Protection Act, 2023 in mind.
- **Fairness:** judge employees on outcomes and context, not call counts alone.

## 9. Tools and Technologies

| Layer | Technologies |
|---|---|
| Frontend | Next.js, TypeScript, Tailwind CSS, Recharts, react-simple-maps |
| Backend | Python, FastAPI, WebSockets for live updates |
| Data | PostgreSQL, pgvector for document search, Redis for caching and jobs |
| Agents and chatbot | LangGraph, Claude or Gemini API, Model Context Protocol (MCP) tools |
| Forecasting and alerts | pandas, scikit-learn, Prophet |
| Security | JWT login, role-based access, audit logs |
| Testing and deployment | pytest, Playwright, Docker, GitHub Actions |
| Development tools | Claude Code, Google Antigravity, GitHub |

## 10. Deliverables

- Working web application.
- Six integrated agents.
- Synthetic dataset.
- Architecture and database design.
- Test report and project documentation.

## 11. Success Criteria

The project succeeds if:

1. All six agents run end to end and their results appear on the dashboard.
2. Dashboard totals match the source data exactly.
3. The chatbot opens the correct view for at least 90% of a fixed set of test commands.
4. Every review, hiring or budget suggestion shows its evidence and waits for human approval.
5. A typical plain-English query is answered within 15 seconds.
6. Users without the right role cannot see employee or financial details.

---

*Source: MD_Dashboard_Problem_Statement.pdf (2 pages). This Markdown version transcribes and structures the document content; it does not add implementation requirements beyond the source.*
