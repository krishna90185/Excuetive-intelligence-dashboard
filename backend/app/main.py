from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health
from app.api.v1 import agents, audit, auth, departments, overview, recommendations


def create_app() -> FastAPI:
    app = FastAPI(title="Executive Intelligence Dashboard API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    for module in (auth, overview, departments, audit, agents, recommendations):
        app.include_router(module.router, prefix="/api/v1")
    return app


app = create_app()
