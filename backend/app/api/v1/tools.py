"""Simulator, chat, forecasts and reports."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.v1.common import as_of, period_params
from app.db.models.org import User
from app.db.session import get_session
from app.security.deps import audit, current_user, require
from app.security.permissions import areas
from app.services import forecasting, reports, simulator
from app.services.chatbot import navigator
from app.services.llm import get_llm
from app.services.metrics import Period

router = APIRouter()


class Scenario(BaseModel):
    channel: str
    region: str | None = None
    proposed_monthly_budget: float | None = Field(None, ge=0, le=1_000_000_000)


class Chat(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    context: dict = Field(default_factory=dict)


@router.get("/simulator/channels", tags=["simulator"])
def simulator_channels(user: User = Depends(require("marketing_spend")),
                       db: Session = Depends(get_session)) -> dict:
    return {"items": simulator.channels(db)}


@router.post("/simulator", tags=["simulator"])
def simulate(body: Scenario, user: User = Depends(require("marketing_spend")),
             db: Session = Depends(get_session)) -> dict:
    try:
        return simulator.scenario(db, body.channel, body.region, body.proposed_monthly_budget)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@router.post("/chat", tags=["chat"])
def chat(body: Chat, user: User = Depends(current_user), db: Session = Depends(get_session),
         llm=Depends(get_llm)) -> dict:
    try:
        result = navigator.answer(db, user, llm, body.message, body.context)
    except ValueError as error:  # malformed dates in the context sent back by a client
        raise HTTPException(422, "That filter is not valid") from error
    audit(db, user.id, "chat", "chat", view=result["view"])
    return result


@router.get("/forecasts/sales", tags=["forecasts"])
def sales_forecast(user: User = Depends(current_user), db: Session = Depends(get_session)) -> dict:
    if not areas(user) & {"sales", "finance"}:
        raise HTTPException(403, "Your role does not allow this")
    return forecasting.forecast(db, "sales")


@router.get("/forecasts/cash", tags=["forecasts"])
def cash_forecast(user: User = Depends(require("finance")),
                  db: Session = Depends(get_session)) -> dict:
    return forecasting.forecast(db, "cash")


@router.get("/reports/{kind}", tags=["reports"])
def report(kind: str, format: Literal["csv", "pdf"] = "csv",
           period: Period = Depends(period_params), user: User = Depends(current_user),
           db: Session = Depends(get_session)) -> Response:
    if kind not in reports.KINDS:
        raise HTTPException(404, "No such report")
    if reports.KINDS[kind] not in areas(user):
        raise HTTPException(403, "Your role does not allow this")
    head = reports.header(kind, period)
    sections = reports.build(db, kind, period, user, as_of(db))
    content = (reports.to_csv if format == "csv" else reports.to_pdf)(head, sections)
    audit(db, user.id, "report", kind, format=format)
    media = "text/csv" if format == "csv" else "application/pdf"
    name = f"{kind}-{period.start}-{period.end}.{format}"
    return Response(content, media_type=media,
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})
