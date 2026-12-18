# API contract (`/api/v1`)

What the app expects from a backend. JSON everywhere; timestamps are ISO-8601 with a UTC offset.
Authenticated calls send `Authorization: Bearer <token>`. Errors are `{"error": "message"}` with the
status below; the app shows `error` to the user, so keep it human-readable.

| Method and path             | Auth | Request                 | Success                                                                        | Errors                                                        |
| --------------------------- | ---- | ----------------------- | ------------------------------------------------------------------------------ | ------------------------------------------------------------- |
| `POST /auth/login`          | no   | `{email, password}`     | `200 {token, user:{id,email,name}}`                                            | 401 bad credentials                                           |
| `POST /auth/logout`         | yes  | none                    | `204` / `200`                                                                  |                                                               |
| `GET /events`               | no   | none                    | `200 [Event]`                                                                  |                                                               |
| `GET /me/participation`     | yes  | none                    | `200 {requirements:[{requirement,complete,eventTitle,date}], rsvps:[eventId]}` | 401                                                           |
| `POST /events/{id}/rsvp`    | yes  | none                    | `200` (idempotent)                                                             | 401, 404                                                      |
| `POST /events/{id}/sign-in` | yes  | `{latitude, longitude}` | `200` (idempotent)                                                             | 400 bad coordinates, 401, 403 too far, 404, 409 window closed |

`Event`: `{id, title, description, requirement: "UHP"|"SJ", location, startsAt, endsAt, latitude|null, longitude|null, radiusM}`.

`participation.requirements` always has one entry per requirement (`UHP`, `SJ`), computed for the
current academic year; `date` is the start of the event that satisfied it, else `null`.

## Implementation and tests

Implemented in `uhp_app/mobile_api.py`; the sign-in rules are shared with the browser endpoints via
`services.record_sign_in`. Auth is a signed, expiring token (itsdangerous, salted separately from
session cookies, lifetime `MOBILE_TOKEN_MAX_AGE`, default 30 days). Tokens are stateless, so
`/auth/logout` cannot revoke them; the app discards its copy. Changing `SECRET_KEY` invalidates all
tokens.

Example bodies are pinned in `contract/v1/*.json`. The mobile app keeps an identical copy and tests
against it, so the two repositories never need each other to run their tests; see
`contract/v1/README.md`.
