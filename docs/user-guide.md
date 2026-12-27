# User guide

## Sign in
Open http://localhost:3000 for the home page, then Sign in. Demo accounts end in `@example.test`: `md`, `finance`, `sales`,
`marketing`, `hr`, `publicity.manager`, `analyst`. The password is `SEED_PASSWORD` in your `.env`.
Each account sees only the screens its role allows.

## Screens
| Screen | What it answers |
|---|---|
| Overview | Your role's own dashboard (see below) |
| Sales | Calls, funnel, teams; select a team, then a person |
| Workforce | Attendance, task completion, who is overloaded |
| Finance | Income, spend, cash, budgets, unusual spending, cash estimate |
| Marketing | Which channels and campaigns bring revenue for their cost |
| Publicity | Brand reach against target and proposed funding |
| Regions | The same results on a map; select a market |
| Simulator | Estimated effect of changing a channel budget |
| Recommendations | Read the evidence, then approve, reject or defer |
| Agents | What each agent last did; the MD can run them |
| Reports | CSV or PDF for the chosen dates |
| Audit log | Who did what |

The period buttons, or the From and To boxes, set the period.

## Your dashboard
| Account | Dashboard shows |
|---|---|
| `md` | Every department, alerts, trends, regions, decisions |
| `finance` | Cash flow, lines over budget, affordability checks |
| `sales` | Funnel, team leaderboard, reviews and training |
| `marketing` | Channel revenue, spend, brand reach, proposals |
| `hr` | Attendance, workload, hiring and training |
| `publicity.manager` | Its own department's workload and people |
| `analyst` | Company-wide sales and channel figures, no individual records |

Every dashboard starts with a daily briefing. Accounts are one per role; there is no screen for
designing a dashboard per individual.

## Shortcuts
- `Ctrl+K`: open a screen or ask a question.
- Bell: alerts, waiting decisions and, while open, agent progress.
- Sun or moon: dark and light theme.
- On the overview, select a chart month or region bar to drill in.
- Tables: select a heading to sort; longer tables can be searched and exported as CSV.
- Simulator: pin an estimate, change the budget, and estimate again to compare.

## Navigator chat
"Ask the dashboard" opens a screen with the right filters and answers from the same data, e.g.
"Show South region cold callers this month", "Why did conversions fall last month?",
"What is monitored about employees?". It cannot approve or change anything.

## Reading the numbers
Figures marked estimate (forecasts, simulator) are not actuals. Confidence on a finding means how
complete the data behind it is, not how likely it is to be true.
