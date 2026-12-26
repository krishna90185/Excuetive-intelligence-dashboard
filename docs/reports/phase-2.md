# Phase 2 report: database and synthetic data

**Done:** 27 tables with constraints and two migrations, a reproducible generator, a loader,
metric definitions and reconciliation checks.

**Commands:** `alembic upgrade head`, `alembic downgrade base`, `python -m app.db.seed`,
`python -m app.services.reconcile`, `pytest`.

**Results:** 29 backend tests passed; reconciliation passed on the seeded database.

**Deviations:** database host port is 5440 because another container on this computer uses 5433.

**Next:** Phase 3, login, roles and APIs.
