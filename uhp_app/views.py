"""Server-rendered pages."""

from __future__ import annotations

from flask import Blueprint, current_app, g, render_template
from sqlalchemy import select

from .auth import login_required
from .models import Attendance, Event, Rsvp, Update, db, utcnow
from .services import participation_status

bp = Blueprint("views", __name__)


@bp.get("/")
@bp.get("/home")
def home() -> str:
    now = utcnow()
    events = db.session.scalars(
        select(Event).where(Event.ends_at >= now).order_by(Event.starts_at).limit(20)
    ).all()
    updates = db.session.scalars(select(Update).order_by(Update.created_at.desc()).limit(20)).all()
    rsvped: set[int] = set()
    attended: set[int] = set()
    if g.user:
        rsvped = set(db.session.scalars(select(Rsvp.event_id).where(Rsvp.user_id == g.user.id)))
        attended = set(
            db.session.scalars(select(Attendance.event_id).where(Attendance.user_id == g.user.id))
        )
    early = int(current_app.config["SIGN_IN_EARLY_MINUTES"])
    open_ids = {e.id for e in events if e.sign_in_open(now, early)}
    return render_template(
        "home.html",
        events=events,
        updates=updates,
        rsvped=rsvped,
        attended=attended,
        open_ids=open_ids,
    )


@bp.get("/status")
@login_required
def status() -> str:
    result = participation_status(g.user.id, utcnow())
    complete = all(s.complete for s in result.values())
    return render_template("status.html", status=result, complete=complete)


@bp.get("/requirements")
def requirements() -> str:
    return render_template("requirements.html")


@bp.get("/faq")
def faq() -> str:
    return render_template("faq.html")
