# User guide

## Sign in
Open http://localhost:3000. Demo accounts end in `@example.test`: `md`, `finance`, `sales`,
`marketing`, `hr`, `publicity.manager`, `analyst`. The password is `SEED_PASSWORD` in your `.env`.
Each account sees only the screens its role allows.

## Screens
| Screen | What it answers |
|---|---|
| Overview | How are we doing, what needs attention, what waits for a decision |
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

The From and To boxes at the top set the period.

## Navigator chat
"Ask the dashboard" opens a screen with the right filters and answers from the same data, e.g.
"Show South region cold callers this month", "Why did conversions fall last month?",
"What is monitored about employees?". It cannot approve or change anything.

## Reading the numbers
Figures marked estimate (forecasts, simulator) are not actuals. Confidence on a finding means how
complete the data behind it is, not how likely it is to be true.
