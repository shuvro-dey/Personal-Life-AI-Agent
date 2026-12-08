"""Self-hosted signup CAPTCHA — Personal Life AI Agent.

Zero cost, no third-party service: the challenge is generated and
verified entirely inside this app (stdlib only). No Google reCAPTCHA,
hCaptcha, Cloudflare Turnstile or any external CAPTCHA — using one
would break the project's zero-cost / no-one's-API rule.

How it works
------------
* Image challenge: a 5-character code (letters + digits, ambiguous
  0/O/1/I/L removed) rendered as an SVG built from a tiny built-in
  5x7 bitmap font. Each glyph is a set of small filled <rect>s,
  randomly rotated/jittered, on a light background with noise rects
  and wavy lines. The answer is NEVER in the SVG or the response —
  it lives server-side only, in the ``captcha_challenges`` table.
* Math fallback: a server-generated "8 + 6 = ?" question, same
  verification path, for users who cannot read the image.
* One-time use: a challenge is deleted on a correct answer, on
  3 failed attempts, or after 5 minutes. Reusing a spent challenge
  always fails. Registration cannot be created by calling the API
  directly without a solved CAPTCHA (production mode).

Test mode
---------
When the server env var ``CAPTCHA_TEST_MODE=1`` is set:
(a) ``GET /api/auth/captcha`` also returns the answer in the
response, and (b) ``POST /api/auth/register`` without captcha
fields is accepted (so the existing test suites, which register
users directly, keep working unchanged). In production (env
unset) there is no bypass: register without a valid solved
challenge is rejected with 400. The env var is only ever set by
the test scripts (``tests/test_*.py`` and the smoke test) — never
by ``server.py`` itself.
"""

import os
import random
import secrets
from datetime import datetime, timedelta, timezone

import db

TEST_MODE = os.environ.get("CAPTCHA_TEST_MODE") == "1"

EXPIRY = timedelta(minutes=5)
MAX_ATTEMPTS = 3
CODE_LEN = 5

# Characters used in image codes. Ambiguous 0/O, 1/I/L are left out so a
# human never has to guess which one was drawn.
CHARS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"

# Tiny built-in 5x7 bitmap font: each glyph is 7 rows of 5 cells.
_FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "J": ("..###", "....#", "....#", "....#", "....#", "#...#", ".###."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
}

_GLYPH_COLORS = ("#0F766E", "#1F2937", "#B45309", "#1D4ED8")
_CELL = 8          # px per bitmap cell
_GLYPH_W = 5 * _CELL
_GLYPH_GAP = 12
_PAD_X = 16
_PAD_Y = 16
_IMG_W = _PAD_X * 2 + CODE_LEN * _GLYPH_W + (CODE_LEN - 1) * _GLYPH_GAP
_IMG_H = _PAD_Y * 2 + 7 * _CELL


def ensure_tables(conn=None):
    """CREATE TABLE IF NOT EXISTS captcha_challenges (safe to call often)."""
    own = conn is None
    if own:
        conn = db.get_conn()
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS captcha_challenges ("
            "id TEXT PRIMARY KEY, answer TEXT NOT NULL, kind TEXT NOT NULL, "
            "created_at TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0)")
        conn.commit()
    finally:
        if own:
            conn.close()


def _now():
    return datetime.now(timezone.utc)


