"""Six-month forecasts of sales and net cash flow with Prophet."""

import logging
from functools import lru_cache

import pandas as pd
from sqlalchemy.orm import Session

from app.db.models.finance import Company, Income, Payment
from app.services import finance
from app.services.periods import add_months

HORIZON = 6
HOLDOUT = 3
logging.getLogger("cmdstanpy").setLevel(logging.WARNING)


def _complete_months(db: Session) -> list:
    company = db.query(Company).one()
    month, last = company.opening_date.replace(day=1), add_months(company.as_of_date, -1)
    months = []
    while month <= last:
        months.append(month)
        month = add_months(month, 1)
    return months


@lru_cache(maxsize=16)
def _predict(months: tuple, values: tuple, horizon: int) -> tuple:
    from prophet import Prophet

    # under two years of history: trend only, yearly seasonality cannot be learnt
    model = Prophet(yearly_seasonality=False, weekly_seasonality=False, daily_seasonality=False,
                    interval_width=0.8, n_changepoints=10)
    import numpy as np

    np.random.seed(20261226)  # the interval is sampled; keep it repeatable
    model.fit(pd.DataFrame({"ds": pd.to_datetime(list(months)), "y": list(values)}))
    future = model.make_future_dataframe(periods=horizon, freq="MS").tail(horizon)
    table = model.predict(future)
    return tuple((row.ds.date(), float(row.yhat), float(row.yhat_lower), float(row.yhat_upper))
                 for row in table.itertuples())


def forecast(db: Session, kind: str) -> dict:
    months = _complete_months(db)
    if kind == "sales":
        series = finance.monthly_series(db, Income.received_on, Income.amount, months,
                                        Income.category == "sales_revenue")
        label = "Sales revenue"
    else:
        income = finance.monthly_series(db, Income.received_on, Income.amount, months)
        paid = finance.monthly_series(db, Payment.paid_on, Payment.amount, months)
        series = [i - p for i, p in zip(income, paid, strict=True)]
        label = "Net cash flow (income minus payments)"
    values = tuple(float(v) for v in series)
    if len(values) < 12:
        raise ValueError("At least twelve complete months are needed")
    held = _predict(tuple(months[:-HOLDOUT]), values[:-HOLDOUT], HOLDOUT)
    errors = [abs(actual - p[1]) / abs(actual)
              for actual, p in zip(values[-HOLDOUT:], held, strict=True) if actual]
    return {
        "estimate": True, "series": label, "unit": "INR", "model": "Prophet, trend only",
        "horizon_months": HORIZON,
        "training": {"from": months[0].isoformat(), "to": months[-1].isoformat(),
                     "months": len(months)},
        "actual": [{"month": m.isoformat(), "value": v}
                   for m, v in zip(months, values, strict=True)],
        "forecast": [{"month": m.isoformat(), "value": round(v, 2), "low": round(low, 2),
                      "high": round(high, 2)}
                     for m, v, low, high in _predict(tuple(months), values, HORIZON)],
        "backtest": {"held_out_months": HOLDOUT, "mean_absolute_percent_error":
                     round(sum(errors) / len(errors) * 100, 1) if errors else 0.0},
        "assumptions": ["The recent trend continues", "The range is an 80% interval"],
        "limitations": ["Under two years of synthetic history, so no seasonal pattern",
                        "Does not know about planned budget or staffing changes"],
    }
