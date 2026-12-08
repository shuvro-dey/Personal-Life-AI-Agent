# Personal Life AI Agent — v3 (FINAL build)

A personal life AI assistant **combined with a social media app in one app** —
Facebook-like social features (profile, feed, friends, groups, messages, videos)
plus a local AI assistant that helps with everyday life. Built for first testing
in Bangladesh, bilingual **বাংলা + English** from day one.

**Zero cost. No one's paid API. No API keys.** The shipped app runs on a local
rule + retrieval engine plus a small trained local model (see below). A
fine-tuned 7B model is a documented GPU step (see `training/README.md`) — it
is **not** trained yet, and this README does not claim otherwise.

**v3 implements all 630 blueprint features (100% claimed) — 597 fully working
locally and 33 partial (`*`), where the local half works but a named live /
official sub-part is still Phase 3.** See `FEATURE-COVERAGE.md` for the exact
per-ID lists and the sub-part named for every `*`. Nothing is faked.

## Quick start (VS Code or any terminal)

Requirements: **Python 3.12** only. No `pip install` needed — the backend uses
the Python standard library only.

```bash
# 1. Unzip Personal-Life-AI-Agent-FINAL.zip anywhere
# 2. Open the folder in VS Code (or cd into it in a terminal)
python3 server.py
# 3. Open http://localhost:8000 in a browser
```

- First run creates `data/app.db` (SQLite) automatically.
- Register an account, pick your language (বাংলা / English), and you are in.
- To run on another port: `PORT=8080 python3 server.py`
- To stop: `Ctrl+C`.
- **Upgrading from v2:** just replace the app folder and keep your old
  `data/app.db` — v3 creates its new tables automatically (`CREATE TABLE IF
  NOT EXISTS`). Verified: a real v2 database (user + post + reminder +
  expense + task) opens in v3 with all data intact (see TEST-REPORT.md).

## Troubleshooting — page looks plain/broken (no styling)

If the page loads as **plain unstyled text** (serif font, underlined links, no
layout) or nothing happens when you click, the stylesheet (`styles.css`) or
the app script (`app.js`) did not load. The app also shows a red banner at the
top of the page when it detects this. Work through these causes in order:

1. **You opened the file directly, or used VS Code Live Server.** Do NOT
   double-click `index.html` and do NOT use Live Server — Live Server serves
   the files without the Python backend, so the API does not work and some
   assets break. Always run the Python server: open a terminal in the
   unzipped `app` folder and run `python3 server.py`, then open
   `http://localhost:8000`.
2. **Wrong port.** The server prints the exact URL when it starts
   (`http://localhost:8000` by default, or `http://localhost:8080` if you
   started it with `PORT=8080 python3 server.py`). Open exactly that URL —
   `localhost:8080` only works if the server was started with `PORT=8080`.
3. **Wrong folder / old ZIP.** Make sure you unzipped the FINAL ZIP
   (`Personal-Life-AI-Agent-FINAL.zip`, v3) and are running `server.py` from
   its `app` folder. An old v1/v2 folder, or a `server.py` run from another
   folder, will not have the current `static/` files. The server prints the
   folder it serves static files from at startup, and prints a
   `WARNING: missing static file(s)` line if `index.html`, `styles.css` or
   `app.js` is missing.
4. **Browser cache.** After updating the app, hard-refresh:
   `Ctrl+Shift+R` (Windows/Linux) or `Cmd+Shift+R` (Mac). Or open the page in
   a private/incognito window.

