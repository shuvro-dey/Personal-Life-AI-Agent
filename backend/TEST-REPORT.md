## TEST-REPORT.md — Personal Life AI Agent v3 (FINAL)

**v3 note (2026-12-01):** the v1 (66 checks) and v2 sections below are kept as history. v3 results start at "## v3 — FINAL verification (coordinator)" at the end of this file.

**Date:** 2026-12-01 · **Method:** live server + automated curl/Python test suite
(`integration_test.py`, run by the coordinator) plus the backend team's own
two suites. **Final coordinator run: 66/66 checks pass** (plus 4 extra
upload checks below).

## Coordinator integration run (66/66 PASS)

Server started with `PORT=8123 python3 server.py`, fresh `data/app.db`.
Two test users (Shuvro Test / Friend Test).

| Area | Checks | Result |
|---|---|---|
| Static serving | `/`, `app.js`, `styles.css` return 200 | PASS |
| Auth | unauthenticated `/me` → 401; register 201; duplicate register rejected; wrong password → 401; SQL-injection login (`' OR '1'='1`) → 401; login → 200; CSRF fetch; missing CSRF → 403; logout → 200; session invalid after logout → 401 | PASS (10) |
| Profile | bio update + read-back | PASS |
| Posts | create, like, comment, save, feed shows post, non-owner edit → 403, owner edit works | PASS (7) |
| Friends | request, incoming visible to B, accept, friends list shows B | PASS (4) |
| Groups | create with `ai_allowed`, join, group post, group posts listed | PASS (4) |
| Messages | send, received by B, conversations list | PASS (3) |
| Reminders/expenses | create, done, expense add, 30-day total = 500 | PASS (4) |
| AI intents | place "ঢাকা বিশ্ববিদ্যালয়" (BN) → University of Dhaka; number "999" → National Emergency Service; blank number "ঢাকা মেডিকেল কলেজ হাসপাতাল" → "not verified yet" (nothing invented); Wikipedia (ঢাকা, with sources); weather (live Open-Meteo); assignment draft labelled DRAFT; translation draft; calc `১২৫০ + ৩৪০ = 1590`; datetime; greeting; reminder list; unknown query handled gracefully; AI history | PASS (14) |
| AI preview flow | reminder create → preview returned (not auto-executed) → approve → reminder listed; expense create → preview → approve → total becomes 850 | PASS (4) |
| Dashboard/audit/export/settings | dashboard 200; audit log shows AI actions; language switch bn→en persisted in profile; switch back to bn; data export contains own email; unknown route → 404 | PASS (7) |

## Extra upload checks (4/4 PASS)

- ffmpeg-made MP4 upload → 201; file serve → 200 (3,672 bytes); video list shows it.
- Profile photo (1×1 PNG) upload → 200.
- Fake PNG (text bytes, `.png` name) → **400 rejected** (magic-byte check works).

## Backend team's own suites (reported)

- Suite 1: **64/64**, Suite 2: **26/26** — including rate-limit 429 after 6 failed
  logins, cover upload, video delete, report, block (blocks messaging), account
  delete (wrong password 401, deleted user cannot log in), export download,
  language switch, unknown route 404, and live AI checks (Nominatim coords
  23.7312, 90.3915 for University of Dhaka; Open-Meteo 20.3 °C).
- 4 bugs found and fixed during backend verification, including a critical
  session-id/user-id mix-up and Bengali regex boundary issues.

## Bug found by the coordinator (fixed before delivery)

- **Reminder intent missed "রিমাইন্ডার দাও"**: the create-trigger list had
  "রিমাইন্ডার বানাও" but not "রিমাইন্ডার দাও/দিও/দিন/সেট/করো", so
  "আগামীকাল সকাল ৯টায় আমাকে পড়তে বসার রিমাইন্ডার দাও" was classified
  `unknown`. Fixed in `ai_engine.py` (added the missing Bengali creation
  phrases); full suite re-run: **66/66 PASS**.

## Frontend verification (reported)

- `node --check app.js` passed; grep for `lorem|TODO|mock|fake` and for
  CDN/external URLs: **zero matches**; all 66 `/api/` references match
  `API_CONTRACT.md`; served over `python3 -m http.server` with 200s.
- Live end-to-end clicking through the UI against the real backend was not
  done by the frontend team; the coordinator's API-level suite above covers
  the same flows at the API level. **Recommended first manual check:** register
  → dashboard → AI chat → approve a reminder preview → feed post.

## Data verification (reported)

- `python3 -m py_compile` OK on all scripts + `finetune_lora.py`.
- Sample: BN 199 lines / 274,612 est. tokens / 3.57 MB; EN 159 lines /
  248,509 est. tokens / 1.13 MB; every chunk 512–2048 est. tokens; 0 emails
  and 0 markup residue found by grep.
- **Gutenberg failed from this machine** (Gutendex timeout, gutenberg.org
  HTTP 503) — collectors log it and continue with Wikipedia + Wikisource;
  no data was invented to fill the gap.
- `finetune_lora.py` was not run and no model was downloaded (no GPU here);
  its import fails on this VM with the designed guard message.

## Known limits (honest)

1. Only a subset of the 630 features is implemented; the rest is Phase 2.
2. The 7B fine-tuned model is **not trained** — GPU step, documented only.
3. Live lookups (Wikipedia/Nominatim/Open-Meteo) need internet; offline the AI
   says so instead of guessing.
4. Bangladesh data is a starter set: 192 places; 43 numbers, of which 29
   institution numbers are deliberately blank pending official verification.
5. Translation and assignment outputs are drafts, always previewed.
6. Video serving has no byte-range seeking yet (full download works).
7. Login rate limiting is in-memory (resets on restart).
8. Wikipedia text has small template holes from stdlib regex stripping
   (see `data/README.md`); at dump scale use Parsoid/`mwparserfromhell`.
9. The app is built for local/trusted-network use — see `SECURITY.md` before
   any public deployment (HTTPS, production server, CAPTCHA, backups).

---

# TEST-REPORT.md — v2 (Phase 2, full build) — 2026-12-01

**Method:** the v1 coordinator suite (66/66 in v1) plus 23 new per-module
suites in `app/tests/test_<slug>.py` — each copies `app/` to `/tmp`, starts
a fresh server on its own port with a fresh DB, registers two users,
exercises every route (create → list → get → update → delete) plus
401 unauthenticated / 403 other-user / 400 invalid-input negatives, and
tests AI intents through `POST /api/ai/chat` + `POST /api/ai/approve`.

## Coordinator re-run of all module suites: 23/23 suites PASS — 1,134 checks

