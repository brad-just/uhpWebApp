# Security notes

## Controls
| Area | Control |
| --- | --- |
| Authentication | Email + password, Werkzeug (scrypt) hashes, session cleared on login (no fixation), constant-work login to limit user enumeration |
| Sessions | Signed cookie, `HttpOnly`, `SameSite=Lax`, `Secure` by default |
| CSRF | Flask-WTF token on all forms; JSON calls send it as `X-CSRFToken` |
| Mobile API | `/api/v1` uses signed, expiring bearer tokens (separate salt from cookies), exempt from CSRF because browsers never attach them automatically; a web session cookie does not authenticate it |
| Authorization | All `/api/*` and `/status` require a session; users can only act as themselves |
| Location check | Computed on the server from reported coordinates (see limitation below) |
| Input | Coordinates and payloads validated; SQL via the ORM; Jinja auto-escaping |
| Headers | CSP (`default-src 'self'`, no inline script), `nosniff`, referrer policy, HSTS when secure, `frame-ancestors 'none'` |
| Config | No secrets in the repo; app will not start without `SECRET_KEY` |
| Container | Non-root, read-only root filesystem, all capabilities dropped |
| Supply chain | Dependabot, `pip-audit` and CodeQL in CI; Bootstrap is vendored (no third-party CDN at runtime) |

## Known limitations
- **Geolocation is self-reported.** A determined user can spoof coordinates. The server-side check
  stops casual abuse (and removes the original client-side-only check) but is not proof of presence.
- No login throttling or lockout; put the app behind a reverse proxy with rate limiting.
- Mobile tokens are stateless: logout cannot revoke one before it expires (30 days by default); rotate `SECRET_KEY` to invalidate all.
- No email verification or password reset.
- No audit log or admin roles.

## History
The original (2019) version let the browser tell the server which email was signed in, so any user
could impersonate another. That flaw, along with committed bytecode and a development secret key,
motivated the rewrite. The repository history was checked: no credential files or tokens were ever
committed, but the old development key should be considered public.
