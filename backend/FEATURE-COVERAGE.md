# FEATURE-COVERAGE.md — Personal Life AI Agent v3.2 (FINAL, 630-sweep verified)

**Date:** 2026-12-01 · **Method:** the coordinator loaded all 24 modules and
counted the feature IDs each module's `META.features` claims (630 unique
IDs, 001–630, no duplicates, no gaps — verified by script), then re-ran
every test suite itself after the partial-completion work: 24 module suites
**3,329/3,329**, v1 regression **67/67**, v3 integration **26/26**, wiki-fix
suite **20/20** (see TEST-REPORT.md v3 for the original figures; the
post-audit totals are the current ones). Every ID below has a working local
implementation — database-backed routes + tests. IDs marked `*` are
**partial** — the local half works, but a sub-part named in the notes below
is still Phase 3 (needs a live external service, official data that must
not be invented, or a device/OS capability). Nothing is faked as working.

**Total (2026-12-01, one-by-one sweep of all 630 IDs with real input —
authoritative per-ID ledger: `hidden_files/verification-630.md`):
591 fully working locally; 39 partial (`*`) with a named Phase 3
sub-part; 0 FAIL; 0 wholly unimplemented.** The v1 platform
(profile/feed/posts/friends/groups/messages/videos, AI place / number /
wiki / weather, reminders, expenses, audit, export) underpins all of
this. Where a v3 module extended a v1/v2 feature, the ID is counted once.

**Beyond the 630 (new, not in the sweep totals above): 631 Music — PASS; 632 Storage — PASS; 633 Map — PASS.**
Users upload their own songs (MP3/WAV/OGG/M4A, ≤50 MB) and play them
offline — files live on the user's own machine under `uploads/music/` and
are served locally with Range seeking; no streaming service, no external
API, no ready-made library (copyright + zero-API rule). Premium player
with Web Audio AnalyserNode visuals (frequency bars + bass-driven glow +
breathing background), playlists, favourites, recently/most played.
Verified live: API suite `tests/test_music.py` **53/53**, browser suite
`hidden_files/test_music_browser.py` **22/22** (real playback, analyser
data, offline check with external hosts blocked, 0 JS console errors).
The ZIP builder strips `uploads/`, so a shipped ZIP starts with an empty
music folder — the user uploads their own songs after installing.
**632 Storage** is a Google-Drive-like store inside the app: users keep
important files, photos, music and anything else under `uploads/files/`
on their own machine (local, free, private — no cloud, no API); folders,
search, sort, star, trash/restore/permanent-delete, download, inline
preview (images/text/PDF/audio/video only — HTML uploads download, never
render), friends-only sharing with a preview-before-share dialog, shared-
with-me, a 5 GB soft-quota usage meter (the real limit is the machine's
disk), and a read-only "All files" view of the Music library. Verified
live: API suite `tests/test_storage.py` **73/73**, browser suite
`/tmp/shoot_storage.py` **16/16** (real UI uploads incl. a 40 MB file
with progress, folder create, image preview renders, share preview
dialog, friend sees the file in Shared-with-me, 0 JS console errors).
**633 Map** is a premium 3D Bangladesh map (`#/v2/map`, Travel group): all 64 districts as real interactive SVG polygons with a tilted 3D perspective (Flat/3D toggle), layered extrusion, per-division gradient fills, hover lift + glow, click → district card with real famous places from the app's 192-place list, working Weather (`#/v2/weather/<district>`) and Ask-AI buttons, search (Bangla/English/alias), division filter chips, zoom/pan/reset, and a district list grouped by division. Boundaries are real GADM 4.1 level-2 data (free, non-commercial), verified against Wikipedia's Districts of Bangladesh, simplified to 214 KB and stored inside the app (`app/data/bd-districts.geojson`) — the map works with no internet. Verified live: API suite `tests/test_map.py` **21/21**, browser suite `/tmp/maptest_verify.py` **19/19** (64 rendered districts, Dhaka + Sylhet cards, 3D toggle, search, zoom/pan/reset, division filter, dark mode, mobile 390px zero overflow, 0 real JS console errors), screenshots in `ui-screenshots/map/` (flat, card, 3D, mobile, dark, search — all viewed). Honest limits: polygons simplified 0.005° (accurate at district level); 26 districts have no famous places in the 192-place list and say so honestly; the Weather button needs Open-Meteo.
With 631 + 632 + 633, the working count is **594 of 633** (591 of the original 630 + 3 new). See the "Beyond the 630" section at the end of
`hidden_files/verification-630.md` for the per-ID lines.

