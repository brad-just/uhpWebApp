from datetime import timedelta

import pytest

from uhp_app import create_app
from uhp_app.models import Attendance, Event, db, utcnow
from uhp_app.seed import seed_demo


def _event(**kw):
    now = utcnow()
    defaults = dict(
        title="Mixer",
        requirement="UHP",
        starts_at=now - timedelta(minutes=5),
        ends_at=now + timedelta(hours=1),
        latitude=37.0,
        longitude=-122.0,
        radius_m=100,
    )
    defaults.update(kw)
    ev = Event(**defaults)
    db.session.add(ev)
    db.session.commit()
    return ev.id


def test_healthz(client):
    r = client.get("/healthz")
    assert r.status_code == 200 and r.json == {"status": "ok"}


def test_security_headers(client):
    r = client.get("/faq")
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]
    assert r.headers["X-Content-Type-Options"] == "nosniff"


def test_missing_secret_key_fails_in_production(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("FLASK_DEBUG", raising=False)
    with pytest.raises(RuntimeError):
        create_app({"SQLALCHEMY_DATABASE_URI": "sqlite://"})


def test_public_pages(client, app):
    with app.app_context():
        seed_demo()
    for path in ("/", "/home", "/requirements", "/faq", "/login", "/register"):
        assert client.get(path).status_code == 200
    assert b"Honors Welcome Mixer" in client.get("/").data


def test_register_login_logout(client, make_user):
    assert make_user().status_code == 302
    assert client.get("/status").status_code == 200
    client.post("/logout")
    assert client.get("/status").status_code == 302  # redirected to login
    bad = client.post("/login", data={"email": "a@example.edu", "password": "nope"})
    assert b"Invalid email or password" in bad.data
    ok = client.post("/login", data={"email": "A@Example.edu", "password": "correct-horse"})
    assert ok.status_code == 302


def test_register_validation(client, make_user):
    assert b"at least 8" in make_user(password="short").data
    assert b"valid email" in make_user(email="nope").data
    make_user()
    assert b"already exists" in make_user().data


def test_email_domain_restriction():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "WTF_CSRF_ENABLED": False,
            "ALLOWED_EMAIL_DOMAIN": "example.edu",
        }
    )
    r = app.test_client().post(
        "/register", data={"email": "x@gmail.com", "name": "X", "password": "longenough"}
    )
    assert b"limited to @example.edu" in r.data


def test_open_redirect_blocked(client, make_user):
    make_user()
    client.post("/logout")
    r = client.post(
        "/login?next=//evil.example",
        data={"email": "a@example.edu", "password": "correct-horse"},
    )
    assert "evil" not in r.headers["Location"]


def test_csrf_enforced():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    r = app.test_client().post("/login", data={"email": "a", "password": "b"})
    assert r.status_code == 400


def test_api_requires_login(client, app):
    with app.app_context():
        eid = _event()
    assert client.post(f"/api/events/{eid}/rsvp").status_code == 401
    assert client.post(f"/api/events/{eid}/sign-in", json={}).status_code == 401


def test_rsvp_is_idempotent(client, app, make_user):
    make_user()
    with app.app_context():
        eid = _event()
    assert client.post(f"/api/events/{eid}/rsvp").status_code == 200
    assert client.post(f"/api/events/{eid}/rsvp").status_code == 200
    assert client.post("/api/events/9999/rsvp").status_code == 404


def test_sign_in_flow(client, app, make_user):
    make_user()
    with app.app_context():
        eid = _event()
    url = f"/api/events/{eid}/sign-in"
    assert client.post(url, json={"latitude": "x", "longitude": 1}).status_code == 400
    assert client.post(url, data="not json").status_code == 400
    assert client.post(url, json={"latitude": 38.0, "longitude": -122.0}).status_code == 403
    assert client.post(url, json={"latitude": 37.0, "longitude": -122.0}).status_code == 200
    assert client.post(url, json={"latitude": 37.0, "longitude": -122.0}).status_code == 200
    with app.app_context():
        assert db.session.query(Attendance).count() == 1


def test_sign_in_closed_outside_window(client, app, make_user):
    make_user()
    with app.app_context():
        eid = _event(
            starts_at=utcnow() + timedelta(days=2), ends_at=utcnow() + timedelta(days=2, hours=1)
        )
    r = client.post(f"/api/events/{eid}/sign-in", json={"latitude": 37.0, "longitude": -122.0})
    assert r.status_code == 409


def test_status_reflects_attendance(client, app, make_user):
    make_user()
    with app.app_context():
        eid = _event(title="Done Event")
    client.post(f"/api/events/{eid}/sign-in", json={"latitude": 37.0, "longitude": -122.0})
    page = client.get("/status").data
    assert b"Done Event" in page and b"CURRENT STATUS: INCOMPLETE" in page  # SJ still missing


@pytest.mark.parametrize(
    "target", ["//evil.example", "/\\evil.example", "https://evil.example", "evil"]
)
def test_safe_next_rejects_offsite(app, target):
    from uhp_app.auth import _safe_next

    with app.test_request_context():
        assert _safe_next(target) == "/home"
        assert _safe_next("/status") == "/status"


def test_email_validation_is_linear_time(client):
    evil = "a@" + "a." * 5000 + "!"
    r = client.post("/register", data={"email": evil, "name": "X", "password": "longenough"})
    assert b"valid email" in r.data
