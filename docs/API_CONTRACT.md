# API Contract — Personal Life AI Agent v3 (FINAL)

Base: `http://localhost:8000`. All API responses are JSON: `{ok: true, ...}` or `{ok: false, error: "..."}` with HTTP status.
Auth: session cookie `session` (HttpOnly, SameSite=Lax, 24h). CSRF: `GET /api/csrf` returns `{csrf_token}`; every POST/PUT/DELETE (except login/register) must send header `X-CSRF-Token` with that value. Unauthenticated API calls return 401. All SQL parameterized. Passwords: pbkdf2_hmac sha256, 200k iterations, 16-byte salt, min 8 chars.

## Auth
- POST /api/auth/register {name, email, password, lang?} -> 201 {user:{id,name,email,lang}}
- POST /api/auth/login {email, password} -> 200 {user} ; wrong password -> 401 ; >5 failed attempts per email in 15 min -> 429 (**persistent, SQLite-backed since v3** — survives a server restart; even a correct password gets 429 inside the window)
- POST /api/auth/logout -> 200
- GET /api/auth/me -> 200 {user} or 401
- GET /api/auth/login-history -> 200 {logins: [{id, ip, user_agent, success, created_at}]} (v3; own logins only, latest 50)

## Profile / users
- GET /api/profile -> own profile {id,name,email,bio,photo_url,cover_url,lang,location_enabled,theme}
- PUT /api/profile {name?, bio?, lang?, location_enabled?, theme?}
- POST /api/profile/photo (multipart field `file`, image png/jpeg/gif/webp, <=5MB) -> {photo_url}
- POST /api/profile/cover (multipart field `file`, same limits) -> {cover_url}
- GET /api/users/search?q= -> [{id,name,photo_url}]
- GET /api/users/:id -> public profile {id,name,bio,photo_url,cover_url}