**Correction to the old claim:** this file used to say 597 fully working /
33 partial. The sweep proved that wrong — it found 20 features the
baseline had over-claimed (32, 33, 56, 61, 67, 226, 333, 474, 601, 603,
606, 607, 609, 612, 613, 621, 626, 627, 628, 630) and marked them partial
honestly. The 5-gap fix round then closed the gaps in 160, 205, 224
(already PASS, gaps noted in the ledger) and fixed 226 (PARTIAL → PASS),
and the parent personally re-verified all 5 IDs live (32/0 checks).
Net: 578 PASS / 52 PARTIAL. 474 stays partial — its email
half now works (voice search finds in-app mail), but photo-content search
needs vision/OCR and is impossible locally.

**Fix round 2 (2026-12-01, same day):** 13 more partials were fixed by
building the missing local half and re-verified live by the parent
(46/0 checks): 032, 033, 056, 061, 067, 601, 603, 609, 613, 621, 626,
627, 628. Only 607 of the 14 targets stayed partial — its read-aloud
control is wired but audible speech could not be confirmed on the build
machine (headless Chromium ships zero TTS voices), so it needs one
real-device check. Net: **591 PASS / 39 PARTIAL**. The per-ID evidence
is in `hidden_files/verification-630.md` ("Fix round 2" section).

The 104 partials of the original v3 delivery were audited one by one on
2026-12-01: **71 were completed locally** (free open source, user-entered
data, or local computation — each with new tests, all passing) and **33
remain partial** because the missing sub-part is truly impossible locally.
The per-ID audit trail lives in `hidden_files/partial_completion_tracker.md`
(71 DONE / 33 PARTIAL / 0 TODO).

| Cat | Category | Implemented | IDs implemented |
|---|---|---|---|
| 1 | Email & Communication | 25/25 | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11*, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25 |
| 2 | Calendar / Scheduling / Time | 25/25 | 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50* |
| 3 | Tasks / Reminders / Habits | 25/25 | 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68*, 69, 70, 71, 72, 73, 74, 75 |
| 4 | Finance / Bills / Budgeting | 25/25 | 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95*, 96, 97, 98, 99, 100 |
| 5 | Health / Fitness / Wellness | 25/25 | 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125 |
| 6 | Food / Grocery / Kitchen | 25/25 | 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147*, 148, 149, 150 |
| 7 | Travel / Transport / Navigation | 25/25 | 151, 152*, 153*, 154, 155, 156, 157*, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175 |
| 8 | Shopping & E-commerce | 25/25 | 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189*, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200 |
| 9 | Home & Smart Home | 25/25 | 201, 202, 203, 204, 205, 206, 207*, 208*, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225 |
| 10 | Work / Productivity / Documents | 25/25 | 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236*, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250 |
| 11 | Learning & Education | 25/25 | 251, 252, 253, 254, 255*, 256, 257, 258, 259, 260, 261*, 262, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274, 275 |
| 12 | Social Media & Content | 25/25 | 276, 277, 278, 279, 280, 281, 282, 283, 284, 285, 286, 287, 288, 289, 290, 291, 292, 293*, 294, 295, 296, 297, 298, 299, 300 |
| 13 | Family / Relationships / Social Life | 25/25 | 301, 302, 303, 304, 305, 306, 307, 308, 309, 310, 311, 312, 313, 314, 315, 316, 317, 318, 319, 320, 321, 322, 323, 324, 325 |
| 14 | Safety / Security / Privacy | 25/25 | 326, 327, 328, 329*, 330*, 331, 332, 333*, 334, 335, 336, 337, 338, 339, 340, 341, 342, 343, 344, 345, 346*, 347, 348, 349, 350 |
| 15 | Entertainment / Media / Hobbies | 25/25 | 351, 352, 353, 354, 355, 356, 357, 358, 359, 360, 361, 362, 363, 364, 365, 366, 367, 368, 369, 370, 371, 372, 373*, 374, 375 |
| 16 | Government / Legal / Official Documents | 25/25 | 376, 377, 378, 379, 380*, 381, 382, 383, 384, 385, 386, 387, 388, 389, 390, 391, 392, 393, 394, 395, 396, 397, 398, 399, 400 |
| 17 | Career / Job / Business | 25/25 | 401*, 402, 403, 404, 405, 406, 407, 408, 409, 410, 411, 412, 413, 414, 415, 416, 417, 418, 419, 420, 421, 422, 423*, 424, 425 |
| 18 | Mental Health / Mindfulness / Growth | 25/25 | 426, 427, 428, 429, 430, 431, 432, 433, 434, 435, 436, 437, 438, 439, 440, 441, 442, 443, 444, 445, 446, 447, 448, 449, 450 |
| 19 | Voice / Chat / Assistant Core | 25/25 | 451, 452*, 453, 454, 455, 456, 457, 458, 459*, 460, 461*, 462, 463*, 464, 465, 466, 467, 468, 469, 470, 471, 472, 473, 474*, 475 |
| 20 | Automation / Integrations / Control Center | 25/25 | 476, 477*, 478*, 479, 480*, 481, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, 494, 495, 496, 497, 498, 499, 500* |
| 21 | Students | 100/100 | 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518*, 519, 520*, 521*, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600 |
| 22 | All-people new features | 30/30 | 601, 602, 603, 604, 605, 606*, 607*, 608, 609, 610, 611, 612*, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630* |
## What `*` means, per category (the Phase 3 sub-part for each)

