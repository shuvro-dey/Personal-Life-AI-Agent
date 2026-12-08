"""Verification codes — AIVERSE auth (2026-12-08).

Every new registration must enter a 6-digit code before the account
activates. Only a salted SHA-256 HASH of the code is stored.

Delivery, honestly:
  * Email is sent ONLY when the OPERATOR configured a sender via env
    (AIVERSE_SMTP_HOST, AIVERSE_SMTP_PORT, AIVERSE_SMTP_USER,
    AIVERSE_SMTP_PASSWORD, AIVERSE_SMTP_FROM, AIVERSE_SMTP_TLS=1).
    The user's own connected Gmail is never used silently.
  * SMS is impossible at zero cost (no free SMS gateway, no one's
    API), so phone-only accounts can never receive a real message.
  * With no sender configured the API returns delivery="local_demo"
    plus the code, for clearly-labelled on-screen demo display.
    It never claims a code was sent when it was not.
  * If SMTP is configured but the send fails, delivery is
    "email_failed" and the code is NOT exposed.

Stdlib only.
"""
import hashlib
import os
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

CODE_TTL = timedelta(minutes=10)
MAX_ATTEMPTS = 5
RESEND_COOLDOWN = timedelta(seconds=60)


def _now():
    return datetime.now(timezone.utc)


