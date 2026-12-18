# 2. Local email/password accounts instead of Google Sign-In

**Status:** accepted

## Context
Google Sign-In was implemented client-side only: the browser posted the user's email to the server,
which trusted it. Doing it properly means verifying an ID token against a Google OAuth client, which
no longer exists for this archived project, and would tie the demo to a third party.

## Decision
Use first-party accounts with hashed passwords, CSRF protection and optional domain restriction.

## Consequences
- Runs anywhere without external credentials.
- We own password handling (rate limiting, reset, verification are listed as limitations).
- OIDC (Google/Microsoft) can be added later behind the same `user_id` session.