The 39 remaining partials, grouped by blocker. Every other former `*`
is now full — see the tracker for the per-ID change. The 19 marked
**(sweep)** below are the ones the 2026-12-01 one-by-one sweep found the
baseline had over-claimed; the per-ID evidence is in
`hidden_files/verification-630.md`.

- **Speech-to-text (no local STT engine; browser SpeechRecognition sends
  audio to Google, which violates the no-API rule) — 11, 50, 68, 147, 261,
  293, 459:** 11 voice note to email, 50 meeting recording summary,
  68 voice notes to tasks, 261 lecture recording to notes, 293 auto
  subtitles, 459 call summarising — all work on pasted/typed transcripts
  (extractive summary + action items); 147 recipe video to shopping list
  also needs vision to read a video, so it stays partial too (paste the
  recipe text instead — the shopping-list half works).
- **OCR (no OCR engine locally) — 95, 518:** 95 receipt scan (type the
  receipt — the expense half works), 518 board/slide photo to notes
  (transcribe the photo's text yourself — the notes half works).
- **Live inventory search / booking (needs live provider inventory) —
  152, 153, 157:** 152 flight booking, 153 hotel booking, 157 bus/train
  ticket booking — drafts, price watches and reminders work; no live
  search or booking exists locally.
- **Live parcel tracking (needs carrier APIs) — 189:** tracking numbers
  are stored and checked against user-entered updates; live location and
  status cannot be fetched.
- **Camera / sensor feed (needs a live feed) — 207, 330:** 207 camera
  summary (log/checklist only), 330 camera/sensor alerts (manual
  check-ins only). **208** working door code needs the smart lock itself
  (the code manager + reminders work; nothing can unlock a door).
- **Live discovery is the core; no shippable corpus — 236, 401, 423, 520,
  521:** 236 live job search, 401 daily BDJobs/LinkedIn search, 423 live
  tender discovery, 520 live circular discovery, 521 live stipend result
  fetching. The trackers, application drafts and deadline reminders all
  work on user-entered data; the live discovery half cannot be built
  from a stable corpus, and dates/deadlines must never be invented.
- **Pronunciation correction needs audio analysis — 255:** the language
  practice drills, wordlists and writing checks work; listening to the
  user's speech and correcting pronunciation needs a speech service.
- **Live phone location + remote lock — 329:** needs a device-management
  service; the lost-phone checklist and contact steps work.
- **Spam verdict + call blocking — 346:** needs telephony and a spam
  database; the blocklist log works.
- **Live concert streams / listings — 373:** needs live sources; the
  saved-events board and plans work.
- **Live land-office records — 380:** khatian verification needs the
  land office portal; the land-record tracker and khajna drafts work.
- **Always-listening wake word — 452:** needs a native/background mic;
  the browser half (voice commands while the page is open) works.
- **Full BN↔EN machine translation — 461:** needs an MT engine; the
  phrasebook dictionary (verified phrases both ways) works.
- **Call screening — 463:** needs telephony (answering the call); the
  manual screening log and reply drafts work.
- **OAuth / external accounts — 477, 478, 480, 500:** 477 Gmail sync,
  478 Google Calendar sync, 480 external social connectors, 500
  integration marketplace (connecting new external services). All need
  the provider's OAuth/API; the local halves work (in-app mail drafts,
  local calendar, built-in connectors, built-in marketplace entries).
  **477 update (v3.2):** real Gmail connect is now built WITHOUT OAuth —
  `email_connect.py` (stdlib IMAP/SMTP, App Password stored encrypted on
  the user's own machine, `#/email` page, triage + rules + 15-min
  scheduler poll + preview-before-send), verified 26/0 mocked + HTTP +
  real browser. It stays partial only because the live Gmail handshake
  could not be verified from the build machine (sandbox blocks direct
  IMAP/SMTP) — the first real connect must be tested on the user's own
  computer.
