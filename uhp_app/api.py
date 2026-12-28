"""JSON endpoints used by the browser front-end (RSVP and event sign-in; cookie session + CSRF)."""

from __future__ import annotations

from flask import Blueprint, current_app, g, jsonify, request
from flask.typing import ResponseReturnValue

from .auth import login_required
from .models import Event, db, utcnow
from .services import SignInRefused, record_rsvp, record_sign_in

bp = Blueprint("api", __name__, url_prefix="/api")


@bp.post("/events/<int:event_id>/rsvp")
@login_required
def rsvp(event_id: int) -> ResponseReturnValue:
    if db.session.get(Event, event_id) is None:
        return jsonify(error="Event not found"), 404
    record_rsvp(g.user.id, event_id)
    return jsonify(ok=True)


@bp.post("/events/<int:event_id>/sign-in")
@login_required
def sign_in(event_id: int) -> ResponseReturnValue:
    event = db.session.get(Event, event_id)
    if event is None:
        return jsonify(error="Event not found"), 404
    early = int(current_app.config["SIGN_IN_EARLY_MINUTES"])
    try:
        record_sign_in(g.user.id, event, request.get_json(silent=True), utcnow(), early)
    except SignInRefused as exc:
        return jsonify(error=exc.message), exc.status
    return jsonify(ok=True)
