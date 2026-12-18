"""University Honors Program participation tracker."""

from __future__ import annotations

import os
import secrets
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from flask import Flask, Response
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import text

from .config import Config
from .models import db

csrf = CSRFProtect()

CSP = (
    "default-src 'self'; img-src 'self' data:; object-src 'none'; "
    "base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)


def create_app(overrides: dict[str, object] | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(Config().as_mapping())
    if overrides:
        app.config.update(overrides)

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        Path(app.instance_path).mkdir(parents=True, exist_ok=True)
        app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{Path(app.instance_path) / 'uhp.db'}"
    if not app.config.get("SECRET_KEY"):
        if app.config.get("TESTING") or os.environ.get("FLASK_DEBUG") == "1":
            app.config["SECRET_KEY"] = secrets.token_hex(32)  # ephemeral, dev only
        else:
            raise RuntimeError("SECRET_KEY must be set (see .env.example).")

    db.init_app(app)
    csrf.init_app(app)

    from . import api, auth, cli, mobile_api, views

    app.register_blueprint(views.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(api.bp)
    app.register_blueprint(mobile_api.bp)
    cli.register(app)

    tz = ZoneInfo(str(app.config["DISPLAY_TIMEZONE"]))

    def _local(value: datetime) -> datetime:
        from datetime import UTC

        return value.replace(tzinfo=UTC).astimezone(tz)

    app.jinja_env.filters["localdate"] = lambda v: _local(v).strftime("%a, %b %d, %Y")
    app.jinja_env.filters["localtime"] = lambda v: _local(v).strftime("%I:%M %p").lstrip("0")

    @app.after_request
    def security_headers(resp: Response) -> Response:
        resp.headers.setdefault("Content-Security-Policy", CSP)
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        resp.headers.setdefault("Permissions-Policy", "geolocation=(self)")
        if app.config.get("SESSION_COOKIE_SECURE"):
            resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        return resp

    @app.get("/healthz")
    def healthz() -> tuple[dict[str, str], int]:
        try:
            db.session.execute(text("SELECT 1"))
        except Exception:
            return {"status": "unhealthy"}, 503
        return {"status": "ok"}, 200

    with app.app_context():
        db.create_all()
        if app.config.get("SEED_DEMO_DATA"):
            from .seed import seed_demo

            seed_demo()

    return app
