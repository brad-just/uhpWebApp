"""JSON endpoints used by the front-end (RSVP and event sign-in)."""

from __future__ import annotations

import math

from flask import Blueprint, current_app, g, jsonify, request
from flask.typing import ResponseReturnValue
from sqlalchemy import select

from .auth import login_required
from .models import Attendance, Event, Rsvp, db, utcnow
from .services import within_geofence

bp = Blueprint("api", __name__, url_prefix="/api")


@bp.post("/events/<int:event_id>/rsvp")
@login_required
def rsvp(event_id: int) -> ResponseReturnValue:
    event = db.session.get(Event, event_id)
    if event is None:
        return jsonify(error="Event not found"), 404
    exists = db.session.scalar(
        select(Rsvp).where(Rsvp.user_id == g.user.id, Rsvp.event_id == event_id)
    )
    if not exists:  # idempotent
        db.session.add(Rsvp(user_id=g.user.id, event_id=event_id))
        db.session.commit()
    return jsonify(ok=True)


def _coord(payload: dict[str, object], key: str, limit: float) -> float | None:
    value = payload.get(key)
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    value = float(value)
    return value if math.isfinite(value) and -limit <= value <= limit else None


@bp.post("/events/<int:event_id>/sign-in")
@login_required
def sign_in(event_id: int) -> ResponseReturnValue:
    event = db.session.get(Event, event_id)
    if event is None:
        return jsonify(error="Event not found"), 404

    early = int(current_app.config["SIGN_IN_EARLY_MINUTES"])
    if not event.sign_in_open(utcnow(), early):
        return jsonify(error="Sign-in is not open for this event."), 409

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Expected a JSON body."), 400
    lat = _coord(payload, "latitude", 90)
    lon = _coord(payload, "longitude", 180)
    if lat is None or lon is None:
        return jsonify(error="Valid latitude and longitude are required."), 400

    # The location check is decided here, on the server: the client only reports coordinates.
    if not within_geofence(event, lat, lon):
        return jsonify(error="You are too far from the event to sign in."), 403

    exists = db.session.scalar(
        select(Attendance).where(Attendance.user_id == g.user.id, Attendance.event_id == event_id)
    )
    if not exists:
        db.session.add(
            Attendance(user_id=g.user.id, event_id=event_id, latitude=lat, longitude=lon)
        )
        db.session.commit()
    return jsonify(ok=True)
