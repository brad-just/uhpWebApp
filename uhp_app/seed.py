"""Demo data so a fresh install has something to look at."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select
from werkzeug.security import generate_password_hash

from .models import Event, Update, User, db, utcnow

DEMO_EMAIL = "student@example.edu"
DEMO_PASSWORD = "demo-password"  # noqa: S105 - published demo credential


def seed_demo() -> bool:
    """Insert demo content if the database has no events. Returns True if it seeded."""
    if db.session.scalar(select(func.count()).select_from(Event)):
        return False
    now = utcnow()
    db.session.add_all(
        [
            User(
                email=DEMO_EMAIL,
                name="Demo Student",
                password_hash=generate_password_hash(DEMO_PASSWORD),
            ),
            Event(
                title="Honors Welcome Mixer",
                description="Meet fellow honors students and faculty over snacks.",
                requirement="UHP",
                location="Student Center, Room 101",
                starts_at=now - timedelta(minutes=10),
                ends_at=now + timedelta(hours=2),
                latitude=37.3496,
                longitude=-121.9390,
                radius_m=250,
            ),
            Event(
                title="Community Garden Volunteer Day",
                description="Help prepare beds at the community garden. Gloves provided.",
                requirement="SJ",
                location="Community Garden",
                starts_at=now + timedelta(days=3),
                ends_at=now + timedelta(days=3, hours=3),
                latitude=37.3541,
                longitude=-121.9552,
                radius_m=200,
            ),
            Event(
                title="Faculty Lecture: Ethics of AI",
                description="An evening lecture followed by Q&A.",
                requirement="UHP",
                location="Auditorium A",
                starts_at=now + timedelta(days=10),
                ends_at=now + timedelta(days=10, hours=2),
            ),
            Update(
                subject="Welcome to the new term",
                body="Remember: one UHP event and one Social Justice event each academic year.",
                author="Honors Advisory Council",
            ),
            Update(
                subject="Sign-in is location based",
                body="You must be near the event, while it is running, to sign in.",
                author="Honors Advisory Council",
            ),
        ]
    )
    db.session.commit()
    return True
