"""Business logic kept free of Flask request handling so it is easy to test."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select

from .models import REQUIREMENTS, Attendance, Event, Rsvp, db

EARTH_RADIUS_M = 6_371_000.0


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in metres between two lat/lon points."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def within_geofence(event: Event, lat: float, lon: float) -> bool:
    """True if the event has no geofence, or the point lies inside it."""
    if event.latitude is None or event.longitude is None:
        return True
    return haversine_m(event.latitude, event.longitude, lat, lon) <= event.radius_m


def academic_year_bounds(now: datetime) -> tuple[datetime, datetime]:
    """Academic years run 1 Aug -> 31 Jul. Returns [start, end)."""
    start_year = now.year if now.month >= 8 else now.year - 1
    return datetime(start_year, 8, 1), datetime(start_year + 1, 8, 1)


@dataclass(frozen=True)
class RequirementStatus:
    requirement: str
    complete: bool
    event_title: str = ""
    date: datetime | None = None


def participation_status(user_id: int, now: datetime) -> dict[str, RequirementStatus]:
    """Per-requirement completion for the current academic year."""
    start, end = academic_year_bounds(now)
    rows = db.session.execute(
        select(Attendance, Event)
        .join(Event, Attendance.event_id == Event.id)
        .where(Attendance.user_id == user_id, Event.starts_at >= start, Event.starts_at < end)
        .order_by(Event.starts_at.desc())
    ).all()
    result: dict[str, RequirementStatus] = {}
    for req in REQUIREMENTS:
        match = next((ev for _, ev in rows if ev.requirement == req), None)
        result[req] = (
            RequirementStatus(req, True, match.title, match.starts_at)
            if match
            else RequirementStatus(req, False)
        )
    return result


def parse_coord(payload: dict[str, object], key: str, limit: float) -> float | None:
    """A finite number within ``[-limit, limit]`` from a JSON payload, else ``None``."""
    value = payload.get(key)
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    value = float(value)
    return value if math.isfinite(value) and -limit <= value <= limit else None


def record_rsvp(user_id: int, event_id: int) -> None:
    """Idempotently RSVP a user to an event."""
    exists = db.session.scalar(
        select(Rsvp).where(Rsvp.user_id == user_id, Rsvp.event_id == event_id)
    )
    if not exists:
        db.session.add(Rsvp(user_id=user_id, event_id=event_id))
        db.session.commit()


class SignInRefused(Exception):
    """Sign-in was not allowed. ``status`` is the HTTP status to answer with."""

    def __init__(self, message: str, status: int) -> None:
        super().__init__(message)
        self.message = message
        self.status = status


def record_sign_in(
    user_id: int,
    event: Event,
    payload: object,
    now: datetime,
    early_minutes: int,
) -> None:
    """Validate and record an event sign-in (idempotent). Raises ``SignInRefused``.

    The location check is decided here, on the server: clients only report coordinates.
    """
    if not event.sign_in_open(now, early_minutes):
        raise SignInRefused("Sign-in is not open for this event.", 409)
    if not isinstance(payload, dict):
        raise SignInRefused("Expected a JSON body.", 400)
    lat = parse_coord(payload, "latitude", 90)
    lon = parse_coord(payload, "longitude", 180)
    if lat is None or lon is None:
        raise SignInRefused("Valid latitude and longitude are required.", 400)
    if not within_geofence(event, lat, lon):
        raise SignInRefused("You are too far from the event to sign in.", 403)
    exists = db.session.scalar(
        select(Attendance).where(Attendance.user_id == user_id, Attendance.event_id == event.id)
    )
    if not exists:
        db.session.add(Attendance(user_id=user_id, event_id=event.id, latitude=lat, longitude=lon))
        db.session.commit()
