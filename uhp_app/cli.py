"""``flask`` CLI commands for operating the app."""

from __future__ import annotations

import click
from flask import Flask
from werkzeug.security import generate_password_hash

from .models import User, db


def register(app: Flask) -> None:
    @app.cli.command("seed-demo")
    def seed_demo_cmd() -> None:
        """Insert demo events, updates and a demo student (only if no events exist)."""
        from .seed import DEMO_EMAIL, seed_demo

        if seed_demo():
            click.echo(f"Seeded demo data. Demo login: {DEMO_EMAIL} (see uhp_app/seed.py)")
        else:
            click.echo("Events already exist; nothing seeded.")

    @app.cli.command("create-user")
    @click.argument("email")
    @click.argument("name")
    @click.password_option()
    def create_user(email: str, name: str, password: str) -> None:
        """Create a user account."""
        db.session.add(
            User(
                email=email.strip().lower(),
                name=name,
                password_hash=generate_password_hash(password),
            )
        )
        db.session.commit()
        click.echo(f"Created {email}")
