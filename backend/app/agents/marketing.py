from app.agents.base import Finding, Output, Proposal, confidence, evidence, metric

SHIFT = 0.10


def analyse(data: dict) -> Output:
    out = Output()
    window = f"{data['from'][:7]} to {data['to'][:7]}"
    channels = [c for c in data["channels"] if c["spend"]]
    ranked = sorted(channels, key=lambda c: -c["roi"])
    best, worst = ranked[0], ranked[-1]
    limits = ["Single-touch attribution", "Recent leads may still convert",
              f"Unattributed revenue: INR {data['unattributed']['revenue']:,.0f}"]
    out.findings.append(Finding(
        f"Return on spend by channel, {window}",
        "; ".join(f"{c['channel_name']} {c['roi']:+.2f}" for c in ranked),
        [metric(c["channel_name"], c["roi"], "ROI") for c in ranked],
        [evidence("campaigns", data["campaign_ids"])],
        ["ROI is attributed revenue minus spend, divided by spend"], limits,
        confidence(sum(c["closed"] for c in channels))))
    spending = [r for r in data["regions"] if r["spend"]]
    weakest = min(spending, key=lambda r: r["roi"])
    strongest = max(spending, key=lambda r: r["roi"])
    out.findings.append(Finding(
        "Regional performance",
        f"{strongest['region_name']} returns most ({strongest['roi']:+.2f}); "
        f"{weakest['region_name']} least ({weakest['roi']:+.2f}).",
        [metric(r["region_name"], r["roi"], "ROI") for r in spending],
        limitations=limits, confidence=confidence(sum(r["closed"] for r in spending))))
    note = data["research_notes"].get(weakest["region"])
    research = [evidence("documents", [note["id"]])] if note else []
    out.proposals.append(Proposal(
        f"strategy-{weakest['region']}-{data['to'][:7]}", "campaign_strategy",
        f"Rework the campaign mix in {weakest['region_name']}",
        f"{weakest['region_name']} has the lowest return on spend. Test more "
        f"{best['channel_name'].lower()} and less {worst['channel_name'].lower()}.", "medium",
        [metric("ROI", weakest["roi"]), metric("Conversion rate", weakest["conversion_rate"], "%"),
         metric("Spend", weakest["spend"], "INR")],
        [evidence("campaigns", data["campaign_ids"]), *research],
        ["Channel strength company-wide carries over to this region"],
        "Higher return in the region; size not estimated", limits,
        confidence(weakest["closed"])))
    months = 6
    step = round(best["spend"] / months * SHIFT, 2)
    gain = round(step * (best["roi"] + 1), 2)
    out.proposals.append(Proposal(
        f"budget-{best['channel']}-{data['to'][:7]}", "marketing_budget",
        f"Raise the {best['channel_name'].lower()} budget by 10%",
        f"{best['channel_name']} returned {best['roi']:+.2f} on spend over {window}.", "medium",
        [metric("Current monthly spend", round(best["spend"] / months, 2), "INR"),
         metric("Proposed increase", step, "INR"), metric("ROI", best["roi"])],
        [evidence("campaigns", data["campaign_ids"])],
        ["Returns on the extra spend match the average; real returns usually diminish"],
        f"Up to INR {gain:,.0f} more attributed revenue a month (estimate)", limits,
        confidence(best["closed"]), monthly_cost=step))
    return out
