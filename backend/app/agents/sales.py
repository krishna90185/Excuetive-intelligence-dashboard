from app.agents.base import Finding, Output, Proposal, confidence, evidence, metric


def analyse(data: dict) -> Output:
    out = Output()
    month = data["month"][:7]
    funnel = data["funnel"]
    out.findings.append(Finding(
        f"Sales funnel for {month}",
        ", ".join(f"{s['stage']} {s['count']}" for s in funnel),
        [metric(s["stage"], s["count"], "leads") for s in funnel],
        assumptions=["The funnel follows leads created in the month"],
        limitations=["Recent leads may still convert"],
        confidence=confidence(funnel[0]["count"])))

    before = {r["code"]: r for r in data["regions_before"]}
    for region in data["regions"]:
        usual = before.get(region["code"], {}).get("conversion_rate")
        rate = region["conversion_rate"]
        if usual and rate is not None and region["closed"] >= 20 and rate <= 0.6 * usual:
            team = next((t for t in data["teams"]
                         if t["name"].split()[0] in region["name"]), None)
            numbers = [metric("Conversion rate", rate, "%"),
                       metric("Previous six months", usual, "%"),
                       metric("Leads closed", region["closed"], "leads")]
            reasons = ", ".join(f"{r['reason']} {r['count']}" for r in data["loss_reasons"][:3])
            detail = (f"Conversion was {rate}% against {usual}% before. "
                      f"Company-wide loss reasons that month: {reasons}.")
            proof = [evidence("employees", [p["employee_id"] for p in data["people"]
                                            if team and p["team_id"] == team["team_id"]])]
            out.findings.append(Finding(
                f"Conversions fell in {region['name']}", detail, numbers, proof,
                limitations=["The records show what changed, not why"],
                confidence=confidence(region["closed"])))
            out.proposals.append(Proposal(
                f"sales-drop-{region['code']}-{month}", "sales_review",
                f"Review conversion in {region['name']}", detail, "high", numbers, proof,
                ["Last complete month compared with the six months before it"],
                f"Returning to {usual}% would win about "
                f"{round(region['closed'] * (usual - rate) / 100)} more deals a month",
                ["Cause not established; check calls and loss reasons with the team"],
                confidence(region["closed"]), data["sales_department_id"]))

    stalled = data["stalled"]
    by_team: dict[str, list] = {}
    for lead in stalled:
        by_team.setdefault(lead["team"], []).append(lead)
    for team, leads in sorted(by_team.items(), key=lambda kv: -len(kv[1])):
        if len(leads) < 40 or len(leads) <= len(stalled) / 3:
            continue
        ids = [lead["lead_id"] for lead in leads]
        numbers = [metric("Stalled leads in team", len(leads), "leads"),
                   metric("Stalled leads in company", len(stalled), "leads")]
        out.findings.append(Finding(
            f"Follow-up gap in {team}",
            f"{len(leads)} of {len(stalled)} stalled leads belong to {team}.",
            numbers, [evidence("leads", ids)], ["Stalled means no follow-up for 14 days"],
            confidence=confidence(len(leads))))
        owners: dict[int, list] = {}
        for lead in leads:
            owners.setdefault(lead["employee_id"], []).append(lead)
        worst, mine = max(owners.items(), key=lambda kv: len(kv[1]))
        person = next(p for p in data["people"] if p["employee_id"] == worst)
        out.proposals.append(Proposal(
            f"sales-stalled-{team}", "sales_review", f"Review follow-up in {team}",
            f"{len(leads)} open leads have had no follow-up for 14 days or more.", "high",
            numbers, [evidence("leads", ids)], ["Stalled means no follow-up for 14 days"],
            "Contacting stalled leads can recover some of them; the share is unknown",
            confidence=confidence(len(leads)), department_id=data["sales_department_id"]))
        out.proposals.append(Proposal(
            f"sales-employee-{worst}", "sales_review", f"Review with {person['name']}",
            f"{person['name']} holds {len(mine)} stalled leads.", "medium",
            [metric("Calls, last quarter", person["calls"], "calls"),
             metric("Conversion rate, last quarter", person["conversion_rate"], "%"),
             metric("Stalled leads", len(mine), "leads")],
            [evidence("leads", [m["lead_id"] for m in mine])],
            ["Outcomes and context are considered, not call counts alone"],
            "Clearer follow-up priorities", ["Workload and leave should be checked first"],
            confidence(len(mine)), data["sales_department_id"],
            extra={
                "employee_id": worst,
                "strengths": [f"{person['won']} deals won last quarter",
                              f"{person['calls']} calls made last quarter"],
                "gaps": [f"{len(mine)} leads without follow-up",
                         f"{person['follow_ups_missed']} planned follow-ups not done"],
                "next_actions": ["Agree which stalled leads to contact or close this week",
                                 "Check whether the workload needs to be shared"],
            }))
    return out
