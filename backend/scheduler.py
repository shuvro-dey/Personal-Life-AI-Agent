"""Background scheduler — Personal Life AI Agent v3 (FINAL).

Stdlib only (threading + sqlite3). The scheduler runs inside the app
server process: a daemon thread wakes every 30 seconds and executes
due jobs from the `scheduler_jobs` table (created by
modules._common.schedule_job / SCHEDULER_JOBS_DDL).

Rules (from Shuvro, no exceptions):
- Jobs run ONLY while the user runs the server. If the server is off,
  nothing fires; due jobs run on the next start. The UI says this.
- A job's outward effect must already have been approved by the user
  at scheduling time (e.g. a scheduled post the user previewed), OR
  the action only creates a preview / notification / audit entry for
  later approval. The scheduler NEVER auto-sends a message or posts
  something the user has not approved.
- Every execution is written to the audit log.
"""
import json
import threading
import time
import traceback
from datetime import datetime, timedelta

import db

POLL_SECONDS = 30

# Finding (scheduler stress test): two poll ticks must never execute the
# same job concurrently. _RUN_LOCK serialises run_due_once() in-process,
# and each job is *claimed* (status pending -> running, committed
# before execution) so a second tick — or a second process — skips it.
# A job left 'running' for >10 minutes (e.g. the server died mid-run)
# is treated as stale and re-queued as pending on the next pass.
_RUN_LOCK = threading.Lock()
_STALE_RUNNING_SECONDS = 600


def _now_str(dt=None):
    return (dt or datetime.utcnow()).strftime("%Y-%m-%d %H:%M:%S")


def _parse_run_at(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return None


def run_due_once(now=None):
    """Execute all due pending jobs once. Returns (ran, failed) counts.
    Safe to call from tests: uses a fresh connection per call.
    Concurrency: a non-blocking lock makes overlapping poll ticks a
    no-op (returns 0, 0), and each job is claimed (pending -> running)
    before its action runs, so no job can fire twice."""
    now_dt = now or datetime.utcnow()
    now_s = _now_str(now_dt)
    if not _RUN_LOCK.acquire(blocking=False):
        return 0, 0
    ran, failed = 0, 0
    try:
        import modules
    except Exception as e:
        print("scheduler: cannot import modules: %r" % e, flush=True)
        _RUN_LOCK.release()
        return 0, 1
    conn = db.get_conn()
    try:
        # Table may not exist on a v1 DB until a job is created; create it.
        try:
            from modules._common import SCHEDULER_JOBS_DDL
            conn.execute(SCHEDULER_JOBS_DDL)
            conn.commit()
        except Exception:
            pass
        # Re-queue jobs stuck in 'running' from a crashed earlier run.
        try:
            stale_before = _now_str(now_dt - timedelta(seconds=_STALE_RUNNING_SECONDS))
            conn.execute(
                "UPDATE scheduler_jobs SET status='pending', last_result='re-queued after stale running state' "
                "WHERE status='running' AND COALESCE(last_run, run_at) <= ?",
                (stale_before,))
            conn.commit()
        except Exception:
            pass
        jobs = conn.execute(
            "SELECT * FROM scheduler_jobs WHERE status='pending' AND run_at<=? "
            "ORDER BY run_at ASC LIMIT 50", (now_s,)).fetchall()
        for job in jobs:
            j = dict(job)
            # Claim the job first: only the tick that flips it to
            # 'running' executes it; a concurrent tick sees 'running'
            # and skips it (its SELECT only takes 'pending' rows).
            cur = conn.execute(
                "UPDATE scheduler_jobs SET status='running', last_run=? "
                "WHERE id=? AND status='pending'", (now_s, j["id"]))
            conn.commit()
            if cur.rowcount != 1:
                continue
            try:
                payload = json.loads(j.get("payload") or "{}")
            except ValueError:
                payload = {}
            user_row = conn.execute(
                "SELECT * FROM users WHERE id=?", (j["user_id"],)).fetchone()
            if user_row is None:
                conn.execute("UPDATE scheduler_jobs SET status='failed', "
                             "last_result='user gone' WHERE id=?", (j["id"],))
                conn.commit()
                failed += 1
                continue
            user = db.full_user(user_row)
            try:
                result = modules.execute_scheduled(conn, user, j["kind"], payload)
            except Exception as e:
                traceback.print_exc()
                result = None
                conn.execute(
                    "UPDATE scheduler_jobs SET status='failed', last_run=?, "
                    "last_result=? WHERE id=?",
                    (now_s, ("error: %s" % e)[:500], j["id"]))
                conn.commit()
                failed += 1
                continue
            if result is None:
                conn.execute(
                    "UPDATE scheduler_jobs SET status='failed', last_run=?, "
                    "last_result='unknown kind' WHERE id=?",
                    (now_s, j["id"]))
                conn.commit()
                failed += 1
                continue
            ran += 1
            detail = ("scheduled %s -> %s" % (j["kind"], json.dumps(
                result, ensure_ascii=False, default=str)[:400]))
            try:
                db.audit(conn, j["user_id"], "scheduler_run", detail)
            except Exception:
                pass
            repeat = (j.get("repeat") or "once").lower()
            if repeat == "daily":
                nxt = _parse_run_at(j["run_at"]) or now_dt
                conn.execute(
                    "UPDATE scheduler_jobs SET status='pending', run_at=?, last_run=?, "
                    "last_result=? WHERE id=?",
                    (_now_str(nxt + timedelta(days=1)), now_s,
                     json.dumps(result, ensure_ascii=False, default=str)[:500],
                     j["id"]))
            elif repeat == "weekly":
                nxt = _parse_run_at(j["run_at"]) or now_dt
                conn.execute(
                    "UPDATE scheduler_jobs SET status='pending', run_at=?, last_run=?, "
                    "last_result=? WHERE id=?",
                    (_now_str(nxt + timedelta(days=7)), now_s,
                     json.dumps(result, ensure_ascii=False, default=str)[:500],
                     j["id"]))
            else:
                conn.execute(
                    "UPDATE scheduler_jobs SET status='done', last_run=?, "
                    "last_result=? WHERE id=?",
                    (now_s, json.dumps(result, ensure_ascii=False,
                                       default=str)[:500], j["id"]))
            conn.commit()
    finally:
        conn.close()
        _RUN_LOCK.release()
    return ran, failed


def _loop(stop_event):
    while not stop_event.is_set():
        try:
            run_due_once()
        except Exception:
            traceback.print_exc()
        # Email polling (v3.1.2): check connected mailboxes whose last
        # sync is older than their poll interval. Never sends mail —
        # rules only create previews for the user to approve.
        try:
            import email_connect
            email_connect.poll_due_accounts()
        except Exception:
            traceback.print_exc()
        # BLC polling (2026-12-08): same pattern — check connected BLC
        # accounts whose last sync is older than their poll interval.
        # Never posts anything; sync only reads courses, deadlines
        # and notices into the local cache.
        try:
            import blc_connect
            blc_connect.poll_due_accounts()
        except Exception:
            traceback.print_exc()
        stop_event.wait(POLL_SECONDS)


def start_scheduler():
    """Start the daemon scheduler thread. Returns (thread, stop_event)."""
    stop_event = threading.Event()
    t = threading.Thread(target=_loop, args=(stop_event,),
                         name="plaa-scheduler", daemon=True)
    t.start()
    return t, stop_event