- **Phone permissions need a native app — 333 (sweep):** the in-app
  audit works (6 real findings + score), but a web app cannot read the
  phone's actual app permissions.
- **Voice search photo half — 474 (sweep):** searches
  reminders/expenses/messages/notes/diary/KB and now email too (added in
  the 5-gap round, verified live); photo-content search (text/objects
  inside photos) needs vision/OCR and is impossible locally.
- **All-people features needing live discovery, verified official
  listings, or voice I/O — 606, 607, 612, 630 (sweep; 601, 603, 609, 613,
  621, 626, 627, 628 fixed in round 2):** 606 elderly voice check-in
  (voice check-in needs STT), 607 accessible voice/easy mode (read-aloud
  wired but audible speech unconfirmed on the build machine — needs one
  real-device check; voice answers need STT), 612 voice-only mode for low
  literacy (impossible without local STT/TTS), 630 disaster alert &
  shelter (no live alert feed; checklist + 5 verified emergency numbers
  only).

Per-category partial counts now: Cat 1: 1 (11) · Cat 2: 1 (50) ·
Cat 3: 1 (68) · Cat 4: 1 (95) · Cat 5: 0 · Cat 6: 1 (147) ·
Cat 7: 3 (152, 153, 157) · Cat 8: 1 (189) · Cat 9: 2 (207, 208) ·
Cat 10: 1 (236) · Cat 11: 2 (255, 261) · Cat 12: 1 (293) ·
Cat 13: 0 · Cat 14: 4 (329, 330, 333, 346) · Cat 15: 1 (373) ·
Cat 16: 1 (380) · Cat 17: 2 (401, 423) · Cat 18: 0 ·
Cat 19: 5 (452, 459, 461, 463, 474) · Cat 20: 4 (477, 478, 480, 500) ·
Cat 21: 3 (518, 520, 521) · Cat 22: 4 (606, 607, 612, 630). Total 39.

## What was completed in the 2026-12-01 partial-completion audit (71 IDs)

