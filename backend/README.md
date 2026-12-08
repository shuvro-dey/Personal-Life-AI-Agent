# Personal Life AI Assistant — Backend

The complete backend of the Personal Life AI Assistant: a personal life AI
agent combined with a social media app, built at **zero cost** — no paid or
third-party AI API is used anywhere. The whole backend is **Python 3.12
standard library only**: no pip installs, no frameworks, no external
services to pay for. Knowledge answers are composed at runtime from open
sources (Wikipedia EN/BN, Wikidata, DuckDuckGo, Open-Meteo, OpenStreetMap
and others) plus a self-collected local knowledge dataset.

## Run it

```bash
cd backend
python3 server.py        # Windows: python server.py
# open http://localhost:8000
```

The SQLite database is created automatically on first start
(`data/app.db`). To keep an existing account, copy your old `data/app.db`
into `backend/data/` before starting the server.

## What is in this push

- `server.py` — HTTP server, routing, sessions, CSRF, notifications,
  approval queue (preview-before-submit for every outward action)
- `ai_engine.py` — the AI assistant engine: Bengali + English, intent and
  length control, multi-source retrieval and synthesis, professional
  document answers (Word + PDF)
- `email_connect.py` — Gmail connect (IMAP/SMTP, App Password stored
  encrypted on the user's machine), teacher-assignment automation
- `blc_connect.py` — DIU BLC (Moodle) connect with username/password
  web-login: courses, deadlines, assignment briefs, forum draft replies
- `db.py`, `scheduler.py`, `captcha.py`, `small_model.py`
- `modules/` — 630+ feature modules (study, reminders, expenses, bills,
  inbox organisation, deadline watcher, morning briefing, document
  generation, knowledge dataset loader, and more)
- `data/` — reference data and the self-collected knowledge dataset
  (1,728 intents, 1,350 facts) as JSON
- `training/` — small-model training code

## Not in this push

The web frontend (JavaScript/CSS) and image assets are not
included in this backend push. The database file and any user uploads are
never committed.

## Design rules

- Zero cost: no one's API, data from open sources only
- Preview before submit: nothing is sent, posted, paid or booked without
  the user's explicit approval
- Bilingual from day one: Bengali and English
- Honest errors: a failed connection says so, never a fake success
