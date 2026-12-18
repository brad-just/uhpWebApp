# 4. A separate bearer-token API for the mobile app

**Status:** accepted

## Context
The companion mobile app cannot use the browser's cookie session and CSRF tokens. Both clients need
the same business rules (sign-in window, geofence, status).

## Decision
Add `/api/v1` with signed expiring bearer tokens, exempt from CSRF, next to the cookie-based browser
endpoints. Move the shared rules into `services.py`. Pin the response shapes in `contract/v1`
fixtures that each repository keeps a copy of and tests against, instead of coupling the repos.

## Consequences
One place for the rules, two thin transports. Tokens cannot be revoked before they expire. A contract
change must edit the fixtures in both repositories.