| Suite | Checks | Suite | Checks |
|---|---|---|---|
| test_automation | 32/32 | test_mail | 48/48 |
| test_calendar | 40/40 | test_media | 45/45 |
| test_career | 41/41 | test_mind | 48/48 |
| test_content | 45/45 | test_people | 107/107 |
| test_disaster | 44/44 | test_safety | 35/35 |
| test_docs | 60/60 | test_shopping | 54/54 |
| test_family | 56/56 | test_student | 69/69 |
| test_finance | 45/45 | test_tasks | 59/59 |
| test_food | 45/45 | test_travel | 51/51 |
| test_govt | 25/25 | test_voice | 18/18 |
| test_health | 58/58 | **Total** | **1,134/1,134** |
| test_home | 62/62 | | |
| test_learn | 47/47 | | |

(Worker-reported totals match the re-run exactly; no suite was re-run
with a different count.)

## v1 regression + migration (coordinator, fresh copy)

- v1 flows re-checked on the v2 code: register 201 → login 200 → post 201
  → feed shows it → AI "999" lookup correct → feed 200.
- Migration: a DB created with v1-style data (user + post + reminder +
  expense) was restarted under the v2 server — all v1 rows survived and
  `GET /api/v2` listed 23 modules. v2 only adds tables (`CREATE TABLE IF
  NOT EXISTS`); it never alters or drops v1 tables.

## Integration bugs found and fixed by the coordinator

1. **Multipart uploads were blocked for v2 handlers** — the loader parsed
   every POST body as JSON, so multipart raised 400 before any handler
   ran. Fixed: the loader skips JSON parsing for `multipart/form-data`,
   and `parse_multipart` was added to `modules/_common.py` (contract
   updated). Verified live with a throwaway module (fields + file +
   magic bytes intact), then removed.
2. **v2 JS files 404'd in the browser** — `app.js` loaded `v2/<slug>.js`
   but the server only serves `/static/*`. Fixed: path is now
   `static/v2/<slug>.js`. Verified live: `/static/v2/content.js` → 200.
3. **AI intent collision: "wish" vs "wishlist"** — family's `card_draft`
   triggered on the substring "wish", swallowing "add to wishlist".
   Fixed: trigger is now "birthday wish" / "wish happy birthday" /
   "anniversary wish" / "greeting card"; the birthday-lookup guard was
   narrowed the same way.

## Fresh-install check (v2 ZIP — see below)

- ZIP unzipped to a clean folder → `python3 server.py` → home 200 →
  register 201 → login 200 → one working feature exercised per category
  (23 modules + v1 core) — all returned 200/201. Details in the
  coordinator's final report; the per-module suites above cover the same
  flows at depth.

## Known limits (honest, carried from v1 + new)

1. **269 of 630 features implemented** — the rest is Phase 3
   (see FEATURE-COVERAGE.md). Nothing unbuilt is presented as working.
2. **The 7B model is not trained** — GPU step, documented only.
3. **No background daemon** — automation rules and scheduled posts run
   only when the user taps Run / Post or approves an AI preview.
4. **Login history starts at v2 activation** (v1 login has no hook).
5. **Data collection re-run (v2):** see `data/README.md` for the latest
   collector results; Gutenberg failed from this machine in v1 (503 /
   timeout) and was retried in v2 — result recorded there.
6. **Video serving has no byte-range seeking yet; login rate limiting is
   in-memory; Wikipedia text has small template holes from stdlib regex
   stripping.**

### Fresh-install check result (v2 ZIP, 2026-12-01)
**31/31 PASS.** Unzipped to a clean folder → `python3 server.py` → home
200 → register 201 → login 200 → v1 post 201 → v1 AI "999" lookup
correct → manifest lists 23 modules → one real create per v2 module
(mail 201, calendar 201, tasks 201, finance 201, health 201, food 201,
mind 201, travel 201, shopping 201, home 201, docs 201, learn 201,
student 201, content 201, family 201, media 201, safety PIN 201,
govt 201, automation 201, voice settings GET 200, career 201, people
201, disaster 201) → `/static/v2/mail.js` 200 → mail list OK.
Two first-run payload mistakes (content `scheduled_for` needed
"YYYY-MM-DD HH:MM", not ISO-T; disaster contact phone "999" is rejected
by the phone validator — use a mobile number) were fixed in the test
script, not in the app; the modules behaved as documented.

### Data collection re-run (v2, 2026-12-01)
English collector `--limit 50 --append`: +83 chunks (69 docs kept,
~133,765 est. tokens). Bengali collector `--limit 50 --append`: +45
chunks (78 docs kept, ~62,328 est. tokens). Sample files now
EN 162 lines / 1.2 MB, BN 86 lines / 1.5 MB. Gutenberg: 0 books again
(gutenberg.org HTTP 503 from this machine, same as v1). The two
backgrounded v2 collector runs launched earlier in the session died
silently with empty logs (no output, no files written); the foreground
re-runs above are the recorded result.

### v1 regression re-run on v2 code (2026-12-01)
The v1 coordinator suite (`/tmp/integration_test.py`, 66 checks: auth,
posts, friends, groups, messages, reminders/expenses, AI intents,
preview/approve, dashboard/audit/export, language switch, logout)
re-run against a fresh copy of the v2 code: **66/66 PASS, 0 failed**.
No v1 feature broke in v2.

---

## v3 — FINAL verification (coordinator, 2026-12-01)

**Method:** the coordinator re-ran every suite itself against the v3 code,
plus a live migration test and a fresh-install check from the FINAL ZIP.
No worker-reported number was taken on trust.

### Module suites: 24/24 suites PASS — 2,983/2,983 checks

| Suite | Checks | Suite | Checks |
|---|---|---|---|
| admission | 110/110 | learn | 130/130 |
| automation | 104/104 | mail | 122/122 |
| calendar | 92/92 | media | 218/218 |
| career | 113/113 | mind | 115/115 |
| content | 150/150 | people | 107/107 |
| disaster | 44/44 | safety | 91/91 |
| docs | 101/101 | shopping | 176/176 |
| family | 111/111 | student | 324/324 |
| finance | 106/106 | tasks | 103/103 |
| food | 103/103 | travel | 162/162 |
| govt | 63/63 | voice | 88/88 |
| health | 102/102 | **TOTAL** | **2,983/2,983** |

Each suite copies `app/` to a fresh dir, starts a live server, registers two
users, exercises every route + 401/403/404/400 negatives, and prints PASS n/n.
Logs kept in the coordinator's run notes (`/tmp/v3tests/`).

### v1 regression: 67/67 PASS

The v1 suite (`/tmp/integration_test.py`, 66 checks) is now saved in the repo
as `app/tests/test_v1_regression.py` with one change: the "blank number not
invented" check used to ask for Dhaka Medical College Hospital's number —
which was blank in v1/v2 but is **verified in v3** (0255165001, from
dmch.gov.bd), so the check now asserts the verified number is returned, and
a new check asks for National University (still blank) and asserts the
engine refuses to invent it. Run against a fresh copy of the v3 code:
**67/67 PASS, 0 failed** (one stale-expectation fix, no app change needed).

