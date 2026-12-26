"""Demo accounts. Kept out of generate() because password hashes are salted."""

from app.db.seed.generate import Dataset
from app.security.passwords import hash_password

ACCOUNTS = [
    ("md", "md", None),
    ("finance", "finance_manager", "FINANCE"),
    ("sales", "sales_manager", "SALES"),
    ("marketing", "marketing_manager", "MARKETING"),
    ("hr", "hr_manager", "HR"),
    ("publicity.manager", "department_manager", "PUBLICITY"),
    ("analyst", "analyst", None),
]


def with_users(data: Dataset, password: str | None) -> Dataset:
    departments = {d["code"]: d["id"] for d in data["departments"]}
    hashed = hash_password(password) if password else None
    users = [
        {"id": number, "email": f"{name}@example.test", "password_hash": hashed, "role": role,
         "employee_id": None, "department_id": departments.get(department), "active": True}
        for number, (name, role, department) in enumerate(ACCOUNTS, start=1)
    ]
    return {**data, "users": users}
