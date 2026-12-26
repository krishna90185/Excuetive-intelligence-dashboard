from app.agents.base import Finding, Output, Proposal, confidence, evidence, metric

FALLING = -10  # per cent over six months


def analyse(data: dict) -> Output:
    out = Output()
    budget = data["budget"]
    room = budget["room"]
    needing = [r for r in data["reach"]
               if r["gap"] > 0 and (r["change_percent"] <= FALLING or r["reach"] <
                                    0.9 * r["target_reach"])]
    if not needing:
        out.findings.append(Finding(
            "More publicity is not justified now",
            "No region is well below its reach target or falling.",
            [metric("Budget room", room, "INR")], confidence=0.6))
    needing.sort(key=lambda r: -r["gap"])
    remaining = room
    for region in needing:
        needed = round(region["gap"] * data["cost_per_reach"], 2)
        amount = round(min(needed, remaining), 2)
        numbers = [metric("Reach", region["reach"], "people"),
                   metric("Target", region["target_reach"], "people"),
                   metric("Change over six months", region["change_percent"], "%"),
                   metric("Estimated cost to close the gap", needed, "INR")]
        proof = [evidence("brand_reach", region["record_ids"])]
        detail = (f"Reach in {region['region_name']} is {region['gap']:,} below target.")
        out.findings.append(Finding(
            f"Brand reach is short in {region['region_name']}", detail, numbers, proof,
            ["Reach responds to spend at the past twelve months' average cost"],
            ["Observed: reach and target. Estimated: cost and effect"], 0.6))
        if amount <= 0:
            continue
        remaining -= amount
        out.proposals.append(Proposal(
            f"publicity-{region['region']}-{data['as_of'][:7]}", "publicity_funding",
            f"Fund publicity in {region['region_name']}",
            f"{detail} Suggested funding: INR {amount:,.0f}.", "medium", numbers, proof,
            ["Cost per person reached stays at its twelve-month average",
             "Funding stays within this month's remaining publicity budget"],
            f"About {int(amount / data['cost_per_reach']):,} more people reached (estimate)",
            ["Reach does not guarantee leads or revenue"], confidence(len(proof[0]["record_ids"])),
            monthly_cost=amount, extra={
                "budget_room": room,
                "track": {"measure": "reach", "region": region["region"],
                          "predicted": region["reach"] + int(amount / data["cost_per_reach"])}}))
    return out