### v3 integration suite: 26/26 PASS (`app/tests/test_v3_integration.py`)

- `/api/v2` lists 24 modules; manifest covers 630 features.
- **Scheduler (live thread):** job created via `POST /api/scheduler/jobs`
  (student assignment deadline, run_at +40s) fired while the server ran
  and created the reminder; bad `run_at` → 400; delete works; missing → 404.
- **Small model:** Banglish "ami 500 taka khoroch korlam boi kinte" →
  `expense_add` + preview; "kal sokal 9 tay amake mone koriye dio class er
  jonno" → `reminder_create` + preview; "amar ajker kaj gulo dekhao" →
  `reminder_list`.
- **Video Range:** upload 201 → full GET 200 + `Accept-Ranges: bytes` →
  `Range: bytes=0-99` → **206** + `Content-Range: bytes 0-99/<total>`,
  100 bytes; open-ended range → 206.
- **Login security:** 5 wrong logins → 401, 6th → 429; **429 persists
  across a server restart** (SQLite-backed); correct password is also 429
  inside the 15-min window (documented); second user unaffected; login
  history shows the successful login and survives restart.
- **Wikipedia cleaning (live):** "ঢাকা সম্পর্কে বলো" and "Tell me about
  Bangladesh" return clean summaries with **no** `{{...}}`, `[[...]]`,
  `Coordinates:` or `Template:` residue. (One probe hit a transient fetch
  failure and got the honest "can't reach the internet" reply instead of a
  guess — by design.)

### Migration v2 → v3: PASS (real v2 database)

Extracted `Personal-Life-AI-Agent-v2.zip`, ran the v2 server, created a user
(mig@test.local) + post + reminder + expense + v2 task. Stopped v2, copied
that `data/app.db` under the v3 code, started v3: login 200, feed/reminders/
expenses/tasks all show the v2 rows unchanged, `/api/v2` lists 24 modules,
tables grew 147 → 548 (all new v3 tables created automatically, no data loss).

### Fresh-install check from the FINAL ZIP: 42/42 PASS

`hidden_files/fresh_install_v3.py` — unzipped
`Personal-Life-AI-Agent-FINAL.zip` (2,196,232 bytes) to a clean folder →
server starts → home 200 → register 201 → login 200 → v1 post 201 → AI
"999" correct → manifest 24 modules / 630 features → one real create per
module (24/24, incl. admission) → static `mail.js` 200 → scheduler job
created + fired live + reminder created → small-model Banglish expense →
video upload 201 → Range 206 → login history. **42/42 PASS.**
One first-run script mistake (mail is internal-only, so the recipient
friend@test.com had to be registered first) was fixed in the test script,
not in the app.

### Small model (v3) — training report

`training/train_small_model.py` + `training/SMALL_MODEL_REPORT.md`. TF-IDF +
Naive Bayes, pure stdlib, 715 examples (BN 240 / EN 237 / Banglish 238, 16
labels). Held-out accuracy **0.9371 (134/143)** — optimistic (test shares
templates with training); **10/14 (71%)** on genuinely new phrasings.
Weakest pair reminder_list ↔ expense_list; confidence saturates near 0/1,
so the engine keeps rules first and the model only as a fallback at
confidence ≥ 0.75. Wired into `ai_engine.py`; creates stay preview-gated.
**It is NOT the 7B model.**

### Data (v3)

Samples: BN 152 chunks / 106 docs / 220,074 est. tokens; EN 235 chunks /
120 docs / 369,553 est. tokens; combined **387 chunks / 226 docs /
~590k tokens / ~4.5 MB** (`data/README.md`). Places: **129/192 with
Nominatim-verified coordinates** (63 blank — Nominatim returns nothing
under checked queries; none invented; 8 wrong pins from the first bare-name
run were caught and fixed by district-checked re-queries). Service numbers:
**37/43 filled, 36 verified from official sources** (6 blank by design —
see README.md). Gutenberg: **0 books** (503, third version in a row).

## Failed items — fixed / not fixable and why (v3)

Shuvro asked whether the items that showed a red cross are being fixed.
This is the complete list, with the verdict for each.

1. **Project Gutenberg collection — HTTP 503/timeout: NOT FIXABLE from this
   machine.** gutenberg.org returns 503 here in v1, v2 and v3; the Gutendex
   catalogue query returned 301; direct downloads of *Pride and Prejudice*
   and *Frankenstein* failed with 503. **Workaround:** the sample datasets
   were grown from Wikipedia + Wikisource instead (BN 86 → 152 chunks, EN
   162 → 235 chunks, ~590k tokens). Nothing was invented to fill the gap.
   A machine where gutenberg.org is reachable could re-run the collectors.
2. **7B LoRA training — NOT POSSIBLE on this machine.** The VM has 4 CPUs
   and no GPU; Qwen2.5-7B LoRA needs ~24 GB VRAM. **Workaround:** a
   genuinely trained small model (TF-IDF + Naive Bayes, 715 examples,
   0.9371 held-out) is trained, shipped, and wired into the AI engine as
   a fallback — it is not the 7B model and is never claimed to be. The LoRA
   script + GPU doc stay in `training/` for a GPU machine.
