from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.db.models.org import Attendance, Department, Employee


def make_employee(db, department_id: int) -> Employee:
    employee = Employee(
        department_id=department_id,
        code="E001",
        name="Test Person",
        job_title="Caller",
        hired_on=date(2025, 1, 1),
        monthly_cost=Decimal("40000.00"),
    )
    db.add(employee)
    db.flush()
    return employee


def test_one_attendance_row_per_employee_per_day(db):
    department = Department(code="SALES", name="Sales")
    db.add(department)
    db.flush()
    employee = make_employee(db, department.id)
    day = date(2026, 12, 1)
    db.add(Attendance(employee_id=employee.id, day=day, status="present", hours=Decimal("8")))
    db.flush()
    db.add(Attendance(employee_id=employee.id, day=day, status="leave", hours=Decimal("0")))
    with pytest.raises(IntegrityError):
        db.flush()


def test_employee_needs_an_existing_department(db):
    with pytest.raises(IntegrityError):
        make_employee(db, department_id=999)
