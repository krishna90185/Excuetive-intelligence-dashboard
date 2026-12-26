"""What-if budget scenarios. Estimates, calculated here, never by the language model."""

import numpy as np
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.finance import Company, Expense, MarketingSpend
from app.db.models.sales import Campaign, Channel, Deal, Lead, Region
from app.services.metrics import Period
from app.services.periods import add_months, month_end


def _campaign_months(db: Session, channel_id: int) -> tuple[list[float], list[int]]:
    month = func.date_trunc("month", Expense.expense_date)
    spend = db.execute(
        select(MarketingSpend.campaign_id, month, func.sum(Expense.amount))
        .join(Expense, Expense.id == MarketingSpend.expense_id)
        .join(Campaign, Campaign.id == MarketingSpend.campaign_id)
        .where(Campaign.channel_id == channel_id)
        .group_by(MarketingSpend.campaign_id, month)).all()
    created = func.date_trunc("month", Lead.created_on)
    leads = {(c, m.date()): n for c, m, n in db.execute(
        select(Lead.campaign_id, created, func.count(Lead.id))
        .where(Lead.campaign_id.is_not(None)).group_by(Lead.campaign_id, created))}
    pairs = [(float(s), leads.get((c, m.date()), 0)) for c, m, s in spend]
    pairs = [(s, n) for s, n in pairs if s > 0 and n > 0]
    return [s for s, _ in pairs], [n for _, n in pairs]


def _fit(spend: list[float], leads: list[int]) -> tuple[float, float]:
    """Exponent b of leads ∝ spend^b, and its standard error."""
    if len(spend) < 8:
        raise ValueError("Too little history for this channel")
    x, y = np.log(spend), np.log(leads)
    slope, intercept = np.polyfit(x, y, 1)
    residual = y - (slope * x + intercept)
    error = np.sqrt((residual**2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())
    return float(min(max(slope, 0.05), 1.0)), float(error)


def channels(db: Session) -> list[dict]:
    return [{"code": c.code, "name": c.name}
            for c in db.scalars(select(Channel).order_by(Channel.id))]


def scenario(db: Session, channel_code: str, region_code: str | None,
             proposed: float | None) -> dict:

    channel = db.scalars(select(Channel).where(Channel.code == channel_code)).first()
    if not channel:
        raise ValueError("Unknown channel")
    where = [Campaign.channel_id == channel.id]
    if region_code:
        region = db.scalars(select(Region).where(Region.code == region_code.upper())).first()
        if not region:
            raise ValueError("Unknown region")
        where.append(Campaign.region_id == region.id)
    as_of = db.scalars(select(Company.as_of_date)).one()
    last = add_months(as_of, -1)
    window = Period(add_months(last, -5), month_end(last))
    total_spend = float(db.scalar(
        select(func.coalesce(func.sum(Expense.amount), 0))
        .join(MarketingSpend, MarketingSpend.expense_id == Expense.id)
        .join(Campaign, Campaign.id == MarketingSpend.campaign_id)
        .where(*where, Expense.expense_date.between(window.start, window.end))))
    if not total_spend:
        raise ValueError("No spend on this channel in the last six months")
    total_leads = db.scalar(
        select(func.count(Lead.id)).join(Campaign, Campaign.id == Lead.campaign_id)
        .where(*where, Lead.created_on.between(window.start, window.end)))
    closed, won = db.execute(
        select(func.count(Lead.id), func.count(Lead.id).filter(Lead.status == "won"))
        .join(Campaign, Campaign.id == Lead.campaign_id)
        .where(*where, Lead.closed_on.between(window.start, window.end))).one()
    average_deal = float(db.scalar(
        select(func.coalesce(func.avg(Deal.amount), 0))
        .join(Lead, Lead.id == Deal.lead_id).join(Campaign, Campaign.id == Lead.campaign_id)
        .where(*where, Deal.won_on.between(window.start, window.end))))
    exponent, error = _fit(*_campaign_months(db, channel.id))

    current = round(total_spend / 6, 2)
    proposed = current if proposed is None else float(proposed)
    base_leads = total_leads / 6
    win_rate = won / closed if closed else 0.0
    factor = proposed / current

    def result(leads: float) -> dict:
        return {"leads": round(leads, 1), "wins": round(leads * win_rate, 1),
                "revenue": round(leads * win_rate * average_deal, 2)}

    def leads_at(b: float) -> float:
        return base_leads * factor ** b if factor > 0 else 0.0

    baseline = result(base_leads)
    estimate = result(leads_at(exponent))
    bounds = sorted(leads_at(min(max(exponent + s * 2 * error, 0.05), 1.0)) for s in (-1, 1))
    estimate["leads_range"] = [round(min(bounds[0], estimate["leads"]), 1),
                               round(max(bounds[1], estimate["leads"]), 1)]
    estimate["revenue_range"] = [round(n * win_rate * average_deal, 2)
                                 for n in estimate["leads_range"]]
    warnings = []
    if not 0.5 <= factor <= 1.5:
        warnings.append("The proposed budget is far from past spending, so the estimate is weak")
    return {
        "estimate": True, "channel": channel.code, "channel_name": channel.name,
        "region": region_code, "period_used": {"from": window.start.isoformat(),
                                               "to": window.end.isoformat()},
        "current_monthly_budget": current, "proposed_monthly_budget": round(proposed, 2),
        "baseline": baseline, "scenario": estimate,
        "difference": {k: round(estimate[k] - baseline[k], 2) for k in baseline},
        "assumptions": [
            f"Leads grow with spend to the power {exponent:.2f}, fitted on campaign-month history",
            f"Win rate stays at {win_rate:.1%} and average deal at INR {average_deal:,.0f}",
            "Baseline is the monthly average of the last six complete months",
        ],
        "limitations": ["Single-touch attribution", "Ignores seasonality and competitors",
                        "Revenue arrives after the month the money is spent"],
        "warnings": warnings,
    }
