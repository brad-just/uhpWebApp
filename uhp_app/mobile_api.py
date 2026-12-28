"""Token-authenticated JSON API for the mobile app (``/api/v1``).

The contract is documented in ``docs/api.md`` and pinned by ``contract/v1/*.json``. Authentication
is a signed, expiring bearer token instead of the browser's cookie session, so these routes are
exempt from CSRF (a token in the ``Authorization`` header is never sent automatically by a browser).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from functools import wraps
from typing import Any

from flask import Blueprint, current_app, g, jsonify, request
from flask.typing import ResponseReturnValue
from itsdangerous import BadSignature, URLSafeTimedSerializer
from sqlalchemy import select
from werkzeug.security import check_password_hash

from . import csrf
from .auth import _DUMMY_HASH
from .models import Event, Rsvp, User, db, utcnow
from .services import (
    SignInRefused,
    participation_status,
    record_rsvp,
    record_sign_in,
)

bp = Blueprint("mobile_api", __name__, url_prefix="/api/v1")
csrf.exempt(bp)

_SALT = "uhp-mobile-token"


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(str(current_app.config["SECRET_KEY"]), salt=_SALT)


def issue_token(user: User) -> str:
    return _serializer().dumps(user.id)


def _user_from_token(token: str) -> User | None:
    max_age = int(current_app.config["MOBILE_TOKEN_MAX_AGE"])
    try:
        user_id = _serializer().loads(token, max_age=max_age)
    except BadSignature:
        return None
    return db.session.get(User, user_id) if isinstance(user_id, int) else None


def token_required(view: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        user = _user_from_token(token) if scheme.lower() == "bearer" and token else None
        if user is None:
            return jsonify(error="Not signed in"), 401
        g.mobile_user = user
        return view(*args, **kwargs)

    return wrapped


def iso(value: datetime) -> str:
    """Naive-UTC datetime to ISO-8601 with a ``Z`` suffix."""
    return value.replace(tzinfo=UTC).isoformat().replace("+00:00", "Z")


def _event_json(ev: Event) -> dict[str, object]:
    return {
        "id": ev.id,
        "title": ev.title,
        "description": ev.description,
        "requirement": ev.requirement,
        "location": ev.location,
        "startsAt": iso(ev.starts_at),
        "endsAt": iso(ev.ends_at),
        "latitude": ev.latitude,
        "longitude": ev.longitude,
        "radiusM": ev.radius_m,
    }


@bp.post("/auth/login")
def login() -> ResponseReturnValue:
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Expected a JSON body."), 400
    email, password = payload.get("email"), payload.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify(error="Email and password are required."), 400
    user = db.session.scalar(select(User).where(User.email == email.strip().lower()))
    ok = check_password_hash(user.password_hash if user else _DUMMY_HASH, password)
    if not (user and ok):
        return jsonify(error="Invalid email or password."), 401
    return jsonify(
        token=issue_token(user), user={"id": user.id, "email": user.email, "name": user.name}
    )


@bp.post("/auth/logout")
@token_required
def logout() -> ResponseReturnValue:
    # Tokens are stateless and expire on their own; the app discards its copy.
    return "", 204


@bp.get("/events")
def events() -> ResponseReturnValue:
    rows = db.session.scalars(
        select(Event).where(Event.ends_at >= utcnow()).order_by(Event.starts_at)
    ).all()
    return jsonify([_event_json(e) for e in rows])


@bp.get("/me/participation")
@token_required
def participation() -> ResponseReturnValue:
    user: User = g.mobile_user
    status = participation_status(user.id, utcnow())
    rsvps = db.session.scalars(select(Rsvp.event_id).where(Rsvp.user_id == user.id)).all()
    return jsonify(
        requirements=[
            {
                "requirement": s.requirement,
                "complete": s.complete,
                "eventTitle": s.event_title or None,
                "date": iso(s.date) if s.date else None,
            }
            for s in status.values()
        ],
        rsvps=list(rsvps),
    )


@bp.post("/events/<int:event_id>/rsvp")
@token_required
def rsvp(event_id: int) -> ResponseReturnValue:
    if db.session.get(Event, event_id) is None:
        return jsonify(error="Event not found"), 404
    record_rsvp(g.mobile_user.id, event_id)
    return jsonify(ok=True)


@bp.post("/events/<int:event_id>/sign-in")
@token_required
def sign_in(event_id: int) -> ResponseReturnValue:
    event = db.session.get(Event, event_id)
    if event is None:
        return jsonify(error="Event not found"), 404
    early = int(current_app.config["SIGN_IN_EARLY_MINUTES"])
    try:
        record_sign_in(g.mobile_user.id, event, request.get_json(silent=True), utcnow(), early)
    except SignInRefused as exc:
        return jsonify(error=exc.message), exc.status
    return jsonify(ok=True)
