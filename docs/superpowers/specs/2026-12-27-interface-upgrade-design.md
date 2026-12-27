# Interface upgrade (approved 27 December 2026)

Intent: make the dashboard look and behave like a professional platform in a demo or submission.

Approaches: (a) a component library (more dependencies, rewrite of every screen);
(b) restyle with theme tokens and add features to the shared components (chosen: no new
dependencies, existing screens and tests keep working); (c) landing page only (too little).

## What is built
- Public home page at `/` with a tabbed preview (sample figures, labelled), six clickable agents
  and a role picker. It calls no protected API. The overview moves to `/overview`.
- Theme tokens with light and dark modes, top navigation bar in a teal style (chosen from drawn options), greeting, phone layout.
- Ctrl+K command bar: jump to a permitted screen, or send a question to the navigator.
- Daily briefing on the overview, built from the overview and recommendation APIs.
- Click-to-drill charts, period presets, 3/6/12 month trend range, previous-period values.
- Notification centre: role-scoped alerts, waiting decisions, live agent progress.
- Tables: search, sort, CSV export of the rows on screen (not written to the audit log).
- Simulator: budget slider and a pinned scenario compared with the current one.

- A separate dashboard per role at `/overview` (added at the user's request): the MD keeps the
  executive overview; finance, sales, marketing, HR, department and analyst accounts each get
  their own figures, charts and quick links, built from endpoints their role may already call.

## Constraints
No backend or permission changes, no new dependencies, no company branding, quotes or pricing.
The navigator still calls the overview `/`; the browser translates to `/overview`.
