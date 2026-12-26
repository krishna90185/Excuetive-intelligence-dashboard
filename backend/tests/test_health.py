from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def test_live():
    r = TestClient(create_app()).get("/health/live")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_ready_reports_down_database(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:s3cret@localhost:1/x")
    get_settings.cache_clear()
    try:
        r = TestClient(create_app()).get("/health/ready")
    finally:
        get_settings.cache_clear()
    assert r.status_code == 503 and r.json()["checks"]["database"] is False
    assert "s3cret" not in r.text


def test_frontend_origin_is_allowed():
    r = TestClient(create_app()).get("/health/live", headers={"Origin": "http://localhost:3000"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