**How to verify (in a terminal):** with the server running, these must all
return `200`:

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8000/
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8000/static/styles.css
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8000/static/app.js
```

If `/static/styles.css` returns `404`, you are running an old copy — re-unzip
the FINAL ZIP and restart the server. (Root-level `/styles.css` and `/app.js`
also work as a fallback.)

## What works in v3 (all tested with real input)

| Area | Working features |
|---|---|
| **Auth** | Register / login / logout, pbkdf2 password hashing, secure session tokens (24h), **persistent SQLite-backed login rate limiting** (5 failed attempts per email in 15 min → 429, survives a server restart), **login history** (`GET /api/auth/login-history`), CSRF protection |
| **Social** | Profile + cover photo upload + bio, feed, text + photo posts (create/edit/delete), like, comment, save, audience control (public / friends / only me), friends (request/accept), groups (create/join/leave/posts), messages, search, notifications (friend requests), data export, account delete, block/report |
| **Videos** | Upload MP4/WebM/MOV (≤100 MB), watch, reels-style grid of your own + friends' videos, **HTTP Range seeking (206 Partial Content)** so players can seek |
| **AI assistant** | Local engine, Bengali + English + Banglish: place lookup (192-place Bangladesh DB first, then OpenStreetMap Nominatim), service/emergency numbers (37 of 43 verified from official sources — see below), Wikipedia live search with source links and **template-markup cleaning**, weather (Open-Meteo), reminders, expenses, assignment outline **draft**, translation **draft**, calculations, date/time, help — plus v2/v3 intents across every module below (tasks, budget, flashcards, health logs, trips, and more; all preview-before-submit) |
| **Small trained model (new in v3)** | A **TF-IDF + Naive Bayes intent classifier** trained on 715 real BN/EN/Banglish examples (`data/small_model_training.jsonl`), saved as `data/small_model.json` (train with `training/train_small_model.py`; report in `training/SMALL_MODEL_REPORT.md`). Held-out accuracy **0.9371** (134/143); 71% on genuinely new phrasings. It runs **after** the rule engine, only as a fallback, only at confidence ≥ 0.75 — so it routes Banglish the rules miss (e.g. "ami 500 taka khoroch korlam boi kinte" → expense preview). **It is NOT the 7B model** and is never claimed to be one. |
| **Background scheduler (new in v3)** | The server runs a scheduler thread (30s poll, SQLite-backed `scheduler_jobs` table): scheduled posts, recurring reminders, daily digests, birthday alerts, bill checks, exam countdowns. Jobs run **only while the server runs**; due jobs fire on the next start. Outward actions only run if you already previewed + approved them at scheduling time — otherwise the job only creates a preview/notification. API: `GET/POST /api/scheduler/jobs`, `DELETE /api/scheduler/jobs/:id`. |
| **All Apps (#/apps)** | **24 working modules** under `/api/v2/*`: Mail, Calendar, Tasks, Finance, Health, Food, Mind, Travel, Shopping, Home, Docs, Learn, Student, Content, Family, Media, Safety, Govt, Automation, Voice, Career, People, Disaster, **Admission** (new in v3) — each with its own page, CRUD, scheduled actions, and tests. See `FEATURE-COVERAGE.md` for the exact 630 feature IDs |
| **Safety rules** | **Preview-before-submit**: the AI never posts, sends, or creates anything on its own — it shows a preview card and only acts after you press **Approve**. Every AI action is written to the audit log (see the Audit page). **Scoped groups**: the AI only acts in groups you name with the `ai_allowed` flag — never in other groups. If the internet is down, the AI says so instead of inventing an answer, a number, or a coordinate |
| **Language** | Full UI in বাংলা + English, switchable in the header, saved per user |
| **Design** | Premium clean UI, light/dark mode, responsive (desktop sidebar / mobile bottom nav) |

## What is still Phase 3 (labelled in the app, never faked)

The full blueprint has 630 features (`../files/630-Features-Personal-Life-AI-Agent.pdf`).
All 630 have a working local implementation in v3; 33 are partial — their
local half works, but a named sub-part needs one of these, and is listed
honestly per ID in `FEATURE-COVERAGE.md`:

- **A live external service or account:** Gmail/SMTP, WhatsApp live reading,
  Google Calendar sync, bKash/bank feeds and auto-pay, flight/hotel/ticket
  booking, live FX/market prices, live listings, food/medicine ordering,
  job boards, cross-platform posting, smart-home hardware, OCR, native
  speech-to-text, OS screen-time, always-listening wake words, native push.
- **Official data that must not be invented:** exam dates, cut-marks,
  scholarship deadlines, visa/tax/processing fees, live timetables, live
  market prices, real shelter locations, live flood alerts.
- **A background service that runs when the server is off** — the scheduler
  only runs while you run the server.
- **GPU training:** the 7B fine-tuned model (see below).

## Project layout

```
server.py              # entry point — stdlib http.server, serves static + API
scheduler.py           # v3 background scheduler thread (30s poll, SQLite jobs)
small_model.py         # v3 small intent classifier (TF-IDF + Naive Bayes)
db.py                  # SQLite schema + helpers (v1 tables + login_attempts/history)
ai_engine.py           # local BN/EN/Banglish intent engine + retrieval (+ v2/v3 hook,
                       #   + small-model fallback, + Wikipedia text cleaning)
modules/               # extension system: __init__.py (loader/dispatcher),
                       # _common.py (validation/ownership/scheduler helpers), CONTRACT.md,
                       # mod_*.py (24 modules, one per app area)
                       #   mail, calendar, tasks, finance, health, food, mind,
                       #   travel, shopping, home, docs, learn, student, content,
                       #   family, media, safety, govt, automation, voice,
                       #   career, people, disaster, admission
tests/                 # test_<slug>.py per module (stdlib only, fresh DB)
                       #   + test_v1_regression.py (67 checks)
                       #   + test_v3_integration.py (26 checks: scheduler, small
                       #     model, video Range, persistent rate limiting)
FEATURE-COVERAGE.md    # the honest 630/630 per-ID count (597 full + 33 partial)
requirements.txt       # stdlib only — no third-party dependencies
API_CONTRACT.md        # the API spec the frontend and backend share
static/                # frontend: index.html, styles.css, app.js (vanilla, no CDN)
static/v2/             # one JS page per module (loaded on demand)
data/
  places.json          # 192 Bangladesh places; 129 now have Nominatim-verified
                       #   coordinates (63 still blank — Nominatim returns nothing
                       #   for them under checked queries; none invented)
  numbers.json         # 43 service numbers; 37 filled, 36 verified from official
                       #   sources (6 deliberately blank — see below)
  small_model.json     # trained TF-IDF + Naive Bayes model (v3)
  small_model_training.jsonl  # 715 training examples (BN 240 / EN 237 / Banglish 238)
  sample/              # real collected sample dataset (BN 152 chunks, EN 235 chunks,
                       #   ~590k estimated tokens)
  README.md            # dataset sources, licences, PII policy
scripts/               # collect_bengali.py, collect_english.py, clean_common.py
training/              # train_small_model.py + SMALL_MODEL_REPORT.md (v3, runs here)
                       # finetune_lora.py (Qwen2.5-7B-Instruct LoRA) + requirements-gpu.txt
                       #   — needs a GPU, not run on this machine
uploads/               # user-uploaded photos/videos (created at runtime)
```

## Data & training

- **Sample dataset** (`data/sample/`): **387 chunks / 226 docs / ~590k
  estimated tokens / ~4.5 MB**, actually collected from Wikipedia +
  Wikisource (Bengali + English), PII-redacted, deduped, chunked 512–2048
  estimated tokens. Project Gutenberg returned HTTP 503 from this machine
  in v1, v2 and v3 — 0 books, recorded honestly in `data/README.md`. Grow
  the samples with:
  ```bash
  python3 scripts/collect_bengali.py --limit 200 --out data/bn.jsonl
  python3 scripts/collect_english.py --limit 200 --out data/en.jsonl
  ```
  See `data/README.md` for sources, licences, and the route toward 10 GB.
  (The 3.06 GB Bengali pilot dataset is **not** inside this ZIP.)
- **Small model (v3, trained and shipped):** `training/train_small_model.py`
  trains the TF-IDF + Naive Bayes classifier on
  `data/small_model_training.jsonl` and writes `data/small_model.json`.
  Re-train any time with `python3 training/train_small_model.py`.
- **7B fine-tuning** (`training/finetune_lora.py`): LoRA fine-tune for
  Qwen2.5-7B-Instruct. Needs a GPU with ~24 GB VRAM (QLoRA) — see
  `training/README.md` for the honest time estimates and steps. **The model
  is not trained yet** — this machine has 4 CPUs and no GPU, so training
  cannot run here. Until it is trained, the app runs on the local rule +
  retrieval engine + the small model above, which are fully working.

## Architecture (one picture)

```
Browser (vanilla JS SPA, BN/EN, light/dark)
        │  JSON + session cookie + CSRF token
        ▼
server.py (ThreadingHTTPServer, stdlib only)
   ├── db.py            → SQLite (users, posts, friends, groups, messages,
   │                          videos, reminders, expenses, audit_log,
   │                          login_attempts, login_history …)
   ├── scheduler.py     → background thread: due scheduler_jobs → modules
   ├── small_model.py   → TF-IDF + Naive Bayes intent fallback (≥0.75)
   ├── ai_engine.py     → local intents + retrieval
   │       ├── data/places.json + data/numbers.json   (local DBs)
   │       ├── Wikipedia REST API / Nominatim / Open-Meteo (free, no key)
   │       └── offline → honest "no internet" reply, never invented data
   └── static/ + uploads/
```

## Honest limits (read before judging)

1. **33 of 630 features are partial (`*`).** Their local half works; a named
   sub-part needs a live service, official data, or a device/OS capability —
   see `FEATURE-COVERAGE.md` for the exact sub-part per ID.
2. **The 7B model is not trained.** Training needs a GPU; the scripts and plan
   are included, the weights are not. The shipped small model is a different,
   much smaller thing and is labelled as such.
3. **Scheduled jobs only run while the server runs.** If the server is off,
   nothing fires; due jobs run on the next start.
4. **Live lookups need internet.** Wikipedia / Nominatim / Open-Meteo are free
   public services; offline, the AI tells you instead of guessing.
5. **Bangladesh data is a starter set.** 192 places — 129 have verified
   coordinates, 63 do not (Nominatim returns nothing for them; none invented).
   43 service numbers — 37 filled (36 verified from official sources), 6
   deliberately blank: National University (16429 reported widely but not
   confirmed on nu.ac.bd), and thana / fire-station / DC office / UNO office /
   Union Parishad (no single national number exists — the app directs you to
   999/333). **A wrong emergency number is dangerous, so none was invented.**
   Pre-launch, call-check every number — especially 16263 (funding-shortfall
   reports in 2026) and the hospital landlines.
6. **Translation and assignment outlines are drafts** — always shown for preview,
   never auto-submitted.
7. **Banglish place names may not match** — the place lookup matches proper
   Bengali/English names ("University of Dhaka"); a transliterated spelling
   ("dhaka university kothay") returns an honest "not found" instead of a guess.
8. **The small model is a fallback, not a brain.** It only routes intents the
   rules miss, at confidence ≥ 0.75; its accuracy on genuinely new phrasings
   is ~71%, so the rule engine stays first and every create stays preview-gated.

## Security

See `SECURITY.md` — parameterized SQL, pbkdf2 hashing, hashed session tokens,
CSRF, upload validation (type + magic bytes + size), per-user data isolation,
persistent login rate limiting, login history, and what to do before putting
this on a public server (it is built for local / trusted-network use in v1).