def _iso(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _hash(code, salt_hex):
    return hashlib.sha256(
        (salt_hex + ":" + code).encode("utf-8")).hexdigest()


def _settings(conn):
    try:
        rows = conn.execute(
            "SELECT key, value FROM app_settings WHERE key LIKE 'smtp_sender_%'"
        ).fetchall()
    except Exception:
        return {}
    return {r["key"][len("smtp_sender_"):]: r["value"] for r in rows}


def sender_config(conn):
    """Operator SMTP sender config, or None. Env AIVERSE_SMTP_*
    overrides the settings stored via PUT /api/auth/smtp-sender
    (password encrypted with email_connect's scheme, never returned
    by any API). Returns dict incl. password — internal use only."""
    if os.environ.get("AIVERSE_SMTP_HOST") and os.environ.get("AIVERSE_SMTP_FROM"):
        return {
            "source": "env",
            "host": os.environ["AIVERSE_SMTP_HOST"],
            "port": int(os.environ.get("AIVERSE_SMTP_PORT") or "587"),
            "user": os.environ.get("AIVERSE_SMTP_USER") or "",
            "password": os.environ.get("AIVERSE_SMTP_PASSWORD") or "",
            "from": os.environ["AIVERSE_SMTP_FROM"],
            "tls": os.environ.get("AIVERSE_SMTP_TLS") == "1",
        }
    s = _settings(conn)
    if not s.get("host") or not s.get("from"):
        return None
    password = ""
    if s.get("password_enc"):
        import email_connect
        password = email_connect.decrypt_password(s["password_enc"])
    return {
        "source": "settings",
        "host": s["host"],
        "port": int(s.get("port") or "587"),
        "user": s.get("user") or "",
        "password": password,
        "from": s["from"],
        "tls": s.get("tls") == "1",
    }


def save_sender_config(conn, host, port, user, password, sender, tls):
    """Store operator sender settings; password encrypted, write-only.
    password=None keeps the previously stored one. Caller commits."""
    import email_connect
    values = {"host": host, "port": str(port), "user": user or "",
              "from": sender, "tls": "1" if tls else "0"}
    if password:
        values["password_enc"] = email_connect.encrypt_password(password)
    for k, v in values.items():
        conn.execute(
            "INSERT INTO app_settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            ("smtp_sender_" + k, v))


def clear_sender_config(conn):
    conn.execute("DELETE FROM app_settings WHERE key LIKE 'smtp_sender_%'")


def public_sender_status(conn):
    """Status for the client — never includes the password."""
    cfg = sender_config(conn)
    if cfg is None:
        return {"configured": False, "source": None, "host": None,
                "port": None, "user": None, "from": None, "tls": None,
                "has_password": False}
    return {"configured": True, "source": cfg["source"],
            "host": cfg["host"], "port": cfg["port"], "user": cfg["user"],
            "from": cfg["from"], "tls": cfg["tls"],
            "has_password": bool(cfg["password"])}


def send_email(cfg, to_addr, subject, body):
    """Send via the operator SMTP sender. Raises on failure (caller
    reports it honestly, never claims sent)."""
    msg = EmailMessage()
    msg["From"] = cfg["from"]
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP(cfg["host"], int(cfg["port"]), timeout=15) as smtp:
        if cfg.get("tls"):
            smtp.starttls()
        if cfg.get("user"):
            smtp.login(cfg["user"], cfg.get("password") or "")
        smtp.send_message(msg)
    return True


def send_code_email(cfg, to_addr, code):
    return send_email(
        cfg, to_addr, "Your AIVERSE verification code",
        "Your AIVERSE verification code is %s.\n"
        "It expires in 10 minutes. If you did not create an account, "
        "ignore this email.\n" % code)


def issue(conn, user_id, email):
    """Create a fresh code for the user (invalidating older ones),
    deliver it, and return the delivery dict for the API response.
    Caller commits. The plain code appears in the result ONLY for
    local_demo delivery."""
    code = "%06d" % secrets.randbelow(1_000_000)
    salt = secrets.token_hex(16)
    conn.execute(
        "UPDATE verification_codes SET consumed_at=datetime('now') "
        "WHERE user_id=? AND consumed_at IS NULL", (user_id,))
    conn.execute(
        "INSERT INTO verification_codes "
        "(user_id, code_hash, salt, attempts, expires_at) "
        "VALUES (?, ?, ?, 0, ?)",
        (user_id, _hash(code, salt), salt, _iso(_now() + CODE_TTL)))
    result = {"code_expires_in": int(CODE_TTL.total_seconds())}
    cfg = sender_config(conn) if email else None
    if email and cfg:
        try:
            send_code_email(cfg, email, code)
            result["delivery"] = "email"
        except Exception:
            result["delivery"] = "email_failed"
    else:
        # No operator sender (or phone-only account: SMS impossible
        # at zero cost). Labelled demo delivery, never "sent".
        result["delivery"] = "local_demo"
        result["verification_code"] = code
    return result


def resend_cooldown_left(conn, user_id):
    """Seconds until a resend is allowed (0 = allowed now)."""
    row = conn.execute(
        "SELECT created_at FROM verification_codes WHERE user_id=? "
        "ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
    if row is None:
        return 0
    created = datetime.strptime(
        row["created_at"], "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=timezone.utc)
    left = (created + RESEND_COOLDOWN - _now()).total_seconds()
    return max(0, int(left + 0.999))


def check(conn, user_id, code):
    """Verify a submitted code. Returns (status, attempts_left):
    status in ok | wrong | expired | too_many | none.
    Caller commits (attempt counter / consumption are written here).
    """
    if not isinstance(code, str) or not code.strip().isdigit():
        return "wrong", None
    code = code.strip()
    row = conn.execute(
        "SELECT id, code_hash, salt, attempts, expires_at "
        "FROM verification_codes WHERE user_id=? AND consumed_at IS NULL "
        "ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
    if row is None:
        return "none", None
    if row["expires_at"] < _iso(_now()):
        return "expired", None
    if row["attempts"] >= MAX_ATTEMPTS:
        return "too_many", 0
    if secrets.compare_digest(_hash(code, row["salt"]), row["code_hash"]):
        conn.execute(
            "UPDATE verification_codes SET consumed_at=datetime('now') "
            "WHERE id=?", (row["id"],))
        return "ok", None
    attempts = row["attempts"] + 1
    conn.execute("UPDATE verification_codes SET attempts=? WHERE id=?",
                 (attempts, row["id"]))
    if attempts >= MAX_ATTEMPTS:
        return "too_many", 0
    return "wrong", MAX_ATTEMPTS - attempts
