from fastapi.testclient import TestClient

from app.main import create_app


def test_live():
    r = TestClient(create_app()).get("/health/live")
    assert r.status_code == 200 and r.json() == {"status": "ok"}
