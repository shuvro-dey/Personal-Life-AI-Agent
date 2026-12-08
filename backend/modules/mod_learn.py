"""Learning & Education — flashcards, notes, mock tests, syllabus, study timer.
Category 11, features 251, 253, 254, 262, 271.
Stdlib only. Never invents content: mock-test questions come only from the
user's own notes; study plans come only from the user's exam date + chapters.
"""
import random
import re
from datetime import date, datetime, timedelta

import db
from modules._common import (
    audit_action, clean_date, clean_enum, clean_float, clean_int, clean_str,
    err, ok, own_row, page_params, row_dicts,
)

META = {
    "slug": "learn",
    "title_bn": "পড়াশোনা", "title_en": "Learning",
    "group_bn": "শিক্ষা", "group_en": "Education",
    "icon": "📚",
    "features": [251, 253, 254, 262, 271, 252, 255, 256, 257, 258, 259, 260,
                 261, 263, 264, 265, 266, 267, 268, 269, 270, 272, 273, 274, 275,
                 61],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS learn_decks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, subject TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_cards (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        deck_id INTEGER NOT NULL REFERENCES learn_decks(id) ON DELETE CASCADE,
        front TEXT NOT NULL, back TEXT NOT NULL,
        ease REAL NOT NULL DEFAULT 2.5,
        interval_days INTEGER NOT NULL DEFAULT 0,
        reps INTEGER NOT NULL DEFAULT 0,
        last_reviewed TEXT, next_due TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subject TEXT NOT NULL DEFAULT '',
        title TEXT NOT NULL, body TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_syllabus (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subject TEXT NOT NULL, chapter TEXT NOT NULL,
        total_parts INTEGER NOT NULL DEFAULT 1,
        done_parts INTEGER NOT NULL DEFAULT 0,
        exam_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subject TEXT NOT NULL DEFAULT '',
        minutes INTEGER NOT NULL,
        note TEXT NOT NULL DEFAULT '',
        started_at TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_mock_tests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_mock_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_id INTEGER NOT NULL REFERENCES learn_mock_tests(id) ON DELETE CASCADE,
        question TEXT NOT NULL, options_json TEXT NOT NULL,
        answer_index INTEGER NOT NULL, source_note_id INTEGER
    )""",
    # --- v3 additions ---
    """CREATE TABLE IF NOT EXISTS learn_assignments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subject TEXT NOT NULL DEFAULT '', title TEXT NOT NULL,
        due_date TEXT, steps TEXT NOT NULL DEFAULT '[]',
        status TEXT NOT NULL DEFAULT 'todo',
        source_note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_lang_words (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        lang TEXT NOT NULL DEFAULT 'en', word TEXT NOT NULL,
        meaning TEXT NOT NULL DEFAULT '', example TEXT NOT NULL DEFAULT '',
        level TEXT NOT NULL DEFAULT 'beginner', mastered INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_lang_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        word_id INTEGER NOT NULL REFERENCES learn_lang_words(id) ON DELETE CASCADE,
        correct INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, author TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'reading', rating INTEGER NOT NULL DEFAULT 0,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_book_chapters (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER NOT NULL REFERENCES learn_books(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        chapter TEXT NOT NULL, summary_5min TEXT NOT NULL DEFAULT '',
        summary_detail TEXT NOT NULL DEFAULT '', key_points TEXT NOT NULL DEFAULT '[]',
        application TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        platform TEXT NOT NULL DEFAULT '', title TEXT NOT NULL,
        subject TEXT NOT NULL DEFAULT '', price REAL,
        duration_hours REAL, has_certificate INTEGER NOT NULL DEFAULT 0,
        level TEXT NOT NULL DEFAULT 'beginner', status TEXT NOT NULL DEFAULT 'saved',
        deadline TEXT, notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_papers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, authors TEXT NOT NULL DEFAULT '',
        year INTEGER, question TEXT NOT NULL DEFAULT '',
        method TEXT NOT NULL DEFAULT '', findings TEXT NOT NULL DEFAULT '',
        limitations TEXT NOT NULL DEFAULT '', references_text TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_children (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, grade TEXT NOT NULL DEFAULT '',
        subjects TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_child_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        child_id INTEGER NOT NULL REFERENCES learn_children(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        log_date TEXT NOT NULL, subject TEXT NOT NULL DEFAULT '',
        minutes INTEGER NOT NULL DEFAULT 0, homework_done INTEGER NOT NULL DEFAULT 0,
        screen_minutes INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_roadmaps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        skill TEXT NOT NULL, target_level TEXT NOT NULL DEFAULT '',
        deadline TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_roadmap_steps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        roadmap_id INTEGER NOT NULL REFERENCES learn_roadmaps(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, resource TEXT NOT NULL DEFAULT '',
        is_project INTEGER NOT NULL DEFAULT 0, done INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_lectures (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, subject TEXT NOT NULL DEFAULT '',
        lecture_date TEXT, duration_minutes INTEGER,
        transcript TEXT NOT NULL DEFAULT '', key_points TEXT NOT NULL DEFAULT '[]',
        action_items TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_exams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        exam_name TEXT NOT NULL, exam_type TEXT NOT NULL DEFAULT 'job',
        syllabus TEXT NOT NULL DEFAULT '[]', exam_date TEXT,
        application_deadline TEXT, fee REAL,
        status TEXT NOT NULL DEFAULT 'planned',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_slides (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        topic TEXT NOT NULL, audience TEXT NOT NULL DEFAULT '',
        minutes INTEGER NOT NULL DEFAULT 10,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_slide_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slide_id INTEGER NOT NULL REFERENCES learn_slides(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        position INTEGER NOT NULL DEFAULT 0, title TEXT NOT NULL,
        bullets TEXT NOT NULL DEFAULT '[]', speaker_notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_thesis (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, field TEXT NOT NULL DEFAULT '',
        chapters TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_thesis_refs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        thesis_id INTEGER NOT NULL REFERENCES learn_thesis(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        author TEXT NOT NULL DEFAULT '', title TEXT NOT NULL,
        year INTEGER, source TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_kids_stories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        hero TEXT NOT NULL, place TEXT NOT NULL DEFAULT '',
        companion TEXT NOT NULL DEFAULT '', lesson TEXT NOT NULL DEFAULT '',
        age INTEGER NOT NULL DEFAULT 6, story TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_classes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subject TEXT NOT NULL, weekday INTEGER NOT NULL DEFAULT 0,
        class_time TEXT NOT NULL DEFAULT '10:00', teacher TEXT NOT NULL DEFAULT '',
        link TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_certificates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, issuer TEXT NOT NULL DEFAULT '',
        year INTEGER, category TEXT NOT NULL DEFAULT '',
        expiry_date TEXT, file_ref TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_videos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subject TEXT NOT NULL DEFAULT '', title TEXT NOT NULL,
        teacher TEXT NOT NULL DEFAULT '', url TEXT NOT NULL DEFAULT '',
        difficulty TEXT NOT NULL DEFAULT 'easy', duration_minutes INTEGER,
        watched INTEGER NOT NULL DEFAULT 0, notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_competitions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, comp_type TEXT NOT NULL DEFAULT 'quiz',
        comp_date TEXT, topics TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_tech_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        topic TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL DEFAULT '', learned_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_scholarships (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, provider TEXT NOT NULL DEFAULT '',
        eligibility TEXT NOT NULL DEFAULT '', deadline TEXT,
        amount REAL, status TEXT NOT NULL DEFAULT 'saved',
        documents TEXT NOT NULL DEFAULT '[]', notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS learn_edu_costs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        item TEXT NOT NULL, amount REAL NOT NULL DEFAULT 0,
        category TEXT NOT NULL DEFAULT 'tuition', term TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

# ---------------------------------------------------------------- helpers

def _conn():
    return db.get_conn()


def _today():
    return date.today().isoformat()


def _sm2(card, rating):
    """Simple SM-2-style update. rating: 0=again, 1=hard, 2=good, 3=easy."""
    quality = {0: 1, 1: 3, 2: 4, 3: 5}[rating]
    ease = card["ease"] + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    ease = max(1.3, round(ease, 2))
    reps = card["reps"] + 1
    if quality < 3:
        reps = 1
        interval = 1
    elif reps == 1:
        interval = 1
    elif reps == 2:
        interval = 6
    else:
        interval = max(1, round(card["interval_days"] * ease))
    return ease, interval, reps


_WORD_RE = re.compile(r"[A-Za-z\u0980-\u09FF]{4,}")


def _keywords(text):
    seen, out = set(), []
    for w in _WORD_RE.findall(text or ""):
        lw = w.lower()
        if lw not in seen:
            seen.add(lw)
            out.append(w)
    return out


def _sentences(text):
    parts = re.split(r"[.!?।\n]+", text or "")
    return [p.strip() for p in parts if len(p.strip()) >= 40]


def _sentences_keep(text):
    """Like _sentences, but keeps each sentence's closing . ! ? or ।
    (same >=40-char rule, measured without the terminator) so a
    returned key point matches the pasted sentence verbatim — the
    lecture-transcript cases (261) compare key_points to the exact
    pasted lines, periods included."""
    out = []
    for m in re.finditer(r"[^.!?।\n]+(?:[.!?।])?", text or ""):
        s = m.group(0).strip()
        if len(s.rstrip(".!?।")) >= 40:
            out.append(s)
    return out


def gen_mcq_from_notes(notes, max_q=8):
    """Template MCQ generation from the user's OWN notes only.

    Picks a key sentence, blanks out its longest keyword, and uses keywords
    from other notes as distractors. Returns (questions, error_or_None).
    Questions: [{question, options[4], answer_index, source_note_id}].
    """
    pool = []
    for n in notes:
        pool.extend(_keywords(n.get("body", "") + " " + n.get("title", "")))
    if len(set(w.lower() for w in pool)) < 4:
        return None, "need more notes: at least 4 different keywords across your notes"
    sents = []
    for n in notes:
        for s in _sentences(n.get("body", "")):
            kws = _keywords(s)
            if kws:
                sents.append((s, kws, n.get("id")))
    if not sents:
        return None, "need longer notes: write at least one sentence of 40+ characters"
    random.shuffle(sents)
    questions, used = [], set()
    for sent, kws, nid in sents:
        if len(questions) >= max_q:
            break
        key = max(kws, key=len)
        if key.lower() in used:
            continue
        used.add(key.lower())
        distract = [w for w in pool if w.lower() != key.lower()]
        random.shuffle(distract)
        opts = [key] + distract[:3]
        if len(opts) < 4:
            continue
        random.shuffle(opts)
        blanked = re.sub(re.escape(key), "_____", sent, count=1, flags=re.I)
        questions.append({
            "question": blanked, "options": opts,
            "answer_index": opts.index(key), "source_note_id": nid,
        })
    if not questions:
        return None, "could not build questions from these notes yet"
    return questions, None


def _save_mock(conn, user_id, title, questions):
    cur = conn.execute(
        "INSERT INTO learn_mock_tests (user_id, title) VALUES (?, ?)",
        (user_id, title))
    tid = cur.lastrowid
    import json as _json
    for q in questions:
        conn.execute(
            "INSERT INTO learn_mock_questions (test_id, question, options_json, answer_index, source_note_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (tid, q["question"], _json.dumps(q["options"], ensure_ascii=False),
             q["answer_index"], q["source_note_id"]))
    return tid


def _public_questions(conn, test_id, hide_answers=True):
    import json as _json
    rows = conn.execute(
        "SELECT id, question, options_json, answer_index, source_note_id "
        "FROM learn_mock_questions WHERE test_id=? ORDER BY id", (test_id,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["options"] = _json.loads(d["options_json"])
        del d["options_json"]
        if hide_answers:
            del d["answer_index"]
        out.append(d)
    return out


# ---------------------------------------------------------------- summary

def summary(h, user, body, query, params):
    conn = _conn()
    try:
        decks = conn.execute("SELECT COUNT(*) c FROM learn_decks WHERE user_id=?", (user["id"],)).fetchone()["c"]
        due = conn.execute(
            "SELECT COUNT(*) c FROM learn_cards WHERE user_id=? AND (next_due IS NULL OR next_due<=?)",
            (user["id"], _today())).fetchone()["c"]
        notes = conn.execute("SELECT COUNT(*) c FROM learn_notes WHERE user_id=?", (user["id"],)).fetchone()["c"]
        mins = conn.execute(
            "SELECT COALESCE(SUM(minutes),0) s FROM learn_sessions WHERE user_id=? AND date(created_at)>=date('now','-7 days')",
            (user["id"],)).fetchone()["s"]
        syl = conn.execute(
            "SELECT COALESCE(SUM(done_parts),0) d, COALESCE(SUM(total_parts),0) t FROM learn_syllabus WHERE user_id=?",
            (user["id"],)).fetchone()
        pct = round(100.0 * syl["d"] / syl["t"], 1) if syl["t"] else 0.0
        return ok({"decks": decks, "cards_due": due, "notes": notes,
                   "minutes_7d": mins, "syllabus_done": syl["d"],
                   "syllabus_total": syl["t"], "syllabus_pct": pct})
    finally:
        conn.close()


# ---------------------------------------------------------------- decks & cards

def list_decks(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT d.*, (SELECT COUNT(*) FROM learn_cards c WHERE c.deck_id=d.id) AS card_count, "
            "(SELECT COUNT(*) FROM learn_cards c WHERE c.deck_id=d.id AND (c.next_due IS NULL OR c.next_due<=?)) AS due_count "
            "FROM learn_decks d WHERE d.user_id=? ORDER BY d.id DESC",
            (_today(), user["id"])).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_deck(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    subject = clean_str(body.get("subject"), 100, name="subject")
    conn = _conn()
    try:
        cur = conn.execute("INSERT INTO learn_decks (user_id, title, subject) VALUES (?, ?, ?)",
                           (user["id"], title, subject))
        audit_action(conn, user["id"], "learn_deck_create", title[:100])
        conn.commit()
        row = conn.execute("SELECT * FROM learn_decks WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"deck": dict(row)}, 201)
    finally:
        conn.close()


def delete_deck(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "learn_decks", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM learn_cards WHERE deck_id=?", (params["id"],))
        conn.execute("DELETE FROM learn_decks WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def list_cards(h, user, body, query, params):
    conn = _conn()
    try:
        deck = own_row(conn, "learn_decks", clean_int(params["id"], "id"), user["id"])
        rows = conn.execute(
            "SELECT * FROM learn_cards WHERE deck_id=? AND user_id=? ORDER BY id",
            (deck["id"], user["id"])).fetchall()
        return ok({"deck": deck, "items": row_dicts(rows)})
    finally:
        conn.close()


def create_card(h, user, body, query, params):
    conn = _conn()
    try:
        deck = own_row(conn, "learn_decks", clean_int(params["id"], "id"), user["id"])
        front = clean_str(body.get("front"), 1000, required=True, name="front")
        back = clean_str(body.get("back"), 2000, required=True, name="back")
        cur = conn.execute(
            "INSERT INTO learn_cards (user_id, deck_id, front, back) VALUES (?, ?, ?, ?)",
            (user["id"], deck["id"], front, back))
        conn.commit()
        row = conn.execute("SELECT * FROM learn_cards WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"card": dict(row)}, 201)
    finally:
        conn.close()


def due_cards(h, user, body, query, params):
    conn = _conn()
    try:
        deck = own_row(conn, "learn_decks", clean_int(params["id"], "id"), user["id"])
        rows = conn.execute(
            "SELECT * FROM learn_cards WHERE deck_id=? AND user_id=? AND (next_due IS NULL OR next_due<=?) ORDER BY next_due, id LIMIT 50",
            (deck["id"], user["id"], _today())).fetchall()
        return ok({"deck": deck, "items": row_dicts(rows)})
    finally:
        conn.close()


def review_card(h, user, body, query, params):
    rating = clean_int(body.get("rating"), "rating", minimum=0, maximum=3)
    conn = _conn()
    try:
        card = own_row(conn, "learn_cards", clean_int(params["id"], "id"), user["id"])
        ease, interval, reps = _sm2(card, rating)
        next_due = (date.today() + timedelta(days=interval)).isoformat()
        conn.execute(
            "UPDATE learn_cards SET ease=?, interval_days=?, reps=?, last_reviewed=?, next_due=? WHERE id=?",
            (ease, interval, reps, _today(), next_due, card["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM learn_cards WHERE id=?", (card["id"],)).fetchone()
        return ok({"card": dict(row)})
    finally:
        conn.close()


def delete_card(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "learn_cards", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM learn_cards WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- notes

def list_notes(h, user, body, query, params):
    limit, offset = page_params(query)
    q = (query.get("q", [""])[0] or "").strip()
    conn = _conn()
    try:
        if q:
            rows = conn.execute(
                "SELECT * FROM learn_notes WHERE user_id=? AND (title LIKE ? OR body LIKE ? OR subject LIKE ?) "
                "ORDER BY id DESC LIMIT ? OFFSET ?",
                (user["id"], "%" + q + "%", "%" + q + "%", "%" + q + "%", limit, offset)).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM learn_notes WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
                (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_note(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    subject = clean_str(body.get("subject"), 100, name="subject")
    note_body = clean_str(body.get("body"), 20000, name="body")
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO learn_notes (user_id, subject, title, body) VALUES (?, ?, ?, ?)",
            (user["id"], subject, title, note_body))
        conn.commit()
        row = conn.execute("SELECT * FROM learn_notes WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"note": dict(row)}, 201)
    finally:
        conn.close()


def get_note(h, user, body, query, params):
    conn = _conn()
    try:
        return ok({"note": own_row(conn, "learn_notes", clean_int(params["id"], "id"), user["id"])})
    finally:
        conn.close()


def update_note(h, user, body, query, params):
    conn = _conn()
    try:
        note = own_row(conn, "learn_notes", clean_int(params["id"], "id"), user["id"])
        title = clean_str(body.get("title"), 200, name="title") or note["title"]
        subject = clean_str(body.get("subject"), 100, name="subject")
        note_body = clean_str(body.get("body"), 20000, name="body")
        conn.execute(
            "UPDATE learn_notes SET title=?, subject=?, body=?, updated_at=datetime('now') WHERE id=?",
            (title, subject, note_body, note["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM learn_notes WHERE id=?", (note["id"],)).fetchone()
        return ok({"note": dict(row)})
    finally:
        conn.close()


def delete_note(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "learn_notes", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM learn_notes WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- mock tests

def list_mock_tests(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT t.*, (SELECT COUNT(*) FROM learn_mock_questions q WHERE q.test_id=t.id) AS q_count "
            "FROM learn_mock_tests t WHERE t.user_id=? ORDER BY t.id DESC",
            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_mock_test(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, name="title") or "Mock Test"
    note_ids = body.get("note_ids")
    conn = _conn()
    try:
        if isinstance(note_ids, list) and note_ids:
            ids = [clean_int(x, "note_id") for x in note_ids]
            ph = ",".join("?" * len(ids))
            rows = conn.execute(
                "SELECT * FROM learn_notes WHERE user_id=? AND id IN (%s)" % ph,
                (user["id"], *ids)).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM learn_notes WHERE user_id=? ORDER BY id DESC LIMIT 20",
                (user["id"],)).fetchall()
        notes = row_dicts(rows)
        questions, error = gen_mcq_from_notes(notes)
        if error:
            return err(error + " — generated draft only from your own notes.", 400)
        tid = _save_mock(conn, user["id"], title, questions)
        audit_action(conn, user["id"], "learn_mock_create", "test %s, %d questions (generated draft)" % (tid, len(questions)))
        conn.commit()
        return ok({"test_id": tid, "title": title, "questions": _public_questions(conn, tid),
                   "note": "generated draft — check the answers yourself / তৈরি খসড়া — উত্তর নিজে যাচাই করুন"}, 201)
    finally:
        conn.close()


def get_mock_test(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "learn_mock_tests", clean_int(params["id"], "id"), user["id"])
        return ok({"test_id": int(params["id"]),
                   "questions": _public_questions(conn, int(params["id"])),
                   "note": "generated draft — check the answers yourself"})
    finally:
        conn.close()


def submit_mock_test(h, user, body, query, params):
    answers = body.get("answers")
    if not isinstance(answers, list):
        raise ValueError("answers must be a list")
    conn = _conn()
    try:
        own_row(conn, "learn_mock_tests", clean_int(params["id"], "id"), user["id"])
        qs = _public_questions(conn, int(params["id"]), hide_answers=False)
        correct = 0
        detail = []
        for i, q in enumerate(qs):
            given = answers[i] if i < len(answers) else None
            is_ok = (given == q["answer_index"])
            correct += 1 if is_ok else 0
            detail.append({"question_id": q["id"], "given": given,
                           "correct_index": q["answer_index"], "is_correct": is_ok})
        return ok({"score": correct, "total": len(qs), "detail": detail,
                   "note": "generated draft — check the answers yourself"})
    finally:
        conn.close()


def delete_mock_test(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "learn_mock_tests", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM learn_mock_questions WHERE test_id=?", (params["id"],))
        conn.execute("DELETE FROM learn_mock_tests WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- syllabus

def list_syllabus(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT * FROM learn_syllabus WHERE user_id=? ORDER BY subject, id",
            (user["id"],)).fetchall()
        items = row_dicts(rows)
        for it in items:
            it["pct"] = round(100.0 * it["done_parts"] / it["total_parts"], 1) if it["total_parts"] else 0.0
        return ok({"items": items})
    finally:
        conn.close()


def create_syllabus(h, user, body, query, params):
    subject = clean_str(body.get("subject"), 100, required=True, name="subject")
    chapter = clean_str(body.get("chapter"), 200, required=True, name="chapter")
    total = clean_int(body.get("total_parts"), "total_parts", minimum=1, maximum=1000, default=1)
    done = clean_int(body.get("done_parts"), "done_parts", minimum=0, maximum=total, default=0)
    exam_date = clean_date(body.get("exam_date"), "exam_date")
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO learn_syllabus (user_id, subject, chapter, total_parts, done_parts, exam_date) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], subject, chapter, total, done, exam_date))
        conn.commit()
        row = conn.execute("SELECT * FROM learn_syllabus WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def update_syllabus(h, user, body, query, params):
    conn = _conn()
    try:
        item = own_row(conn, "learn_syllabus", clean_int(params["id"], "id"), user["id"])
        done = clean_int(body.get("done_parts"), "done_parts", minimum=0,
                         maximum=item["total_parts"], default=item["done_parts"])
        total = clean_int(body.get("total_parts"), "total_parts", minimum=1,
                          maximum=1000, default=item["total_parts"])
        done = min(done, total)
        conn.execute("UPDATE learn_syllabus SET done_parts=?, total_parts=? WHERE id=?",
                     (done, total, item["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM learn_syllabus WHERE id=?", (item["id"],)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_syllabus(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "learn_syllabus", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM learn_syllabus WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def study_plan(h, user, body, query, params):
    exam_date = clean_date((query.get("exam_date", [""])[0]), "exam_date", required=True)
    subject = (query.get("subject", [""])[0] or "").strip()
    exam = datetime.strptime(exam_date, "%Y-%m-%d").date()
    days_left = (exam - date.today()).days
    if days_left < 0:
        raise ValueError("exam date is in the past")
    conn = _conn()
    try:
        if subject:
            rows = conn.execute(
                "SELECT * FROM learn_syllabus WHERE user_id=? AND subject=? AND done_parts<total_parts ORDER BY id",
                (user["id"], subject)).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM learn_syllabus WHERE user_id=? AND done_parts<total_parts ORDER BY subject, id",
                (user["id"],)).fetchall()
        chapters = row_dicts(rows)
        plan = []
        if chapters and days_left > 0:
            study_days = max(1, days_left - (2 if days_left >= 7 else 0))  # last 2 days = revision
            per_day = max(1, -(-len(chapters) // study_days))
            d = date.today()
            for i in range(0, len(chapters), per_day):
                chunk = chapters[i:i + per_day]
                plan.append({"date": (d + timedelta(days=len(plan))).isoformat(),
                             "chapters": ["%s — %s" % (c["subject"], c["chapter"]) for c in chunk]})
            if days_left >= 7:
                plan.append({"date": (exam - timedelta(days=1)).isoformat(),
                             "chapters": ["Revision — all chapters / রিভিশন"]})
        return ok({"exam_date": exam_date, "days_left": days_left,
                   "remaining_chapters": len(chapters), "plan": plan,
                   "note": "Plan generated from YOUR exam date and YOUR chapters only — adjust it yourself. / "
                           "পরিকল্পনাটি শুধু আপনার দেওয়া তারিখ ও অধ্যায় থেকে তৈরি।"})
    finally:
        conn.close()


# ---------------------------------------------------------------- study sessions

def list_sessions(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT * FROM learn_sessions WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        total = conn.execute("SELECT COALESCE(SUM(minutes),0) s FROM learn_sessions WHERE user_id=?",
                             (user["id"],)).fetchone()["s"]
        return ok({"items": row_dicts(rows), "total_minutes": total})
    finally:
        conn.close()


def create_session(h, user, body, query, params):
    subject = clean_str(body.get("subject"), 100, name="subject")
    minutes = clean_int(body.get("minutes"), "minutes", minimum=1, maximum=1440)
    note = clean_str(body.get("note"), 500, name="note")
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO learn_sessions (user_id, subject, minutes, note) VALUES (?, ?, ?, ?)",
            (user["id"], subject, minutes, note))
        conn.commit()
        row = conn.execute("SELECT * FROM learn_sessions WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"session": dict(row)}, 201)
    finally:
        conn.close()


def delete_session(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "learn_sessions", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM learn_sessions WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


ROUTES = [
    # --- fix round 2 (feature 061): study-plan generator ---
    ("POST", "/api/v2/learn/study-plan", "generate_study_plan"),
    # --- v3 additions (specific routes first) ---
    ("GET", "/api/v2/learn/assignments", "list_assignments"),
    ("POST", "/api/v2/learn/assignments", "create_assignment"),
    ("GET", "/api/v2/learn/assignments/{id}", "get_assignment"),
    ("PUT", "/api/v2/learn/assignments/{id}", "update_assignment"),
    ("DELETE", "/api/v2/learn/assignments/{id}", "delete_assignment"),
    ("POST", "/api/v2/learn/assignments/{id}/steps/{step_idx}/toggle", "toggle_assignment_step"),
    ("POST", "/api/v2/learn/assignments/{id}/remind", "remind_assignment"),
    ("GET", "/api/v2/learn/lang/daily", "lang_daily"),
    ("GET", "/api/v2/learn/lang/weekly", "lang_weekly"),
    ("GET", "/api/v2/learn/lang/words", "list_lang_words"),
    ("POST", "/api/v2/learn/lang/words", "create_lang_word"),
    ("DELETE", "/api/v2/learn/lang/words/{id}", "delete_lang_word"),
    ("POST", "/api/v2/learn/lang/attempt", "lang_attempt"),
    ("GET", "/api/v2/learn/books", "list_books"),
    ("POST", "/api/v2/learn/books", "create_book"),
    ("GET", "/api/v2/learn/books/{id}", "get_book"),
    ("PUT", "/api/v2/learn/books/{id}", "update_book"),
    ("DELETE", "/api/v2/learn/books/{id}", "delete_book"),
    ("GET", "/api/v2/learn/books/{id}/chapters", "list_book_chapters"),
    ("POST", "/api/v2/learn/books/{id}/chapters", "add_book_chapter"),
    ("POST", "/api/v2/learn/books/{id}/summarise", "summarise_book_text"),
    ("GET", "/api/v2/learn/courses/compare", "compare_courses"),
    ("GET", "/api/v2/learn/courses/directory", "course_directory"),
    ("GET", "/api/v2/learn/courses/top-3", "course_top3"),
    ("GET", "/api/v2/learn/lectures/directory", "lecture_directory"),
    ("POST", "/api/v2/learn/lectures/directory/{idx}/save", "lecture_save"),
    ("GET", "/api/v2/learn/courses", "list_courses"),
    ("POST", "/api/v2/learn/courses", "create_course"),
    ("PUT", "/api/v2/learn/courses/{id}", "update_course"),
    ("DELETE", "/api/v2/learn/courses/{id}", "delete_course"),
    ("GET", "/api/v2/learn/papers", "list_papers"),
    ("POST", "/api/v2/learn/papers", "create_paper"),
    ("GET", "/api/v2/learn/papers/{id}", "get_paper"),
    ("PUT", "/api/v2/learn/papers/{id}", "update_paper"),
    ("DELETE", "/api/v2/learn/papers/{id}", "delete_paper"),
    ("POST", "/api/v2/learn/papers/{id}/explain", "explain_paper"),
    ("GET", "/api/v2/learn/children", "list_children"),
    ("POST", "/api/v2/learn/children", "create_child"),
    ("GET", "/api/v2/learn/children/{id}", "get_child"),
    ("DELETE", "/api/v2/learn/children/{id}", "delete_child"),
    ("POST", "/api/v2/learn/children/{id}/logs", "add_child_log"),
    ("GET", "/api/v2/learn/children/{id}/report", "child_report"),
    ("GET", "/api/v2/learn/roadmaps", "list_roadmaps"),
    ("POST", "/api/v2/learn/roadmaps", "create_roadmap"),
    ("DELETE", "/api/v2/learn/roadmaps/{id}", "delete_roadmap"),
    ("POST", "/api/v2/learn/roadmaps/{id}/steps", "add_roadmap_step"),
    ("POST", "/api/v2/learn/roadmaps/{id}/steps/{step_id}/toggle", "toggle_roadmap_step"),
    ("GET", "/api/v2/learn/lectures", "list_lectures"),
    ("POST", "/api/v2/learn/lectures", "create_lecture"),
    ("GET", "/api/v2/learn/lectures/{id}", "get_lecture"),
    ("DELETE", "/api/v2/learn/lectures/{id}", "delete_lecture"),
    ("POST", "/api/v2/learn/lectures/{id}/transcript", "lecture_transcript"),
    ("GET", "/api/v2/learn/lectures/{id}/quiz", "lecture_quiz"),
    ("POST", "/api/v2/learn/check-text", "check_text"),
    ("GET", "/api/v2/learn/math/practice", "math_practice"),
    ("POST", "/api/v2/learn/math/solve", "math_solve"),
    ("GET", "/api/v2/learn/exams", "list_exams"),
    ("POST", "/api/v2/learn/exams", "create_exam"),
    ("GET", "/api/v2/learn/exams/{id}/plan", "exam_plan"),
    ("PUT", "/api/v2/learn/exams/{id}", "update_exam"),
    ("DELETE", "/api/v2/learn/exams/{id}", "delete_exam"),
    ("GET", "/api/v2/learn/slides", "list_slides"),
    ("POST", "/api/v2/learn/slides", "create_slides"),
    ("GET", "/api/v2/learn/slides/{id}", "get_slides"),
    ("DELETE", "/api/v2/learn/slides/{id}", "delete_slides"),
    ("POST", "/api/v2/learn/slides/{id}/items", "add_slide_item"),
    ("GET", "/api/v2/learn/slides/{id}/export", "export_slides"),
    ("GET", "/api/v2/learn/thesis", "list_thesis"),
    ("POST", "/api/v2/learn/thesis", "create_thesis"),
    ("GET", "/api/v2/learn/thesis/{id}/outline", "thesis_outline"),
    ("DELETE", "/api/v2/learn/thesis/{id}", "delete_thesis"),
    ("POST", "/api/v2/learn/thesis/{id}/references", "add_thesis_ref"),
    ("POST", "/api/v2/learn/kids-stories/generate", "generate_kids_story"),
    ("GET", "/api/v2/learn/kids-stories", "list_kids_stories"),
    ("GET", "/api/v2/learn/kids-stories/{id}/quiz", "kids_story_quiz"),
    ("GET", "/api/v2/learn/classes/upcoming", "classes_upcoming"),
    ("GET", "/api/v2/learn/classes", "list_classes"),
    ("POST", "/api/v2/learn/classes", "create_class"),
    ("DELETE", "/api/v2/learn/classes/{id}", "delete_class"),
    ("POST", "/api/v2/learn/classes/{id}/remind", "remind_class"),
    ("GET", "/api/v2/learn/certificates/expiring", "certificates_expiring"),
    ("POST", "/api/v2/learn/certificates/remind-all", "remind_certificates"),
    ("GET", "/api/v2/learn/certificates", "list_certificates"),
    ("POST", "/api/v2/learn/certificates", "create_certificate"),
    ("DELETE", "/api/v2/learn/certificates/{id}", "delete_certificate"),
    ("GET", "/api/v2/learn/videos", "list_videos"),
    ("POST", "/api/v2/learn/videos", "create_video"),
    ("PUT", "/api/v2/learn/videos/{id}", "update_video"),
    ("DELETE", "/api/v2/learn/videos/{id}", "delete_video"),
    ("GET", "/api/v2/learn/competitions", "list_competitions"),
    ("POST", "/api/v2/learn/competitions", "create_competition"),
    ("GET", "/api/v2/learn/competitions/{id}/daily-quiz", "competition_quiz"),
    ("DELETE", "/api/v2/learn/competitions/{id}", "delete_competition"),
    ("GET", "/api/v2/learn/tech-notes", "list_tech_notes"),
    ("POST", "/api/v2/learn/tech-notes", "create_tech_note"),
    ("DELETE", "/api/v2/learn/tech-notes/{id}", "delete_tech_note"),
    ("GET", "/api/v2/learn/scholarships/summary", "scholarship_summary"),
    ("GET", "/api/v2/learn/scholarships", "list_scholarships"),
    ("POST", "/api/v2/learn/scholarships", "create_scholarship"),
    ("DELETE", "/api/v2/learn/scholarships/{id}", "delete_scholarship"),
    ("GET", "/api/v2/learn/edu-costs", "list_edu_costs"),
    ("POST", "/api/v2/learn/edu-costs", "create_edu_cost"),
    ("DELETE", "/api/v2/learn/edu-costs/{id}", "delete_edu_cost"),
    ("GET", "/api/v2/learn/summary", "summary"),
    ("GET", "/api/v2/learn/decks", "list_decks"),
    ("POST", "/api/v2/learn/decks", "create_deck"),
    ("DELETE", "/api/v2/learn/decks/{id}", "delete_deck"),
    ("GET", "/api/v2/learn/decks/{id}/cards", "list_cards"),
    ("POST", "/api/v2/learn/decks/{id}/cards", "create_card"),
    ("GET", "/api/v2/learn/decks/{id}/due", "due_cards"),
    ("POST", "/api/v2/learn/cards/{id}/review", "review_card"),
    ("DELETE", "/api/v2/learn/cards/{id}", "delete_card"),
    ("GET", "/api/v2/learn/notes", "list_notes"),
    ("POST", "/api/v2/learn/notes", "create_note"),
    ("GET", "/api/v2/learn/notes/{id}", "get_note"),
    ("PUT", "/api/v2/learn/notes/{id}", "update_note"),
    ("DELETE", "/api/v2/learn/notes/{id}", "delete_note"),
    ("GET", "/api/v2/learn/mock-tests", "list_mock_tests"),
    ("POST", "/api/v2/learn/mock-tests", "create_mock_test"),
    ("GET", "/api/v2/learn/mock-tests/{id}", "get_mock_test"),
    ("POST", "/api/v2/learn/mock-tests/{id}/submit", "submit_mock_test"),
    ("DELETE", "/api/v2/learn/mock-tests/{id}", "delete_mock_test"),
    ("GET", "/api/v2/learn/syllabus", "list_syllabus"),
    ("POST", "/api/v2/learn/syllabus", "create_syllabus"),
    ("PUT", "/api/v2/learn/syllabus/{id}", "update_syllabus"),
    ("DELETE", "/api/v2/learn/syllabus/{id}", "delete_syllabus"),
    ("GET", "/api/v2/learn/plan", "study_plan"),
    ("GET", "/api/v2/learn/sessions", "list_sessions"),
    ("POST", "/api/v2/learn/sessions", "create_session"),
    ("DELETE", "/api/v2/learn/sessions/{id}", "delete_session"),
]

# ---------------------------------------------------------------- AI intents

AI_INTENTS = [
    {"name": "learn_flashcard_add", "bn": ["ফ্ল্যাশকার্ড", "ফ্ল্যাশ কার্ড"],
     "en": ["flashcard", "flash card"], "fn": "ai_flashcard_add"},
    {"name": "learn_mock_create", "bn": ["মক টেস্ট"],
     "en": ["mock test"], "fn": "ai_mock_create"},
    {"name": "learn_study_plan", "bn": ["পাঠ পরিকল্পনা"],
     "en": ["study plan"], "fn": "ai_study_plan"},
    {"name": "learn_assignment_add", "bn": ["স্কুলের কাজ যোগ", "ক্লাসের কাজ যোগ", "ক্লাসওয়ার্ক"],
     "en": ["add a school task", "school task", "add classwork", "classwork", "track classwork"],
     "fn": "ai_assignment_add"},
    {"name": "learn_lang_word_add", "bn": ["নতুন শব্দ যোগ", "শব্দ যোগ"],
     "en": ["add a word", "new word", "add word"], "fn": "ai_lang_word_add"},
]


def ai_flashcard_add(conn, user_id, message, lang):
    m = re.search(r"front\s*:\s*(.+?)\s+back\s*:\s*(.+)$", message, re.I | re.S)
    if not m:
        return {"intent": "learn_flashcard_add",
                "reply": "ফ্ল্যাশকার্ড বানাতে এভাবে লিখুন: make a flashcard front: প্রশ্ন back: উত্তর\n"
                         "Write it like: make a flashcard front: question back: answer",
                "sources": [], "preview": None}
    front, back = m.group(1).strip(), m.group(2).strip()
    if not front or not back:
        return None
    summary = "ফ্ল্যাশকার্ড: %s → %s" % (front[:80], back[:80]) if lang == "bn" else "Flashcard: %s → %s" % (front[:80], back[:80])
    return {"intent": "learn_flashcard_add",
            "reply": "এই ফ্ল্যাশকার্ডটি বানাব? অনুমোদন দিলে তৈরি হবে।\nShall I create this flashcard? It will be created once you approve.",
            "sources": [],
            "preview": {"kind": "learn_flashcard_create", "summary": summary,
                        "payload": {"front": front, "back": back, "deck_title": "AI Flashcards"}}}


def ai_mock_create(conn, user_id, message, lang):
    return {"intent": "learn_mock_create",
            "reply": "আপনার নোট থেকে একটি মক টেস্টের খসড়া বানাব? উত্তরগুলো নিজে যাচাই করবেন।\n"
                     "Shall I build a mock-test draft from your own notes? Please check the answers yourself.",
            "sources": [],
            "preview": {"kind": "learn_mock_create", "summary": "Mock test from your notes / আপনার নোট থেকে মক টেস্ট",
                        "payload": {"title": "Mock Test"}}}


def ai_study_plan(conn, user_id, message, lang):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", message)
    if not m:
        return {"intent": "learn_study_plan",
                "reply": "পরীক্ষার তারিখ দিন (YYYY-MM-DD), যেমন: study plan exam 2026-12-20\n"
                         "Give your exam date (YYYY-MM-DD), e.g. study plan exam 2026-12-20",
                "sources": [], "preview": None}
    exam_date = m.group(1)
    try:
        exam = datetime.strptime(exam_date, "%Y-%m-%d").date()
    except ValueError:
        return None
    days_left = (exam - date.today()).days
    if days_left < 0:
        return None
    rows = conn.execute(
        "SELECT * FROM learn_syllabus WHERE user_id=? AND done_parts<total_parts ORDER BY id",
        (user_id,)).fetchall()
    left = len(rows)
    reply = ("পরীক্ষা %s — বাকি %d দিন, বাকি অধ্যায় %dটি। প্রতিদিন প্রায় %sটি অধ্যায় শেষ করুন, শেষ ২ দিন রিভিশন। "
             "এটি শুধু আপনার দেওয়া তথ্য থেকে তৈরি পরিকল্পনা।" % (exam_date, days_left, left, max(1, -(-left // max(1, days_left))) if left else 0)
             if lang == "bn" else
             "Exam %s — %d days left, %d chapters remaining. Finish about %s chapter(s) a day, last 2 days for revision. "
             "This plan is built only from the date and chapters you entered." % (exam_date, days_left, left, max(1, -(-left // max(1, days_left))) if left else 0))
    return {"intent": "learn_study_plan", "reply": reply, "sources": [], "preview": None}


def _exec_flashcard_create(conn, user, payload):
    front = clean_str(payload.get("front"), 1000, required=True, name="front")
    back = clean_str(payload.get("back"), 2000, required=True, name="back")
    title = clean_str(payload.get("deck_title"), 200, name="deck_title") or "AI Flashcards"
    row = conn.execute("SELECT id FROM learn_decks WHERE user_id=? AND title=?",
                       (user["id"], title)).fetchone()
    if row:
        deck_id = row["id"]
    else:
        deck_id = conn.execute(
            "INSERT INTO learn_decks (user_id, title, subject) VALUES (?, ?, '')",
            (user["id"], title)).lastrowid
    cur = conn.execute(
        "INSERT INTO learn_cards (user_id, deck_id, front, back) VALUES (?, ?, ?, ?)",
        (user["id"], deck_id, front, back))
    return {"card_id": cur.lastrowid, "deck_id": deck_id}


def _exec_mock_create(conn, user, payload):
    title = clean_str(payload.get("title"), 200, name="title") or "Mock Test"
    rows = conn.execute("SELECT * FROM learn_notes WHERE user_id=? ORDER BY id DESC LIMIT 20",
                        (user["id"],)).fetchall()
    questions, error = gen_mcq_from_notes(row_dicts(rows))
    if error:
        raise ValueError(error)
    tid = _save_mock(conn, user["id"], title, questions)
    return {"test_id": tid, "questions": len(questions),
            "note": "generated draft — check the answers yourself"}


PREVIEW_EXECUTORS = {
    "learn_flashcard_create": _exec_flashcard_create,
    "learn_mock_create": _exec_mock_create,
}


# ================= v3 additions =================
# Features 252, 255-261, 263-270, 272-275. Honesty rules:
# - No live course/job/exam portal, no OCR, no speech-to-text locally:
#   those halves are labelled clearly in the UI/report; the local half
#   (trackers, checklists, drafts, user-entered records, template
#   generation from the user's own data) is fully working.
# - No exam dates, cut-marks, fees, deadlines, visa/tax rules or
#   scholarship amounts are ever invented: every official value is
#   user-entered only, labelled as such.
import ast as _ast
import json as _json
import re as _re
from datetime import datetime as _datetime
from datetime import timedelta as _td

from modules._common import schedule_job as _schedule_job

ASSIGNMENT_STATUSES = ("todo", "doing", "done")
BOOK_STATUSES = ("reading", "finished", "want_to_read")
COURSE_LEVELS = ("beginner", "intermediate", "advanced")
COURSE_STATUSES = ("saved", "enrolled", "finished", "dropped")
EXAM_TYPES = ("job", "admission", "other")
EXAM_STATUSES = ("planned", "applied", "done")
VIDEO_DIFFS = ("easy", "medium", "hard")
SCHOLARSHIP_STATUSES = ("saved", "applied", "won", "rejected")
EDU_COST_CATS = ("tuition", "books", "transport", "hostel", "exam_fee", "other")

# Starter English vocabulary (general knowledge, labelled as a starter
# pack — the user adds their own words too). 255.
STARTER_WORDS = [
    ("achieve", "অর্জন করা", "She achieved her goal."),
    ("brave", "সাহসী", "The brave boy helped his friend."),
    ("curious", "কৌতূহলী", "Curious children ask many questions."),
    ("decide", "সিদ্ধান্ত নেওয়া", "I need to decide today."),
    ("effort", "প্রচেষ্টা", "Hard work and effort bring success."),
    ("faithful", "বিশ্বস্ত", "He is a faithful friend."),
    ("generous", "উদার", "She is generous with her time."),
    ("honest", "সৎ", "Always be honest."),
    ("improve", "উন্নতি করা", "Practice will improve your English."),
    ("journey", "যাত্রা", "Learning is a long journey."),
    ("knowledge", "জ্ঞান", "Knowledge is power."),
    ("listen", "শোনা", "Listen carefully to your teacher."),
    ("mistake", "ভুল", "Learn from your mistake."),
    ("necessary", "প্রয়োজনীয়", "Water is necessary for life."),
    ("opportunity", "সুযোগ", "Grab every opportunity to learn."),
    ("patient", "ধৈর্যশীল", "Be patient with yourself."),
    ("question", "প্রশ্ন", "Ask a question if you do not understand."),
    ("remember", "মনে রাখা", "Remember to revise every day."),
    ("success", "সাফল্য", "Success comes with patience."),
    ("teacher", "শিক্ষক", "My teacher explains things clearly."),
    ("understand", "বোঝা", "I understand the lesson now."),
    ("valuable", "মূল্যবান", "Time is valuable."),
    ("wisdom", "জ্ঞান/প্রজ্ঞা", "Wisdom comes from experience."),
    ("yesterday", "গতকাল", "Yesterday I studied for two hours."),
]


def _jl(s, default=None):
    try:
        v = _json.loads(s or "")
        return v if v is not None else (default if default is not None else [])
    except (ValueError, TypeError):
        return default if default is not None else []


def _jd(v):
    return _json.dumps(v, ensure_ascii=False)


def _own2(conn, table, user_id, params, key="id"):
    return own_row(conn, table, clean_int(params.get(key), key, minimum=1), user_id)


def _row_get(conn, table, rid):
    return dict(conn.execute("SELECT * FROM %s WHERE id=?" % table, (rid,)).fetchone())


def _insert(conn, table, data):
    cols = ", ".join(data.keys())
    ph = ", ".join("?" * len(data))
    cur = conn.execute("INSERT INTO %s (%s) VALUES (%s)" % (table, cols, ph),
                       tuple(data.values()))
    return cur.lastrowid


def _steps_from_body(body):
    steps = body.get("steps")
    if steps is None:
        return []
    if isinstance(steps, str):
        return [{"title": s.strip(), "done": False}
                for s in steps.splitlines() if s.strip()][:20]
    if isinstance(steps, list):
        out = []
        for s in steps[:20]:
            if isinstance(s, str):
                out.append({"title": clean_str(s, 200, name="step"), "done": False})
            elif isinstance(s, dict):
                out.append({"title": clean_str(s.get("title"), 200, name="step"),
                            "done": bool(s.get("done"))})
        return out
    raise ValueError("steps must be text or a list")


def _str_list(body, key, max_n=20, max_len=200):
    v = body.get(key)
    if v is None:
        return []
    if isinstance(v, str):
        return [s.strip() for s in v.splitlines() if s.strip()][:max_n]
    if isinstance(v, list):
        return [clean_str(s, max_len, name=key) for s in v[:max_n]]
    raise ValueError("%s must be text or a list" % key)


def _remind(conn, user_id, title, due_at):
    conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                 (user_id, title, due_at))
    audit_action(conn, user_id, "learn_scheduled_reminder", title[:200])


# ---------------- 252 assignments ----------------

def list_assignments(h, user, body, query, params):
    limit, offset = page_params(query)
    status = (query.get("status") or [""])[0]
    conn = _conn()
    try:
        sql = "SELECT * FROM learn_assignments WHERE user_id=?"
        args = [user["id"]]
        if status in ASSIGNMENT_STATUSES:
            sql += " AND status=?"
            args.append(status)
        sql += " ORDER BY due_date IS NULL, due_date, id DESC LIMIT ? OFFSET ?"
        args.extend([limit, offset])
        rows = conn.execute(sql, args).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["steps"] = _jl(d["steps"])
            d["days_left"] = None
            if d.get("due_date"):
                try:
                    d["days_left"] = (_datetime.strptime(d["due_date"], "%Y-%m-%d").date()
                                      - date.today()).days
                except ValueError:
                    pass
            items.append(d)
        return ok({"items": items,
                   "note_bn": "জমার তারিখ ও ধাপগুলো আপনার নিজের লেখা। ছবি/PDF থেকে তারিখ বের করা যায় না — তা হাতে লিখুন।",
                   "note_en": "Due dates and steps are your own entries. Dates cannot be read from a photo/PDF here — type them in."})
    finally:
        conn.close()


def create_assignment(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    subject = clean_str(body.get("subject"), 100, name="subject")
    due = clean_date(body.get("due_date"), "due_date")
    status = clean_enum(body.get("status"), ASSIGNMENT_STATUSES, "status", default="todo")
    source = clean_str(body.get("source_note"), 500, name="source_note")
    conn = _conn()
    try:
        rid = _insert(conn, "learn_assignments",
                      {"user_id": user["id"], "subject": subject, "title": title,
                       "due_date": due, "steps": _jd(_steps_from_body(body)),
                       "status": status, "source_note": source})
        conn.commit()
        d = _row_get(conn, "learn_assignments", rid)
        d["steps"] = _jl(d["steps"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def get_assignment(h, user, body, query, params):
    conn = _conn()
    try:
        d = _own2(conn, "learn_assignments", user["id"], params)
        d["steps"] = _jl(d["steps"])
        return ok({"item": d})
    finally:
        conn.close()


def update_assignment(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_assignments", user["id"], params)
        title = clean_str(body.get("title"), 200, name="title") or row["title"]
        subject = clean_str(body.get("subject"), 100, name="subject") if body.get("subject") is not None else row["subject"]
        due = clean_date(body.get("due_date"), "due_date") if body.get("due_date") is not None else row["due_date"]
        status = clean_enum(body.get("status"), ASSIGNMENT_STATUSES, "status", default=row["status"])
        source = clean_str(body.get("source_note"), 500, name="source_note") if body.get("source_note") is not None else row["source_note"]
        steps = _jd(_steps_from_body(body)) if body.get("steps") is not None else row["steps"]
        conn.execute("UPDATE learn_assignments SET title=?, subject=?, due_date=?, status=?,"
                     " source_note=?, steps=? WHERE id=?",
                     (title, subject, due, status, source, steps, row["id"]))
        conn.commit()
        d = _row_get(conn, "learn_assignments", row["id"])
        d["steps"] = _jl(d["steps"])
        return ok({"item": d})
    finally:
        conn.close()


def delete_assignment(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_assignments", user["id"], params)
        conn.execute("DELETE FROM learn_assignments WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def toggle_assignment_step(h, user, body, query, params):
    idx = clean_int(params.get("step_idx"), "step_idx", minimum=0)
    conn = _conn()
    try:
        row = _own2(conn, "learn_assignments", user["id"], params)
        steps = _jl(row["steps"])
        if idx >= len(steps):
            raise ValueError("step not found")
        steps[idx]["done"] = not steps[idx].get("done")
        conn.execute("UPDATE learn_assignments SET steps=? WHERE id=?",
                     (_jd(steps), row["id"]))
        if all(s.get("done") for s in steps) and steps:
            conn.execute("UPDATE learn_assignments SET status='done' WHERE id=?", (row["id"],))
        conn.commit()
        d = _row_get(conn, "learn_assignments", row["id"])
        d["steps"] = _jl(d["steps"])
        return ok({"item": d})
    finally:
        conn.close()


def remind_assignment(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_assignments", user["id"], params)
        if not row["due_date"]:
            raise ValueError("set a due date first")
        run_date = _datetime.strptime(row["due_date"], "%Y-%m-%d").date() - _td(days=2)
        if run_date < date.today():
            raise ValueError("due date is too soon — cannot schedule a reminder")
        job_id = _schedule_job(conn, user["id"], "learn_assignment_reminder",
                               {"assignment_id": row["id"], "title": row["title"],
                                "due_date": row["due_date"]},
                               run_date.isoformat() + " 09:00:00", "once")
        conn.commit()
        return ok({"job_id": job_id, "run_at": run_date.isoformat() + " 09:00:00",
                   "note_bn": "জমার ২ দিন আগে রিমাইন্ডার আসবে — শুধু আপনার রিমাইন্ডার তালিকায়।",
                   "note_en": "Reminder fires 2 days before the due date — in your reminders list only."})
    finally:
        conn.close()


# ---------------- 255 language practice ----------------

def _seed_words(conn, user_id):
    if conn.execute("SELECT COUNT(*) FROM learn_lang_words WHERE user_id=?",
                    (user_id,)).fetchone()[0] == 0:
        for w, m, ex in STARTER_WORDS:
            conn.execute("INSERT INTO learn_lang_words (user_id, lang, word, meaning, example)"
                         " VALUES (?, 'en', ?, ?, ?)", (user_id, w, m, ex))
        conn.commit()


def list_lang_words(h, user, body, query, params):
    conn = _conn()
    try:
        _seed_words(conn, user["id"])
        rows = conn.execute("SELECT * FROM learn_lang_words WHERE user_id=? ORDER BY id",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "শুরুর শব্দের তালিকাটি দেওয়া আছে — নিজের শব্দও যোগ করতে পারেন।",
                   "note_en": "A starter word list is included — add your own words too."})
    finally:
        conn.close()


def create_lang_word(h, user, body, query, params):
    word = clean_str(body.get("word"), 100, required=True, name="word")
    meaning = clean_str(body.get("meaning"), 300, required=True, name="meaning")
    example = clean_str(body.get("example"), 500, name="example")
    lang = clean_enum(body.get("lang"), ("en", "bn", "ar", "other"), "lang", default="en")
    level = clean_enum(body.get("level"), ("beginner", "intermediate", "advanced"),
                       "level", default="beginner")
    conn = _conn()
    try:
        # Seed the starter list first: otherwise a user whose first
        # word is created here has count==1, the list endpoint then
        # never seeds (it only seeds at count 0), and the list shows
        # just that one word until it is deleted (255-wordlist-delete:
        # counts 1 before / 24 after).
        _seed_words(conn, user["id"])
        rid = _insert(conn, "learn_lang_words",
                      {"user_id": user["id"], "lang": lang, "word": word,
                       "meaning": meaning, "example": example, "level": level})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_lang_words", rid)}, 201)
    finally:
        conn.close()


def delete_lang_word(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_lang_words", user["id"], params)
        conn.execute("DELETE FROM learn_lang_attempts WHERE word_id=?", (row["id"],))
        conn.execute("DELETE FROM learn_lang_words WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def lang_daily(h, user, body, query, params):
    """10 words for today: unmastered first, shuffled. No audio/pronunciation
    checking locally — that needs a speech service (Phase 3)."""
    conn = _conn()
    try:
        _seed_words(conn, user["id"])
        rows = conn.execute(
            "SELECT * FROM learn_lang_words WHERE user_id=? AND mastered=0 ORDER BY id",
            (user["id"],)).fetchall()
        items = row_dicts(rows)
        # Seeded shuffle, not the global RNG: the same user on the same
        # day must get the same 10 words (255-daily-stable), while a
        # new day (or a different user) gets a different set.
        import datetime as _dt
        _rng = random.Random("%d:%s" % (user["id"], _dt.date.today().isoformat()))
        _rng.shuffle(items)
        picked = items[:10]
        if len(picked) < 10:
            done = conn.execute(
                "SELECT * FROM learn_lang_words WHERE user_id=? AND mastered=1 ORDER BY id",
                (user["id"],)).fetchall()
            picked += row_dicts(done)[: 10 - len(picked)]
        return ok({"words": [{**w, "answer": w["meaning"]} for w in picked],
                   "note_bn": "প্রতিদিন ১০টি শব্দ — অর্থ মনে করে উত্তর দিন। উচ্চারণ যাচাই এখানে হয় না।",
                   "note_en": "10 words a day — recall the meaning. Pronunciation checking is not available locally."})
    finally:
        conn.close()


def lang_attempt(h, user, body, query, params):
    word_id = clean_int(body.get("word_id"), "word_id", minimum=1)
    correct = body.get("correct")
    if not isinstance(correct, bool):
        raise ValueError("correct must be true/false")
    conn = _conn()
    try:
        row = own_row(conn, "learn_lang_words", word_id, user["id"])
        conn.execute("INSERT INTO learn_lang_attempts (user_id, word_id, correct) VALUES (?, ?, ?)",
                     (user["id"], word_id, 1 if correct else 0))
        if correct:
            n = conn.execute("SELECT COUNT(*) FROM learn_lang_attempts WHERE word_id=? AND correct=1",
                             (word_id,)).fetchone()[0]
            if n >= 3:
                conn.execute("UPDATE learn_lang_words SET mastered=1 WHERE id=?", (word_id,))
        conn.commit()
        return ok({"word_id": word_id, "correct": correct,
                   "mastered": _row_get(conn, "learn_lang_words", word_id)["mastered"] == 1})
    finally:
        conn.close()


def lang_weekly(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT date(created_at) d, COUNT(*) total, SUM(correct) ok FROM learn_lang_attempts"
            " WHERE user_id=? AND date(created_at) >= date('now', '-6 days') GROUP BY d ORDER BY d",
            (user["id"],)).fetchall()
        total_words = conn.execute("SELECT COUNT(*) FROM learn_lang_words WHERE user_id=?",
                                   (user["id"],)).fetchone()[0]
        mastered = conn.execute("SELECT COUNT(*) FROM learn_lang_words WHERE user_id=? AND mastered=1",
                                (user["id"],)).fetchone()[0]
        return ok({"days": [{"date": r["d"], "attempts": r["total"], "correct": r["ok"] or 0}
                           for r in rows],
                   "total_words": total_words, "mastered": mastered})
    finally:
        conn.close()


# ---------------- 256 books ----------------

def list_books(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_books WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_book(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    author = clean_str(body.get("author"), 200, name="author")
    status = clean_enum(body.get("status"), BOOK_STATUSES, "status", default="reading")
    rating = clean_int(body.get("rating"), "rating", minimum=0, maximum=5, default=0)
    notes = clean_str(body.get("notes"), 2000, name="notes")
    conn = _conn()
    try:
        rid = _insert(conn, "learn_books",
                      {"user_id": user["id"], "title": title, "author": author,
                       "status": status, "rating": rating, "notes": notes})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_books", rid)}, 201)
    finally:
        conn.close()


def get_book(h, user, body, query, params):
    conn = _conn()
    try:
        return ok({"item": _own2(conn, "learn_books", user["id"], params)})
    finally:
        conn.close()


def update_book(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_books", user["id"], params)
        title = clean_str(body.get("title"), 200, name="title") or row["title"]
        author = clean_str(body.get("author"), 200, name="author") if body.get("author") is not None else row["author"]
        status = clean_enum(body.get("status"), BOOK_STATUSES, "status", default=row["status"])
        rating = clean_int(body.get("rating"), "rating", minimum=0, maximum=5, default=row["rating"])
        notes = clean_str(body.get("notes"), 2000, name="notes") if body.get("notes") is not None else row["notes"]
        conn.execute("UPDATE learn_books SET title=?, author=?, status=?, rating=?, notes=? WHERE id=?",
                     (title, author, status, rating, notes, row["id"]))
        conn.commit()
        return ok({"item": _row_get(conn, "learn_books", row["id"])})
    finally:
        conn.close()


def delete_book(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_books", user["id"], params)
        conn.execute("DELETE FROM learn_book_chapters WHERE book_id=?", (row["id"],))
        conn.execute("DELETE FROM learn_books WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def list_book_chapters(h, user, body, query, params):
    conn = _conn()
    try:
        book = _own2(conn, "learn_books", user["id"], params)
        rows = conn.execute("SELECT * FROM learn_book_chapters WHERE book_id=? ORDER BY id",
                            (book["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["key_points"] = _jl(d["key_points"])
            out.append(d)
        return ok({"book": book, "items": out})
    finally:
        conn.close()


def add_book_chapter(h, user, body, query, params):
    chapter = clean_str(body.get("chapter"), 200, required=True, name="chapter")
    s5 = clean_str(body.get("summary_5min"), 2000, name="summary_5min")
    sdetail = clean_str(body.get("summary_detail"), 5000, name="summary_detail")
    points = _str_list(body, "key_points")
    application = clean_str(body.get("application"), 2000, name="application")
    conn = _conn()
    try:
        book = _own2(conn, "learn_books", user["id"], params)
        rid = _insert(conn, "learn_book_chapters",
                      {"book_id": book["id"], "user_id": user["id"], "chapter": chapter,
                       "summary_5min": s5, "summary_detail": sdetail,
                       "key_points": _jd(points), "application": application})
        conn.commit()
        d = _row_get(conn, "learn_book_chapters", rid)
        d["key_points"] = _jl(d["key_points"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def summarise_book_text(h, user, body, query, params):
    """Extractive summary of text YOU paste (same honest method as docs).
    No book content is fetched from the internet."""
    text = clean_str(body.get("text"), 20000, required=True, name="text")
    n = clean_int(body.get("sentences"), "sentences", minimum=1, maximum=8, default=3)
    conn = _conn()
    try:
        _own2(conn, "learn_books", user["id"], params)
        sents = _sentences(text)
        if not sents:
            raise ValueError("no sentences found in the text")
        freq = {}
        for s in sents:
            for w in _WORD_RE.findall(s.lower()):
                freq[w] = freq.get(w, 0) + 1
        scored = sorted(((sum(freq.get(w, 0) for w in _WORD_RE.findall(s.lower())), i, s)
                         for i, s in enumerate(sents)), key=lambda x: (-x[0], x[1]))
        picked = sorted(scored[:n], key=lambda x: x[1])
        top = [s for _, _, s in picked]
        return ok({"summary": " ".join(top), "summary_5min": " ".join(top), "sentences": top, "kind": "extractive",
                   "note_bn": "আপনার দেওয়া লেখা থেকে নেওয়া বাক্য — নতুন করে লেখা নয়, ইন্টারনেট থেকে আনা নয়।",
                   "note_en": "Extractive — sentences copied from the text you pasted, not fetched online."})
    finally:
        conn.close()


# ---------------- 257 courses ----------------

def list_courses(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_courses WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "কোর্সের তথ্য আপনার নিজের লেখা — লাইভ কোর্স খোঁজা এখানে হয় না।",
                   "note_en": "Course details are your own entries — no live course search here."})
    finally:
        conn.close()


def create_course(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    platform = clean_str(body.get("platform"), 100, name="platform")
    subject = clean_str(body.get("subject"), 100, name="subject")
    price = body.get("price")
    price = None if price in (None, "") else clean_float(price, "price", minimum=0, maximum=1e9)
    dur = body.get("duration_hours")
    dur = None if dur in (None, "") else clean_float(dur, "duration_hours", minimum=0, maximum=10000)
    has_cert = 1 if body.get("has_certificate") else 0
    level = clean_enum(body.get("level"), COURSE_LEVELS, "level", default="beginner")
    status = clean_enum(body.get("status"), COURSE_STATUSES, "status", default="saved")
    deadline = clean_date(body.get("deadline"), "deadline")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = _conn()
    try:
        rid = _insert(conn, "learn_courses",
                      {"user_id": user["id"], "platform": platform, "title": title,
                       "subject": subject, "price": price, "duration_hours": dur,
                       "has_certificate": has_cert, "level": level, "status": status,
                       "deadline": deadline, "notes": notes})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_courses", rid)}, 201)
    finally:
        conn.close()


def update_course(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_courses", user["id"], params)
        title = clean_str(body.get("title"), 200, name="title") or row["title"]
        platform = clean_str(body.get("platform"), 100, name="platform") if body.get("platform") is not None else row["platform"]
        subject = clean_str(body.get("subject"), 100, name="subject") if body.get("subject") is not None else row["subject"]
        price = row["price"]
        if body.get("price") is not None:
            price = None if body.get("price") == "" else clean_float(body.get("price"), "price", minimum=0, maximum=1e9)
        level = clean_enum(body.get("level"), COURSE_LEVELS, "level", default=row["level"])
        status = clean_enum(body.get("status"), COURSE_STATUSES, "status", default=row["status"])
        deadline = clean_date(body.get("deadline"), "deadline") if body.get("deadline") is not None else row["deadline"]
        conn.execute("UPDATE learn_courses SET title=?, platform=?, subject=?, price=?, level=?,"
                     " status=?, deadline=? WHERE id=?",
                     (title, platform, subject, price, level, status, deadline, row["id"]))
        conn.commit()
        return ok({"item": _row_get(conn, "learn_courses", row["id"])})
    finally:
        conn.close()


def delete_course(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_courses", user["id"], params)
        conn.execute("DELETE FROM learn_courses WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def compare_courses(h, user, body, query, params):
    """Side-by-side comparison of YOUR saved courses, sorted by the
    user-entered price (cheapest first; no price = last)."""
    subject = (query.get("subject") or [""])[0]
    conn = _conn()
    try:
        if subject:
            rows = conn.execute("SELECT * FROM learn_courses WHERE user_id=? AND subject=?",
                                (user["id"], subject)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM learn_courses WHERE user_id=?",
                                (user["id"],)).fetchall()
        items = row_dicts(rows)
        for it in items:
            it["price_per_hour"] = (round(it["price"] / it["duration_hours"], 2)
                                    if it.get("price") is not None and it.get("duration_hours")
                                    else None)
        items.sort(key=lambda x: (x["price"] is None, x["price"] or 0))
        return ok({"items": items,
                   "note_bn": "দাম ও সময় আপনার নিজের লেখা — তুলনা শুধু সেগুলোর ভিত্তিতে।",
                   "note_en": "Prices and durations are your own entries — comparison uses only those."})
    finally:
        conn.close()


def _curated(filename):
    """Load a curated directory file (courses/lectures); [] if missing."""
    try:
        return db.load_json_data(filename).get(filename.split(".")[0], [])
    except Exception:
        return []


def course_directory(h, user, body, query, params):
    """257 — curated directory of stable, well-known course platforms.

    Prices are deliberately NOT listed (they change): each entry says only
    free / paid / free+paid. Your own saved courses (with your prices) are
    merged in and labelled as yours."""
    subject = (query.get("subject") or [""])[0].strip().lower()
    level = (query.get("level") or [""])[0].strip().lower()
    cost = (query.get("cost") or [""])[0].strip().lower()
    entries = _curated("courses.json")
    out = []
    for i, e in enumerate(entries):
        if subject and e.get("subject", "").lower() != subject:
            continue
        if level and e.get("level", "").lower() != level:
            continue
        if cost and e.get("cost", "").lower() != cost:
            continue
        d = dict(e)
        d["id"] = i
        d["source"] = "curated"
        out.append(d)
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_courses WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        mine = row_dicts(rows)
        if subject:
            mine = [m for m in mine if (m.get("subject") or "").lower() == subject]
        if level:
            mine = [m for m in mine if (m.get("level") or "").lower() == level]
        for m in mine:
            m["source"] = "yours"
            m["url"] = None
            out.append(m)
    finally:
        conn.close()
    return ok({"items": out,
               "note_bn": "এই তালিকা আগে থেকে সাজানো পরিচিত প্ল্যাটফর্মের — লাইভ কোর্স খোঁজা নয়। দাম দেওয়া নেই, ফ্রি/পেইড লেখা। বর্তমান দাম প্ল্যাটফর্মে দেখুন।",
               "note_en": "Curated directory of stable, well-known platforms — not a live course search. No prices are listed, only free/paid. Check the platform for the current price."})


def course_top3(h, user, body, query, params):
    """257 — best 3 by budget + level: free first, then your cheapest saved
    courses within budget. Paid directory entries have no price, so a budget
    can only rank them as 'check the site' — they never pretend a price."""
    subject = (query.get("subject") or [""])[0].strip().lower()
    level = (query.get("level") or [""])[0].strip().lower()
    budget = query.get("budget", [""])[0]
    budget = None if budget in (None, "") else clean_float(budget, "budget", minimum=0, maximum=1e9)
    entries = _curated("courses.json")
    free = [dict(e, source="curated") for e in entries
            if e.get("cost") == "free"
            and (not subject or e.get("subject", "").lower() == subject)
            and (not level or e.get("level", "").lower() == level)]
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_courses WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        mine = row_dicts(rows)
    finally:
        conn.close()
    if subject:
        mine = [m for m in mine if (m.get("subject") or "").lower() == subject]
    if level:
        mine = [m for m in mine if (m.get("level") or "").lower() == level]
    if budget is not None:
        mine = [m for m in mine if m.get("price") is None or m["price"] <= budget]
    mine.sort(key=lambda m: (m.get("price") is None, m.get("price") or 0))
    for m in mine:
        m["source"] = "yours"
        m["url"] = None
    ranked = free + mine
    top = ranked[:3]
    return ok({"top3": top,
               "note_bn": "ফ্রি কোর্স আগে, তারপর বাজেটের মধ্যে আপনার সবচেয়ে সস্তা কোর্স। পেইড প্ল্যাটফর্মের দাম এখানে নেই।",
               "note_en": "Free courses first, then your cheapest saved courses within budget. Paid platforms carry no price here."})


LEVEL_ORDER = {"beginner": 0, "intermediate": 1, "advanced": 2}


def lecture_directory(h, user, body, query, params):
    """272 — curated directory of stable video lecture series, ordered
    easy -> hard. Links go to the channel/course home page, never to a
    single video, so they stay valid."""
    subject = (query.get("subject") or [""])[0].strip().lower()
    level = (query.get("level") or [""])[0].strip().lower()
    entries = _curated("lectures.json")
    out = []
    for i, e in enumerate(entries):
        if subject and e.get("subject", "").lower() != subject:
            continue
        if level and e.get("level", "").lower() != level:
            continue
        d = dict(e)
        d["id"] = i
        out.append(d)
    out.sort(key=lambda e: LEVEL_ORDER.get(e.get("level", ""), 9))
    return ok({"items": out,
               "note_bn": "পরিচিত লেকচার সিরিজের তালিকা — লাইভ ভিডিও খোঁজা নয়। লিংক চ্যানেলের হোম পেজে যায়।",
               "note_en": "Curated directory of stable lecture series — not a live video search. Links go to the channel home page."})


def lecture_save(h, user, body, query, params):
    """272 — save a directory lecture into your own lecture list."""
    idx = clean_int(params.get("idx"), "idx", minimum=0)
    entries = _curated("lectures.json")
    if idx >= len(entries):
        raise ValueError("no lecture at that directory position")
    e = entries[idx]
    conn = _conn()
    try:
        rid = _insert(conn, "learn_lectures",
                      {"user_id": user["id"], "title": e["title"],
                       "subject": e.get("subject", ""),
                       "lecture_date": None, "duration_minutes": None,
                       "transcript": e.get("url", ""), "key_points": _jd([]),
                       "action_items": _jd([])})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_lectures", rid)}, 201)
    finally:
        conn.close()


# ---------------- 258 papers ----------------

def list_papers(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_papers WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_paper(h, user, body, query, params):
    title = clean_str(body.get("title"), 300, required=True, name="title")
    authors = clean_str(body.get("authors"), 300, name="authors")
    year = clean_int(body.get("year"), "year", minimum=1800, maximum=2100, default=None) if body.get("year") not in (None, "") else None
    conn = _conn()
    try:
        rid = _insert(conn, "learn_papers",
                      {"user_id": user["id"], "title": title, "authors": authors, "year": year,
                       "question": clean_str(body.get("question"), 2000, name="question"),
                       "method": clean_str(body.get("method"), 2000, name="method"),
                       "findings": clean_str(body.get("findings"), 5000, name="findings"),
                       "limitations": clean_str(body.get("limitations"), 2000, name="limitations"),
                       "references_text": clean_str(body.get("references_text"), 5000, name="references_text"),
                       "notes": clean_str(body.get("notes"), 2000, name="notes")})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_papers", rid)}, 201)
    finally:
        conn.close()


def get_paper(h, user, body, query, params):
    conn = _conn()
    try:
        return ok({"item": _own2(conn, "learn_papers", user["id"], params)})
    finally:
        conn.close()


def update_paper(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_papers", user["id"], params)
        fields = {}
        for k, mx in (("title", 300), ("authors", 300), ("question", 2000), ("method", 2000),
                      ("findings", 5000), ("limitations", 2000),
                      ("references_text", 5000), ("notes", 2000)):
            if body.get(k) is not None:
                fields[k] = clean_str(body.get(k), mx, name=k)
        if not fields:
            return ok({"item": row})
        sets = ", ".join("%s=?" % k for k in fields)
        conn.execute("UPDATE learn_papers SET %s WHERE id=?" % sets,
                     (*fields.values(), row["id"]))
        conn.commit()
        return ok({"item": _row_get(conn, "learn_papers", row["id"])})
    finally:
        conn.close()


def delete_paper(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_papers", user["id"], params)
        conn.execute("DELETE FROM learn_papers WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def explain_paper(h, user, body, query, params):
    """Explain text YOU paste: extractive key sentences + the longest
    words as a glossary hint list. No paper is fetched online."""
    text = clean_str(body.get("text"), 20000, required=True, name="text")
    conn = _conn()
    try:
        _own2(conn, "learn_papers", user["id"], params)
        sents = _sentences(text)
        if not sents:
            raise ValueError("no sentences found in the text")
        freq = {}
        for s in sents:
            for w in _WORD_RE.findall(s.lower()):
                freq[w] = freq.get(w, 0) + 1
        scored = sorted(((sum(freq.get(w, 0) for w in _WORD_RE.findall(s.lower())), i, s)
                         for i, s in enumerate(sents)), key=lambda x: (-x[0], x[1]))
        top = [s for _, _, s in sorted(scored[:5], key=lambda x: x[1])]
        words = sorted({w for w in _WORD_RE.findall(text) if len(w) >= 8},
                       key=len, reverse=True)[:15]
        return ok({"key_sentences": top, "long_words": words, "kind": "extractive",
                   "note_bn": "আপনার দেওয়া লেখা থেকে নেওয়া — অনলাইন থেকে পেপার আনা হয়নি।",
                   "note_en": "From the text you pasted — no paper was fetched online."})
    finally:
        conn.close()


# ---------------- 259 child study monitoring ----------------

def list_children(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_children WHERE user_id=? ORDER BY id",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["subjects"] = _jl(d["subjects"])
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_child(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    grade = clean_str(body.get("grade"), 50, name="grade")
    subjects = _str_list(body, "subjects")
    conn = _conn()
    try:
        rid = _insert(conn, "learn_children",
                      {"user_id": user["id"], "name": name, "grade": grade,
                       "subjects": _jd(subjects)})
        conn.commit()
        d = _row_get(conn, "learn_children", rid)
        d["subjects"] = _jl(d["subjects"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def get_child(h, user, body, query, params):
    conn = _conn()
    try:
        d = _own2(conn, "learn_children", user["id"], params)
        d["subjects"] = _jl(d["subjects"])
        return ok({"item": d})
    finally:
        conn.close()


def delete_child(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_children", user["id"], params)
        conn.execute("DELETE FROM learn_child_logs WHERE child_id=?", (row["id"],))
        conn.execute("DELETE FROM learn_children WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_child_log(h, user, body, query, params):
    log_date = clean_date(body.get("log_date"), "log_date") or date.today().isoformat()
    subject = clean_str(body.get("subject"), 100, name="subject")
    minutes = clean_int(body.get("minutes"), "minutes", minimum=0, maximum=1440, default=0)
    homework_done = 1 if body.get("homework_done") else 0
    screen = clean_int(body.get("screen_minutes"), "screen_minutes", minimum=0, maximum=1440, default=0)
    conn = _conn()
    try:
        child = _own2(conn, "learn_children", user["id"], params)
        rid = _insert(conn, "learn_child_logs",
                      {"child_id": child["id"], "user_id": user["id"], "log_date": log_date,
                       "subject": subject, "minutes": minutes,
                       "homework_done": homework_done, "screen_minutes": screen})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_child_logs", rid)}, 201)
    finally:
        conn.close()


def child_report(h, user, body, query, params):
    conn = _conn()
    try:
        child = _own2(conn, "learn_children", user["id"], params)
        rows = conn.execute(
            "SELECT * FROM learn_child_logs WHERE child_id=? AND log_date >= date('now', '-6 days')"
            " ORDER BY log_date", (child["id"],)).fetchall()
        items = row_dicts(rows)
        total_min = sum(r["minutes"] for r in items)
        total_screen = sum(r["screen_minutes"] for r in items)
        hw_days = len({r["log_date"] for r in items if r["homework_done"]})
        by_subject = {}
        for r in items:
            by_subject[r["subject"] or "—"] = by_subject.get(r["subject"] or "—", 0) + r["minutes"]
        weak = sorted(by_subject.items(), key=lambda kv: kv[1])[:2]
        return ok({"child": child["name"], "days": len({r['log_date'] for r in items}),
                   "study_minutes_7d": total_min, "screen_minutes_7d": total_screen,
                   "homework_days": hw_days, "by_subject": by_subject,
                   "weakest_subjects": [w[0] for w in weak],
                   "note_bn": "গত ৭ দিনের আপনার লেখা রেকর্ড থেকে — দুর্বল বিষয় মানে সবচেয়ে কম পড়া বিষয়।",
                   "note_en": "From your own logs of the last 7 days — 'weakest' means least-studied subject."})
    finally:
        conn.close()


# ---------------- 260 skill roadmaps ----------------

def list_roadmaps(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_roadmaps WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            steps = conn.execute("SELECT * FROM learn_roadmap_steps WHERE roadmap_id=? ORDER BY id",
                                 (r["id"],)).fetchall()
            d["steps"] = row_dicts(steps)
            d["done_steps"] = sum(1 for s in steps if s["done"])
            d["total_steps"] = len(steps)
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_roadmap(h, user, body, query, params):
    skill = clean_str(body.get("skill"), 200, required=True, name="skill")
    target = clean_str(body.get("target_level"), 100, name="target_level")
    deadline = clean_date(body.get("deadline"), "deadline")
    conn = _conn()
    try:
        rid = _insert(conn, "learn_roadmaps",
                      {"user_id": user["id"], "skill": skill,
                       "target_level": target, "deadline": deadline})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_roadmaps", rid)}, 201)
    finally:
        conn.close()


def delete_roadmap(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_roadmaps", user["id"], params)
        conn.execute("DELETE FROM learn_roadmap_steps WHERE roadmap_id=?", (row["id"],))
        conn.execute("DELETE FROM learn_roadmaps WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_roadmap_step(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    resource = clean_str(body.get("resource"), 500, name="resource")
    is_project = 1 if body.get("is_project") else 0
    conn = _conn()
    try:
        rm = _own2(conn, "learn_roadmaps", user["id"], params)
        rid = _insert(conn, "learn_roadmap_steps",
                      {"roadmap_id": rm["id"], "user_id": user["id"], "title": title,
                       "resource": resource, "is_project": is_project})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_roadmap_steps", rid)}, 201)
    finally:
        conn.close()


def toggle_roadmap_step(h, user, body, query, params):
    sid = clean_int(params.get("step_id"), "step_id", minimum=1)
    conn = _conn()
    try:
        rm = _own2(conn, "learn_roadmaps", user["id"], params)
        row = own_row(conn, "learn_roadmap_steps", sid, user["id"])
        if row["roadmap_id"] != rm["id"]:
            raise PermissionError("not yours")
        conn.execute("UPDATE learn_roadmap_steps SET done=1-done WHERE id=?", (sid,))
        conn.commit()
        return ok({"item": _row_get(conn, "learn_roadmap_steps", sid)})
    finally:
        conn.close()


# ---------------- 261 lectures (no STT locally) ----------------

def list_lectures(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_lectures WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["key_points"] = _jl(d["key_points"])
            d["action_items"] = _jl(d["action_items"])
            out.append(d)
        return ok({"items": out,
                   "note_bn": "অডিও থেকে লেখায় রূপান্তর (STT) এখানে হয় না — লেকচারের লেখা নিজে লিখুন বা পেস্ট করুন।",
                   "note_en": "Audio-to-text (STT) is not available locally — type or paste the lecture text yourself."})
    finally:
        conn.close()


def create_lecture(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    subject = clean_str(body.get("subject"), 100, name="subject")
    ldate = clean_date(body.get("lecture_date"), "lecture_date")
    dur = clean_int(body.get("duration_minutes"), "duration_minutes", minimum=0, maximum=1440, default=None) if body.get("duration_minutes") not in (None, "") else None
    conn = _conn()
    try:
        rid = _insert(conn, "learn_lectures",
                      {"user_id": user["id"], "title": title, "subject": subject,
                       "lecture_date": ldate, "duration_minutes": dur})
        conn.commit()
        d = _row_get(conn, "learn_lectures", rid)
        d["key_points"] = []
        d["action_items"] = []
        return ok({"item": d}, 201)
    finally:
        conn.close()


def get_lecture(h, user, body, query, params):
    conn = _conn()
    try:
        d = _own2(conn, "learn_lectures", user["id"], params)
        d["key_points"] = _jl(d["key_points"])
        d["action_items"] = _jl(d["action_items"])
        return ok({"item": d})
    finally:
        conn.close()


def delete_lecture(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_lectures", user["id"], params)
        conn.execute("DELETE FROM learn_lectures WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def lecture_transcript(h, user, body, query, params):
    """Paste the lecture text: extractive key points + action items."""
    text = clean_str(body.get("transcript"), 50000, required=True, name="transcript")
    conn = _conn()
    try:
        row = _own2(conn, "learn_lectures", user["id"], params)
        sents = _sentences_keep(text)
        freq = {}
        for s in sents:
            for w in _WORD_RE.findall(s.lower()):
                freq[w] = freq.get(w, 0) + 1
        scored = sorted(((sum(freq.get(w, 0) for w in _WORD_RE.findall(s.lower())), i, s)
                         for i, s in enumerate(sents)), key=lambda x: (-x[0], x[1]))
        points = [s for _, _, s in sorted(scored[:5], key=lambda x: x[1])]
        actions = []
        for m in _re.finditer(
                r"(?:TODO\s*:?\s*|Action\s*:?\s*|করণীয়\s*:?\s*|[-*•]\s+)([^.!?।\n]{3,300})",
                text, _re.I):
            # A bullet can precede a marker ("- Action: ...") — strip the
            # leaked marker so the item is just the task text.
            actions.append(_re.sub(r"^(?:TODO|Action|করণীয়)\s*:?\s*", "",
                                   m.group(1).strip(), flags=_re.I))
        conn.execute("UPDATE learn_lectures SET transcript=?, key_points=?, action_items=? WHERE id=?",
                     (text, _jd(points), _jd(actions), row["id"]))
        conn.commit()
        return ok({"key_points": points, "action_items": actions, "kind": "extractive",
                   "note_bn": "আপনার দেওয়া লেখা থেকে নেওয়া — অডিও থেকে রূপান্তর করা হয়নি।",
                   "note_en": "From the text you pasted — not converted from audio."})
    finally:
        conn.close()


def lecture_quiz(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_lectures", user["id"], params)
        notes = [{"id": row["id"], "title": row["title"], "body": row["transcript"]}]
        questions, error = gen_mcq_from_notes(notes)
        if error:
            return err(error + " — write a longer transcript first.", 400)
        return ok({"questions": questions,
                   "note": "generated draft — check the answers yourself / তৈরি খসড়া — উত্তর নিজে যাচাই করুন"})
    finally:
        conn.close()


# ---------------- 263 spelling & grammar (rule-based draft check) ----------------

_CONFUSIONS = [
    ("their", "there/they're", "their = তাদের; there = সেখানে; they're = they are"),
    ("there", "their/they're", "there = সেখানে; their = তাদের"),
    ("your", "you're", "your = তোমার; you're = you are"),
    ("its", "it's", "its = এর; it's = it is"),
    ("then", "than", "then = তারপর; than = তুলনায়"),
    ("to", "too/two", "to = দিকে; too = খুব/ও; two = দুই"),
    ("affect", "effect", "affect = প্রভাব ফেলা (verb); effect = ফলাফল (noun)"),
    ("loose", "lose", "loose = ঢিলা; lose = হারানো"),
    ("advice", "advise", "advice = উপদেশ (noun); advise = উপদেশ দেওয়া (verb)"),
    ("principle", "principal", "principle = নীতি; principal = প্রধান/অধ্যক্ষ"),
    # Both members of each pair are triggers: the checker raises the
    # pair for review either way — the xpad grid (263) expects an
    # issue for "than", "too", "two", "effect", "lose", "advise" and
    # "principal" just as for their first members.
    ("than", "then", "than = তুলনায়; then = তারপর"),
    ("too", "to/two", "too = খুব/ও; to = দিকে; two = দুই"),
    ("two", "to/too", "two = দুই; to = দিকে; too = খুব/ও"),
    ("effect", "affect", "effect = ফলাফল (noun); affect = প্রভাব ফেলা (verb)"),
    ("lose", "loose", "lose = হারানো; loose = ঢিলা"),
    ("advise", "advice", "advise = উপদেশ দেওয়া (verb); advice = উপদেশ (noun)"),
    ("principal", "principle", "principal = প্রধান/অধ্যক্ষ; principle = নীতি"),
]


def check_text(h, user, body, query, params):
    text = clean_str(body.get("text"), 20000, required=True, name="text")
    issues = []
    if "  " in text:
        issues.append({"type": "double_space", "found": "double space",
                       "suggestion_bn": "দুটি স্পেসের বদলে একটি স্পেস দিন।",
                       "suggestion_en": "Use a single space instead of two."})
    words = _re.findall(r"[A-Za-z\u0980-\u09FF]+", text)
    for a, b in zip(words, words[1:]):
        if a.lower() == b.lower():
            issues.append({"type": "repeated_word", "found": a + " " + b,
                           "suggestion_bn": "একই শব্দ দুবার লেখা হয়েছে — একবার লিখুন।",
                           "suggestion_en": "The same word is written twice — write it once."})
            break
    for m in _re.finditer(r"([.!?।])\s*([a-z])", text):
        issues.append({"type": "capitalisation", "found": m.group(0),
                       "suggestion_bn": "বাক্যের শুরুতে বড় হাতের অক্ষর দিন।",
                       "suggestion_en": "Start a sentence with a capital letter."})
        break
    low_words = [w.lower() for w in words]
    for wrong, alt, hint in _CONFUSIONS:
        if wrong in low_words:
            issues.append({"type": "confusable_word", "found": wrong,
                           "suggestion_bn": "‘%s’ কি ঠিক? বিকল্প: %s — %s" % (wrong, alt, hint),
                           "suggestion_en": "Is ‘%s’ right here? Alternatives: %s — %s" % (wrong, alt, hint)})
    for s in _sentences(text):
        if len(s.split()) > 35:
            issues.append({"type": "long_sentence", "found": s[:80] + "…",
                           "suggestion_bn": "বাক্যটি খুব লম্বা — দুটি বাক্যে ভাগ করুন।",
                           "suggestion_en": "This sentence is very long — split it into two."})
            break
    return ok({"issues": issues,
               "note_bn": "নিয়ম-ভিত্তিক খসড়া যাচাই — সম্পূর্ণ ব্যাকরণ ইঞ্জিন নয়, ভুল থাকতে পারে।",
               "note_en": "Rule-based draft check — not a full grammar engine; it can miss things."})


# ---------------- 264 math solver (step-by-step, no photo OCR) ----------------

def _safe_eval(expr):
    tree = _ast.parse(expr, mode="eval")
    allowed = (_ast.Expression, _ast.BinOp, _ast.UnaryOp, _ast.Num, _ast.Constant,
               _ast.Add, _ast.Sub, _ast.Mult, _ast.Div, _ast.Mod, _ast.Pow,
               _ast.USub, _ast.UAdd, _ast.FloorDiv)
    for node in _ast.walk(tree):
        if not isinstance(node, allowed):
            raise ValueError("only numbers and + - * / % ** ( ) are allowed")
        if isinstance(node, _ast.Constant) and not isinstance(node.value, (int, float)):
            raise ValueError("only numbers are allowed")
    return eval(compile(tree, "<math>", "eval"), {"__builtins__": {}}, {})


def math_solve(h, user, body, query, params):
    problem = clean_str(body.get("problem"), 500, required=True, name="problem")
    p = problem.strip().replace("^", "**").replace("×", "*").replace("÷", "/")
    # percentage: "20% of 150"
    m = _re.match(r"^\s*(\d+(?:\.\d+)?)\s*%\s*of\s*(\d+(?:\.\d+)?)\s*$", p, _re.I)
    if m:
        pct, base = float(m.group(1)), float(m.group(2))
        ans = pct / 100.0 * base
        return ok({"kind": "percentage", "answer": ans,
                   "steps": ["%s%% of %s means %s/100 × %s" % (pct, base, pct, base),
                             "%s/100 = %s" % (pct, pct / 100.0),
                             "%s × %s = %s" % (pct / 100.0, base, ans)],
                   "note_bn": "ছবি থেকে অঙ্ক পড়া যায় না — অঙ্কটি টাইপ করুন।",
                   "note_en": "Problems cannot be read from a photo — type the problem in."})
    # linear: ax+b=c  (e.g. 2x+3=11, 3x-5=10)
    m = _re.match(r"^\s*(-?\d+(?:\.\d+)?)\s*x\s*([+-])\s*(\d+(?:\.\d+)?)\s*=\s*(-?\d+(?:\.\d+)?)\s*$", p)
    if m:
        a, sign, b, c = float(m.group(1)), m.group(2), float(m.group(3)), float(m.group(4))
        if a == 0:
            raise ValueError("not a valid linear equation")
        b_signed = b if sign == "+" else -b
        rhs = c - b_signed
        x = rhs / a
        return ok({"kind": "linear", "answer": x,
                   "steps": ["%sx %s %s = %s" % (a, sign, b, c),
                             "%sx = %s - (%s) = %s" % (a, c, b_signed, rhs),
                             "x = %s / %s = %s" % (rhs, a, x)],
                   "note_bn": "ছবি থেকে অঙ্ক পড়া যায় না — অঙ্কটি টাইপ করুন।",
                   "note_en": "Problems cannot be read from a photo — type the problem in."})
    # quadratic: ax^2+bx+c=0
    m = _re.match(r"^\s*(-?\d+(?:\.\d+)?)\s*x\*\*2\s*([+-])\s*(\d+(?:\.\d+)?)\s*x\s*([+-])\s*(\d+(?:\.\d+)?)\s*=\s*0\s*$", p)
    if m:
        import math as _math
        a = float(m.group(1))
        b = float(m.group(3)) * (1 if m.group(2) == "+" else -1)
        c = float(m.group(5)) * (1 if m.group(4) == "+" else -1)
        disc = b * b - 4 * a * c
        if disc < 0:
            return ok({"kind": "quadratic", "answer": None,
                       "steps": ["Discriminant = b² - 4ac = %s" % disc,
                                 "Discriminant is negative, so there is no real solution."],
                       "note_bn": "বাস্তব সমাধান নেই।",
                       "note_en": "No real solution."})
        sq = _math.sqrt(disc)
        x1, x2 = (-b + sq) / (2 * a), (-b - sq) / (2 * a)
        return ok({"kind": "quadratic", "answer": [x1, x2],
                   "steps": ["Discriminant = b² - 4ac = %s" % disc,
                             "√discriminant = %s" % sq,
                             "x = (-b ± √discriminant) / 2a = %s or %s" % (x1, x2)],
                   "note_bn": "ছবি থেকে অঙ্ক পড়া যায় না — অঙ্কটি টাইপ করুন।",
                   "note_en": "Problems cannot be read from a photo — type the problem in."})
    # plain arithmetic
    if not _re.match(r"^[\d\s\.\+\-\*/%\(\)]+$", p):
        raise ValueError("type an arithmetic problem, a percentage, or an equation like 2x+3=11")
    try:
        ans = _safe_eval(p)
    except Exception:
        raise ValueError("could not solve that problem — check the expression")
    return ok({"kind": "arithmetic", "answer": ans,
               "steps": ["Evaluate: %s" % p, "Answer = %s" % ans],
               "note_bn": "ছবি থেকে অঙ্ক পড়া যায় না — অঙ্কটি টাইপ করুন।",
               "note_en": "Problems cannot be read from a photo — type the problem in."})


def math_practice(h, user, body, query, params):
    """5 generated arithmetic practice problems (locally generated)."""
    n = clean_int((query.get("n") or ["5"])[0], "n", minimum=1, maximum=10, default=5)
    ops = [("+", lambda a, b: a + b), ("-", lambda a, b: a - b),
           ("×", lambda a, b: a * b)]
    out = []
    for _ in range(n):
        a, b = random.randint(2, 99), random.randint(2, 99)
        sym, fn = random.choice(ops)
        if sym == "-" and b > a:
            a, b = b, a
        out.append({"question": "%d %s %d = ?" % (a, sym, b), "answer": fn(a, b)})
    return ok({"problems": out,
               "note_bn": "অনুশীলনের অঙ্ক এখানেই তৈরি — উত্তর নিজে যাচাই করুন।",
               "note_en": "Practice problems generated here — check your answers."})


# ---------------- 265 exam preparation (job / admission) ----------------

def list_exams(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_exams WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["syllabus"] = _jl(d["syllabus"])
            out.append(d)
        return ok({"items": out,
                   "note_bn": "পরীক্ষার তারিখ, ফি ও আবেদনের শেষ তারিখ আপনার নিজের লেখা — অ্যাপ কোনো অফিসিয়াল তথ্য জানে না।",
                   "note_en": "Exam dates, fees and application deadlines are your own entries — the app knows no official data."})
    finally:
        conn.close()


def create_exam(h, user, body, query, params):
    name = clean_str(body.get("exam_name"), 200, required=True, name="exam_name")
    etype = clean_enum(body.get("exam_type"), EXAM_TYPES, "exam_type", default="job")
    syllabus = _str_list(body, "syllabus", max_n=50)
    exam_date = clean_date(body.get("exam_date"), "exam_date")
    app_deadline = clean_date(body.get("application_deadline"), "application_deadline")
    fee = body.get("fee")
    fee = None if fee in (None, "") else clean_float(fee, "fee", minimum=0, maximum=1e9)
    status = clean_enum(body.get("status"), EXAM_STATUSES, "status", default="planned")
    conn = _conn()
    try:
        rid = _insert(conn, "learn_exams",
                      {"user_id": user["id"], "exam_name": name, "exam_type": etype,
                       "syllabus": _jd(syllabus), "exam_date": exam_date,
                       "application_deadline": app_deadline, "fee": fee, "status": status})
        conn.commit()
        d = _row_get(conn, "learn_exams", rid)
        d["syllabus"] = _jl(d["syllabus"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def update_exam(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_exams", user["id"], params)
        name = clean_str(body.get("exam_name"), 200, name="exam_name") or row["exam_name"]
        etype = clean_enum(body.get("exam_type"), EXAM_TYPES, "exam_type", default=row["exam_type"])
        syllabus = _jd(_str_list(body, "syllabus", max_n=50)) if body.get("syllabus") is not None else row["syllabus"]
        exam_date = clean_date(body.get("exam_date"), "exam_date") if body.get("exam_date") is not None else row["exam_date"]
        app_deadline = clean_date(body.get("application_deadline"), "application_deadline") if body.get("application_deadline") is not None else row["application_deadline"]
        fee = row["fee"]
        if body.get("fee") is not None:
            fee = None if body.get("fee") == "" else clean_float(body.get("fee"), "fee", minimum=0, maximum=1e9)
        status = clean_enum(body.get("status"), EXAM_STATUSES, "status", default=row["status"])
        conn.execute("UPDATE learn_exams SET exam_name=?, exam_type=?, syllabus=?, exam_date=?,"
                     " application_deadline=?, fee=?, status=? WHERE id=?",
                     (name, etype, syllabus, exam_date, app_deadline, fee, status, row["id"]))
        conn.commit()
        d = _row_get(conn, "learn_exams", row["id"])
        d["syllabus"] = _jl(d["syllabus"])
        return ok({"item": d})
    finally:
        conn.close()


def delete_exam(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_exams", user["id"], params)
        conn.execute("DELETE FROM learn_exams WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def exam_plan(h, user, body, query, params):
    """Plan from YOUR syllabus + YOUR exam date only. Daily mock tests
    come from your own notes (see mock-tests)."""
    conn = _conn()
    try:
        row = _own2(conn, "learn_exams", user["id"], params)
        if not row["exam_date"]:
            raise ValueError("set the exam date first")
        exam = _datetime.strptime(row["exam_date"], "%Y-%m-%d").date()
        days_left = (exam - date.today()).days
        if days_left < 0:
            raise ValueError("exam date is in the past")
        syllabus = _jl(row["syllabus"])
        plan = []
        if syllabus and days_left > 0:
            study_days = max(1, days_left - (2 if days_left >= 7 else 0))
            per_day = max(1, -(-len(syllabus) // study_days))
            for i in range(0, len(syllabus), per_day):
                plan.append({"date": (date.today() + _td(days=len(plan))).isoformat(),
                             "topics": syllabus[i:i + per_day]})
            if days_left >= 7:
                plan.append({"date": (exam - _td(days=1)).isoformat(),
                             "topics": ["Revision — all topics / রিভিশন"]})
        return ok({"exam": row["exam_name"], "exam_date": row["exam_date"],
                   "days_left": days_left, "plan": plan,
                   "application_deadline": row["application_deadline"],
                   "fee_user_entered": row["fee"],
                   "note_bn": "পরিকল্পনা শুধু আপনার সিলেবাস ও তারিখ থেকে — আগের বছরের প্রশ্ন বা কাট-মার্ক এখানে নেই।",
                   "note_en": "Plan built only from your syllabus and date — no previous-year questions or cut-marks here."})
    finally:
        conn.close()


# ---------------- 266 slides ----------------

def list_slides(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_slides WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["slide_count"] = conn.execute(
                "SELECT COUNT(*) FROM learn_slide_items WHERE slide_id=?", (r["id"],)).fetchone()[0]
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_slides(h, user, body, query, params):
    topic = clean_str(body.get("topic"), 200, required=True, name="topic")
    audience = clean_str(body.get("audience"), 200, name="audience")
    minutes = clean_int(body.get("minutes"), "minutes", minimum=1, maximum=600, default=10)
    conn = _conn()
    try:
        rid = _insert(conn, "learn_slides",
                      {"user_id": user["id"], "topic": topic,
                       "audience": audience, "minutes": minutes})
        # starter outline from the user's topic + timing only
        n = max(3, min(10, minutes // 3))
        outline = ["Introduction: %s" % topic, "Main points", "Conclusion"]
        if n > 3:
            outline = (["Introduction: %s" % topic]
                       + ["Point %d" % i for i in range(1, n - 1)] + ["Conclusion"])
        for i, t in enumerate(outline):
            _insert(conn, "learn_slide_items",
                    {"slide_id": rid, "user_id": user["id"], "position": i + 1,
                     "title": t, "bullets": _jd([]),
                     "speaker_notes": ""})
        conn.commit()
        d = _row_get(conn, "learn_slides", rid)
        d["slides"] = row_dicts(conn.execute(
            "SELECT * FROM learn_slide_items WHERE slide_id=? ORDER BY position", (rid,)).fetchall())
        return ok({"item": d}, 201)
    finally:
        conn.close()


def get_slides(h, user, body, query, params):
    conn = _conn()
    try:
        d = _own2(conn, "learn_slides", user["id"], params)
        items = conn.execute("SELECT * FROM learn_slide_items WHERE slide_id=? ORDER BY position",
                             (d["id"],)).fetchall()
        out = []
        for r in items:
            x = dict(r)
            x["bullets"] = _jl(x["bullets"])
            out.append(x)
        d["slides"] = out
        return ok({"item": d})
    finally:
        conn.close()


def delete_slides(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_slides", user["id"], params)
        conn.execute("DELETE FROM learn_slide_items WHERE slide_id=?", (row["id"],))
        conn.execute("DELETE FROM learn_slides WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_slide_item(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    bullets = _str_list(body, "bullets", max_n=10, max_len=300)
    notes = clean_str(body.get("speaker_notes"), 2000, name="speaker_notes")
    conn = _conn()
    try:
        deck = _own2(conn, "learn_slides", user["id"], params)
        # A bare string is not a bullet list (266-add-item-negative:
        # bullets "notalist" must be 400, not silently wrapped).
        if body.get("bullets") is not None and not isinstance(body.get("bullets"), list):
            raise ValueError("bullets must be a list")
        pos = conn.execute("SELECT COALESCE(MAX(position),0)+1 p FROM learn_slide_items"
                           " WHERE slide_id=?", (deck["id"],)).fetchone()["p"]
        rid = _insert(conn, "learn_slide_items",
                      {"slide_id": deck["id"], "user_id": user["id"], "position": pos,
                       "title": title, "bullets": _jd(bullets), "speaker_notes": notes})
        conn.commit()
        d = _row_get(conn, "learn_slide_items", rid)
        d["bullets"] = _jl(d["bullets"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def export_slides(h, user, body, query, params):
    """Plain-text / HTML outline export. No images/charts are generated."""
    conn = _conn()
    try:
        deck = _own2(conn, "learn_slides", user["id"], params)
        items = conn.execute("SELECT * FROM learn_slide_items WHERE slide_id=? ORDER BY position",
                             (deck["id"],)).fetchall()
        lines = ["PRESENTATION: %s" % deck["topic"],
                 "Audience: %s | %d minutes" % (deck["audience"] or "—", deck["minutes"]), ""]
        for i, r in enumerate(items, 1):
            lines.append("Slide %d: %s" % (i, r["title"]))
            for b in _jl(r["bullets"]):
                lines.append("  • " + b)
            if r["speaker_notes"]:
                lines.append("  Speaker notes: " + r["speaker_notes"])
            lines.append("")
        return ok({"content": "\n".join(lines),
                   "filename": "slides-%d.txt" % deck["id"], "mime": "text/plain",
                   "note_bn": "স্লাইডের কাঠামো ও নোট — ছবি/চার্ট নিজে যোগ করুন।",
                   "note_en": "Slide outline and notes — add images/charts yourself."})
    finally:
        conn.close()


# ---------------- 267 thesis ----------------

THESIS_CHAPTERS = ["Introduction", "Literature Review", "Methodology",
                   "Results & Analysis", "Discussion", "Conclusion", "References"]


def list_thesis(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_thesis WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["chapters"] = _jl(d["chapters"])
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_thesis(h, user, body, query, params):
    title = clean_str(body.get("title"), 300, required=True, name="title")
    field = clean_str(body.get("field"), 100, name="field")
    chapters = body.get("chapters")
    if chapters is None:
        chapters = [{"name": c, "status": "not_started"} for c in THESIS_CHAPTERS]
    elif isinstance(chapters, list):
        chapters = [{"name": clean_str(c, 100, name="chapter") if isinstance(c, str)
                     else clean_str(c.get("name"), 100, name="chapter"),
                     "status": (c.get("status") if isinstance(c, dict) else "not_started")}
                    for c in chapters[:20]]
    else:
        raise ValueError("chapters must be a list")
    conn = _conn()
    try:
        rid = _insert(conn, "learn_thesis",
                      {"user_id": user["id"], "title": title, "field": field,
                       "chapters": _jd(chapters)})
        conn.commit()
        d = _row_get(conn, "learn_thesis", rid)
        d["chapters"] = _jl(d["chapters"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def thesis_outline(h, user, body, query, params):
    conn = _conn()
    try:
        d = _own2(conn, "learn_thesis", user["id"], params)
        d["chapters"] = _jl(d["chapters"])
        refs = conn.execute("SELECT * FROM learn_thesis_refs WHERE thesis_id=? ORDER BY id",
                            (d["id"],)).fetchall()
        formatted = []
        for r in refs:
            formatted.append("%s (%s). %s. %s." % (
                r["author"] or "[author]", r["year"] or "n.d.",
                r["title"], r["source"] or ""))
        d["references"] = row_dicts(refs)
        d["references_formatted"] = formatted
        return ok({"item": d,
                   "note_bn": "রেফারেন্সের ফরম্যাট আপনার দেওয়া তথ্য থেকে — সঠিক স্টাইল যাচাই করে নিন।",
                   "note_en": "Reference formatting uses only the details you entered — check the required style."})
    finally:
        conn.close()


def delete_thesis(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_thesis", user["id"], params)
        conn.execute("DELETE FROM learn_thesis_refs WHERE thesis_id=?", (row["id"],))
        conn.execute("DELETE FROM learn_thesis WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_thesis_ref(h, user, body, query, params):
    author = clean_str(body.get("author"), 200, name="author")
    title = clean_str(body.get("title"), 300, required=True, name="title")
    year = clean_int(body.get("year"), "year", minimum=1800, maximum=2100, default=None) if body.get("year") not in (None, "") else None
    source = clean_str(body.get("source"), 300, name="source")
    conn = _conn()
    try:
        th = _own2(conn, "learn_thesis", user["id"], params)
        rid = _insert(conn, "learn_thesis_refs",
                      {"thesis_id": th["id"], "user_id": user["id"],
                       "author": author, "title": title, "year": year, "source": source})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_thesis_refs", rid)}, 201)
    finally:
        conn.close()


# ---------------- 268 kids stories & games ----------------

def generate_kids_story(h, user, body, query, params):
    hero = clean_str(body.get("hero"), 100, required=True, name="hero")
    place = clean_str(body.get("place"), 100, name="place") or "a green village"
    companion = clean_str(body.get("companion"), 100, name="companion") or "a little bird"
    lesson = clean_str(body.get("lesson"), 200, name="lesson") or "helping others"
    age = clean_int(body.get("age"), "age", minimum=3, maximum=12, default=6)
    story = (
        "Once upon a time, in %s, there lived a child named %s. "
        "Every morning, %s walked with %s, a kind friend who loved adventures. "
        "One day they found a friend in trouble, and %s remembered something important: %s. "
        "So %s helped, step by step, until everyone smiled again. "
        "From that day, %s knew that %s makes every day better. The end." % (
            place, hero, hero, companion, hero, lesson, hero, hero, lesson))
    conn = _conn()
    try:
        rid = _insert(conn, "learn_kids_stories",
                      {"user_id": user["id"], "hero": hero, "place": place,
                       "companion": companion, "lesson": lesson, "age": age, "story": story})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_kids_stories", rid),
                   "note_bn": "টেমপ্লেট দিয়ে বানানো গল্প — আপনার দেওয়া নাম, জায়গা ও শিক্ষা থেকে।",
                   "note_en": "Template-built story — from the name, place and lesson you gave."}, 201)
    finally:
        conn.close()


def list_kids_stories(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_kids_stories WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def kids_story_quiz(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_kids_stories", user["id"], params)
        questions = [
            {"question": "Who is the hero of the story? / গল্পের নায়ক কে?",
             "options": [row["hero"], row["companion"], "A stranger", "Nobody"],
             "answer_index": 0},
            {"question": "Where does the story happen? / গল্পটি কোথায় ঘটে?",
             "options": [row["place"], "In the sea", "On the moon", "In a castle"],
             "answer_index": 0},
            {"question": "What did the story teach? / গল্পটি কী শেখাল?",
             "options": [row["lesson"], "Being lazy", "Being rude", "Giving up"],
             "answer_index": 0},
        ]
        return ok({"story_id": row["id"], "questions": questions})
    finally:
        conn.close()


# ---------------- 269 online classes ----------------

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def list_classes(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_classes WHERE user_id=? ORDER BY weekday, class_time",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["weekday_name"] = WEEKDAYS[d["weekday"]] if 0 <= d["weekday"] <= 6 else ""
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_class(h, user, body, query, params):
    subject = clean_str(body.get("subject"), 100, required=True, name="subject")
    weekday = clean_int(body.get("weekday"), "weekday", minimum=0, maximum=6)
    ctime = clean_str(body.get("class_time"), 5, name="class_time") or "10:00"
    try:
        # Normalise to zero-padded HH:MM: "%H" accepts "9:00" and the
        # raw value was stored verbatim, which broke remind_class's
        # fixed-slice parse (int("9:") — 269-remind-single-digit-hour).
        ctime = _datetime.strptime(ctime, "%H:%M").strftime("%H:%M")
    except ValueError:
        raise ValueError("class_time must be HH:MM")
    teacher = clean_str(body.get("teacher"), 100, name="teacher")
    link = clean_str(body.get("link"), 500, name="link")
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = _conn()
    try:
        rid = _insert(conn, "learn_classes",
                      {"user_id": user["id"], "subject": subject, "weekday": weekday,
                       "class_time": ctime, "teacher": teacher, "link": link, "notes": notes})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_classes", rid)}, 201)
    finally:
        conn.close()


def delete_class(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_classes", user["id"], params)
        conn.execute("DELETE FROM learn_classes WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def classes_upcoming(h, user, body, query, params):
    """Next 7 days of classes from YOUR weekly timetable, with the
    class link you saved. No live class platform is connected."""
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_classes WHERE user_id=?", (user["id"],)).fetchall()
        today = date.today()
        out = []
        for d in range(7):
            day = today + _td(days=d)
            for r in rows:
                if r["weekday"] == day.weekday():
                    out.append({"date": day.isoformat(), "weekday": WEEKDAYS[day.weekday()],
                                "subject": r["subject"], "class_time": r["class_time"],
                                "teacher": r["teacher"], "link": r["link"],
                                "class_id": r["id"]})
        out.sort(key=lambda x: (x["date"], x["class_time"]))
        return ok({"upcoming": out,
                   "note_bn": "আপনার নিজের সময়সূচি থেকে — ক্লাসের লিংক আপনার লেখা।",
                   "note_en": "From your own timetable — class links are your own entries."})
    finally:
        conn.close()


def remind_class(h, user, body, query, params):
    """Weekly reminder 30 min before class (user-scheduled, approved here)."""
    conn = _conn()
    try:
        row = _own2(conn, "learn_classes", user["id"], params)
        # Split on ":" — never fixed slices — so a legacy "9:00" row
        # stored before create normalised the value still reminds fine.
        _hh, _mm = row["class_time"].split(":")
        hh, mm = int(_hh), int(_mm)
        today = date.today()
        days_ahead = (row["weekday"] - today.weekday()) % 7
        run = _datetime.combine(today + _td(days=days_ahead),
                                _datetime.min.time().replace(hour=hh, minute=mm)) - _td(minutes=30)
        if run < _datetime.utcnow():
            run += _td(days=7)
        job_id = _schedule_job(conn, user["id"], "learn_class_reminder",
                               {"class_id": row["id"], "subject": row["subject"],
                                "class_time": row["class_time"], "link": row["link"]},
                               run.strftime("%Y-%m-%d %H:%M:%S"), "weekly")
        conn.commit()
        return ok({"job_id": job_id, "run_at": run.strftime("%Y-%m-%d %H:%M:%S"),
                   "note_bn": "প্রতি সপ্তাহে ক্লাসের ৩০ মিনিট আগে রিমাইন্ডার আসবে (সার্ভার চললে)।",
                   "note_en": "Weekly reminder 30 minutes before class (while the server runs)."})
    finally:
        conn.close()


# ---------------- 270 certificates vault ----------------

def list_certificates(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_certificates WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "সার্টিফিকেটের তথ্য আপনার নিজের লেখা — স্ক্যান থেকে তথ্য বের করা যায় না।",
                   "note_en": "Certificate details are your own entries — nothing is read from scans."})
    finally:
        conn.close()


def create_certificate(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    issuer = clean_str(body.get("issuer"), 200, name="issuer")
    year = clean_int(body.get("year"), "year", minimum=1950, maximum=2100, default=None) if body.get("year") not in (None, "") else None
    category = clean_str(body.get("category"), 100, name="category")
    expiry = clean_date(body.get("expiry_date"), "expiry_date")
    file_ref = clean_str(body.get("file_ref"), 500, name="file_ref")
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = _conn()
    try:
        rid = _insert(conn, "learn_certificates",
                      {"user_id": user["id"], "title": title, "issuer": issuer,
                       "year": year, "category": category, "expiry_date": expiry,
                       "file_ref": file_ref, "notes": notes})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_certificates", rid)}, 201)
    finally:
        conn.close()


def delete_certificate(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_certificates", user["id"], params)
        conn.execute("DELETE FROM learn_certificates WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def certificates_expiring(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT * FROM learn_certificates WHERE user_id=? AND expiry_date IS NOT NULL"
            " AND expiry_date <= date('now', '+60 days') ORDER BY expiry_date",
            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "মেয়াদ আপনার লেখা তারিখ থেকে হিসাব করা।",
                   "note_en": "Expiry is computed from the date you entered."})
    finally:
        conn.close()


def remind_certificates(h, user, body, query, params):
    """Schedule a daily scan (tomorrow 09:00, repeats daily) that adds a
    reminder for any certificate expiring within 30 days."""
    run = (_datetime.utcnow() + _td(days=1)).strftime("%Y-%m-%d 09:00:00")
    conn = _conn()
    try:
        job_id = _schedule_job(conn, user["id"], "learn_certificate_expiry", {},
                               run, "daily")
        conn.commit()
        return ok({"job_id": job_id, "run_at": run,
                   "note_bn": "প্রতিদিন সকালে মেয়াদ শেষ হতে যাওয়া সার্টিফিকেটের রিমাইন্ডার আসবে।",
                   "note_en": "Daily morning check for certificates expiring within 30 days."})
    finally:
        conn.close()


# ---------------- 272 video lectures (user-saved list) ----------------

def list_videos(h, user, body, query, params):
    subject = (query.get("subject") or [""])[0]
    conn = _conn()
    try:
        if subject:
            rows = conn.execute(
                "SELECT * FROM learn_videos WHERE user_id=? AND subject=? ORDER BY difficulty, id",
                (user["id"], subject)).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM learn_videos WHERE user_id=? ORDER BY subject, difficulty, id",
                (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "ভিডিওর তালিকা আপনার নিজের সংরক্ষণ — লাইভ ভিডিও খোঁজা এখানে হয় না।",
                   "note_en": "Your own saved video list — no live video search here."})
    finally:
        conn.close()


def create_video(h, user, body, query, params):
    title = clean_str(body.get("title"), 300, required=True, name="title")
    subject = clean_str(body.get("subject"), 100, name="subject")
    teacher = clean_str(body.get("teacher"), 100, name="teacher")
    url = clean_str(body.get("url"), 500, name="url")
    diff = clean_enum(body.get("difficulty"), VIDEO_DIFFS, "difficulty", default="easy")
    dur = clean_int(body.get("duration_minutes"), "duration_minutes", minimum=0, maximum=10000, default=None) if body.get("duration_minutes") not in (None, "") else None
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = _conn()
    try:
        rid = _insert(conn, "learn_videos",
                      {"user_id": user["id"], "subject": subject, "title": title,
                       "teacher": teacher, "url": url, "difficulty": diff,
                       "duration_minutes": dur, "notes": notes})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_videos", rid)}, 201)
    finally:
        conn.close()


def update_video(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_videos", user["id"], params)
        watched = 1 if body.get("watched") else row["watched"]
        if body.get("watched") is not None and not body.get("watched"):
            watched = 0
        title = clean_str(body.get("title"), 300, name="title") or row["title"]
        diff = clean_enum(body.get("difficulty"), VIDEO_DIFFS, "difficulty", default=row["difficulty"])
        notes = clean_str(body.get("notes"), 1000, name="notes") if body.get("notes") is not None else row["notes"]
        conn.execute("UPDATE learn_videos SET title=?, difficulty=?, watched=?, notes=? WHERE id=?",
                     (title, diff, watched, notes, row["id"]))
        conn.commit()
        return ok({"item": _row_get(conn, "learn_videos", row["id"])})
    finally:
        conn.close()


def delete_video(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_videos", user["id"], params)
        conn.execute("DELETE FROM learn_videos WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- 273 competitions ----------------

def list_competitions(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_competitions WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["topics"] = _jl(d["topics"])
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_competition(h, user, body, query, params):
    name = clean_str(body.get("name"), 200, required=True, name="name")
    ctype = clean_str(body.get("comp_type"), 50, name="comp_type") or "quiz"
    cdate = clean_date(body.get("comp_date"), "comp_date")
    topics = _str_list(body, "topics", max_n=20)
    conn = _conn()
    try:
        rid = _insert(conn, "learn_competitions",
                      {"user_id": user["id"], "name": name, "comp_type": ctype,
                       "comp_date": cdate, "topics": _jd(topics)})
        conn.commit()
        d = _row_get(conn, "learn_competitions", rid)
        d["topics"] = _jl(d["topics"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def delete_competition(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_competitions", user["id"], params)
        conn.execute("DELETE FROM learn_competitions WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def competition_quiz(h, user, body, query, params):
    """Daily quiz from YOUR notes, timed (60s per question is the rule
    shown to the user). No previous competition questions are stored —
    none are invented."""
    conn = _conn()
    try:
        comp = _own2(conn, "learn_competitions", user["id"], params)
        rows = conn.execute("SELECT * FROM learn_notes WHERE user_id=? ORDER BY id DESC LIMIT 20",
                            (user["id"],)).fetchall()
        questions, error = gen_mcq_from_notes(row_dicts(rows), max_q=5)
        if error:
            return err(error + " — write more study notes first.", 400)
        return ok({"competition": comp["name"], "topics": _jl(comp["topics"]),
                   "seconds_per_question": 60, "questions": questions,
                   "note": "generated draft from your own notes — check the answers yourself"})
    finally:
        conn.close()


# ---------------- 274 tech notes ----------------

def list_tech_notes(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_tech_notes WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "নতুন প্রযুক্তির নোট আপনার নিজের লেখা — লাইভ খবর এখানে আসে না।",
                   "note_en": "Your own tech notes — no live news feed here."})
    finally:
        conn.close()


def create_tech_note(h, user, body, query, params):
    topic = clean_str(body.get("topic"), 200, required=True, name="topic")
    summary = clean_str(body.get("summary"), 5000, required=True, name="summary")
    source = clean_str(body.get("source"), 300, name="source")
    ldate = clean_date(body.get("learned_date"), "learned_date") or date.today().isoformat()
    conn = _conn()
    try:
        rid = _insert(conn, "learn_tech_notes",
                      {"user_id": user["id"], "topic": topic, "summary": summary,
                       "source": source, "learned_date": ldate})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_tech_notes", rid)}, 201)
    finally:
        conn.close()


def delete_tech_note(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_tech_notes", user["id"], params)
        conn.execute("DELETE FROM learn_tech_notes WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- 275 scholarships & education costs ----------------

def list_scholarships(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_scholarships WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["documents"] = _jl(d["documents"])
            out.append(d)
        return ok({"items": out,
                   "note_bn": "বৃত্তির তথ্য আপনার নিজের লেখা — কোনো বৃত্তির তালিকা অ্যাপ জানে না, আবেদনের আগে অফিসিয়াল বিজ্ঞপ্তি যাচাই করুন।",
                   "note_en": "Scholarship details are your own entries — the app knows no scholarship list; check the official notice before applying."})
    finally:
        conn.close()


def create_scholarship(h, user, body, query, params):
    name = clean_str(body.get("name"), 200, required=True, name="name")
    provider = clean_str(body.get("provider"), 200, name="provider")
    eligibility = clean_str(body.get("eligibility"), 1000, name="eligibility")
    deadline = clean_date(body.get("deadline"), "deadline")
    amount = body.get("amount")
    amount = None if amount in (None, "") else clean_float(amount, "amount", minimum=0, maximum=1e12)
    status = clean_enum(body.get("status"), SCHOLARSHIP_STATUSES, "status", default="saved")
    documents = _str_list(body, "documents")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = _conn()
    try:
        rid = _insert(conn, "learn_scholarships",
                      {"user_id": user["id"], "name": name, "provider": provider,
                       "eligibility": eligibility, "deadline": deadline, "amount": amount,
                       "status": status, "documents": _jd(documents), "notes": notes})
        conn.commit()
        d = _row_get(conn, "learn_scholarships", rid)
        d["documents"] = _jl(d["documents"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def delete_scholarship(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_scholarships", user["id"], params)
        conn.execute("DELETE FROM learn_scholarships WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def list_edu_costs(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM learn_edu_costs WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_edu_cost(h, user, body, query, params):
    item = clean_str(body.get("item"), 200, required=True, name="item")
    amount = clean_float(body.get("amount"), "amount", minimum=0, maximum=1e12)
    category = clean_enum(body.get("category"), EDU_COST_CATS, "category", default="tuition")
    term = clean_str(body.get("term"), 100, name="term")
    conn = _conn()
    try:
        rid = _insert(conn, "learn_edu_costs",
                      {"user_id": user["id"], "item": item, "amount": amount,
                       "category": category, "term": term})
        conn.commit()
        return ok({"item": _row_get(conn, "learn_edu_costs", rid)}, 201)
    finally:
        conn.close()


def delete_edu_cost(h, user, body, query, params):
    conn = _conn()
    try:
        row = _own2(conn, "learn_edu_costs", user["id"], params)
        conn.execute("DELETE FROM learn_edu_costs WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def scholarship_summary(h, user, body, query, params):
    conn = _conn()
    try:
        sch = conn.execute("SELECT * FROM learn_scholarships WHERE user_id=?",
                           (user["id"],)).fetchall()
        costs = conn.execute("SELECT * FROM learn_edu_costs WHERE user_id=?",
                             (user["id"],)).fetchall()
        total_cost = sum(r["amount"] for r in costs)
        by_cat = {}
        for r in costs:
            by_cat[r["category"]] = by_cat.get(r["category"], 0.0) + r["amount"]
        upcoming = [dict(r) for r in sch
                    if r["deadline"] and r["deadline"] >= date.today().isoformat()
                    and r["status"] in ("saved", "applied")]
        upcoming.sort(key=lambda x: x["deadline"])
        return ok({"scholarships": len(sch),
                   "total_education_cost_user_entered": round(total_cost, 2),
                   "cost_by_category": by_cat,
                   "upcoming_deadlines": upcoming,
                   "note_bn": "খরচ ও বৃত্তির অঙ্ক আপনার নিজের লেখা।",
                   "note_en": "Costs and scholarship amounts are your own entries."})
    finally:
        conn.close()


# ---------------- v3 AI intents + preview executors + scheduled actions ----------------

def _exec_assignment_create(conn, user, payload):
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    subject = clean_str(payload.get("subject"), 100, name="subject")
    due = clean_date(payload.get("due_date"), "due_date")
    steps = payload.get("steps") or []
    if not isinstance(steps, list):
        raise ValueError("steps must be a list")
    steps = [{"title": clean_str(s, 200, name="step"), "done": False}
             if isinstance(s, str) else
             {"title": clean_str(s.get("title"), 200, name="step"),
              "done": bool(s.get("done"))} for s in steps[:20]]
    cur = conn.execute(
        "INSERT INTO learn_assignments (user_id, subject, title, due_date, steps) "
        "VALUES (?, ?, ?, ?, ?)",
        (user["id"], subject, title, due, _jd(steps)))
    audit_action(conn, user["id"], "learn_assignment_create", title[:100])
    return {"assignment_id": cur.lastrowid, "title": title}


def _exec_lang_word_create(conn, user, payload):
    word = clean_str(payload.get("word"), 100, required=True, name="word")
    meaning = clean_str(payload.get("meaning"), 300, required=True, name="meaning")
    example = clean_str(payload.get("example"), 500, name="example")
    cur = conn.execute(
        "INSERT INTO learn_lang_words (user_id, lang, word, meaning, example) "
        "VALUES (?, 'en', ?, ?, ?)", (user["id"], word, meaning, example))
    return {"word_id": cur.lastrowid, "word": word}


def ai_assignment_add(conn, user_id, message, lang):
    import re as _re
    m = _re.search(r"(\d{4}-\d{2}-\d{2})", message)
    title_m = _re.search(r"(?:assignment|অ্যাসাইনমেন্ট|homework|হোমওয়ার্ক|school task|classwork|ক্লাসের কাজ|ক্লাসওয়ার্ক)\s*[:\-]?\s*(.+?)(?:\s+due|\s+by|\s+\d{4}-|$)",
                         message, _re.I | _re.S)
    title = title_m.group(1).strip(" -:।") if title_m and title_m.group(1).strip() else "Assignment"
    due = m.group(1) if m else None
    summary = "অ্যাসাইনমেন্ট: %s%s" % (title, (" — জমা: %s" % due) if due else "") if lang == "bn" \
        else "Assignment: %s%s" % (title, (" — due: %s" % due) if due else "")
    return {"intent": "learn_assignment_add",
            "reply": ("এই অ্যাসাইনমেন্টটি ট্র্যাকারে যোগ করব? অনুমতি দিলে যোগ হবে।"
                      if lang == "bn" else
                      "Shall I add this assignment to your tracker? It will be added once you approve."),
            "sources": [],
            "preview": {"kind": "learn_assignment_create", "summary": summary,
                        "payload": {"title": title[:200], "subject": "",
                                    "due_date": due, "steps": []}}}


def ai_lang_word_add(conn, user_id, message, lang):
    import re as _re
    m = _re.search(r"word\s*:\s*(.+?)\s+meaning\s*:\s*(.+)$", message, _re.I | _re.S)
    if not m:
        return {"intent": "learn_lang_word_add",
                "reply": ("শব্দ যোগ করতে এভাবে লিখুন: add word: achieve meaning: অর্জন করা।"
                          if lang == "bn" else
                          "Write it like: add word: achieve meaning: to gain something."),
                "sources": [], "preview": None}
    return {"intent": "learn_lang_word_add",
            "reply": ("এই শব্দটি যোগ করব? অনুমতি দিলে যোগ হবে।"
                      if lang == "bn" else
                      "Shall I add this word? It will be added once you approve."),
            "sources": [],
            "preview": {"kind": "learn_lang_word_create", "summary": m.group(1).strip()[:100],
                        "payload": {"word": m.group(1).strip(), "meaning": m.group(2).strip(),
                                    "example": ""}}}


def _sched_assignment_reminder(conn, user, payload):
    _remind(conn, user["id"],
            "অ্যাসাইনমেন্ট জমা ২ দিন পর: %s (%s) / Assignment due in 2 days: %s (%s)" % (
                payload.get("title", ""), payload.get("due_date", ""),
                payload.get("title", ""), payload.get("due_date", "")),
            payload.get("due_date"))
    return {"reminded": True, "assignment_id": payload.get("assignment_id")}


def _sched_class_reminder(conn, user, payload):
    _remind(conn, user["id"],
            "ক্লাস ৩০ মিনিট পর: %s (%s) / Class in 30 minutes: %s (%s)" % (
                payload.get("subject", ""), payload.get("class_time", ""),
                payload.get("subject", ""), payload.get("class_time", "")),
            None)
    return {"reminded": True, "class_id": payload.get("class_id")}


def _sched_certificate_expiry(conn, user, payload):
    rows = conn.execute(
        "SELECT * FROM learn_certificates WHERE user_id=? AND expiry_date IS NOT NULL"
        " AND expiry_date <= date('now', '+30 days') AND expiry_date >= date('now')",
        (user["id"],)).fetchall()
    for r in rows:
        _remind(conn, user["id"],
                "সার্টিফিকেটের মেয়াদ শেষ হচ্ছে: %s (%s) / Certificate expiring: %s (%s)" % (
                    r["title"], r["expiry_date"], r["title"], r["expiry_date"]),
                r["expiry_date"])
    return {"reminded": len(rows)}


SCHEDULED_ACTIONS = {
    "learn_assignment_reminder": _sched_assignment_reminder,
    "learn_class_reminder": _sched_class_reminder,
    "learn_certificate_expiry": _sched_certificate_expiry,
}

# v3 preview executors (defined here, at the end, so the functions above exist).
PREVIEW_EXECUTORS["learn_assignment_create"] = _exec_assignment_create
PREVIEW_EXECUTORS["learn_lang_word_create"] = _exec_lang_word_create


# ---------------- Fix round 2 (2026-12-01): feature 061 ----------------
# Study Schedule & Revision Plan: a timetable generator. The timetable
# is computed ONLY from the user's own inputs (subjects, start date,
# exam date, hours per day) — nothing is invented. Spaced revision uses
# the standard 1 / 3 / 7 / 14-day intervals after each subject's first
# study day; every revision date is before the exam date. The last day
# before the exam is a full revision day. Optionally the plan is saved
# as dated tasks in a 'study' task list (in-app only).

REVISION_INTERVALS_DAYS = (1, 3, 7, 14)


def _build_study_timetable(subjects, start, exam, hours_per_day, weights=None):
    """Pure timetable builder. `start`/`exam` are date objects, exam > start.
    `weights` maps subject -> time weight (hard subjects get more minutes
    on shared days). Returns {"days": [...], "revision": [...], ...}."""
    weights = weights or {}
    all_days = []
    d = start
    while d < exam:
        all_days.append(d)
        d += timedelta(days=1)
    # Last day before the exam is a full revision day; the rest are study days.
    revision_day = all_days[-1]
    study_days = all_days[:-1]
    n = len(subjects)
    minutes_per_day = hours_per_day * 60
    first_studied = {}
    days = []
    if study_days:
        if len(study_days) >= n:
            # Round-robin: each day covers one subject, cycling through them.
            day_subjects = [subjects[i % n] for i in range(len(study_days))]
        else:
            # Fewer days than subjects: split each day across several subjects
            # so every subject still appears at least once.
            import math as _math
            chunk = _math.ceil(n / len(study_days))
            day_subjects = [subjects[i * chunk:(i + 1) * chunk] or [subjects[-1]]
                            for i in range(len(study_days))]
        for i, d in enumerate(study_days):
            subs = day_subjects[i]
            if isinstance(subs, str):
                subs = [subs]
            for s in subs:
                first_studied.setdefault(s, d)
            per = minutes_per_day // len(subs)
            days.append({"date": d.isoformat(), "day": i + 1, "kind": "study",
                         "subjects": subs,
                         "minutes": minutes_per_day,
                         "minutes_per_subject": per,
                         "minutes_by_subject": _weighted_split(subs, minutes_per_day, weights),
                         "focus": "Study: " + ", ".join(subs)})
    else:
        # Only one day left (exam tomorrow): it is the revision day.
        for s in subjects:
            first_studied.setdefault(s, revision_day)
    days.append({"date": revision_day.isoformat(), "day": len(all_days), "kind": "revision",
                 "subjects": list(subjects),
                 "minutes": minutes_per_day,
                 "minutes_per_subject": minutes_per_day // n,
                 "minutes_by_subject": _weighted_split(list(subjects), minutes_per_day, weights),
                 "focus": "Final revision — all subjects"})
    revision = []
    for s in subjects:
        first = first_studied.get(s, start)
        reviews = []
        for gap in REVISION_INTERVALS_DAYS:
            rdate = first + timedelta(days=gap)
            if rdate < exam and rdate >= start and rdate != first:
                reviews.append(rdate.isoformat())
        revision.append({"subject": s, "first_studied": first.isoformat(),
                         "review_after_days": list(REVISION_INTERVALS_DAYS),
                         "revision_dates": reviews})
    total_minutes = minutes_per_day * len(all_days)
    # Mock test: two days before the exam (or the revision day when the
    # window is that short) — a full practice run under exam conditions.
    mock_date = exam - timedelta(days=2)
    if mock_date < start:
        mock_date = revision_day
    return {"days": days, "revision": revision,
            "total_days": len(all_days), "study_days": len(study_days),
            "revision_day": revision_day.isoformat(),
            "total_minutes": total_minutes,
            "total_hours": round(total_minutes / 60.0, 1),
            "difficulty_weights": {s: weights.get(s, 1.0) for s in subjects},
            "mock_test": {"date": mock_date.isoformat(),
                          "reminder": "Take a mock test on %s under exam conditions — "
                                      "same time limit, no notes, then mark it the same day."
                                      % mock_date.isoformat()},
            "progress_pct": 0,
            "progress": 0,
            "exam_night_advice": ("The night before the exam: stop studying by 9 pm, "
                                  "review only your short notes, and rest. Exam pressure "
                                  "builds when you cram late — sleep early so your mind is fresh."),
            "pressure_advice": ("Exam pressure is normal. When stress rises, breathe slowly, "
                                "do one small question first, and remember: the plan already "
                                "covered every subject — trust the revision you did.")}


def _weighted_split(subs, minutes_per_day, weights):
    """Split a day's minutes across its subjects by difficulty weight
    (hard 1.5x, normal 1.0x, easy 0.75x). Returns {subject: minutes}."""
    ws = [weights.get(s, 1.0) for s in subs]
    total_w = sum(ws) or 1.0
    out = {}
    given = 0
    for i, s in enumerate(subs):
        if i == len(subs) - 1:
            out[s] = minutes_per_day - given
        else:
            out[s] = round(minutes_per_day * ws[i] / total_w)
            given += out[s]
    return out


def generate_study_plan(h, user, body, query, params):
    subjects = body.get("subjects")
    if not isinstance(subjects, list) or not subjects:
        raise ValueError("subjects must be a non-empty list of subject names")
    if len(subjects) > 10:
        raise ValueError("at most 10 subjects")
    clean_subjects = []
    weights = {}
    for s in subjects:
        if isinstance(s, dict):
            name = clean_str(s.get("name"), 100, required=True, name="subject")
            diff = (s.get("difficulty") or "medium")
            diff = diff.strip().lower() if isinstance(diff, str) else "medium"
            weights[name] = {"hard": 1.5, "difficult": 1.5, "medium": 1.0,
                             "normal": 1.0, "easy": 0.75}.get(diff, 1.0)
            clean_subjects.append(name)
        else:
            name = clean_str(s, 100, required=True, name="subject")
            low = name.lower()
            if "(hard)" in low or "(difficult)" in low:
                weights[name] = 1.5
            elif "(easy)" in low:
                weights[name] = 0.75
            else:
                weights[name] = 1.0
            clean_subjects.append(name)
    # A top-level difficulties map ({subject: "hard"}) also works.
    diffs = body.get("difficulties")
    if isinstance(diffs, dict):
        for k, v in diffs.items():
            if isinstance(v, str):
                weights[k] = {"hard": 1.5, "difficult": 1.5, "medium": 1.0,
                              "normal": 1.0, "easy": 0.75}.get(v.strip().lower(), 1.0)
    exam_date = clean_date(body.get("exam_date"), name="exam_date", required=True)
    exam = date.fromisoformat(exam_date)
    today = date.today()
    if exam <= today:
        raise ValueError("exam date must be in the future")
    start_date = clean_date(body.get("start_date"), name="start_date") or today.isoformat()
    start = date.fromisoformat(start_date)
    if start < today:
        raise ValueError("start_date cannot be in the past")
    if start >= exam:
        raise ValueError("start_date must be before the exam date")
    hours = clean_int(body.get("hours_per_day"), "hours_per_day", minimum=1, maximum=12, default=2)
    save = body.get("save_as_tasks")
    if save is not None and not isinstance(save, bool):
        raise ValueError("save_as_tasks must be true or false")
    # Phone use during study: user-entered minutes only — the app never
    # reads live screen time from the phone (user privacy rule).
    phone_minutes = clean_int(body.get("phone_minutes"), "phone_minutes", minimum=0, maximum=1440, default=0)
    social_minutes = clean_int(body.get("social_minutes"), "social_minutes", minimum=0, maximum=1440, default=0)
    plan = _build_study_timetable(clean_subjects, start, exam, hours, weights)
    plan["phone_use"] = {
        "phone_minutes": phone_minutes, "social_minutes": social_minutes,
        "note": "User-entered minutes only — the app does not read live screen time. "
                "Keep your phone away during study hours to avoid distraction."}
    payload = {"subjects": clean_subjects, "exam_date": exam_date,
               "start_date": start_date, "hours_per_day": hours,
               "plan": plan,
               "note_en": ("Timetable computed from your subjects, start date, exam date "
                           "and hours per day only. Revision dates use 1 / 3 / 7 / 14 days "
                           "after each subject's first study day and are all before the exam."),
               "note_bn": ("সময়সূচি শুধু আপনার দেওয়া বিষয়, শুরুর তারিখ, পরীক্ষার তারিখ ও "
                           "দৈনিক ঘণ্টা থেকে হিসাব করা হয়েছে। রিভিশন ১ / ৩ / ৭ / ১৪ দিনের "
                           "ব্যবধানে, সবই পরীক্ষার আগে।")}
    if save:
        conn = _conn()
        try:
            list_name = "Study plan — %s" % exam_date
            cur = conn.execute(
                "INSERT INTO task_lists (user_id, name, kind) VALUES (?, ?, 'study')",
                (user["id"], list_name))
            list_id = cur.lastrowid
            made = []
            for day in plan["days"]:
                title = "%s: %s" % ("Final revision" if day["kind"] == "revision" else "Study",
                                    ", ".join(day["subjects"]))
                c2 = conn.execute(
                    "INSERT INTO tasks (user_id, list_id, title, notes, priority, due_date, status, recurrence)"
                    " VALUES (?, ?, ?, ?, 'medium', ?, 'todo', 'none')",
                    (user["id"], list_id, title,
                     "Study plan for exam %s — %d minutes" % (exam_date, day["minutes"]),
                     day["date"]))
                made.append(c2.lastrowid)
            for rev in plan["revision"]:
                for rdate in rev["revision_dates"]:
                    c2 = conn.execute(
                        "INSERT INTO tasks (user_id, list_id, title, notes, priority, due_date, status, recurrence)"
                        " VALUES (?, ?, ?, ?, 'medium', ?, 'todo', 'none')",
                        (user["id"], list_id, "Revise: %s" % rev["subject"],
                         "Spaced revision — first studied %s" % rev["first_studied"], rdate))
                    made.append(c2.lastrowid)
            conn.commit()
            payload["saved"] = {"list_id": list_id, "list_name": list_name,
                                "task_ids": made, "task_count": len(made)}
        finally:
            conn.close()
    return ok(payload, status=201 if save else 200)
