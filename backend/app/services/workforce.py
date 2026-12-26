"""Workload, attendance and task figures. Work records only."""

from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.models.org import Attendance, Department, Employee, Task, Team
from app.services.metrics import Period, percent


def employees(db: Session, period: Period, department_id: int | None = None) -> list[dict]:
    attendance = {
        e: (present, days, hours) for e, present, days, hours in db.execute(
            select(Attendance.employee_id,
                   func.count(Attendance.id).filter(Attendance.status == "present"),
                   func.count(Attendance.id), func.sum(Attendance.hours))
            .where(Attendance.day.between(period.start, period.end))
            .group_by(Attendance.employee_id))
    }
    due = {
        e: (total, on_time) for e, total, on_time in db.execute(
            select(Task.employee_id, func.count(Task.id),
                   func.count(Task.id).filter(Task.completed_on <= Task.due_on))
            .where(Task.due_on.between(period.start, period.end)).group_by(Task.employee_id))
    }
    open_tasks = dict(db.execute(
        select(Task.employee_id, func.count(Task.id))
        .where(Task.assigned_on <= period.end,
               or_(Task.completed_on.is_(None), Task.completed_on > period.end))
        .group_by(Task.employee_id)).all())
    query = (select(Employee, Department.name, Team.name)
             .join(Department, Department.id == Employee.department_id)
             .outerjoin(Team, Team.id == Employee.team_id)
             .where(Employee.hired_on <= period.end,
                    or_(Employee.left_on.is_(None), Employee.left_on > period.end)))
    if department_id is not None:
        query = query.where(Employee.department_id == department_id)
    rows = []
    for person, department, team in db.execute(query.order_by(Employee.id)):
        present, days, hours = attendance.get(person.id, (0, 0, 0))
        total, on_time = due.get(person.id, (0, 0))
        rows.append({
            "employee_id": person.id, "name": person.name, "job_title": person.job_title,
            "department_id": person.department_id, "department": department,
            "team_id": person.team_id, "team": team,
            "attendance_rate": percent(present, days),
            "hours_per_day": round(float(hours) / present, 1) if present else None,
            "tasks_due": total, "tasks_on_time": on_time,
            "on_time_rate": percent(on_time, total),
            "open_tasks": open_tasks.get(person.id, 0),
        })
    return rows


def groups(rows: list[dict]) -> list[dict]:
    """Roll employees up by sales team, or by department where there is no team."""
    names: dict[str, list[dict]] = {}
    for row in rows:
        names.setdefault(row["team"] or row["department"], []).append(row)
    mean = sum(r["open_tasks"] for r in rows) / len(rows) if rows else 0
    result = []
    for name, members in names.items():
        per_person = sum(m["open_tasks"] for m in members) / len(members)
        due = sum(m["tasks_due"] for m in members)
        result.append({
            "name": name, "department_id": members[0]["department_id"],
            "team_id": members[0]["team_id"], "people": len(members),
            "open_tasks_per_person": round(per_person, 1),
            "workload_ratio": round(per_person / mean, 2) if mean else None,
            "on_time_rate": percent(sum(m["tasks_on_time"] for m in members), due),
            "employee_ids": [m["employee_id"] for m in members],
        })
    return result


def headcount_by_department(rows: list[dict]) -> list[dict]:
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["department"]] = counts.get(row["department"], 0) + 1
    return [{"department": k, "headcount": v} for k, v in counts.items()]


def average_monthly_cost(db: Session, department_id: int, as_of: date) -> float:
    value = db.scalar(select(func.avg(Employee.monthly_cost)).where(
        Employee.department_id == department_id, Employee.hired_on <= as_of))
    return float(value or 0)