3. **29 blank institution phone numbers: FIXED as far as verifiable
   (23 filled, 6 remain blank by design).** 23 numbers were verified one by
   one from official sources (hospital/university/govt/utility sites, each
   with its source URL in the file). Re-verification also corrected one
   old error: **Robi 123 → 121** (Robi's own support page). The 6 that stay
   blank: National University (16429 is widely reported but NOT found on
   nu.ac.bd) and thana / fire-station / DC office / UNO office / Union
   Parishad (no single national number exists — the app directs users to
   999/333). Banglalink 121 is kept but flagged "to-verify" (not visible on
   the fetched homepage). Pre-launch call-check of all numbers is still
   advised, especially 16263.
4. **v2 known limits — ALL FOUR FIXED in v3:**
   - Video byte-range seeking: **fixed** — `Range` header support in
     `server.py` (206 Partial Content + `Content-Range`); verified live by
     the v3 integration suite and the fresh-install check.
   - In-memory login rate limiting: **fixed** — persistent SQLite-backed
     `login_attempts` table; verified: 429 persists across a server restart.
   - Wikipedia template holes: **fixed** — `_clean_extract()` in
     `ai_engine.py` strips `{{...}}`, `[[link|text]]`, `Coordinates:` lines;
     verified live on Dhaka/Bangladesh replies (zero residue).
   - Login history from v2 activation onward: **fixed** — `login_history`
     table + `GET /api/auth/login-history`; verified live, survives restart.
5. **Module test failures workers hit: ALL FIXED, none were app bugs.**
   - 12 of 24 suites "failed" when first run all at once in parallel:
     **load artefact, not app failures** — 24 servers starting at once on
     1.5 shared CPUs exceeded the tests' 10-second start wait ("server did
     not start" / connection refused). Re-run sequentially: all pass.
   - Travel 161/162 ("nearby 200-or-503 got 0"): **flaky Overpass timing**
     — the handler's 15s Overpass timeout raced the test client's 15s
     timeout. **Fixed** by lowering the handler timeout to 10s (clean 503
     instead of a dropped connection); re-run **162/162**.
   - v1 regression 65/66 ("AI blank number not invented"): **stale test
     expectation, not an app bug** — DMCH's number is verified in v3, so the
     suite now checks the verified number is returned and checks the
     still-blank National University for the refusal. **67/67.**
   - Worker-time bugs found and fixed during the build: missing
     `clean_float`/`clean_date` imports (content, safety), undefined `_t`
     helper breaking the safety scam-check intent, invalid-time acceptance
     in mind's `_hhmm`, JSON-field defaults passed to SQLite as bare
     list/dict (student), lab-stats hook never running (student), AI subject
     parser mangling "on Biology" (student), one `mod_finance.py` overwrite
     restored byte-identical from the v2 ZIP. All verified by the re-run
     suites above.
6. **Exec timeouts / kills in earlier handoffs — NOT real failures.**
   - `output_drain_timeout`: the exec wrapper reports this when a shell
     exits while a background child (a `nohup` server) keeps the output
     open. The servers were **still running and healthy** (home 200 checked
     right after). No work was lost; the wrapper's complaint is about its
     own output drain, not the app.
   - `sigterm` on an exec session: **self-inflicted by the coordinator** —
     a `pkill -f "server.py"` pattern matched the coordinator's own shell
     command line and killed its own exec. No server or test was harmed;
     the work was re-run. Lesson recorded: never `pkill -f` with a pattern
     that appears in the command itself; kill by PID file / exact PID only.

## Known limits (honest, v3 FINAL)

1. **104 of 630 features are partial (`*`).** Local half works; a named
   sub-part needs a live service, official data, or a device/OS capability —
   see `FEATURE-COVERAGE.md` for the exact sub-part per ID. 0 wholly
   unimplemented.
2. **The 7B model is not trained** (no GPU on this machine). The shipped
   small model is a different, smaller thing — see above.
3. **Scheduled jobs only run while the server runs.** If the server is off,
   nothing fires; due jobs run on the next start.
4. **Gutenberg: 0 books** (503 from this machine, three versions running).
5. **63 places have no coordinates; 6 service numbers blank** — by design,
   never invented (see README.md).
6. **Banglish place names may not match** ("dhaka university kothay" →
   honest "not found"); proper Bengali/English names match.
7. **The small model is a fallback, not a brain** (~71% on genuinely new
   phrasings; rules stay first; creates stay preview-gated).

---

## v3.1 — error-fix sweep (coordinator verification, 2026-12-01)

**Scope:** everything found by the runtime audit, the data audit, the
user-reported unstyled-page bug (localhost:8080 photo) and the user-reported
wiki "false offline" bug, plus completing partial features to 597 full /
33 partial and wiring the new endpoints into the UI. The FINAL ZIP was
rebuilt from the live source after this sweep; the pre-sweep ZIP is stale
and must not be used.

**Method:** the coordinator (this run) re-ran the full battery itself,
sequentially (parallel runs are a known load artefact on this 1.5-CPU VM),
plus a scheduler stress test, a fresh-install check from the rebuilt ZIP,
and a new personal smoke script (`hidden_files/personal_smoke_test.sh`)
run against a fresh unzip of the rebuilt ZIP. No worker-reported number was
taken on trust.

### Errors found this sweep, root cause, and fix

**A. Runtime audit — 12 findings, all fixed (verified by
`app/tests/test_runtime_fixes.py`, 230/230)**

1. **Bare `/api/v2/<slug>` 404 for 21/24 modules** (BLOCKS). Root cause:
   `modules/__init__.py:97` `dispatch()` returned None for bare routes; only
   mail/calendar/tasks had one. Fix: generic list/create/get/update/delete
   dispatch per module (primary-resource aliasing + DB-level generic-item
   fallback, ownership enforced). Verified live for all 24 slugs.
2. **Register did not log the user in** (BLOCKS). Root cause: `server.py:576`
   `_register()` never called `_set_session_cookie`; the frontend assumed a
   session and bounced to login with "session expired". Fix: `_register()`
   creates the session + CSRF like `_login()` and returns `csrf_token`.
3. **CSRF tokens not session-bound** (SECURITY). Root cause: `GET /api/csrf`
   minted a valid token unauthenticated (`CSRF_STORE`, `server.py:40,417-421`)
   and `_require_csrf` accepted any unexpired token. Fix: CSRF is bound to
   the session; `CSRF_STORE` deleted; unauthenticated `GET /api/csrf` → 401
   and mints nothing. Frontend re-fetches CSRF after login and clears it on
   401/logout.
4. **AI calc failed on natural-language questions** (BLOCKS). Root cause:
   `ai_engine.py:167` `extract_calc_expr` regex matched the first run of
   arithmetic characters (a lone space), so "What is 12 * 8 + 5?" fell to
   wiki with a false "no internet". Fix: pick the longest/most plausible
   arithmetic expression, with gating (explicit framing or whole-message
   expression). A first version hijacked dates/fractions ("2026-12-24 to
   2026-12-26" → 1990) and crashed govt/student/career suites — fixed with
   date-form rejection, time-fragment/glued-hyphen skipping, and gating;
   anti-hijack regression tests added.
5. **AI weather failed on natural-language English** (BLOCKS). Root cause:
   `_strip_triggers` left "What is the" in the Nominatim query
   (`ai_engine.py:619-624, 971-979`). Fix: `_strip_question_words()` strips
   question words (EN + BN) in the weather/place/small-model branches;
   "What is the weather in Dhaka?" now queries "Dhaka".
6. **Wikipedia "not found" misreported as "no internet"** (COSMETIC). Root
   cause: `_http_json` raises HTTPError on 404 and `handle_wiki` treated any
   exception as offline. Fix: 404 is distinguished from connection errors
   (see B below — same mechanism, fixed there).
7. **AI expense title garbled** (COSMETIC). Root cause: `parse_expense`
   (`ai_engine.py:564`) stripped spent/taka/numbers but not filler words, so
   "I spent 500 taka on books" → "I on books". Fix: stop-word list extended
   (I/on/at/for/আমি/আমার/…); now → "books".
8. **AI reminder title kept time words; hour-only times unparsed**
   (COSMETIC). Root cause: no hour-only am/pm parsing and no time-word
   stripping. Fix: title-strip regex via `_TIME_PATTERNS` + hour-only am/pm
   and BN forms (সকাল ৯টায়, বিকেল ৫টা +12). "call mom at 6pm" → ("call mom",
   today 18:00 Dhaka).
9. **Wiki extract residue** (COSMETIC). Root cause: `_clean_extract`
   left a stray ")" (Einstein reply started with it). Fix: bracket-balance
   pass in `_clean_extract`; verified live.
10. **Reminder `due_at` rejected seconds** (MINOR). Root cause: scheduler
    required `YYYY-MM-DD HH:MM:SS` exactly. Fix: `YYYY-MM-DD`, `HH:MM` and
    `HH:MM:SS` all accepted in reminder + scheduler APIs.
11. **Scheduler accepted any `kind` string at create** (MINOR). Root cause:
    no validation; the job 201'd and failed later. Fix: kind validated
    against `modules.scheduled_kinds()` (71 kinds); unknown → 400.
12. **Out-of-range video Range returned 200, no HEAD support** (MINOR).
    Root cause: no 416 path; `do_HEAD` was 501. Fix: start ≥ size or
    start > end → 416 with `Content-Range: bytes */size`; suffix ranges
    honoured; `do_HEAD` added.

**B. User bug #1 — plain unstyled page (photo of localhost:8080). ROOT CAUSE
CONFIRMED, fixed.**

Root cause: `static/index.html` referenced `styles.css`/`app.js` with
RELATIVE paths, but `server.py` `do_GET` only served `/`, `/static/*`,
`/uploads/*` — everything else 404'd as JSON. CSS and JS both 404'd, so the
page rendered as unstyled serif text. Port 8080 was NOT the cause (README
documents `PORT=8080`); wrong CWD was NOT the cause (`STATIC_DIR` is already
`__file__`-relative). Why it was missed: every smoke test checked home 200
(HTML) + API endpoints, never fetched `/styles.css` or `/app.js`.
Fix (v3.1): (1) `index.html` → absolute `/static/styles.css` +
`/static/app.js`; (2) `server.py` root-level static fallback for
`.css`/`.js`/`.png` etc. (defence in depth) + HEAD support; (3) startup
self-check printing the exact URL + a WARNING if static files are missing;
(4) inline in-page error banner (BN+EN) + 2 s guard script checking
`getComputedStyle` + `window.__APP_LOADED__`, telling the user to run
`python3 server.py`, not Live Server; (5) README troubleshooting section.
Verified from a fresh unzip: port 8000, `PORT=8080`, different CWD — `/`,
`/static/styles.css`, `/styles.css`, `/static/app.js`, `/app.js`,
`/static/v2/tasks.js` all 200; `/static/missing.css` 404; HEAD 200s;
register → login → dashboard → feed OK. **Not yet verified in a real
browser** (no live browser available to subagents) — the banner logic is
verified by code inspection + curl only; a real browser load of the rebuilt
ZIP is the last confirmation, and the parent's personal test must include it.

**C. User bug #2 — wiki biography returned false "offline" (Shuvro's exact
question "বঙ্গবন্ধু শেখ মুজিবুর রহমানের জীবনী দাও"). ROOT CAUSE CONFIRMED,
fixed.**

Root cause (parent-verified): `handle_wiki()` passed the FULL message as the
rest_v1 title; the genitive form "…রহমানের" 404'd; urllib raised HTTPError;
the except branch set `last_err` and broke, returning the offline reply.
The not-found check never ran; the topic was never cleaned and there was no
search fallback. Fix (v3.1): (1) `_clean_wiki_topic` strips request words
(BN: জীবনী, দাও, বলো, সম্পর্কে, জানাও, দিন; EN: biography, tell me about,
who is, what is) + genitive suffix strip (রহমানের → রহমান); (2) HTTP 404 is
not-found and continues to the next language, never offline; (3) Wikipedia
opensearch fallback (action API) to find the correct title, then rest_v1
summary AND action-API extracts as a second fallback — opensearch prefers an
exact-match title over the blind first result (Mujib opensearch ranks the
museum first, the person third); (4) the offline reply is returned ONLY on
genuine network error (URLError/timeout/ConnectionError) or Wikipedia 5xx.
Verified live, no mocking for headline cases (`test_wiki_fix.py`, 20/20):
Shuvro's exact question → "শেখ মুজিবুর রহমান, সংক্ষিপ্তাকারে শেখ মুজিব বা
বঙ্গবন্ধু, ছিলেন বাংলাদেশের প্রথম রাষ্ট্রপতি…"; "ঢাকা সম্পর্কে বলো" → Dhaka
summary; "who is Sheikh Mujibur Rahman" → EN summary; "asdfqwerzxc" →
not-found reply, NOT offline. Mocked 404 → not-found; mocked URLError →
offline. v1 regression re-run 67/67. This fix also closes runtime finding
#6 and #9 above.

**D. Data audit — 3 wrong pins FIXED, numbers all verified.**

- Dhaka Medical College id76: (23.7010094, 90.4350914) — wrong diploma
  college in Dholairpar → (23.7247158, 90.3994764), Nominatim top result.
- Bandarban id5: district centroid (21.787476, 92.4124752), 49.6 km off →
  (22.1972889, 92.2217498), Bandarban town.
- Mainamati id26: highway pin (23.4948399, 91.1066147), 8.3 km off →
  (23.4261, 91.1378), Wikipedia coordinates, matches Shalban Vihara.
- 118/129 filled pins matched within 2 km; 11 flagged, 8 were query
  artefacts and re-verified correct. Borderline kept: Hatirjheel (lake,
  0.85 km), Mongla Port (port residential area). 63 blank places stay blank.
- Numbers: all 8 short codes verified correct, 0 changed: 999, 333, 16263,
  109, 1098, 106, 16445, 121 (all operators). Robi 121 CONFIRMED correct
  (123 was old). All 37 filled numbers spot-verified with sources; 28/37
  source URLs HTTP 200.
- Source-hygiene fixes: Shastho Batayon malformed URL →
  https://www.dghs.gov.bd/; Banglalink source →
  https://www.banglalink.net/ (121 verified via directories, NOT yet on the
  official homepage — confirm by calling before launch); 5 blank entries'
  source fields trimmed to plain URLs; Fire Service note flags the 102 vs
  16163 conflict (blank, verify by calling).
