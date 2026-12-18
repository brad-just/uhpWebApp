# Architecture

## Request flow

```mermaid
sequenceDiagram
  participant U as Student's browser
  participant F as Flask
  participant DB as Database
  U->>F: GET / (events, updates)
  F->>DB: upcoming events, updates
  F-->>U: HTML
  U->>U: Geolocation API (when sign-in is open)
  U->>F: POST /api/events/{id}/sign-in {lat, lon} + X-CSRFToken
  F->>F: session user? sign-in window open? within geofence?
  F->>DB: insert Attendance (unique per user+event)
  F-->>U: 200 / 401 / 403 / 409
```

## Data model

```mermaid
erDiagram
  USERS ||--o{ RSVPS : makes
  USERS ||--o{ ATTENDANCE : has
  EVENTS ||--o{ RSVPS : receives
  EVENTS ||--o{ ATTENDANCE : records
  USERS { int id PK; string email UK; string name; string password_hash }
  EVENTS { int id PK; string title; string requirement "UHP|SJ"; datetime starts_at; datetime ends_at; float latitude; float longitude; float radius_m }
  RSVPS { int user_id FK; int event_id FK }
  ATTENDANCE { int user_id FK; int event_id FK; datetime signed_in_at; float latitude; float longitude }
  UPDATES { int id PK; string subject; string body; string author }
```

All timestamps are stored as naive UTC and converted to `DISPLAY_TIMEZONE` for display.

## Business rules (`services.py`)

- **Academic year**: 1 Aug to 31 Jul.
- **Status**: complete when the student has an attendance record for at least one `UHP` and one `SJ`
  event starting in the current academic year.
- **Sign-in**: allowed from `SIGN_IN_EARLY_MINUTES` before the start until the end of the event, and
  only within `radius_m` of the event (events without coordinates skip the check).

## Layout

```
uhp_app/        application package (factory, models, blueprints, services, CLI)
  templates/    Jinja templates       static/   vendored Bootstrap, CSS, one JS file
tests/          pytest suite (in-memory SQLite)
Dockerfile, docker-compose.yml, .github/ (CI, CodeQL, Dependabot), scripts/
```
