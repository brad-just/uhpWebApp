"""Tests for the token API used by the mobile app, and its pinned contract (contract/v1)."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import pytest

from uhp_app.models import Attendance, Event, User, db, utcnow
from uhp_app.seed import DEMO_EMAIL, DEMO_PASSWORD, seed_demo

FIXTURES = Path(__file__).parent.parent / "contract" / "v1"
AT_EVENT = {"latitude": 37.3496, "longitude": -121.9390}


def fixture(name: str):
    return json.loads((FIXTURES / f"{name}.json").read_text())


def assert_same_shape(actual, expected, path="$"):
    """Same keys and JSON types as the fixture.

    A list fixture lists *variants*: every item of the real list must match at least one of them
    (that is how a nullable field is expressed: one variant with a value, one with ``null``).
    A ``null`` in a fixture means the value must be null in that variant.
    """
    if expected is None:
        assert actual is None, f"{path}: expected null, got {actual!r}"
    elif isinstance(expected, dict):
        assert isinstance(actual, dict), f"{path}: expected object, got {actual!r}"
        msg = f"{path}: keys {sorted(actual)} != {sorted(expected)}"
        assert actual.keys() == expected.keys(), msg
        for key, value in expected.items():
            assert_same_shape(actual[key], value, f"{path}.{key}")
    elif isinstance(expected, list):
        assert isinstance(actual, list), f"{path}: expected array, got {actual!r}"
        for i, item in enumerate(actual):
            if not expected:
                continue
            errors = []
            for variant in expected:
                try:
                    assert_same_shape(item, variant, f"{path}[{i}]")
                    break
                except AssertionError as exc:
                    errors.append(str(exc))
            else:
                raise AssertionError("; ".join(errors))
    elif isinstance(expected, bool):
        assert isinstance(actual, bool), f"{path}: expected bool, got {actual!r}"
    elif isinstance(expected, int | float):
        is_number = isinstance(actual, int | float) and not isinstance(actual, bool)
        assert is_number, f"{path}: expected number, got {actual!r}"
    else:
        assert isinstance(actual, type(expected)), f"{path}: expected string, got {actual!r}"


@pytest.fixture
def seeded(app):
    with app.app_context():
        seed_demo()


@pytest.fixture
def auth(client, seeded):
    r = client.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json['token']}"}


def open_event_id(app) -> int:
    with app.app_context():
        return db.session.query(Event).filter(Event.title == "Honors Welcome Mixer").one().id


# --- contract: real responses have the pinned shapes -------------------------------------------


def test_login_matches_contract(client, seeded):
    r = client.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
    assert r.status_code == 200
    assert_same_shape(r.json, fixture("login"))


def test_events_match_contract(client, seeded):
    r = client.get("/api/v1/events")
    assert r.status_code == 200 and len(r.json) >= 1
    assert_same_shape(r.json, fixture("events"))
    assert all(e["startsAt"].endswith("Z") for e in r.json)
    assert [e["startsAt"] for e in r.json] == sorted(e["startsAt"] for e in r.json)


def test_participation_matches_contract(client, app, auth):
    eid = open_event_id(app)
    client.post(f"/api/v1/events/{eid}/sign-in", json=AT_EVENT, headers=auth)
    client.post("/api/v1/events/2/rsvp", headers=auth)
    r = client.get("/api/v1/me/participation", headers=auth)
    assert r.status_code == 200
    assert_same_shape(r.json, fixture("participation"))
    by_req = {x["requirement"]: x for x in r.json["requirements"]}
    assert by_req["UHP"]["complete"] and by_req["UHP"]["eventTitle"] == "Honors Welcome Mixer"
    assert by_req["SJ"] == {
        "requirement": "SJ",
        "complete": False,
        "eventTitle": None,
        "date": None,
    }
    assert r.json["rsvps"] == [2]


def test_errors_match_contract(client, app, auth):
    eid = open_event_id(app)
    far = client.post(
        f"/api/v1/events/{eid}/sign-in", json={"latitude": 0, "longitude": 0}, headers=auth
    )
    assert far.status_code == 403
    assert_same_shape(far.json, fixture("error"))


# --- behaviour ---------------------------------------------------------------------------------


def test_login_rejects_bad_credentials_and_bodies(client, seeded):
    url = "/api/v1/auth/login"
    assert client.post(url, json={"email": DEMO_EMAIL, "password": "nope"}).status_code == 401
    assert client.post(url, json={"email": "who@example.edu", "password": "x"}).status_code == 401
    assert client.post(url, json={"email": 1, "password": 2}).status_code == 400
    assert client.post(url, data="not json").status_code == 400


def test_login_is_case_insensitive_on_email(client, seeded):
    r = client.post(
        "/api/v1/auth/login", json={"email": " Student@Example.EDU ", "password": DEMO_PASSWORD}
    )
    assert r.status_code == 200


@pytest.mark.parametrize(
    "path,method",
    [
        ("/api/v1/me/participation", "get"),
        ("/api/v1/auth/logout", "post"),
        ("/api/v1/events/1/rsvp", "post"),
        ("/api/v1/events/1/sign-in", "post"),
    ],
)
def test_member_endpoints_require_a_valid_token(client, seeded, path, method):
    call = getattr(client, method)
    assert call(path).status_code == 401
    assert call(path, headers={"Authorization": "Bearer garbage"}).status_code == 401
    assert call(path, headers={"Authorization": "Basic abc"}).status_code == 401


def test_events_are_public_and_hide_past_events(client, app, seeded):
    with app.app_context():
        db.session.add(
            Event(
                title="Old",
                requirement="SJ",
                starts_at=utcnow() - timedelta(days=3),
                ends_at=utcnow() - timedelta(days=3) + timedelta(hours=1),
            )
        )
        db.session.commit()
    titles = [e["title"] for e in client.get("/api/v1/events").json]
    assert "Old" not in titles and "Honors Welcome Mixer" in titles


def test_expired_token_is_rejected(client, app, seeded):
    app.config["MOBILE_TOKEN_MAX_AGE"] = -1  # every token is already too old
    r = client.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
    headers = {"Authorization": f"Bearer {r.json['token']}"}
    assert client.get("/api/v1/me/participation", headers=headers).status_code == 401


def test_token_for_deleted_user_is_rejected(client, app, auth):
    with app.app_context():
        db.session.query(User).delete()
        db.session.commit()
    assert client.get("/api/v1/me/participation", headers=auth).status_code == 401


def test_a_web_session_cookie_does_not_authenticate_the_api(client, make_user, seeded):
    make_user()  # logs the browser session in
    assert client.get("/api/v1/me/participation").status_code == 401


def test_rsvp_is_idempotent_and_404s(client, auth):
    assert client.post("/api/v1/events/2/rsvp", headers=auth).status_code == 200
    assert client.post("/api/v1/events/2/rsvp", headers=auth).status_code == 200
    assert client.post("/api/v1/events/9999/rsvp", headers=auth).status_code == 404
    assert client.get("/api/v1/me/participation", headers=auth).json["rsvps"] == [2]


def test_sign_in_rules(client, app, auth):
    eid = open_event_id(app)
    url = f"/api/v1/events/{eid}/sign-in"
    assert client.post(url, json={"latitude": "x", "longitude": 1}, headers=auth).status_code == 400
    assert client.post(url, data="nope", headers=auth).status_code == 400
    assert client.post(url, json={"latitude": 0, "longitude": 0}, headers=auth).status_code == 403
    assert client.post(url, json=AT_EVENT, headers=auth).status_code == 200
    assert client.post(url, json=AT_EVENT, headers=auth).status_code == 200  # idempotent
    with app.app_context():
        assert db.session.query(Attendance).count() == 1
    # Not open yet (the garden day is days away) and unknown events.
    assert client.post("/api/v1/events/2/sign-in", json=AT_EVENT, headers=auth).status_code == 409
    assert (
        client.post("/api/v1/events/9999/sign-in", json=AT_EVENT, headers=auth).status_code == 404
    )


def test_logout_returns_no_content(client, auth):
    assert client.post("/api/v1/auth/logout", headers=auth).status_code == 204


def test_api_v1_is_exempt_from_csrf_but_the_web_forms_are_not():
    from uhp_app import create_app

    app = create_app(
        {"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://", "SEED_DEMO_DATA": True}
    )
    c = app.test_client()  # CSRF protection stays on
    ok = c.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
    assert ok.status_code == 200
    assert (
        c.post("/login", data={"email": DEMO_EMAIL, "password": DEMO_PASSWORD}).status_code == 400
    )