- Watch items: 16263 funding-shortfall reports (re-check at launch; fallback
  999); National University 16429 NOT on nu.ac.bd — correctly blank;
  Teletalk site unreachable (number corroborated by directories); DMCH site
  HTTP 500 now (number from crawled official page + directories).
- Counts unchanged: 192 places (129 with coordinates), 43 numbers (37
  filled, 6 blank). Both JSON copies kept identical.

**E. Partial completion — 526 full / 104 partial → 597 full / 33 partial,
0 unimplemented.**

71 DONE / 33 PARTIAL in `hidden_files/partial_completion_tracker.md`;
`FEATURE-COVERAGE.md` rewritten and script-verified (22 rows, 630 unique
IDs, exactly 33 `*` marks). The final 18 completed+tested: 419 LinkedIn
branding studio, 457 (verified existing), 466/482 sync centre, 467
offline-tools page, 481 home-routine plans, 497 bill reminders
(self-perpetuating once-job; scheduler has no monthly repeat), 502 routine
change from a named-group message (+ calendar event; fixed
room-number-as-time + "on Saturday" parser bugs), 511 answer-script coach,
514 English writing coach, 515 Bangla essay outline, 523 study-group
coordinator, 534 (verified), 576 roommate board, 582 metro fare from the
verified DTCA MRT-6 chart (`metro_fares.json`, 17×17, 289 pairs), 583
discount wallet, 587 peer board, 593 class-notes sharing. Earlier 53 also
green. Remaining 33 partials by blocker: STT (7: 11, 50, 68, 147, 261, 293,
459 — browser SpeechRecognition sends audio to Google, violates the no-API
rule; pasted transcripts work), OCR (95, 518), live inventory (152, 153,
157), parcel tracking (189), camera feed (207, 330; 208 needs a smart lock),
live discovery with no corpus (236, 401, 423, 520, 521), 255
pronunciation, 329 live phone location, 346 spam/call blocking, 373 live
concerts, 380 land records, 452 wake word, 461 full MT (phrasebook only),
463 call screening, OAuth/external (477, 478, 480, 500).
Small model v2: 715 → 750 examples (+35 real wiki examples); held-out
0.9400 (141/150); new-phrasing 48-set 37/48 (77.1%), 14-set 11/14 (78.6%),
combined 48/62 (77.4%). Alpha kept 0.5; threshold kept 0.75 (remaining 7
wrongs all ≥ 0.9999 confidence — no threshold fixes them).
New data: `wordlist_en.json` (24,973), `wordlist_bn.json` (30,086),
`courses.json` (24), `lectures.json` (18), `events.json` (12),
`metro_fares.json` (289 pairs). Shared helpers in `modules/_common.py`.

