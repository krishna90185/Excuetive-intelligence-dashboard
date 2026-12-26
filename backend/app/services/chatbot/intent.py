"""Rule-based understanding of a command: view, region, period and question type."""

import re
from dataclasses import dataclass
from datetime import date

from app.services.periods import add_months, month_end

MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september",
          "october", "november", "december"]
REGION_WORDS = {
    "south": "SOUTH", "north": "NORTH", "east": "EAST", "west": "WEST", "uae": "AE",
    "emirates": "AE", "dubai": "AE", "singapore": "SG", "uk": "GB", "united kingdom": "GB",
    "britain": "GB",
}
REGION_CODES = frozenset(REGION_WORDS.values())
# checked in order: the more specific views first
POLICY = r"\bpolicy\b|privacy|monitored|monitoring"
VIEW_PATTERNS = [
    ("/audit", r"\baudit\b"),
    ("/reports", r"\b(report|download|export)\w*"),
    ("/simulator", r"what[- ]?if|simulat|what happens|scenario"),
    ("/recommendations", r"recommend|suggestion|approv|\bpending"),
    ("/agents", r"\bagents?\b"),
    ("/publicity", r"publicity|brand|\breach\b"),
    ("/regions", r"\bmap\b|regional|compare regions|\bregions\b(?!.*reach)"),
    ("/marketing", r"marketing|campaign|channel|\broi\b|return on spend|spend share"),
    ("/sales", r"sales|call|telecall|\blead|funnel|conver|\bdeal|clos(e|ing)|stalled|revenue"),
    ("/workforce", r"workforce|attendance|headcount|overload|\btasks?\b|productiv|employee|hiring"
                   r"|training|capacity"),
    ("/finance", r"financ|cash|budget|variance|unusual|spend|spent|expense|income|payment"),
    ("/", r"overview|summary|dashboard|home"),
]


@dataclass
class Intent:
    view: str | None
    region: str | None
    start: date | None
    end: date | None
    question: str  # navigate | why | stalled | explain | value


def period_from(text: str, today: date) -> tuple[date, date] | None:
    this_month = today.replace(day=1)
    if "this month" in text:
        return this_month, today
    if "last month" in text:
        start = add_months(today, -1)
        return start, month_end(start)
    quarter = date(today.year, (today.month - 1) // 3 * 3 + 1, 1)
    if "this quarter" in text:
        return quarter, today
    if "last quarter" in text:
        start = add_months(quarter, -3)
        return start, month_end(add_months(start, 2))
    if "this year" in text:
        return date(today.year, 1, 1), today
    if "last year" in text:
        return date(today.year - 1, 1, 1), date(today.year - 1, 12, 31)
    for number, name in enumerate(MONTHS, start=1):
        found = re.search(rf"\b{name}\b(?:\s+(\d{{4}}))?", text)
        if found and (name != "may" or re.search(r"\b(in|for|of) may\b|\bmay \d{4}", text)):
            year = int(found.group(1)) if found.group(1) else (
                today.year if number <= today.month else today.year - 1)
            start = date(year, number, 1)
            return start, min(month_end(start), today) if year == today.year else month_end(start)
    return None


def parse(message: str, today: date, context: dict) -> Intent:
    text = message.lower().strip()
    view = next((v for v, pattern in VIEW_PATTERNS if re.search(pattern, text)), None)
    region = next((code for word, code in REGION_WORDS.items()
                   if re.search(rf"\b{word}\b", text)), None)
    period = period_from(text, today)

    question = "navigate"
    if re.search(POLICY, text):
        return Intent(None, None, None, None, "policy")
    if re.search(r"\bwhy\b", text):
        question = "why"
    elif "stalled" in text:
        question = "stalled"
    elif re.search(r"explain|what does (this|the) (chart|graph)", text):
        question = "explain"
    elif re.search(r"\b(what|how much|how many|which|any|did|are|is|do)\b", text):
        question = "value"

    previous = context.get("filters") or {}
    if view is None and (question in ("explain", "why") or region or period):
        view = context.get("view")
    if region is None:
        region = previous.get("region")
    if period is None and previous.get("from") and previous.get("to"):
        period = date.fromisoformat(previous["from"]), date.fromisoformat(previous["to"])
    return Intent(view, region, *(period or (None, None)), question)
