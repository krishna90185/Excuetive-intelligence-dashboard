"""Builds the synthetic company in memory. No database, no clock: the seed decides everything."""

import random
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

Dataset = dict[str, list[dict]]

SEED = 20261226
START = date(2025, 1, 1)
AS_OF = date(2026, 12, 26)
IST = timezone(timedelta(hours=5, minutes=30))

REGIONS = [
    ("NORTH", "North India", "356"),
    ("SOUTH", "South India", "356"),
    ("EAST", "East India", "356"),
    ("WEST", "West India", "356"),
    ("AE", "United Arab Emirates", "784"),
    ("SG", "Singapore", "702"),
    ("GB", "United Kingdom", "826"),
]
# code, name, typical monthly spend, leads per sqrt(spend / 1000), win-rate factor
CHANNELS = [
    ("search", "Search ads", 190_000, 1.45, 1.10),
    ("social", "Social media", 140_000, 1.50, 0.85),
    ("email", "Email", 60_000, 1.35, 0.95),
    ("events", "Events", 160_000, 0.95, 1.20),
    ("referral", "Referral programme", 80_000, 1.20, 1.45),
    ("print", "Print", 100_000, 0.70, 0.75),
]
DEPARTMENTS = [
    ("SALES", "Sales and Calling", 30),
    ("MARKETING", "Marketing", 8),
    ("FINANCE", "Finance", 6),
    ("HR", "Human Resources", 4),
    ("PUBLICITY", "Publicity and Funding", 4),
    ("OPERATIONS", "Operations", 8),
]
SALES_TEAMS = ["North", "South", "East", "West", "International"]
JOB_TITLES = {
    "SALES": "Telecaller",
    "MARKETING": "Marketing Executive",
    "FINANCE": "Finance Executive",
    "HR": "HR Executive",
    "PUBLICITY": "Publicity Executive",
    "OPERATIONS": "Operations Executive",
}
FIRST = ["Aarav", "Diya", "Kabir", "Isha", "Rohan", "Meera", "Vikram", "Anaya", "Farhan", "Tara",
         "Nikhil", "Sana", "Arjun", "Leela", "Devan"]
LAST = ["Avasarala", "Bedi", "Chandran", "Dsouza", "Eapen", "Ghosh", "Hegde", "Iyer", "Joshi",
        "Kulkarni", "Lal", "Menon"]
TASKS = ["Update lead records", "Prepare weekly summary", "Follow up pending files",
         "Review customer documents", "Plan next week"]
OUTCOMES_CONNECTED = ["interested", "callback", "not_interested", "documents_requested"]
LOST_REASONS = ["price", "no_response", "chose_competitor", "not_eligible"]


def money(value: float) -> Decimal:
    return Decimal(int(round(value))).quantize(Decimal("0.01"))


def month_starts() -> list[date]:
    return [date(y, m, 1) for y in (2025, 2026) for m in range(1, 13)]


