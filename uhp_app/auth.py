"""Email + password authentication (replaces the original Google Sign-In)."""

from __future__ import annotations

import re
from collections.abc import Callable
from functools import wraps
from typing import Any
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import select
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.wrappers import Response

from .models import User, db

bp = Blueprint("auth", __name__)

# Dots are excluded from the domain labels so the pattern has no ambiguous overlap (no ReDoS).
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+$")
MIN_PASSWORD = 8
# Constant-time-ish defence against user enumeration on login.
_DUMMY_HASH = generate_password_hash("not-a-real-password")


@bp.before_app_request
def load_user() -> None:
    uid = session.get("user_id")
    g.user = db.session.get(User, uid) if uid else None


def login_required(view: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if g.user is None:
            if request.path.startswith("/api/"):
                return jsonify(error="Not signed in"), 401
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def _safe_next(target: str | None) -> str:
    """Resolve a post-login redirect target to one of this app's own GET pages.

    The raw value is never redirected to: it must be a plain path that matches a registered route,
    and the URL returned is rebuilt from that route with ``url_for``.
    """
    default = url_for("views.home")
    if not target or "\\" in target or not target.startswith("/") or target.startswith("//"):
        return default
    parts = urlsplit(target)
    if parts.scheme or parts.netloc:
        return default
    try:
        endpoint, values = current_app.url_map.bind("localhost").match(parts.path, method="GET")
    except HTTPException:  # NotFound, MethodNotAllowed, RequestRedirect
        return default
    if endpoint == "static":
        return default
    return url_for(endpoint, **values)


def _start_session(user: User) -> None:
    session.clear()  # avoid session fixation
    session["user_id"] = user.id


@bp.route("/login", methods=["GET", "POST"])
def login() -> str | Response:
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = db.session.scalar(select(User).where(User.email == email))
        ok = check_password_hash(user.password_hash if user else _DUMMY_HASH, password)
        if user and ok:
            _start_session(user)
            return redirect(_safe_next(request.args.get("next")))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")


@bp.route("/register", methods=["GET", "POST"])
def register() -> str | Response:
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        name = request.form.get("name", "").strip()
        password = request.form.get("password", "")
        domain = str(current_app.config.get("ALLOWED_EMAIL_DOMAIN") or "")
        error = None
        if len(email) > 254 or not EMAIL_RE.match(email):
            error = "Enter a valid email address."
        elif domain and not email.endswith("@" + domain):
            error = f"Sign-ups are limited to @{domain} addresses."
        elif not name or len(name) > 120:
            error = "Enter your name."
        elif len(password) < MIN_PASSWORD:
            error = f"Password must be at least {MIN_PASSWORD} characters."
        elif db.session.scalar(select(User).where(User.email == email)):
            error = "An account with that email already exists."
        if error:
            flash(error, "danger")
        else:
            user = User(email=email, name=name, password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            _start_session(user)
            return redirect(url_for("views.home"))
    return render_template("register.html")


@bp.post("/logout")
def logout() -> Response:
    session.clear()
    return redirect(url_for("views.home"))
