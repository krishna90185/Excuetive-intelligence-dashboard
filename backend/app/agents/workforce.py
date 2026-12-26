import math

from app.agents.base import Finding, Output, Proposal, confidence, evidence, metric

OVERLOAD = 1.8


def analyse(data: dict) -> Output:
    out = Output()
    month = data["month"][:7]
    groups = data["groups"]
    out.findings.append(Finding(
        f"Workload by team for {month}",
        "; ".join(f"{g['name']}: {g['open_tasks_per_person']} open tasks per person"
                  for g in groups),
        [metric(g["name"], g["open_tasks_per_person"], "tasks per person") for g in groups],
        limitations=["Task counts do not measure difficulty"],
        confidence=confidence(len(data["employees"]))))
    for group in groups:
        ratio = group["workload_ratio"] or 0
        if ratio < OVERLOAD:
            continue
        numbers = [metric("Open tasks per person", group["open_tasks_per_person"], "tasks"),
                   metric("Compared with company average", ratio, "times"),
                   metric("On-time task rate", group["on_time_rate"], "%"),
                   metric("People", group["people"], "employees")]
        proof = [evidence("employees", group["employee_ids"])]
        detail = (f"{group['name']} carries {ratio} times the average open work per person.")
        out.findings.append(Finding(f"{group['name']} is overloaded", detail, numbers, proof,
                                    confidence=confidence(group["people"] * 10)))
        out.proposals.append(Proposal(
            f"workload-{group['name']}-{data['month'][:7]}", "workforce_review",
            f"Rebalance work in {group['name']}", detail, "medium", numbers, proof,
            ["Open tasks at month end show current load"],
            "Shorter queues and fewer late tasks",
            ["Ask the team lead which tasks can move"],
            confidence(group["people"] * 10), group["department_id"]))
        # enough extra people to bring the load to 1.5 times average, at most half the team
        extra = min(math.ceil(group["people"] * (ratio / 1.5 - 1)), math.ceil(group["people"] / 2))
        cost = round(extra * group["average_monthly_cost"], 2)
        load_after = round(group["open_tasks_per_person"] * group["people"]
                           / (group["people"] + extra), 1)
        out.proposals.append(Proposal(
            f"hiring-{group['name']}-{data['month'][:7]}", "hiring",
            f"Hire {extra} for {group['name']}",
            f"{detail} {extra} more people would bring it near 1.5 times average.", "medium",
            numbers, proof,
            ["New hires cost the department's current average",
             "Work divides evenly across the enlarged team"],
            f"Load per person falls to about {load_after} open tasks",
            ["Recruitment time and training are not costed",
             "Try rebalancing before hiring"],
            confidence(group["people"] * 10), group["department_id"], cost,
            extra={"role": "Telecaller" if group["team_id"] else "Executive", "headcount": extra}))

    teams: dict[int, list] = {}
    for person in data["employees"]:
        if person["on_time_rate"] is not None:
            teams.setdefault(person["department_id"], []).append(person)
    for department_id, people in teams.items():
        mean = sum(p["on_time_rate"] for p in people) / len(people)
        for person in people:
            if person["tasks_due"] >= 8 and person["on_time_rate"] <= mean - 30:
                out.proposals.append(Proposal(
                    f"training-{person['employee_id']}-{data['month'][:7]}", "training",
                    f"Offer task-planning support to {person['name']}",
                    f"{person['on_time_rate']}% of tasks were on time against a department "
                    f"average of {round(mean, 1)}%.", "low",
                    [metric("On-time rate", person["on_time_rate"], "%"),
                     metric("Tasks due", person["tasks_due"], "tasks"),
                     metric("Open tasks", person["open_tasks"], "tasks")],
                    [evidence("employees", [person["employee_id"]])],
                    ["One month of task records"], "Better on-time completion",
                    ["Workload and task difficulty may explain the gap"],
                    confidence(person["tasks_due"]), department_id,
                    extra={"employee_id": person["employee_id"]}))
    return out
