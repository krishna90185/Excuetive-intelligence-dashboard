"""Agent 6: combines the others. Text comes from their findings, optionally rephrased."""

import json

from app.agents.base import Finding, Output
from app.services.llm import grounded

PRIORITY = {"high": 0, "medium": 1, "low": 2}


def analyse(data: dict) -> Output:
    proposals = sorted(data["proposals"], key=lambda p: (PRIORITY[p.priority],
                                                         -(p.confidence or 0), p.title))
    challenged = [p for p in proposals if p.extra.get("finance_challenge")]
    refused = [p.title for p in challenged if not p.extra["finance_challenge"]["affordable"]]
    failed = data["failed"]
    headline = [f.title for f in data["findings"]
                if any(word in f.title for word in ("fell", "Unusual", "overloaded", "short",
                                                    "gap"))]
    summary = ("Needs attention: " + "; ".join(headline) + "." if headline
               else "No major problem was found.")
    if failed:
        summary += f" Incomplete: the {', '.join(failed)} agent failed."
    facts = json.dumps([{"title": f.title, "detail": f.detail} for f in data["findings"]])
    narrative = data["llm"].generate(
        "You brief a Managing Director. In at most five sentences, summarise ONLY these facts. "
        "Do not add numbers or causes that are not listed.\n"
        + facts)
    if narrative and not grounded(narrative, facts):
        narrative = None
    out = Output()
    out.findings.append(Finding(
        "Executive summary", narrative or summary,
        assumptions=["Built from the findings of the five specialist agents"],
        limitations=[] if narrative else ["Written explanation unavailable; rule-based summary"]))
    out.findings.append(Finding(
        "Finance challenge",
        (f"{len(challenged)} costed proposals were tested. "
         + (f"Not affordable: {', '.join(refused)}." if refused else "All are affordable."))))
    out.findings.append(Finding(
        "Ranked recommendations", "\n".join(
            f"{number}. {p.title} ({p.priority})" for number, p in enumerate(proposals, 1))))
    return out
