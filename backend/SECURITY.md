# SECURITY.md — Personal Life AI Agent v1

## What is implemented

| Control | How |
|---|---|
| **Password storage** | `hashlib.pbkdf2_hmac("sha256", password, salt, 200_000)`, 16-byte random salt per user. No plaintext passwords anywhere, in code or in the database. |
| **Sessions** | `secrets.token_urlsafe(32)`; only the **SHA-256 hash** of the token is stored in the DB. Cookie is `HttpOnly`, `SameSite=Lax`, `Path=/`, 24-hour expiry. Logout deletes the session row. |
| **CSRF** | Per-session CSRF token from `GET /api/csrf`; required as `X-CSRF-Token` on every mutating API call except login/register. Missing/wrong token → 403. |
| **Login rate limiting** | More than 5 failed logins per IP + email in 15 minutes → 429. (In-memory; resets on server restart — see limits.) |
| **SQL injection** | All SQL uses parameter placeholders (`?`) with bound values. No user input is ever concatenated into SQL. Verified: `' OR '1'='1` login attempt returns 401. |
| **Input validation** | Length limits on names, bios, posts, comments, messages; allowed-value checks on enums (audience, language, theme); numeric validation on amounts and IDs. |
| **File uploads** | Images: PNG/JPEG/GIF/WebP only, ≤5 MB, magic bytes checked. Videos: MP4/WebM/MOV only, ≤100 MB, magic bytes checked. Files are stored under a random hex name — user-supplied filenames are never used on disk and never rendered unsanitised. Uploads are served from `/uploads/` with safe filenames only. |
| **Per-user isolation** | Every data query filters by the logged-in user id. Posts respect audience (`public` / `friends` / `only_me`). Non-owners cannot edit/delete others' posts (403), cannot read others' reminders/expenses/audit log/export. Blocked users cannot message you. |
| **Audit log** | Every AI action (and every approved preview execution) is written to `audit_log` and viewable by the user on the Audit page. Nothing is posted/sent without preview + Approve. |
| **No secrets in code** | There are no API keys, passwords, or tokens in the source. The app calls only free public services (Wikipedia, Nominatim, Open-Meteo) with no key. |
| **PII in data** | The dataset collectors redact emails, URLs, phone numbers (including Bengali digits) and NID-like digit runs before writing JSONL. Personal user data is never sent to any external service — only the question text goes to public sources (e.g. a place name to Nominatim). |
| **Signup CAPTCHA** | Self-hosted, stdlib-only (`captcha.py`) — no Google reCAPTCHA / hCaptcha / Turnstile or any external service. The image challenge is an SVG rendered from a built-in 5x7 bitmap font (jittered, rotated glyphs + noise); the answer lives server-side only in `captcha_challenges` and is never sent to the client. One-time use, 5-minute expiry, max 3 attempts. A math-question fallback ("8 + 6 = ?") is offered for users who cannot read the image. `POST /api/auth/register` rejects the account creation (400) without a solved challenge. Login keeps its existing rate limiting (no CAPTCHA on login). Test mode: `CAPTCHA_TEST_MODE=1` (set only by the test scripts) makes `GET /api/auth/captcha` return the answer and lets register proceed without captcha fields; production has no bypass. |
| **Account control** | Data export (own data as JSON) and account delete (password confirmation required) are built in. Location use is opt-in via a settings toggle; the app never tracks location in the background. |

## What is NOT in v1 — read before exposing this publicly

1. **This is built for local / trusted-network use.** It runs over plain HTTP on
   localhost. Before putting it on a public server you MUST add: HTTPS
   (reverse proxy, e.g. Caddy/nginx with TLS), `Secure` cookies, and a
   production WSGI server — `http.server` is not a production server.
2. **Rate limiting is in-memory** and resets on restart; a persistent store
   (e.g. a `login_attempts` table) is a Phase 2 hardening item.
3. **Session cookies are not `Secure`** in v1 (required for plain-HTTP local
   use). Set the flag when you deploy behind HTTPS.
4. **Uploads are not virus-scanned.** Add a scanner before public use.
5. **No automated backup.** Back up `data/app.db` and `uploads/` yourself.

## Reporting a problem

If you find a vulnerability, do not post it publicly. Fix it in `server.py` /
`db.py` / `ai_engine.py`, add a regression test to the integration test, and
note it in `TEST-REPORT.md`.
