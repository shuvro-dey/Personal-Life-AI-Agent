# v2 Module Contract — READ THIS FIRST, follow it exactly

You are building v2 modules for the Personal Life AI Agent. **You may ONLY
create these files** (never edit `server.py`, `db.py`, `ai_engine.py`,
`static/app.js`, `static/index.html`, `static/styles.css`, `README.md`,
or anyone else's module — the coordinator integrates everything):

- `app/modules/mod_<slug>.py` — backend (one file per module; a worker with
  two modules writes two files)
- `app/static/v2/<slug>.js` — frontend page for that module
- `app/tests/test_<slug>.py` — runnable test script (see below)

## Hard rules (from Shuvro — no exceptions)

- **Zero cost, no one's API.** Stdlib Python only, SQLite, vanilla JS. No
  pip installs, no CDN, no API keys. Free open sources only (Wikipedia,
  OSM Nominatim/Overpass, Open-Meteo) with honest offline fallback.
- **NEVER invent** phone numbers, coordinates, prices, dates, or official
  data. User-entered values are labelled user-entered; estimates are
  labelled "estimate". If a value is not verified, say so — do not fill it in.
- **Preview-before-submit:** the AI never posts/sends/creates anything on
  its own. Any AI action returns a preview the user must Approve.
- **Security:** every SQL statement parameterized; every query scoped
  `WHERE user_id=?`; ownership checked on every `{id}` lookup (use
  `_common.own_row`); validate all input with `_common` helpers; never
  trust client-supplied ids, amounts, or dates.
- **Bilingual:** every user-facing string in Bengali AND English
  (backend replies and frontend labels).
- **Never fake a feature.** If something cannot work locally, leave it out
  of your module and list it as Phase 3 in your report.

## Backend — `app/modules/mod_<slug>.py`

```python
"""One-line description. Category X, features <ids>."""
import db
from modules._common import ok, err, clean_str, clean_int, clean_float, clean_date, clean_enum, page_params, own_row, audit_action, row_dicts

META = {
    "slug": "mail",                 # URL slug, also the JS filename
    "title_bn": "মেইল", "title_en": "Mail",
    "group_bn": "যোগাযোগ", "group_en": "Communication",
    "icon": "✉",
    "features": [1, 2, 3],          # feature IDs from the JSON files you actually implemented
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS mail_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        ... (your columns) ...,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

ROUTES = [
    ("GET", "/api/v2/mail", "list_mail"),
    ("POST", "/api/v2/mail", "create_mail"),
    ("GET", "/api/v2/mail/{id}", "get_mail"),
    ("DELETE", "/api/v2/mail/{id}", "delete_mail"),
]

def list_mail(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()
```

- Handler signature: `fn(h, user, body, query, params)` → returns
  `(status, payload)` via `ok({...})` / `err("message", 400)`.
  `h` is the server Handler (only needed for multipart uploads — see
  below). `body` is the parsed JSON dict (`{}` on GET). `query` is the
  `parse_qs` dict (`query.get("q", [""])[0]`). `params` holds `{id}` path
  parts. Raise `LookupError` → 404, `PermissionError` → 403,
  `ValueError` → 400 (the loader converts them).
- **Auth + CSRF are already enforced** by the server for all `/api/v2/*`
  routes (401 without login, 403 without a valid CSRF token on
  POST/PUT/DELETE). You do not need to check them.
- **Uploads:** if your module needs a file, accept multipart in the
  handler: `from modules._common import parse_multipart` then
  `fields, files = parse_multipart(h._read_body(),
  h.headers.get("Content-Type"))` — `files` is `{name: (filename, bytes)}`.
  (The loader skips JSON parsing for multipart requests, so the body
  reaches your handler intact.) Validate magic bytes yourself (PNG
  `89 50 4E 47`, JPEG `FF D8 FF`, PDF `%PDF`), size ≤ 5 MB
  (images/docs) or ≤ 100 MB (video), save under `uploads/` with
  `secrets.token_hex(8)` filename, store only the relative URL. Never
  trust the client filename or extension. (Base64-in-JSON also works.)
- **AI intents (optional but wanted):** add
  ```python
  AI_INTENTS = [
      {"name": "flashcard_add", "bn": ["ফ্ল্যাশকার্ড", "ফ্ল্যাশ কার্ড"],
       "en": ["flashcard", "flash card"], "fn": "ai_flashcard_add"},
  ]
  def ai_flashcard_add(conn, user_id, message, lang):
      # return {"intent": "flashcard_add", "reply": "...", "sources": [],
      #         "preview": {...}} or None if the message does not really match.
      # If the action CREATES something, return a preview dict
      # {"kind": "<your kind>", "summary": "...", "payload": {...}}
      # and do NOT write to the DB — the server executes previews only
      # after the user approves. Preview kinds are executed by the
      # coordinator in server.py; keep kinds simple and document them
      # in your report (kind name + payload fields).
  ```
  Note: your intent function only runs when one of its triggers appears
  in the message. Return `None` for false matches. Keep replies short,
  bilingual-aware (`lang` is "bn" or "en").
- **Executing approved previews:** if your intent returns a preview with
  a NEW `kind`, you must also export
  ```python
  PREVIEW_EXECUTORS = {"task_create": execute_task_create}
  def execute_task_create(conn, user, payload):
      # validate payload with _common helpers, INSERT/UPDATE with
      # user_id=user["id"], return a small result dict.
      # Raise ValueError on bad payload. Never touch other users' rows.
  ```
  The server calls this only after the user presses Approve. Reuse the
  v1 kinds (`reminder_create`, `expense_add`, `post_create`,
  `message_send`) where they fit instead of inventing new ones.

## Frontend — `app/static/v2/<slug>.js`

```js
'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["mail"] = {
  group_bn: "যোগাযোগ", group_en: "Communication",
  title_bn: "মেইল", title_en: "Mail", icon: "✉",
  render: async function (parts) { /* fill #view */ }
};
```

- Available globals (do NOT redefine): `api(path, opts)`, `apiForm(path,
  formData)`, `t(key)`, `esc(s)`, `fmtDate(d)`, `fmtMoney(n)`, `toast(msg)`,
  `openModal(html)`, `closeModal()`, `currentUser`, `LANG`.
- Keep your own strings in a local `const L = {bn: {...}, en: {...}}`
  and `const lt = (k) => (L[LANG] || L.en)[k] || k;`.
- Use existing CSS classes from `static/styles.css` (grep it first):
  `.card`, `.btn`, `.btn-primary`, `.btn-danger`, `.muted`, `.empty`,
  `.error-box`, `.grid`, `.form-row`, `input/select/textarea` styles.
  Escape every user value with `esc()`. Confirm destructive actions
  with `confirm()` or a modal. Show an empty state when there is no data.
- Every page must work after a plain reload (fetch its own data via
  `api()` — never rely on another page having run first).

## Tests — `app/tests/test_<slug>.py`

Standalone, runnable as `python3 app/tests/test_<slug>.py` from the repo
root. It must:
1. Copy `app/` to a temp dir (`/tmp/v2test_<slug>/`), `rm` any
   `data/app.db` there, start `PORT=18xxx python3 server.py` in the
   copy, wait for `/` to answer 200.
2. Register a user, log in, fetch `/api/csrf`, then exercise **every**
   route you built: create → list → get → update → delete, plus one
   negative test each for: unauthenticated (401), other-user access
   (403/404), and invalid input (400). If you added AI intents, test
   them through `POST /api/ai/chat` (note: v2 intents are wired by the
   coordinator — if your test runs before wiring, call your intent
   function directly in-process instead and say so in the report).
3. Print `PASS n/n` lines and exit non-zero on any failure. Kill the
   server at the end.
4. Use only stdlib (`urllib`, `subprocess`, `json`, `shutil`).

## Report back (to your parent, in your final message)

- Files you wrote; feature IDs implemented (exact list) vs. left for
  Phase 3; test result (e.g. `PASS 24/24`); anything that could not be
  built locally and what you did instead; any preview `kind` you
  introduced (name + payload fields) so the coordinator can wire the
  Approve execution.
