"""Who may see and decide what. The design document's table, in code."""

from app.db.models.org import User

ALL_AREAS = frozenset({
    "overview", "sales", "sales_people", "workforce", "finance", "marketing", "marketing_spend",
    "publicity", "audit", "agents",
})

ROLE_AREAS = {
    "md": ALL_AREAS,
    "finance_manager": {"overview", "finance", "marketing", "marketing_spend", "publicity",
                        "agents"},
    "sales_manager": {"overview", "sales", "sales_people", "agents"},
    "marketing_manager": {"overview", "marketing", "marketing_spend", "publicity", "agents"},
    "hr_manager": {"overview", "workforce", "agents"},
    "department_manager": {"overview", "workforce"},
    "analyst": {"overview", "sales", "marketing"},
}

# which area a recommendation category belongs to, for reading it
CATEGORY_VIEWERS = {
    "sales_review": {"md", "sales_manager", "hr_manager"},
    "workforce_review": {"md", "hr_manager"},
    "training": {"md", "hr_manager", "sales_manager"},
    "hiring": {"md", "hr_manager", "finance_manager"},
    "campaign_strategy": {"md", "marketing_manager"},
    "marketing_budget": {"md", "marketing_manager", "finance_manager"},
    "publicity_funding": {"md", "marketing_manager", "finance_manager"},
}
CATEGORY_DECIDERS = {
    "sales_review": {"md", "sales_manager"},
    "workforce_review": {"md", "hr_manager"},
    "training": {"md", "hr_manager"},
    "hiring": {"md"},
    "campaign_strategy": {"md", "marketing_manager"},
    "marketing_budget": {"md"},
    "publicity_funding": {"md"},
}
DEPARTMENT_CATEGORIES = {"sales_review", "workforce_review", "training"}


def areas(user: User) -> set[str]:
    return set(ROLE_AREAS.get(user.role, set()))


def _own_department(user: User, category: str, department_id: int | None) -> bool:
    return (user.role == "department_manager" and category in DEPARTMENT_CATEGORIES
            and department_id is not None and department_id == user.department_id)


def may_view(user: User, category: str, department_id: int | None) -> bool:
    # a sales manager reads training proposals for the sales department only
    if user.role == "sales_manager" and category == "training":
        return department_id is not None and department_id == user.department_id
    return (user.role in CATEGORY_VIEWERS.get(category, set())
            or _own_department(user, category, department_id))


def may_decide(user: User, category: str, department_id: int | None) -> bool:
    return (user.role in CATEGORY_DECIDERS.get(category, set())
            or _own_department(user, category, department_id))
