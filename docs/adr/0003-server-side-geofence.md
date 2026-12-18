# 3. Decide the location check on the server

**Status:** accepted

## Context
The original page computed "is the user close enough" in JavaScript and posted the boolean result,
so anyone could skip the check by editing the request.

## Decision
The client only reports coordinates. The server checks the sign-in time window and the haversine
distance against the event's geofence and records the coordinates with the attendance.

## Consequences
Casual bypasses are gone. Coordinates remain self-reported and can be spoofed, which is documented
in `docs/security.md`.
