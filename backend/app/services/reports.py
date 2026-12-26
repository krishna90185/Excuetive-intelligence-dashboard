"""Management reports as CSV or PDF, built from the same services as the screens."""

import csv
import io
from datetime import date, datetime

from fpdf import FPDF
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.governance import Recommendation
from app.db.models.org import Department, User
from app.security.deps import department_scope
from app.security.permissions import areas, may_view
from app.services import finance, marketing, metrics, publicity, sales, workforce
from app.services.metrics import Period

# report -> area needed (recommendations are filtered row by row instead)
KINDS = {"overview": "overview", "sales": "sales", "workforce": "workforce", "finance": "finance",
         "marketing": "marketing", "publicity": "publicity", "recommendations": "overview"}

Section = tuple[str, list[str], list[list]]


def safe_cell(value):
    """Stop spreadsheet programs treating text as a formula."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return "" if value is None else value


def _table(title: str, rows: list[dict], columns: list[tuple[str, str]]) -> Section:
    return (title, [label for _, label in columns],
            [[row.get(key) for key, _ in columns] for row in rows])


def build(db: Session, kind: str, period: Period, user: User, as_of: date) -> list[Section]:
    allowed = areas(user)
    department_id = department_scope(user)
    if kind == "overview":
        functions = [("Active employees",
                      lambda db, p: metrics.active_employees(db, p, department_id))]
        if department_id is None or db.get(Department, department_id).code == "SALES":
            functions += [("Calls made", metrics.calls_made),
                          ("Conversion rate %", metrics.conversion_rate)]
        if allowed & {"finance", "sales", "marketing"}:
            functions.insert(0, ("Revenue INR", metrics.revenue))
        if "finance" in allowed:
            functions.append(("Total spend INR", metrics.total_spend))
        rows = [[name, (result := f(db, period)).value, result.definition]
                for name, f in functions]
        return [("Key figures", ["Metric", "Value", "Definition"], rows)]
    if kind == "sales":
        sections = [
            _table("Funnel", sales.funnel(db, period), [("stage", "Stage"), ("count", "Leads")])]
        if "sales_people" in allowed:
            sections.append(_table("Teams", sales.teams(db, period), [
                ("name", "Team"), ("people", "People"), ("calls", "Calls"), ("won", "Won"),
                ("conversion_rate", "Conversion %"), ("revenue", "Revenue INR")]))
            sections.append(_table("People", sales.employees(db, period), [
                ("name", "Employee"), ("calls", "Calls"), ("won", "Won"),
                ("conversion_rate", "Conversion %"), ("revenue", "Revenue INR")]))
        return sections
    if kind == "workforce":
        return [_table("People", workforce.employees(db, period, department_id), [
            ("name", "Employee"), ("department", "Department"),
            ("attendance_rate", "Attendance %"), ("on_time_rate", "On time %"),
            ("open_tasks", "Open tasks")])]
    if kind == "finance":
        return [
            _table("Income", finance.income_by_category(db, period),
                   [("category", "Category"), ("amount", "INR")]),
            _table("Expenses", finance.expense_by_category(db, period),
                   [("category", "Category"), ("amount", "INR")]),
            _table("Budget variance (whole months)", finance.budget_variance(db, period), [
                ("department", "Department"), ("category", "Category"), ("budget", "Budget"),
                ("actual", "Actual"), ("variance", "Variance")])]
    if kind == "marketing":
        rows = marketing.rollup(marketing.campaigns(db, period), "channel", "channel_name")
        columns = [("channel_name", "Channel"), ("leads", "Leads"), ("won", "Won"),
                   ("revenue", "Revenue INR")]
        if "marketing_spend" in allowed:
            columns += [("spend", "Spend INR"), ("roi", "ROI")]
        return [_table("Channels", rows, columns)]
    if kind == "publicity":
        return [_table("Brand reach", publicity.reach_by_region(db, as_of), [
            ("region_name", "Region"), ("reach", "Reach"), ("target_reach", "Target"),
            ("change_percent", "Six-month change %")])]
    rows = [r for r in db.scalars(select(Recommendation).order_by(Recommendation.id))
            if may_view(user, r.category, r.payload.get("department_id"))]
    return [("Recommendations", ["Title", "Category", "Priority", "Status"],
             [[r.title, r.category, r.priority, r.status] for r in rows])]


def header(kind: str, period: Period) -> list[tuple[str, str]]:
    return [
        ("Report", kind.title()),
        ("Period", f"{period.start.isoformat()} to {period.end.isoformat()}"),
        ("Filters", "none"),
        ("Generated at", datetime.now().astimezone().isoformat(timespec="seconds")),
        ("Source", "Executive Intelligence Dashboard database (synthetic data)"),
    ]


def to_csv(head: list, sections: list[Section]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerows(head)
    for title, columns, rows in sections:
        writer.writerows([[], [title], columns])
        writer.writerows([[safe_cell(v) for v in row] for row in rows])
    return buffer.getvalue().encode("utf-8-sig")


def _text(value) -> str:
    return ("" if value is None else str(value)).encode("latin-1", "replace").decode("latin-1")


def to_pdf(head: list, sections: list[Section]) -> bytes:
    pdf = FPDF(orientation="landscape")
    pdf.add_page()
    pdf.set_font("helvetica", size=10)
    for label, value in head:
        pdf.cell(0, 6, _text(f"{label}: {value}"), new_x="LMARGIN", new_y="NEXT")
    for title, columns, rows in sections:
        pdf.ln(4)
        pdf.set_font("helvetica", "B", 11)
        pdf.cell(0, 7, _text(title), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("helvetica", size=8)
        with pdf.table() as table:
            for row in [columns, *rows]:
                line = table.row()
                for value in row:
                    line.cell(_text(value))
    return bytes(pdf.output())
