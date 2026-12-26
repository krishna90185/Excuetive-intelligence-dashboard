"""Scheduled background jobs: `arq app.worker.WorkerSettings`."""

import asyncio

from arq import cron
from arq.connections import RedisSettings
from sqlalchemy.orm import Session

from app.agents import orchestrator
from app.core.config import get_settings
from app.db.session import get_engine
from app.services.llm import get_llm


def _run() -> None:
    with Session(get_engine()) as db:
        orchestrator.run_all(db, get_llm())


async def run_agents_job(ctx: dict) -> None:
    await asyncio.to_thread(_run)  # the orchestrator starts its own event loops


class WorkerSettings:
    functions = [run_agents_job]
    # 01:30 UTC is 07:00 in India: results are ready before the working day
    cron_jobs = [cron(run_agents_job, hour={1}, minute={30}, timeout=600, unique=True)]
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
