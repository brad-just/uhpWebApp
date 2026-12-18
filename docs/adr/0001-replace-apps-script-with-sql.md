# 1. Replace Google Apps Script with a SQL database

**Status:** accepted

## Context
The original backend was a Google Apps Script reading and writing Sheets and Calendar, called
through the Apps Script API with an OAuth token on every request. That Google project no longer
exists, the design was slow and hard to test, and credentials had to live on the server.

## Decision
Store data in a relational database through SQLAlchemy. SQLite is the default (zero setup, a single
file on a Docker volume); any SQLAlchemy URL, such as Postgres, works via `DATABASE_URL`.

## Consequences
- The app is self-contained and runnable with one command; tests use in-memory SQLite.
- Staff no longer edit a spreadsheet; an admin UI or import tool would be needed (future work).
- Schema changes need migrations (Alembic) once there is production data.
