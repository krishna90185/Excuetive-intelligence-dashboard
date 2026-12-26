from sqlalchemy import select

from app.db.models.governance import AuditEvent


def login(client, password="test-password-1", email="md@example.test"):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_login_gives_tokens_that_work(client):
    tokens = login(client).json()
    me = client.get("/api/v1/auth/me",
                    headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.status_code == 200 and me.json()["role"] == "md"
    refreshed = client.post("/api/v1/auth/refresh",
                            json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200 and refreshed.json()["access_token"]


def test_wrong_password_and_unknown_user_look_the_same(client):
    a = login(client, password="nope")
    b = login(client, email="nobody@example.test")
    assert a.status_code == b.status_code == 401 and a.json() == b.json()


def test_refresh_token_is_not_an_access_token(client):
    tokens = login(client).json()
    r = client.get("/api/v1/auth/me",
                   headers={"Authorization": f"Bearer {tokens['refresh_token']}"})
    assert r.status_code == 401


def test_sign_in_is_audited(client, seeded):
    login(client)
    login(client, password="nope")
    actions = set(seeded.scalars(select(AuditEvent.action)))
    assert {"login", "login_failed"} <= actions
