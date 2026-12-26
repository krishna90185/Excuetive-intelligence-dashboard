# Agent workflows

One LangGraph run, in order (`backend/app/agents/orchestrator.py`):

sales → workforce → finance → marketing → publicity → finance challenge → executive

- Agents read data only through MCP tools (`app/agents/tools.py`), which call the same services
  as the screens, so an agent cannot report a figure the dashboard would not show.
- Findings and proposals are rule-based and carry metrics, evidence record IDs, assumptions,
  limitations and a data-coverage confidence. Gemini, when configured, only words explanations.
- A failed agent is recorded as failed and the others continue; the executive summary says which.
- The finance challenge checks each costed proposal for affordability and lowers the priority of
  one that does not fit.
- Rerunning updates pending proposals and removes ones no longer made. A decision covers the month
  it was made about; a later month can raise the matter again.
- Only one run happens at a time across the API and the worker (a database lock).
- After approval, sales conversion and brand reach proposals are compared with the first full month
  of later data. Other proposals have no measure to compare.
- Nothing is executed. A person approves, rejects or defers; approving records a decision only.

Runs start from the Agents screen (MD), on first start-up, and daily at 07:00 IST (`worker`).