**F. Frontend wiring of the new endpoints (was backend + tests only).**

Wired into the UI: `app.js` + 19 `static/v2/*.js` files — automation (sync
centre 466/482, home routines 481, bill reminders 497, SMS parse), student
(502, 511, 514, 515, 523, 576, 582 metro fare, 583, 587, 593), voice
(offline-tools 467), mind, mail (WhatsApp/DM import), calendar (family
links), tasks (delegation), finance (trip plan, SMS parse, currency),
health, food, travel (leave-by, price-watch, offline-pack), shopping, home
(bill drafts, lights/pump), docs (signatures), learn (courses/lectures),
content (cross-post drafts, trending, blog), family (school replies), media
(privacy self-search, sports OpenLigaDB, audiobooks, events), govt (visa
kit — no fee/date shown, user-entered only), career (LinkedIn studio 419).
No backend touched. COUNT CORRECTION: `app.js` still showed 526/104 when
checked (an earlier session's fix did not persist in the file) — fixed to
597 full / 33 partial in the features UI, the features badge and the All
Apps coverage badge. Real UI bugs found by live testing and FIXED: voice.js
queue-add free-text → select (backend only accepts reminder/note);
automation.js routine trigger options morning/arriving → arrive/bedtime/
leaving, device free input → select from registered devices; family.js
reply-kind options → thanks/leave_request/absence/meeting_request/
fees_query; home.js bill-draft delete button called a nonexistent DELETE →
noDelete option added. Verification: `node --check` all 21 files pass;
curl `/` + styles.css + app.js + all 20 changed JS → 200; endpoint exercise
80 PASS / 0 FAIL incl. two-user flows. 33 partials labelled honestly in UI.
`README.md` counts were ALSO still stale (526/104 in 4 places) — fixed in
this sweep to 597/33.

**G. Scheduler hardening (part of the runtime fix).**

`_RUN_LOCK` (non-blocking), per-job claim pending → running, stale re-queue
> 600 s, daily/weekly reset to pending after claiming. The fresh-install
run-1 silent server death (v3 audit: server died with zero tracebacks in
the scheduler-fire window) could NOT be reproduced under load — see the
stress test below.

### v3.1 full battery (coordinator re-run, sequential, 2026-12-01)

| Suite | Checks | Suite | Checks |
|---|---|---|---|
| admission | 110/110 | learn | 138/138 |
| automation | 124/124 | mail | 140/140 |
| calendar | 116/116 | media | 258/258 |
| career | 117/117 | mind | 146/146 |
| content | 166/166 | people | 107/107 |
| disaster | 44/44 | safety | 91/91 |
| docs | 109/109 | shopping | 201/201 |
| family | 117/117 | student | 358/358 |
| finance | 131/131 | tasks | 112/112 |
| food | 124/124 | travel | 176/176 |
| govt | 71/71 | voice | 89/89 |
| health | 120/120 | **24 modules** | **3,329/3,329** |
| home | 164/164 | v1 regression | 67/67 |
| | | v3 integration | 26/26 |
| | | wiki fix | 20/20 |
| | | runtime fixes | 230/230 |
| | | **GRAND TOTAL** | **3,672/3,672** |

One harness incident, NOT an app failure: the first v1-regression run
reported 60/67 because the coordinator's own runner (a) copied the live
`data/app.db` into the test copy (wrong path — the DB lives at
`data/app.db`, not `app.db`) and (b) left the battery-run server holding
port 8123, so the re-run's server failed to bind and the suite hit the old
stale-DB server again (register 409 "email already registered", "already
friends", expense totals 1350/1700 instead of 500/850 — exactly the stale
DB's rows). Re-run against a truly fresh copy with the port free:
**67/67 PASS**. Lesson: kill servers by exact PID (the `nohup … &` pid file
holds the subshell PID, not the server's), and always delete `data/app.db`.
No suite was flaky on re-run; no suite needed a second run except v1 (for
the harness reason above). Only warnings: `datetime.utcnow()`
DeprecationWarnings in test files and app code (e.g. `scheduler.py:_now_str`)
— cosmetic cleanup candidate.

### Scheduler stress test (coordinator re-run, 2-minute short run)

`app/tests/stress_scheduler.py 2` — 24 due jobs (mixed kinds) + 3 hammer
threads: server stayed alive; home 200: 664 ok / 0 fail; API 885 ok /
0 fail; 24/24 jobs done, 0 failed/stuck, exactly 24 `scheduler_run` rows,
19 reminders, 0 duplicate titles, no Traceback. **FAILURES: 0.** (The
fixer's full 4-minute run gave the same result: 1,327 home ok, 1,768 API
ok, 24/24 jobs.) The v3 silent-death race is NOT reproducible under load.

### Fresh-install check from the REBUILT FINAL ZIP: 42/42 PASS

`hidden_files/fresh_install_v3.py` against the rebuilt ZIP (2,633,847
bytes): server starts → home 200 → register 201 → login 200 → v1 post 201
→ AI "999" correct → manifest 24 modules / 630 features → one real create
per module (24/24, incl. admission) → static `mail.js` 200 → scheduler job
created + fired live + reminder created → small-model Banglish expense →
video upload 201 → Range 206 → login history. **42/42 PASS.**
Harness incident, NOT an app failure: the first run of this script against
the rebuilt ZIP scored 11/41 — every POST 403 "missing CSRF token" — because
the script still fetched CSRF once BEFORE login, which worked before v3.1
fix #3 (unauthenticated minting) and is 401 by design now. The script was
updated to the same post-login CSRF pattern the runtime fixer applied to
the module suites (`test_v3_integration.py` `Client.login`); no app code
changed and no expectation was lowered. Re-run: **42/42 PASS.** Re-run
again on the final rebuilt ZIP (docs-only change after the first rebuild):
**42/42 PASS**.

### Personal handover pack (parent's own testing)

- `hidden_files/personal_test_checklist.md` — checklist organised by (i)
  first-run smoke, (ii) every module (24 + v1 core) with 2–4 concrete
  prompts/actions each, (iii) every AI intent with an exact Bengali AND
  English example prompt, (iv) security checks, (v) the 33 remaining
  partials with the expected (labelled-partial) behaviour.
- `hidden_files/personal_smoke_test.sh` — single bash script
  (`bash personal_smoke_test.sh /path/to/unzipped/app`, curl + python3
  only): starts the server, registers/logs in, exercises one real action
  per module (create → list → delete where supported) and one prompt per AI
  intent, prints PASS/FAIL/SKIP per step and a final tally, then stops the
  server. Run against the rebuilt ZIP's fresh unzip (run 4, after fixing
  the script's own bugs — see below): **116 PASS / 1 FAIL / 1 SKIP out of
  118 steps.** Re-run on the final rebuilt ZIP (run 5, docs-only change):
  identical **116/1/1**. The 1 SKIP is by design (safety PIN has no
  delete). The 1 FAIL is the open wiki blocker (next section) — everything
  else passes, including register → login, all 24 module create/list/delete
  cycles, scheduler job firing, video Range 206 + 416, export, and all
  security spot-checks. The script also guards against the stale-server
  contamination that invalidated its run 3 (pre-flight refusal if the port
  already answers; `exec` so cleanup kills the real server PID).
  Script-harness bugs found and fixed during verification (NOT app bugs):
  `jget` returned `{}` for a missing key and ids were read from the wrong
  nesting (`post.id`/`item.id`, not top-level `id`), which sent literal
  `{}` as an id (the server drops the connection with no response on a
  `{}` path segment — see the minor wart below); `/api/me` should be
  `/api/auth/me`; prayer route is `/api/v2/calendar/prayer`, not
  `prayer-times`; translation intent is `translate`, and its expected
  output is the word-level draft ("আমি will যাও to Dhaka কাল"), not a
  fluent translation.

### Known limits (honest, v3.1 FINAL — supersedes the v3 list above)

1. **33 of 630 features are partial (`*`).** Local half works; a named
   sub-part needs a live service, official data, or a device/OS capability —
   see `FEATURE-COVERAGE.md` for the exact sub-part per ID. 0 wholly
   unimplemented. (Was 104 in v3.)
2. **The 7B model is not trained** (no GPU on this machine). The shipped
   small model is v2 now: TF-IDF + Naive Bayes, 750 examples, held-out
   0.9400, ~77% on genuinely new phrasings; rules stay first, creates stay
   preview-gated.
3. **Scheduled jobs only run while the server runs.** If the server is off,
   nothing fires; due jobs run on the next start.
4. **Gutenberg: 0 books** (503 from this machine, fourth version running).
5. **63 places have no coordinates; 6 service numbers blank** — by design,
   never invented (see README.md).
6. **Banglish place names may not match** ("dhaka university kothay" →
   honest "not found"); proper Bengali/English names match.
7. **Live weather is rate-limit flaky from this machine** — Open-Meteo
   429s this egress IP; the handler reports it honestly as offline and the
   mocked test is the deterministic proof. The live smoke script retries
   5× at 15 s and records a SKIP (not a FAIL) if still rate-limited.
8. **The in-page load-error banner was NOT exercised in a real browser**
   (no live browser available to subagents). The parent's personal test
   must load the rebuilt ZIP in a real browser and confirm the styled page
   (and, if possible, the banner by temporarily breaking a static path).
9. **Scheduler-triggered silent death (v3 fresh-install run 1) is unexplained
   but not reproduced** — zero tracebacks, external SIGKILL/OOM suspected;
   stress-tested twice (2-min and 4-min runs, 24 jobs + hammer threads,
   0 failures). It cannot be excluded 100%.

### ⛔ OPEN BLOCKER — wiki "false offline" still reproduces for English-profile users (found by this verification, NOT fixed)

**Status: BLOCKS a green verdict on the v3.1 ZIP. Do not claim this ZIP is
fully green until a fixer pass lands and this check passes.**

- **Symptom (reproduced 6+ times, in-process and via the live server):**
  with an account whose language is **English**, Shuvro's exact question
  "বঙ্গবন্ধু শেখ মুজিবুর রহমানের জীবনী দাও" returns intent `wiki` with the
  reply "Sorry, I can't reach the internet right now…" — the exact false
  offline reply user bug #2 was supposed to fix. With a Bengali-profile
  account the same question returns the correct biography. The personal
  smoke script records it as its single FAIL (116 PASS / 1 FAIL / 1 SKIP).
- **Why the v3.1 wiki fix looked verified:** `test_wiki_fix.py` (20/20) and
  the fixer's live checks exercised the Bengali-first path (`lang='bn'` or
  direct `handle_wiki` calls with `'bn'`). Nothing tested the English-first
  path with a topic that misses on the first language.
- **Root cause (demonstrated step by step):** with `lang='en'`,
  `handle_wiki` tries `langs = ["en", "bn"]`. (1) EN REST summary for the
  Bengali title correctly returns `not_found` (0.83 s). (2) The EN
  opensearch fallback for the full cleaned topic 'বঙ্গবন্ধু শেখ মুজিবুর
  রহমান' **times out at the 6 s `_http_json` timeout — reproduced 6/6,
  on both en and bn opensearch**. (3) The timeout is classified `offline`,
  `network_down` is set, and `handle_wiki` **breaks out of the language
  loop before ever trying Bengali** — even though the BN REST call for the
  same topic succeeds in 0.58 s. The user gets the offline reply for a
  page that exists.
- **Why opensearch times out for this topic (partially understood):** the
  shorter query 'শেখ মুজিবুর রহমান' via opensearch is fast (0.3–0.8 s,
  6/6, same UA, same machine) and plain `curl` opensearch was fast once
  (0.63 s), so it is not a blanket Wikipedia outage — it is specific to
  the full 4-word Bengali topic (and/or intermittent action-API slowness
  / per-IP throttling on `w/api.php` from this machine). The fixer must
  decide the remedy; candidate fixes, in order of safety: (a) a timeout
  on ONE endpoint/language must NOT abort the whole lookup — continue to
  the next language / next fallback instead of `break` (this alone fixes
  the reported question, since BN REST succeeds); (b) retry opensearch
  once, and/or raise its timeout; (c) try BN REST before EN opensearch
  when the topic is Bengali script.
- **What is NOT broken:** BN-profile wiki (all headline cases), EN wiki
  for topics that exist on en.wikipedia ("who is Sheikh Mujibur Rahman",
  "ঢাকা সম্পর্কে বলো" — via REST), nonsense topics (correctly
  "not found", never "offline"), the 404-vs-offline classification in
  `_wiki_rest_summary`/`_wiki_extracts`, and the `_clean_extract` residue
  fix. `test_wiki_fix.py` still passes 20/20 — it just does not cover this
  path. **Required regression test for the fixer:** `handle_wiki` (and
  `/api/ai/chat`) with `lang='en'` for "বঙ্গবন্ধু শেখ মুজিবুর রহমানের
  জীবনী দাও" must return the biography, plus a mocked-opensearch-timeout
  case proving the lookup continues to the next language.

### ✅ BLOCKER RESOLVED (fixer pass, 2026-12-01 00:10) — re-verified by the coordinator
- `handle_wiki` rewritten: per-language/per-endpoint failures are only recorded; the loop always continues. Offline is returned only if Wikipedia never answered definitively anywhere and every attempt failed with a genuine network error/5xx. Two-phase lookup: exact-title REST in **every** language first, then opensearch → REST → extracts per language. Global budget 14 s (REST 5 s, opensearch 4 s + one 3 s retry, extracts 4 s).
- Verified live by the fixer AND independently by the coordinator from a fresh unzip of the rebuilt ZIP (PORT=8080, EN-profile account): Shuvro's exact question → 200, intent `wiki`, biography returned in ~1.2 s, no offline text. Mocked opensearch-timeout cases (EN only, and both languages) return the Bengali biography. `test_wiki_fix.py` now 24/24 (20 + 4 new); v1 67/67, v3 integration 26/26, runtime-fixes 230/230.
- The `{}`-path wart is also fixed: `_route()` rejects segments containing `{`/`}` up front → clean 400 JSON (`DELETE /api/v2/mail/{}` → 400; `PUT /api/posts/{}` → 400). (The original "dropped connection" was largely curl-side brace globbing.)
- Rebuilt FINAL ZIP (sha256 `2d688ee5…`, 118 files) re-verified by the coordinator: personal smoke script **117 PASS / 0 FAIL / 1 SKIP** (the 1 SKIP is by design — safety PIN has no delete); the previous 116/1/1 FAIL was this blocker, now cleared.

### PORT=8080 check (final ZIP, fresh unzip, launched from a different CWD)

`PORT=8080 python3 server.py` from `/tmp` against the final ZIP's fresh
unzip: home 200, `/static/styles.css` 200, `/static/app.js` 200, root-level
`/styles.css` fallback 200, HEAD `/` 200, register 201 (BN-profile user).
Note: the server took ~30 s to start listening on this run (and ~15 s on
an earlier run) — the VM had just rebooted (`uptime` 33 min, `/tmp` wiped)
and the process sat in disk wait before binding. The smoke script's 60 s
start wait covers this; no app change needed, but a slow first start on a
cold machine is worth knowing about.

### Minor wart found during verification (not a blocker, report for the fixer)

- **A literal `{}` path segment kills the connection with no response.**
  `DELETE /api/v2/mail/{}` (and `PUT /api/posts/{}`) return empty output —
  no status, no body, no traceback in the server log — while
  `/api/v2/mail/None` cleanly returns 400 and `/api/v2/mail/` returns 404.
  Likely a `.format()`/route-matching exception on the braces that escapes
  the handler. No real client sends `{}` as an id; it only bit the smoke
  script when its id extractor returned `{}` for a missing key. Worth a
  hardening fix (return 400), not a ship-blocker.

### Harness incidents during this verification (NOT app failures)

1. **v1 regression first run 60/67** — the coordinator's runner copied the
   live `data/app.db` into the test copy (wrong path — the DB lives at
   `data/app.db`) and left the battery-run server holding port 8123, so the
   re-run's server failed to bind and the suite hit the stale-DB server.
   Re-run with a truly fresh copy and a free port: **67/67 PASS**.
2. **Fresh-install first run 11/41** — the script fetched CSRF once BEFORE
   login (valid before v3.1 fix #3, 401 by design now). Updated to the
   post-login pattern: **42/42 PASS**.
3. **Smoke run 1: 86/118** — all script bugs (id extraction, wrong routes,
   wrong intent name, Range `-w` newline). Fixed in the script.
4. **Smoke run 3: invalid, discarded** — a run-2 server survived cleanup
   (the `$!`-is-a-subshell-PID trap) and held port 18444; the run-3 unzip
   deleted/recreated the directory under it, so its per-request DB opens
   hit a fresh table-less `app.db` and register 500'd. The script now
   refuses to start if the port already answers and kills the real server
   PID via `exec`. Run 4 (clean): **116/1/1**, the 1 FAIL being the wiki
   blocker above.
5. **`/tmp` was wiped mid-verification** (battery log, smoke run-1 log,
   debug unzips and debug servers lost). All workspace files survived.
   Verification artefacts were moved to `hidden_files/` afterwards.
6. **Slow server starts observed once** (a server sat in D-state ~15 s
   before listening, after the `/tmp` wipe — likely VM disk slowness).
   The smoke script's 60 s start wait covers it; no action needed.

## v3.1.1 — modal-backdrop fix (parent verification, 2026-12-01)

Found by the parent while taking real-browser screenshots of the FINAL ZIP:
`.modal-root` in `static/styles.css` set `display:grid`, which overrode the
`hidden` attribute on `<div id="modal-root" hidden>` — so the 55%-dark modal
backdrop covered the whole screen at all times, dimming every page and
intercepting clicks (this is why a UI login click did not navigate in the
screenshot run). Fix: one line — `.modal-root[hidden]{display:none}`.
Rebuilt FINAL + v3 ZIPs from the same source; re-ran the personal smoke
script against the rebuilt ZIP and re-took browser screenshots to confirm
the dimming is gone. No other file changed in v3.1.1.
