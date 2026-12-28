# Changelog

## Unreleased

### Added
- Token-authenticated JSON API for the mobile app under `/api/v1` (login, events, participation, RSVP,
  geofenced sign-in), documented in `docs/api.md` and pinned by `contract/v1` fixtures.
- `MOBILE_TOKEN_MAX_AGE` setting.

### Changed
- RSVP and sign-in rules moved into `services.py` so the browser and mobile endpoints share them.

## 1.0.0 — Modernization

Rewrite of the original 2019 Flask 1.1 / Google Apps Script app.

### Added
- Pluggable SQL backend (SQLite by default, Postgres via `DATABASE_URL`) replacing Google Apps Script.
- Email/password accounts with hashed passwords; CSRF protection; security headers; session hardening.
- Server-side geofenced event sign-in and sign-in time window.
- Dockerfile, docker-compose (SQLite or Postgres), health check.
- Test suite, ruff, mypy, pre-commit, CI (lint, tests, pip-audit, Docker smoke test), CodeQL, Dependabot.
- Documentation: README, architecture, security notes, ADRs.

### Changed
- Dependencies managed with uv (`uv.lock`, dependency groups); Flask 3, Python 3.11+, app factory + blueprints, Bootstrap 5 (vendored, no jQuery).

### Removed
- Google Sign-In, Apps Script integration, pickled OAuth tokens, committed bytecode.

### Fixed
- Forged sign-in: the server previously trusted a client-supplied email.
- Client-side-only location check; sign-out crash when not signed in.
