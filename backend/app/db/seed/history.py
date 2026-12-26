"""Past decisions with their later results, so predicted and actual can be compared."""

from datetime import date, datetime

from app.db.seed.generate import IST, Dataset
from app.services.periods import add_months

# (region, channel, month decided, predicted extra leads in the following three months as a share)
PAST = [("NORTH", "search", 3, 0.10), ("SOUTH", "social", 4, 0.20), ("WEST", "search", 5, 0.15)]


def _leads(data: Dataset, region: int, channel: int, months: list[date]) -> int:
    campaigns = {c["id"] for c in data["campaigns"]
                 if c["region_id"] == region and c["channel_id"] == channel}
    return sum(1 for x in data["leads"] if x["campaign_id"] in campaigns
               and x["created_on"].replace(day=1) in months)


def with_history(data: Dataset) -> Dataset:
    regions = {r["code"]: r for r in data["regions"]}
    channels = {c["code"]: c for c in data["channels"]}
    recommendations, decisions = [], []
    for number, (region, channel, month, uplift) in enumerate(PAST, start=1):
        r, c = regions[region], channels[channel]
        decided = date(2026, month, 1)
        before = _leads(data, r["id"], c["id"], [add_months(decided, i - 3) for i in range(3)])
        actual = _leads(data, r["id"], c["id"], [add_months(decided, i) for i in range(3)])
        recommendations.append({
            "id": number, "run_id": None, "category": "marketing_budget",
            "title": f"Raise {c['name'].lower()} spend in {r['name']}",
            "description": "Past proposal from the synthetic history.", "priority": "medium",
            "confidence": None, "status": "approved",
            "payload": {
                "key": f"history-{number}", "metrics": [], "evidence": [],
                "assumptions": ["Synthetic past record"], "limitations": [
                    "Other changes in the same months also affect the result"],
                "expected_impact": f"{int(uplift * 100)}% more leads", "department_id": None,
                "outcome": {"metric": "Leads in the following three months", "baseline": before,
                            "predicted": round(before * (1 + uplift)), "actual": actual},
            },
        })
        decisions.append({
            "id": number, "recommendation_id": number, "user_id": 1, "decision": "approved",
            "note": "Synthetic past decision",
            "decided_at": datetime(2026, month, 1, 10, 0, tzinfo=IST),
        })
    return {**data, "recommendations": recommendations, "decisions": decisions}