## Posts / feed
- GET /api/feed -> posts (own + friends', respecting audience: public/friends/only_me; only_me only for owner) [{id,user_id,author_name,author_photo,body,image_url,audience,group_id,likes,liked_by_me,comments_count,created_at}]
- POST /api/posts {body, audience?, group_id?} -> 201 post ; multipart variant with `file` image (<=5MB)
- PUT /api/posts/:id {body?, audience?} (owner only)
- DELETE /api/posts/:id (owner only)
- POST /api/posts/:id/like -> {likes} ; DELETE /api/posts/:id/like (legacy compatibility layer over the 'like' reaction — POST sets your reaction to like, DELETE removes a like reaction only)
- POST /api/reactions {item_type: post|video|photo, item_id, reaction: like|love|care|haha|salam|dhonnobad} -> {reactions:{counts:{like,love,care,haha,salam,dhonnobad}, total, my_reaction}} ; tapping your current reaction again removes it (toggle); tapping another switches it. GET /api/reactions?item_type=&item_id= -> {reactions:{...}} ; DELETE /api/reactions?item_type=&item_id= removes yours. Invisible/missing item -> 404 (never leaks a private item's existence); invalid reaction/item_type -> 400. Only aggregate counts + your own reaction are returned. Photos are posts with an image_url (no separate photo store); videos are visible to owner + friends only, same as GET /api/videos.
- GET /api/posts/:id/comments -> [{id,user_id,author_name,body,created_at}]
- POST /api/posts/:id/comments {body}
- POST /api/posts/:id/save ; DELETE /api/posts/:id/save ; GET /api/saved -> posts

## Friends
- POST /api/friends/request {user_id} ; POST /api/friends/accept {user_id} ; POST /api/friends/reject {user_id}
- GET /api/friends -> [{id,name,photo_url}] ; GET /api/friends/requests -> {incoming:[...], outgoing:[...]}

## Groups (AI whitelist: AI only acts in groups where ai_allowed=true, set by the user)
- POST /api/groups {name, description?, ai_allowed?} -> 201 {id,...}
- GET /api/groups -> [{id,name,description,ai_allowed,member_count,joined}]
- POST /api/groups/:id/join ; POST /api/groups/:id/leave
- GET /api/groups/:id/posts ; POST /api/groups/:id/posts {body} (creates a post with group_id)

## Messages
- GET /api/conversations -> [{user_id,name,photo_url,last_message,last_at}]
- GET /api/messages?user_id=N -> [{id,from_id,to_id,body,created_at}]
- POST /api/messages {to_user_id, body}

## Videos (local upload only)
- POST /api/videos (multipart `file`, mp4/webm/mov, <=100MB, `title?`) -> 201 {id,title,url}
- GET /api/videos -> [{id,user_id,author_name,title,url,created_at}] (own + friends')
- GET /api/videos/:id/file -> serves the video file (Content-Type video/mp4 etc.). **v3: HTTP Range supported** — `Range: bytes=0-99` -> 206 Partial Content with `Content-Range: bytes 0-99/<total>` and `Accept-Ranges: bytes`, so players can seek.
- DELETE /api/videos/:id (owner only)

## Scheduler (v3) — background jobs while the server runs
- GET /api/scheduler/jobs -> 200 {jobs: [{id, kind, payload, run_at, repeat, status, created_at}]} (own jobs only)
- POST /api/scheduler/jobs {kind, run_at: "YYYY-MM-DD HH:MM:SS" (UTC), repeat?: "once"|"daily"|"weekly", payload?: {}} -> 201 {job} ; bad run_at -> 400 ; repeat must be once/daily/weekly
- DELETE /api/scheduler/jobs/:id -> 200 ; missing -> 404 ; another user's job -> 403
- A scheduler thread (30s poll) executes due jobs. A job's outward effect must already have been approved by the user at scheduling time (e.g. a scheduled post the user previewed), or the action only creates a preview / notification / audit entry. The scheduler NEVER auto-sends or auto-posts anything unapproved. Jobs run only while the server runs; due jobs fire on the next start. Known kinds live in each module's `SCHEDULED_ACTIONS` (64 kinds across 24 modules, e.g. `student_assignment_deadline`, `student_exam_countdown`, `admission_deadline_alert`, `post_publish` — the last publishes only a post that is still `scheduled`, i.e. user-approved).

## AI chat (local engine, no external AI API)
- POST /api/ai/chat {message} -> 200 {reply, intent, sources?:[{title,url}], preview?:{kind, summary, token} | null}
  - If the message asks for an ACTION (create reminder, add expense, post something, send message), do NOT execute: return reply + preview {kind, summary, token}. Execution only via approve.
  - Intents: greeting, help, place, number, wiki, weather, reminder_create, reminder_list, reminder_done, expense_add, expense_list, expense_total, assignment, translate, calc, datetime, unknown.
  - **v3 small model:** after ALL rule intents and v2/v3 module intents fail, the trained TF-IDF + Naive Bayes classifier (`small_model.py`, `data/small_model.json`) gets one chance at confidence ≥ 0.75; its label is routed to the matching v1 handler (`_dispatch_small_model`). It never creates anything without a preview, and assignment/translate labels are not served by it (their parsing is exact-phrase work the rules cover).
  - place: look up 192-place DB first (exact/partial BN+EN match), else Nominatim (if offline: say so, never invent coords). Reply includes name, district, category, and a link to OpenStreetMap search when coords known. 129/192 places have verified coordinates; the rest say so honestly.
  - number: look up 43-entry numbers DB (37 filled, 36 verified from official sources); only show numbers that exist in the DB; if blank, say it is not verified yet — NEVER invent a phone number.
  - wiki: Wikipedia REST API summary (BN then EN), with source link; offline -> say so. **v3: template markup (`{{...}}`, `[[link|text]]`, `Coordinates:` lines) is stripped before the reply is built.**
  - weather: Open-Meteo geocode (Nominatim) + forecast; offline -> say so.
  - assignment: build an outline from the user's own topic text, labelled as DRAFT for preview.
  - translate: BN<->EN draft, labelled as draft, with preview note.
  - calc: safe arithmetic only (no eval of arbitrary code).
- POST /api/ai/approve {token} -> 200 {executed: true, result} — executes the previewed action, logs it in the audit log.
- POST /api/ai/reject {token} -> 200 (discards preview)
- GET /api/ai/history -> [{id, message, reply, intent, created_at}]

## Dashboard / settings / audit
- GET /api/dashboard -> {tasks_today:[...], reminders:[...], expenses_total_30d, counts:{friends, groups, posts, videos}}
- PUT /api/settings {lang?, location_enabled?, theme?}
- POST /api/users/block {user_id} ; POST /api/report {type, target_type, target_id, reason}
- GET /api/export -> JSON file download of the user's own data
- DELETE /api/account {password} -> deletes own account + data
- GET /api/audit -> [{id, action, detail, created_at}] (own audit log; every AI action logged here)

## Reminders / expenses (also usable directly, not only via AI)
- GET /api/reminders ; POST /api/reminders {title, due_at?} ; POST /api/reminders/:id/done ; DELETE /api/reminders/:id
- GET /api/expenses ; POST /api/expenses {title, amount, category?} ; GET /api/expenses/total?days=30 -> {total}

## Static
- GET / -> serves static/index.html ; /static/* served from app/static/ ; /uploads/* serves uploaded files (images/videos) with safe filenames only.
- All other unknown routes -> 404 JSON.

## v2 modules (Phase 2) — `/api/v2/*` — plus v3: 24 modules, 2,333 routes

All v2 routes require auth (401 without login) and CSRF on POST/PUT/DELETE
(403 without a valid `X-CSRF-Token`). All are user-scoped: a user only ever
sees their own rows; another user's id returns 403/404. JSON in, JSON out.

- `GET /api/v2` -> `{modules: [{slug, title_bn, title_en, group_bn, group_en, icon, features: [ids]}]}` — the manifest; the All Apps page (`#/apps`) renders from it. **v3: 24 modules, 630 feature IDs total.**
- `GET /api/v2/<slug>` -> list (paginated `?limit=&offset=`); `POST /api/v2/<slug>` -> create (201); `GET/PUT/DELETE /api/v2/<slug>/{id}` -> one item. Slugs: `mail`, `calendar`, `tasks`, `finance`, `health`, `food`, `mind`, `travel`, `shopping`, `home`, `docs`, `learn`, `student`, `content`, `family`, `media`, `safety`, `govt`, `automation`, `voice`, `career`, `people`, `disaster`, **`admission` (v3)**. Exact fields per slug are documented in each module's `ROUTES` and its frontend page; every module has a test in `app/tests/test_<slug>.py` that exercises them.
- Multipart uploads to v2 routes are accepted (the loader skips JSON parsing for `multipart/form-data`); modules validate magic bytes + size like v1.
- AI intents: v2 modules add intents to `POST /api/ai/chat` (tried after v1 intents). Actions return a preview `{kind, summary, token}` and execute only via `POST /api/ai/approve`. New preview kinds (all executed by `modules.execute_preview`): `mail_send`, `docs_document_create`, `event_create`, `task_create`, `habit_checkin`, `finance_bill_add`, `career_application_add`, `health_log_create`, `health_medicine_create`, `health_period_create`, `health_workout_create`, `food_grocery_add`, `mind_mood_log`, `mind_gratitude_add`, `mind_goal_create`, `travel_trip_create`, `travel_document_create`, `shop_wishlist_add`, `shop_list_create`, `home_meter_add`, `home_chore_add`, `learn_flashcard_create`, `learn_mock_create`, `student_exam_create`, `student_citation_create`, `student_attendance_add`, `content_scheduled_post_create`, `family_gift_create`, `family_card_create`, `media_watch_add`, `media_book_add`, `safety_contact_add`, `govt_doc_status`, `automation_run_morning`, `people_log_create`, `people_checkin_create`, `disaster_diary_create`. Payload fields are in each module's `PREVIEW_EXECUTORS`.
- **v3 preview kinds (new):** `admission_target_create`, `admission_scholarship_create`, `admission_sop_create`, `student_mcq_generate`, `student_revision_create`, `ooo_activate`, `emergency_notify`, `goal_create`, `day_replan`, `task_delegate` (plus each module's own — see its `PREVIEW_EXECUTORS`; 87 executors total).
- **v3 scheduled kinds (new):** each module's `SCHEDULED_ACTIONS` (64 total) — executed by the scheduler thread via `modules.execute_scheduled`; they only create reminders / notifications / audit entries, or run an action the user already approved at scheduling time.