def _iso(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _prune(conn):
    """Drop challenges older than 10 minutes (housekeeping on create)."""
    conn.execute("DELETE FROM captcha_challenges WHERE created_at < ?",
                 (_iso(_now() - timedelta(minutes=10)),))


def _render_svg(code):
    """Render the code as an SVG of jittered, rotated bitmap glyphs."""
    rng = random.Random()
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
             'viewBox="0 0 %d %d" role="img" aria-label="captcha image">'
             % (_IMG_W, _IMG_H, _IMG_W, _IMG_H)]
    parts.append('<rect width="100%" height="100%" fill="#F7F5F0"/>')
    # noise: small light rects scattered over the background
    for _ in range(26):
        x = rng.randint(0, _IMG_W - 4)
        y = rng.randint(0, _IMG_H - 4)
        parts.append('<rect x="%d" y="%d" width="3" height="3" fill="#D8D3C8"/>'
                     % (x, y))
    # two wavy lines crossing the image
    for y0 in (_IMG_H // 3, 2 * _IMG_H // 3):
        pts = " ".join("%d,%d" % (x, y0 + rng.randint(-7, 7))
                       for x in range(0, _IMG_W + 1, 18))
        parts.append('<polyline points="%s" fill="none" stroke="#C9C2B2" '
                     'stroke-width="1.5"/>' % pts)
    # the glyphs themselves
    for i, ch in enumerate(code):
        glyph = _FONT[ch]
        gx = _PAD_X + i * (_GLYPH_W + _GLYPH_GAP)
        gy = _PAD_Y
        cx = gx + _GLYPH_W // 2
        cy = gy + 7 * _CELL // 2
        angle = rng.randint(-13, 13)
        jx = rng.randint(-2, 2)
        jy = rng.randint(-2, 2)
        color = rng.choice(_GLYPH_COLORS)
        parts.append('<g transform="rotate(%d %d %d) translate(%d %d)" fill="%s">'
                     % (angle, cx, cy, jx, jy, color))
        for row, line in enumerate(glyph):
            for col, cell in enumerate(line):
                if cell == "#":
                    parts.append('<rect x="%d" y="%d" width="%d" height="%d"/>'
                                 % (gx + col * _CELL, gy + row * _CELL,
                                    _CELL - 1, _CELL - 1))
        parts.append('</g>')
    parts.append('</svg>')
    return "".join(parts)


def create_challenge(kind="image"):
    """Create a challenge. Returns a dict for the API response.

    kind "image" -> {challenge_id, type, svg}; kind "math" ->
    {challenge_id, type, question}. In test mode the answer is also
    included (``answer`` key) so automated tests can solve it.
    """
    kind = kind if kind == "math" else "image"
    if kind == "math":
        a = random.randint(2, 15)
        b = random.randint(2, 15)
        if random.random() < 0.5:
            answer = str(a + b)
            question = "%d + %d = ?" % (a, b)
        else:
            if b > a:
                a, b = b, a
            answer = str(a - b)
            question = "%d - %d = ?" % (a, b)
        payload = {"type": "math", "question": question}
    else:
        code = "".join(secrets.choice(CHARS) for _ in range(CODE_LEN))
        answer = code
        payload = {"type": "image", "svg": _render_svg(code)}
    challenge_id = secrets.token_urlsafe(16)
    conn = db.get_conn()
    try:
        ensure_tables(conn)
        _prune(conn)
        conn.execute(
            "INSERT INTO captcha_challenges (id, answer, kind, created_at, attempts) "
            "VALUES (?, ?, ?, ?, 0)",
            (challenge_id, answer, kind, _iso(_now())))
        conn.commit()
    finally:
        conn.close()
    out = {"challenge_id": challenge_id}
    out.update(payload)
    if TEST_MODE:
        out["answer"] = answer
    return out


def verify(challenge_id, answer):
    """Verify an answer. Returns (ok, error_message_or_None).

    One-time use: the challenge row is deleted on success, on the
    3rd failed attempt, and on expiry (5 minutes). Case-insensitive,
    surrounding whitespace ignored.
    """
    if not challenge_id or not isinstance(answer, str) or not answer.strip():
        return False, "captcha required — please solve the challenge"
    conn = db.get_conn()
    try:
        ensure_tables(conn)
        row = conn.execute(
            "SELECT * FROM captcha_challenges WHERE id=?", (challenge_id,)
        ).fetchone()
        if row is None:
            return False, "captcha expired — please try a new challenge"
        try:
            created = datetime.strptime(row["created_at"], "%Y-%m-%d %H:%M:%S")
        except (ValueError, TypeError):
            created = _now() - timedelta(hours=1)
        if _now() - created.replace(tzinfo=timezone.utc) > EXPIRY:
            conn.execute("DELETE FROM captcha_challenges WHERE id=?", (challenge_id,))
            conn.commit()
            return False, "captcha expired — please try a new challenge"
        attempts = int(row["attempts"]) + 1
        if answer.strip().upper() == row["answer"].upper():
            conn.execute("DELETE FROM captcha_challenges WHERE id=?", (challenge_id,))
            conn.commit()
            return True, None
        if attempts >= MAX_ATTEMPTS:
            conn.execute("DELETE FROM captcha_challenges WHERE id=?", (challenge_id,))
            conn.commit()
            return False, ("captcha incorrect — too many attempts, "
                           "please try a new challenge")
        conn.execute("UPDATE captcha_challenges SET attempts=? WHERE id=?",
                     (attempts, challenge_id))
        conn.commit()
        return False, "captcha incorrect — please try the new image"
    finally:
        conn.close()