- **Mail (4, 23, 24):** WhatsApp export parsing + unread summary,
  unified DM inbox import, voicemail/missed-call summaries from pasted
  transcripts (live reading still needs the named-group WhatsApp
  connect — that is the user's whitelist rule, not a gap).
- **Calendar (28, 31, 42):** prayer times now computed (equation of
  time, Karachi 18°/18°, Asr Shafi + Hanafi — within 1 min of published
  Dhaka timetables); mutual-consent family linking; group free-time
  finder over consented members only.
- **Tasks (58):** in-app delegation accept/decline with task copy.
- **Finance (76, 81, 88):** SMS expense/card parsing (preview → approve),
  travel budget + currency conversion on user-entered rates.
- **Health (103, 117):** steps goal + import from a pasted health-app
  export; screen-time break plans from logged averages.
- **Food (130, 131, 132, 133, 143, 145, 150):** order drafts from the
  grocery list, own-price comparison, favourite-order repeat, restaurant
  discovery (saved listings + free Overpass search), group-lunch totals,
  fish-cut order drafts, seasonal guide enriched with own prices.
- **Travel (158, 168, 170, 173):** leave-by time (OSRM + Open-Meteo),
  currency-rate comparison on saved rates, price-watch checks, offline
  trip packs. **Media (354):** live football scores via free OpenLigaDB
  (leagues, favourites, digest, manual results for other sports).
- **Shopping (176, 177, 183, 186, 187, 199):** wishlist price history +
  fake-discount verdict, deal alerts on manual prices, medicine order
  drafts + refill reminders, used-price depreciation estimate, best
  coupon picker, bazar cheapest-shop totals — all on the user's own
  recorded prices.
- **Home (201, 206, 210):** electricity bill drafts (typed or meter
  estimate), smart-light routine plans, water-pump summaries + schedules
  (plans and reminders only — no hardware control).
- **Govt (384, 390):** visa kit (type guide + checklist + 13 verified
  official portals, no invented fees/dates), khajna payment drafts +
  reminders (never pays).
- **Docs (245):** e-signature drafts with drawn-signature capture
  (nothing sent to a signer).
- **Learn (257, 263, 264, 272):** stable course directory (24 platforms)
  and lecture directory (18 series), spelling/grammar checker, math
  solver — all verified already working.
- **Content (276, 284, 294, 297):** cross-post drafts per platform,
  follower insights from own logs, trending via free Wikimedia
  Pageviews + own-hashtag ranking, blog publishing to the in-app feed.
- **Family (311):** school/teacher comms — extractive summary, action
  items, meeting-date detection, 5 polite reply templates (user sends).
- **Media (328, 343, 351, 366, 369):** self-search leak alerts (own
  query, consent required) + takedown steps, heuristic file check +
  quarantine, watchlist picks from own titles, audiobook bookmarks +
  uploads, local-events board (12 annual Bangladesh events) + plans.
- **Career (419):** LinkedIn branding studio — summary from the user's
  own words + skills + post ideas, saved as a draft; curated trending
  topics per field (labelled not live LinkedIn data).
- **Voice (457, 467):** chat summarising + draft replies verified;
  offline-tools page (what works offline vs needs internet).
- **Automation (466, 481, 482, 497):** sync centre (status / change
  preview / refresh / notifications inbox), home-routine plans +
  reminders, bill reminders (monthly, self-perpetuating — the scheduler
  has no monthly repeat, so the executor re-schedules itself).
- **Students (502, 511, 514, 515, 523, 534, 576, 582, 583, 587, 593):**
  routine changes from a pasted named-group message (accept also
  inserts a calendar event), answer-script coach, English writing coach,
  Bangla essay outlines, study-group coordinator, plagiarism check vs
  own documents (verified), roommate board + hostel compare, metro fares
  from the verified DTCA MRT-6 chart (17×17), discount expiry + match,
  peer board in a named group, class-notes sharing to a named class
  group. Two parser bugs were fixed by the tests: room numbers (e.g.
  "room 202") were read as times, and day words leaked into subjects.

## What is still Phase 3 (whole capabilities, not single IDs)

- **Live external services / accounts:** Gmail/SMTP, WhatsApp live
  reading, Google Calendar sync, bKash/bank feeds and auto-pay,
  flight/hotel/ticket booking, live FX rates, live prices/listings,
  food/medicine ordering, job boards, cross-platform posting, smart-home
  hardware, OCR, native speech-to-text, OS screen-time, wake words,
  multi-device push sync. None of these can work at zero cost with no
  third-party API, so they are not faked — the local half is built and
  the live half is labelled.
- **Official data that must not be invented:** exam dates, cut-marks,
  scholarship deadlines, visa/tax/processing fees, live timetables,
  live market prices, real shelter locations, live flood alerts. The app
  only ever shows user-entered or officially verified values for these,
  labelled as such.
- **Background service limits:** jobs run only while the user runs the
  server (the scheduler thread lives in the server process). If the
  server is off, nothing fires; due jobs run on the next start. The UI
  says this.
- **GPU training:** the 7B fine-tuned model. The LoRA script and GPU doc
  are in `training/`; training was not run on this machine (no GPU — see
  TEST-REPORT.md). What v3 DOES ship is a genuinely trained small local
  model: TF-IDF + Naive Bayes intent classifier (**750 real BN/EN/
  Banglish examples**, held-out accuracy **0.9400 (141/150)** on a
  stratified 80/20 split, seed 42; **77.4% (48/62)** on genuinely new
  phrasings the model never trained on — see `app/training/
  SMALL_MODEL_REPORT.md` §0/§10 for the v2 audit), saved as
  `app/data/small_model.json` (612 KB) and wired into the AI engine as a
  fallback after the rule engine (confidence ≥ 0.75). It is NOT the 7B
  model and is never claimed to be.
