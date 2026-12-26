from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="Executive Intelligence Dashboard API", version="0.1.0")

    @app.get("/health/live")
    def live() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
