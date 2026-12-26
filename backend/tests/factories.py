from datetime import date
from decimal import Decimal

from app.db.models.org import Department, Employee


def employee(db, code: str = "E001") -> Employee:
    department = Department(code=f"D{code}", name="Sales")
    db.add(department)
    db.flush()
    row = Employee(
        department_id=department.id,
        code=code,
        name="Test Person",
        job_title="Caller",
        hired_on=date(2025, 1, 1),
        monthly_cost=Decimal("40000.00"),
    )
    db.add(row)
    db.flush()
    return row
