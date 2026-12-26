from app.agents.base import Finding, Output, Proposal, confidence, evidence, metric


def analyse(data: dict) -> Output:
    out = Output()
    month = data["month"][:7]
    cash = data["cash"]
    out.findings.append(Finding(
        "Cash position",
        f"Cash is INR {cash['cash']:,.0f} with an average monthly surplus of "
        f"INR {cash['average_monthly_surplus']:,.0f}.",
        [metric("Cash", cash["cash"], "INR"),
         metric("Average monthly surplus", cash["average_monthly_surplus"], "INR")],
        assumptions=["Surplus is averaged over the last six complete months"],
        confidence=0.8))
    over = [v for v in data["variance"] if v["variance"] > 0]
    over.sort(key=lambda v: -v["variance"])
    out.findings.append(Finding(
        f"Budget variance for {month}",
        "; ".join(f"{v['department']} {v['category']} over by INR {v['variance']:,.0f}"
                  for v in over[:5]) or "No category is over budget",
        [metric(f"{v['department']} {v['category']}", v["variance"], "INR") for v in over[:5]],
        confidence=0.8))
    for flag in data["unusual"]:
        numbers = [metric("Spend", flag["amount"], "INR"),
                   metric("Usual", flag["baseline"], "INR")]
        proof = [evidence("expenses", flag["record_ids"])]
        out.findings.append(Finding(
            f"Unusual {flag['category']} spending", flag["explanation"], numbers, proof,
            ["Unusual means at least twice the previous six-month average"],
            ["An unusual amount may still be planned"],
            confidence(len(flag["record_ids"]) * 10)))
        if flag["category"] in ("events", "marketing"):
            out.proposals.append(Proposal(
                f"overspend-{flag['category']}-{flag['month'][:7]}", "marketing_budget",
                f"Check the {flag['category']} overspend", flag["explanation"], "high", numbers,
                proof, ["The previous six months represent normal spending"],
                "Confirm the spend was intended before it repeats",
                confidence=confidence(len(flag["record_ids"]) * 10)))
    return out
