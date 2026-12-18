# UHP Participation Tracker

A small Flask web app for a university honors program. Students browse upcoming events and program
updates, RSVP, **sign in to events from their phone (location-verified)**, and see whether they have
met the yearly requirement: one *UHP* event and one *Social Justice* event.

I wrote the first version in 2019 as an undergraduate. It used Google Sign-In and a Google Apps Script
as its only backend. This repo is the same idea, modernized: a real database, proper authentication,
tests, containers and CI. See [What changed](#what-changed-since-2019).

## Quick start

Pick one: run it in Docker, or directly on your machine. Both give you the same app.

### Option A: with Docker

Requires Docker with the Compose plugin.

```bash
cp .env.example .env            # then set SECRET_KEY to a long random value
SEED_DEMO_DATA=true docker compose up --build
```

Open <http://localhost:8000>. With demo data you can sign in as `student@example.edu` / `demo-password`
(seeded only when `SEED_DEMO_DATA=true`; never enable this on a public deployment).
Data lives in the `uhp-data` volume, so it survives restarts. `docker compose down -v` deletes it.

To use Postgres instead of SQLite:

```bash
UV_EXTRAS="--extra postgres" \
DATABASE_URL=postgresql+psycopg://uhp:uhp@db:5432/uhp \
docker compose --profile postgres up --build
```

Or build and run the image on its own:

```bash
docker build -t uhp-app .
docker run --rm -p 8000:8000 -e SECRET_KEY="$(openssl rand -hex 32)" -v uhp-data:/data uhp-app
```

### Option B: without Docker

Requires [uv](https://docs.astral.sh/uv/), which also installs the right Python (3.11+) for you.

```bash
make install        # uv sync + pre-commit hooks
make run            # dev server with demo data at http://127.0.0.1:5000
```

No `make`? The equivalent is:

```bash
uv sync
FLASK_DEBUG=1 SEED_DEMO_DATA=true SESSION_COOKIE_SECURE=false uv run flask --app uhp_app run
```

To run it like production (gunicorn) without Docker:

```bash
uv sync --no-dev
export SECRET_KEY="$(openssl rand -hex 32)" SESSION_COOKIE_SECURE=false   # true behind HTTPS
uv run gunicorn --bind 127.0.0.1:8000 --workers 1 --threads 4 "uhp_app:create_app()"
```

Without uv, plain pip works too: `python -m venv .venv && .venv/bin/pip install .`

### Checks

```bash
make lint typecheck test      # ruff, mypy, pytest (no Docker needed)
```

The same checks run in CI on every pull request, along with a job that builds the Docker image
(with and without the Postgres driver), validates `docker-compose.yml`, and smoke-tests the running
container, so the container can't silently break.

## Configuration

All settings are environment variables (see [`.env.example`](.env.example)).

| Variable | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | *(required)* | Signs session cookies. The app refuses to start without it. |
| `DATABASE_URL` | SQLite in `instance/` | Any SQLAlchemy URL (SQLite, Postgres, …). |
| `ALLOWED_EMAIL_DOMAIN` | *(any)* | Restrict sign-ups to one domain, e.g. `example.edu`. |
| `SESSION_COOKIE_SECURE` | `true` | Set `false` only for plain-HTTP local use. |
| `SEED_DEMO_DATA` | `false` | Insert demo events, updates and a demo user if the DB has no events. |
| `MOBILE_TOKEN_MAX_AGE` | `2592000` | Lifetime in seconds of mobile API tokens. |
| `DISPLAY_TIMEZONE` | `America/Los_Angeles` | Time zone used when rendering event times. |

CLI helpers: `flask --app uhp_app seed-demo`, `flask --app uhp_app create-user EMAIL NAME`.

## How it works

```mermaid
flowchart LR
  B[Browser] -->|HTML / JSON + CSRF token| F[Flask app<br/>gunicorn]
  F --> S[services.py<br/>geofence, status rules]
  F --> D[(SQL database<br/>SQLite or Postgres)]
```

- `uhp_app/__init__.py`: app factory, security headers, health check
- `models.py`: `User`, `Event`, `Rsvp`, `Attendance`, `Update` (SQLAlchemy 2.0)
- `services.py`: haversine geofence and academic-year status logic (pure, unit-tested)
- `auth.py` / `views.py` / `api.py`: blueprints for accounts, pages and the browser JSON endpoints
- `mobile_api.py`: bearer-token API at `/api/v1` for the companion mobile app ([docs/api.md](docs/api.md))

More detail: [docs/architecture.md](docs/architecture.md), [docs/security.md](docs/security.md),
and the [decision records](docs/adr/).

## What changed since 2019

| Then | Now |
| --- | --- |
| Google Apps Script + Sheets as the backend | SQLAlchemy models; SQLite by default, Postgres by config |
| Server trusted the email sent by the browser (anyone could impersonate anyone) | Password accounts, hashed with Werkzeug; session reset on login |
| Location check done in browser JS | Server-side haversine geofence and sign-in time window |
| No CSRF protection, `debug=True` on `0.0.0.0` | CSRF tokens, CSP and other headers, gunicorn, non-root container |
| Flask 1.1, Python 3.6, jQuery, Bootstrap 4 (2019 pins) | Flask 3, Python 3.11+, Bootstrap 5 vendored, small vanilla JS file |
| Committed `.pyc` files and OAuth token handling via pickle | Clean repo, env-based config, no pickles |
| No tests or CI | pytest (about 95% coverage), ruff, mypy, pip-audit, CodeQL, Docker smoke test |

## Known limitations

No admin UI (events are managed through the database or a seed script), no password reset email,
no login rate limiting, and no migrations (tables are created on start; Alembic is the next step).
See [docs/security.md](docs/security.md).

## Development

[CONTRIBUTING.md](CONTRIBUTING.md) · [CHANGELOG.md](CHANGELOG.md) · [SECURITY.md](SECURITY.md) · MIT licensed.