def month_end(month: date) -> date:
    following = date(month.year + month.month // 12, month.month % 12 + 1, 1)
    return following - timedelta(days=1)


def workday(rng: random.Random, start: date, end: date) -> date:
    """A random day in [start, end], never a Sunday unless the range holds nothing else."""
    day = start + timedelta(days=rng.randint(0, max((end - start).days, 0)))
    if day.weekday() == 6:
        day = day - timedelta(days=1) if day > start else min(day + timedelta(days=1), end)
    return day


class Builder:
    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.data: Dataset = {}

    def add(self, table: str, **row) -> int:
        rows = self.data.setdefault(table, [])
        row = {"id": len(rows) + 1, **row}
        rows.append(row)
        return row["id"]

    def expense(self, department: str, category: str, day: date, amount: Decimal, text: str) -> int:
        expense_id = self.add(
            "expenses",
            department_id=self.department[department],
            category=category,
            expense_date=day,
            amount=amount,
            description=text,
        )
        paid_on = day + timedelta(days=self.rng.randint(3, 20))
        if paid_on <= AS_OF:
            self.add("payments", expense_id=expense_id, paid_on=paid_on, amount=amount)
        return expense_id

    def organisation(self) -> None:
        self.add("company", name="Meridian Capital Finance (synthetic)", currency="INR",
                 opening_balance=money(45_000_000), opening_date=START, as_of_date=AS_OF)
        self.region = {
            code: self.add("regions", code=code, name=name, country_iso_numeric=iso)
            for code, name, iso in REGIONS
        }
        self.channel = {c[0]: self.add("channels", code=c[0], name=c[1]) for c in CHANNELS}
        self.department = {
            code: self.add("departments", code=code, name=name) for code, name, _ in DEPARTMENTS
        }
        self.team = {}
        for name in SALES_TEAMS:
            region = self.region.get(name.upper())
            self.team[name] = self.add("teams", department_id=self.department["SALES"],
                                       region_id=region, name=f"{name} Sales")
        names = self.rng.sample([f"{f} {last}" for f in FIRST for last in LAST], 60)
        self.people: dict[str, list[int]] = {}
        self.team_people: dict[str, list[int]] = {name: [] for name in SALES_TEAMS}
        for code, _, count in DEPARTMENTS:
            for i in range(count):
                team_name = SALES_TEAMS[i // 6] if code == "SALES" else None
                lead = (i % 6 == 0) if code == "SALES" else i == 0
                number = sum(map(len, self.people.values())) + 1
                employee = self.add(
                    "employees",
                    department_id=self.department[code],
                    team_id=self.team.get(team_name),
                    code=f"E{number:03d}",
                    name=names[number - 1],
                    job_title=("Team Lead" if code == "SALES" else "Manager") if lead
                    else JOB_TITLES[code],
                    hired_on=date(2024, 1, 1) + timedelta(days=self.rng.randint(0, 360)),
                    left_on=None,
                    monthly_cost=money(self.rng.randrange(35, 70) * 1000 * (1.5 if lead else 1)),
                )
                self.people.setdefault(code, []).append(employee)
                if team_name:
                    self.team_people[team_name].append(employee)

    def work_records(self) -> None:
        rng = self.rng
        west = set(self.team_people["West"])
        days = [START + timedelta(days=i) for i in range((AS_OF - START).days + 1)]
        days = [d for d in days if d.weekday() != 6]
        for employee in (e["id"] for e in self.data["employees"]):
            for day in days:
                roll = rng.random()
                status = "present" if roll < 0.93 else ("leave" if roll < 0.97 else "absent")
                hours = money(rng.choice([8, 8, 8, 9, 7]) + (1 if employee in west else 0))
                self.add("attendance", employee_id=employee, day=day, status=status,
                         hours=hours if status == "present" else money(0))
            for month in month_starts():
                last = min(month_end(month), AS_OF)
                for _ in range(14 if employee in west else 8):
                    assigned = workday(rng, month, last)
                    due = assigned + timedelta(days=rng.randint(3, 12))
                    done = assigned + timedelta(days=rng.randint(1, 10))
                    finished = rng.random() < (0.85 if employee in west else 0.97)
                    self.add("tasks", employee_id=employee, title=rng.choice(TASKS),
                             assigned_on=assigned, due_on=due,
                             completed_on=done if finished and done <= AS_OF else None,
                             effort_hours=money(rng.randint(1, 8)))
        for employee in self.people["SALES"]:
            for month in month_starts():
                for metric, value in (("calls", 300), ("wins", 3), ("revenue", 450_000)):
                    self.add("targets", employee_id=employee, month=month, metric=metric,
                             value=money(value))

    def campaigns_and_leads(self) -> None:
        rng = self.rng
        rotating = ["email", "events", "referral", "print"]
        spec = {c[0]: c for c in CHANNELS}
        for quarter in range(8):
            months = month_starts()[quarter * 3 : quarter * 3 + 3]
            for index, (region, region_name, _) in enumerate(REGIONS):
                for code in ("search", "social", rotating[(index + quarter) % 4]):
                    _, channel_name, typical, lead_rate, win_factor = spec[code]
                    scale = rng.uniform(0.55, 1.45) * (1.0 if index < 4 else 0.75)
                    campaign = self.add(
                        "campaigns",
                        channel_id=self.channel[code],
                        region_id=self.region[region],
                        name=f"{region_name} {channel_name} Q{quarter % 4 + 1} {months[0].year}",
                        starts_on=months[0],
                        ends_on=month_end(months[-1]),
                        budget=money(typical * scale * 3),
                    )
                    for month in months:
                        spend = typical * scale * rng.uniform(0.85, 1.15)
                        if code == "events" and month == date(2026, 11, 1):
                            spend *= 4  # planted overspend
                        day = workday(rng, month, month + timedelta(days=9))
                        expense = self.expense(
                            "MARKETING", "events" if code == "events" else "marketing", day,
                            money(spend), f"{channel_name}: {region_name}")
                        self.add("marketing_spend", campaign_id=campaign, expense_id=expense)
                        effective = min(spend, typical * scale * 1.3)
                        reach = lead_rate * (effective / 1000) ** 0.5
                        count = round(reach * rng.uniform(0.85, 1.15))
                        for _ in range(count):
                            self.lead(region, campaign, month, win_factor)
        for month in month_starts():
            for region, _, _ in REGIONS:
                for _ in range(rng.randint(3, 7)):
                    self.lead(region, None, month, 1.0)

    def lead(self, region: str, campaign: int | None, month: date, win_factor: float) -> None:
        rng = self.rng
        team = region.title() if region in ("NORTH", "SOUTH", "EAST", "WEST") else "International"
        owner = rng.choice(self.team_people[team])
        created = workday(rng, month, min(month_end(month), AS_OF))
        closes = workday(rng, created + timedelta(days=4), created + timedelta(days=45))
        abandoned = rng.random() < (0.15 if region == "EAST" else 0.02)
        closed_on = None if abandoned or closes > AS_OF else closes
        status = "open"
        if closed_on:
            chance = 0.25 * win_factor
            if region == "SOUTH" and date(2026, 11, 1) <= closed_on <= date(2026, 11, 30):
                chance *= 0.3  # planted conversion drop
            status = "won" if rng.random() < chance else "lost"
        qualified = None
        if status == "won" or rng.random() < 0.5:
            qualified = min(created + timedelta(days=rng.randint(1, 3)), closed_on or AS_OF)
        lead = self.add(
            "leads", region_id=self.region[region], campaign_id=campaign, owner_employee_id=owner,
            created_on=created, status=status, qualified_on=qualified, closed_on=closed_on,
            lost_reason=rng.choice(LOST_REASONS) if status == "lost" else None,
        )
        last_contact = closed_on or min(created + timedelta(days=40), AS_OF)
        # calls are spread over the lead's whole expected life; those after today have not happened
        expected_end = closed_on or created + timedelta(days=40)
        for number in range(rng.randint(2, 8)):
            day = workday(rng, created, expected_end)
            if day > AS_OF:
                continue
            connected = rng.random() < 0.6
            moment = datetime.combine(day, time(rng.randint(9, 18), rng.randrange(60)), tzinfo=IST)
            self.add(
                "calls", lead_id=lead, employee_id=owner, called_at=moment, connected=connected,
                duration_seconds=rng.randint(30, 600) if connected else 0,
                outcome=rng.choice(OUTCOMES_CONNECTED) if connected else "no_answer",
                is_cold=number == 0 and campaign is None,
            )
        for _ in range(rng.randint(1, 2)):
            due = created + timedelta(days=rng.randint(2, 12))
            done = due if due <= last_contact else None
            self.add("follow_ups", lead_id=lead, employee_id=owner, due_on=due, done_on=done,
                     note="Call back about the application")
        if status == "open":
            # East leaves many open leads untouched; other teams mostly keep up
            neglected = rng.random() < (0.9 if abandoned else 0.5) if region == "EAST" \
                else abandoned and rng.random() < 0.3
            recent = AS_OF - timedelta(days=rng.randint(0, 10))
            if not neglected and recent >= created:
                self.add("follow_ups", lead_id=lead, employee_id=owner, due_on=recent,
                         done_on=recent, note="Status check")
        if status == "won":
            amount = money(rng.triangular(40_000, 420_000, 130_000))
            deal = self.add("deals", lead_id=lead, employee_id=owner, won_on=closed_on,
                            amount=amount)
            self.add("income", received_on=closed_on, category="sales_revenue", amount=amount,
                     deal_id=deal)

    def operating_money(self) -> None:
        rng = self.rng
        for month in month_starts():
            last = min(month_end(month), AS_OF)
            self.add("income", received_on=workday(rng, month, last), category="service_fees",
                     amount=money(rng.uniform(600_000, 900_000)), deal_id=None)
            for code, name, _ in DEPARTMENTS:
                pay = sum(
                    (e["monthly_cost"] for e in self.data["employees"]
                     if e["department_id"] == self.department[code]), Decimal(0))
                for category, amount in (
                    ("salaries", pay),
                    ("rent", money(120_000)),
                    ("software", money(rng.uniform(20_000, 35_000))),
                    ("travel", money(rng.uniform(15_000, 45_000))),
                ):
                    day = workday(rng, month, last)
                    self.expense(code, category, day, amount, f"{name} {category}")
                    planned = float(pay) if category == "salaries" else \
                        {"rent": 120_000, "software": 30_000, "travel": 33_000}[category]
                    self.add("budgets", department_id=self.department[code], category=category,
                             month=month, amount=money(planned))
            for category, planned in (("marketing", 2_700_000), ("events", 420_000)):
                self.add("budgets", department_id=self.department["MARKETING"], category=category,
                         month=month, amount=money(planned))
            self.add("budgets", department_id=self.department["PUBLICITY"], category="publicity",
                     month=month, amount=money(700_000))

    def publicity(self) -> None:
        rng = self.rng
        for position, month in enumerate(month_starts()):
            for index, (region, region_name, _) in enumerate(REGIONS):
                target = (220 - index * 20) * 1000
                level = rng.uniform(0.97, 1.08)
                if region in ("SOUTH", "GB") and position >= 18:
                    level = 0.95 - 0.05 * (position - 18)  # reach falls in the last half year
                self.add("brand_reach", region_id=self.region[region], month=month,
                         reach=int(target * level), target_reach=target)
                if month.month % 3 == (index % 3 + 1) % 3:
                    day = workday(rng, month, min(month_end(month), AS_OF))
                    expense = self.expense("PUBLICITY", "publicity", day,
                                           money(rng.uniform(120_000, 260_000)),
                                           f"Publicity: {region_name}")
                    self.add("publicity_activities", region_id=self.region[region],
                             expense_id=expense, name=f"{region_name} outreach",
                             activity_date=day)

    def documents(self) -> None:
        for code, name, _ in REGIONS:
            self.add("documents", kind="market_research", region_id=self.region[code],
                     title=f"{name} market note",
                     body=f"Synthetic research note for {name}. Customers compare interest rates "
                          "and response time. Referrals and search enquiries convert best; print "
                          "reaches fewer qualified borrowers.", embedding=None)
        for title, body in (
            ("Employee monitoring notice",
             "Only work records are tracked: calls, leads, follow-ups, attendance, tasks and "
             "targets. Access is limited by role and recorded."),
            ("Recommendation policy",
             "Agent suggestions are proposals. An authorised person approves, rejects or defers "
             "each one. No payment or employee action happens automatically."),
        ):
            self.add("documents", kind="policy", region_id=None, title=title, body=body,
                     embedding=None)


def generate(seed: int = SEED) -> Dataset:
    builder = Builder(seed)
    builder.organisation()
    builder.work_records()
    builder.campaigns_and_leads()
    builder.operating_money()
    builder.publicity()
    builder.documents()
    return builder.data
