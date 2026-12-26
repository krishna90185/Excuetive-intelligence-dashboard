"""Campaign spend traced to leads, wins and revenue (single-touch: the lead's source campaign)."""

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.finance import Expense, MarketingSpend
from app.db.models.sales import Campaign, Channel, Deal, Lead, Region
from app.services.metrics import Period, percent

ATTRIBUTION = ("Revenue and leads are credited to the campaign recorded as the lead's source. "
               "Spend counts by expense date, leads by creation date, revenue by won date.")


def campaigns(db: Session, period: Period) -> list[dict]:
    spend = dict(db.execute(
        select(MarketingSpend.campaign_id, func.sum(Expense.amount))
        .join(Expense, Expense.id == MarketingSpend.expense_id)
        .where(Expense.expense_date.between(period.start, period.end))
        .group_by(MarketingSpend.campaign_id)).all())
    leads = dict(db.execute(
        select(Lead.campaign_id, func.count(Lead.id))
        .where(Lead.created_on.between(period.start, period.end))
        .group_by(Lead.campaign_id)).all())
    closed = {c: (total, won) for c, total, won in db.execute(
        select(Lead.campaign_id, func.count(Lead.id),
               func.count(Lead.id).filter(Lead.status == "won"))
        .where(Lead.closed_on.between(period.start, period.end)).group_by(Lead.campaign_id))}
    revenue = dict(db.execute(
        select(Lead.campaign_id, func.sum(Deal.amount)).join(Deal, Deal.lead_id == Lead.id)
        .where(Deal.won_on.between(period.start, period.end)).group_by(Lead.campaign_id)).all())
    rows = []
    query = (select(Campaign, Channel.code, Channel.name, Region.code, Region.name)
             .join(Channel, Channel.id == Campaign.channel_id)
             .join(Region, Region.id == Campaign.region_id).order_by(Campaign.id))
    for campaign, channel, channel_name, region, region_name in db.execute(query):
        if not any(campaign.id in source for source in (spend, leads, closed, revenue)):
            continue
        total_closed, won = closed.get(campaign.id, (0, 0))
        rows.append(_row(spend.get(campaign.id, Decimal(0)), leads.get(campaign.id, 0),
                         total_closed, won, revenue.get(campaign.id, Decimal(0)),
                         campaign_id=campaign.id, name=campaign.name, channel=channel,
                         channel_name=channel_name, region=region, region_name=region_name,
                         budget=campaign.budget))
    return rows


def _row(spend, leads, closed, won, revenue, **labels) -> dict:
    return {
        **labels, "spend": spend, "leads": leads, "closed": closed, "won": won, "revenue": revenue,
        "conversion_rate": percent(won, closed),
        "roi": round(float((revenue - spend) / spend), 2) if spend else None,
        "cost_per_lead": round(float(spend) / leads, 2) if leads else None,
    }


def rollup(rows: list[dict], key: str, label: str) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(row[key], []).append(row)
    total_spend = sum((r["spend"] for r in rows), Decimal(0))
    result = []
    for value, members in groups.items():
        sums = {k: sum((m[k] for m in members), Decimal(0) if k in ("spend", "revenue") else 0)
                for k in ("spend", "leads", "closed", "won", "revenue")}
        result.append(_row(**sums, **{key: value, label: members[0][label]},
                           spend_share=percent_of(sums["spend"], total_spend)))
    return sorted(result, key=lambda r: -r["revenue"])


def percent_of(part: Decimal, whole: Decimal) -> float | None:
    return round(float(part / whole * 100), 1) if whole else None


def unattributed(db: Session, period: Period, region_id: int | None = None) -> dict:
    here = [Lead.region_id == region_id] if region_id is not None else []
    leads = db.scalar(select(func.count(Lead.id)).where(
        Lead.campaign_id.is_(None), Lead.created_on.between(period.start, period.end), *here))
    revenue = db.scalar(select(func.coalesce(func.sum(Deal.amount), 0))
                        .join(Lead, Lead.id == Deal.lead_id)
                        .where(Lead.campaign_id.is_(None),
                               Deal.won_on.between(period.start, period.end), *here))
    return {"leads": leads, "revenue": revenue}


def regions(db: Session, period: Period) -> list[dict]:
    """Every region, including any with no campaign activity in the period."""
    by_region = {r["region"]: r for r in rollup(campaigns(db, period), "region", "region_name")}
    result = []
    for region in db.scalars(select(Region).order_by(Region.id)):
        found = by_region.get(region.code) or _row(
            Decimal(0), 0, 0, 0, Decimal(0), region=region.code, region_name=region.name,
            spend_share=0.0)
        result.append({**found, "region_id": region.id,
                       "country_iso_numeric": region.country_iso_numeric})
    return result


SPEND_KEYS = {"spend", "roi", "cost_per_lead", "spend_share", "budget"}


def without_spend(rows: list[dict]) -> list[dict]:
    return [{k: v for k, v in row.items() if k not in SPEND_KEYS} for row in rows]
