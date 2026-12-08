"""v2 module loader — Personal Life AI Agent.

Discovers app/modules/mod_*.py, collects META / TABLES / ROUTES /
AI_INTENTS, and dispatches /api/v2/* requests. A broken module is
logged and skipped at startup (never takes v1 down); the strict
check in tests/test_loader.py fails loudly instead.
"""
import glob
import importlib
import os
import re
import sys
import traceback

import db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULES = None


def _load_all():
    global _MODULES
    if _MODULES is not None:
        return _MODULES
    mods = []
    sys.path.insert(0, os.path.dirname(BASE_DIR))
    for path in sorted(glob.glob(os.path.join(BASE_DIR, "mod_*.py"))):
        name = os.path.basename(path)[:-3]
        try:
            mod = importlib.import_module("modules." + name)
        except Exception:
            sys.stderr.write("MODULE LOAD FAILED %s:\n%s\n" % (name, traceback.format_exc()))
            continue
        meta = getattr(mod, "META", None)
        if not meta or "slug" not in meta:
            sys.stderr.write("MODULE %s has no META.slug — skipped\n" % name)
            continue
        mods.append({
            "name": name,
            "module": mod,
            "meta": meta,
            "tables": list(getattr(mod, "TABLES", [])),
            "routes": list(getattr(mod, "ROUTES", [])),
            "ai_intents": list(getattr(mod, "AI_INTENTS", [])),
        })
    _MODULES = mods
    return mods


def reload():
    global _MODULES
    _MODULES = None
    return _load_all()


def init_tables(strict=False):
    """CREATE TABLE IF NOT EXISTS for every module (safe on v1 DBs)."""
    conn = db.get_conn()
    try:
        for m in _load_all():
            for stmt in m["tables"]:
                try:
                    conn.execute(stmt)
                except Exception as e:
                    sys.stderr.write("MODULE TABLE FAILED %s: %r\n" % (m["name"], e))
                    if strict:
                        raise
        conn.commit()
    finally:
        conn.close()


def manifest():
    out = []
    for m in _load_all():
        meta = dict(m["meta"])
        meta["features"] = list(meta.get("features", []))
        out.append(meta)
    return out


def _match(pattern, path):
    """Pattern like /api/v2/mail/{id} -> params dict, or None."""
    pp = [s for s in pattern.strip("/").split("/") if s]
    sp = [s for s in path.strip("/").split("/") if s]
    if len(pp) != len(sp):
        return None
    params = {}
    for a, b in zip(pp, sp):
        if a.startswith("{") and a.endswith("}"):
            params[a[1:-1]] = b
        elif a != b:
            return None
    return params


def scheduled_kinds():
    """Union of every module's SCHEDULED_ACTIONS keys (finding #11).
    The /api/scheduler/jobs endpoint validates new jobs against this
    whitelist so an unknown kind is rejected at create time (400)
    instead of being accepted and failing later in the scheduler."""
    kinds = set()
    for m in _load_all():
        kinds |= set(getattr(m["module"], "SCHEDULED_ACTIONS", {}).keys())
    return kinds


def _table_names(m):
    out = []
    for stmt in m["tables"]:
        mm = re.search(r"CREATE TABLE IF NOT EXISTS (\w+)", stmt)
        if mm:
            out.append(mm.group(1))
    return out


def _primary_resource(m):
    """The module's primary sub-resource for the generic bare routes
    (runtime-audit finding #1): GET /api/v2/<slug> and GET/PUT
    /api/v2/<slug>/{id} alias to this sub-resource's handlers.
    FEATURE 9 FIX (2026-12-06): bare POST /api/v2/<slug> and bare
    DELETE /api/v2/<slug>/{id} are NOT aliased — a write through a
    path that names no resource once silently created/deleted a real
    birthday (a mistyped weather-alert id deleted birthday id 5 and
    got a 200), so those methods return None and the server answers
    404 unknown-route; use the explicit /api/v2/<slug>/<resource>
    routes instead. Picked from ROUTES: the first sub-resource (in
    route order) with a GET list + POST create, scored by how complete
    its item CRUD is (update+delete, or get+delete, or get) and by
    whether its name matches the module's first table. Returns
    {'seg': str, 'list'|'create'|'get'|'update'|'delete': fn-name}
    with missing item ops left out (the generic DB fallback covers
    them), or None if the module has no list+create sub-resource."""
    slug = m["meta"]["slug"]
    segs = []
    for (_rm, pat, _fn) in m["routes"]:
        parts = [s for s in pat.strip("/").split("/") if s]
        if len(parts) >= 4 and parts[:3] == ["api", "v2", slug]:
            seg = parts[3]
            if not seg.startswith("{") and seg not in segs:
                segs.append(seg)
    tables = _table_names(m)
    first_tokens = set(re.split(r"_", tables[0])) if tables else set()
    best = None
    for i, seg in enumerate(segs):
        ops = {}
        for (rm, pat, fn) in m["routes"]:
            parts = [s for s in pat.strip("/").split("/") if s]
            if len(parts) == 4 and parts[:3] == ["api", "v2", slug] and parts[3] == seg:
                if rm == "GET":
                    ops.setdefault("list", fn)
                elif rm == "POST":
                    ops.setdefault("create", fn)
            elif len(parts) == 5 and parts[:3] == ["api", "v2", slug] \
                    and parts[3] == seg and parts[4].startswith("{"):
                if rm == "GET":
                    ops.setdefault("get", fn)
                elif rm == "PUT":
                    ops.setdefault("update", fn)
                elif rm == "DELETE":
                    ops.setdefault("delete", fn)
        if "list" not in ops or "create" not in ops:
            continue
        score = 0
        # One point per item op present, +1 for complete item CRUD:
        # a resource you can get, update and delete is a better
        # "primary resource" than one you can only list and create.
        score += len({"get", "update", "delete"} & set(ops))
        if {"get", "update", "delete"} <= set(ops):
            score += 1
        if set(re.split(r"[-_]", seg)) & first_tokens:
            score += 2
        score += (len(segs) - i) * 0.01  # earliest wins ties
        if best is None or score > best[0]:
            best = (score, {"seg": seg, **ops})
    return best[1] if best else None


def _table_for_resource(m, seg):
    """Best-guess table for a primary sub-resource, for the generic
    item fallback (used only when the module has no get/update/delete
    handler for it). Scored by shared name tokens with the segment,
    then by TABLES order; only tables with id + user_id columns qualify
    (checked live against the DB)."""
    seg_tokens = set(re.split(r"[-_]", seg))
    scored = []
    for idx, table in enumerate(_table_names(m)):
        toks = set(table.split("_"))
        shared = len(seg_tokens & toks)
        scored.append((-shared, idx, table))
    scored.sort()
    conn = db.get_conn()
    try:
        for attempt in range(2):
            for _neg, _idx, table in scored:
                try:
                    cols = [r[1] for r in conn.execute(
                        "PRAGMA table_info(%s)" % table).fetchall()]
                except Exception:
                    continue
                if "id" in cols and "user_id" in cols:
                    return table, cols
            # Tables are created at server startup (init_tables); if
            # they are missing (e.g. a fresh DB), create them and retry.
            if attempt == 0:
                try:
                    init_tables()
                except Exception:
                    pass
    finally:
        conn.close()
    return None, []


def _generic_item(m, user, body, method, item_id):
    """DB-level get/update/delete for a primary resource whose module
    has no item handler for that method. Ownership is enforced
    (user_id = caller); returns (status, payload) like a module fn."""
    primary = _primary_resource(m)
    table, cols = _table_for_resource(m, primary["seg"])
    if table is None:
        return 404, {"ok": False, "error": "not found"}
    try:
        rid = int(item_id)
    except (TypeError, ValueError):
        return 404, {"ok": False, "error": "not found"}
    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM %s WHERE id=? AND user_id=?" % table,
            (rid, user["id"])).fetchone()
        if row is None:
            return 404, {"ok": False, "error": "not found"}
        if method == "GET":
            return 200, {"ok": True, "item": dict(row)}
        if method == "DELETE":
            conn.execute("DELETE FROM %s WHERE id=?" % table, (rid,))
            conn.commit()
            return 200, {"ok": True, "deleted": True}
        # PUT: update only real columns the caller sent, never id/user_id.
        sets, args = [], []
        for key, val in (body or {}).items():
            if key in cols and key not in ("id", "user_id", "created_at"):
                sets.append("%s=?" % key)
                args.append(val)
        if not sets:
            return 400, {"ok": False, "error": "nothing to update"}
        args.append(rid)
        conn.execute("UPDATE %s SET %s WHERE id=?" % (table, ", ".join(sets)), args)
        conn.commit()
        row = conn.execute("SELECT * FROM %s WHERE id=?" % table, (rid,)).fetchone()
        return 200, {"ok": True, "item": dict(row)}
    finally:
        conn.close()


def _call_module_fn(m, fname, handler, user, body, query, params):
    """Invoke one module handler with the dispatcher's error mapping."""
    fn = getattr(m["module"], fname, None)
    if fn is None:
        return None
    try:
        return fn(handler, user, body, query, params)
    except LookupError:
        return 404, {"ok": False, "error": "not found"}
    except PermissionError:
        return 403, {"ok": False, "error": "not allowed"}
    except ValueError as e:
        return 400, {"ok": False, "error": str(e)}


def dispatch(handler, method, path, user, query):
    """Returns (status, payload, extra_headers) or None if no v2 route."""
    if path == "/api/v2" and method == "GET":
        return 200, {"ok": True, "modules": manifest()}, None
    body = {}
    if method in ("POST", "PUT", "PATCH", "DELETE"):
        ctype = (handler.headers.get("Content-Type") or "")
        if "multipart/form-data" in ctype:
            # Multipart bodies are parsed by the handler itself via
            # modules._common.parse_multipart(handler._read_body(), ctype);
            # parsing them as JSON would raise and block the upload.
            body = {}
        else:
            body = handler._json_body()
    for m in _load_all():
        for (rmethod, pattern, fname) in m["routes"]:
            if rmethod != method:
                continue
            params = _match(pattern, path)
            if params is None:
                continue
            fn = getattr(m["module"], fname, None)
            if fn is None:
                return 500, {"ok": False, "error": "module route missing: %s" % fname}, None
            try:
                status, payload = fn(handler, user, body, query, params)
            except LookupError:
                return 404, {"ok": False, "error": "not found"}, None
            except PermissionError:
                return 403, {"ok": False, "error": "not allowed"}, None
            except ValueError as e:
                return 400, {"ok": False, "error": str(e)}, None
            return status, payload, None
    # ---- generic bare routes (finding #1) ----
    # API_CONTRACT documents GET /api/v2/<slug> and GET/PUT
    # /api/v2/<slug>/{id} for every slug, but only mail/calendar/tasks
    # had explicit bare routes — the other 21 modules 404'd. Alias
    # the read-only bare routes to each module's primary sub-resource
    # (see _primary_resource); a missing item handler falls back to a
    # DB-level get/update on that resource's table, still enforcing
    # per-user ownership. FEATURE 9 FIX (2026-12-06): bare POST
    # /api/v2/<slug> and bare DELETE /api/v2/<slug>/{id} are NOT
    # aliased — a destructive write must never be reachable through a
    # path that names no resource (a mistyped id once deleted a real
    # birthday and got a 200); those return None below so the server
    # answers 404 unknown-route. Auth + CSRF are enforced by the
    # server before dispatch() is reached.
    parts = [s for s in path.strip("/").split("/") if s]
    if len(parts) in (3, 4) and parts[:2] == ["api", "v2"] \
            and method in ("GET", "POST", "PUT", "DELETE"):
        slug = parts[2]
        for m in _load_all():
            if m["meta"]["slug"] != slug:
                continue
            primary = _primary_resource(m)
            if primary is None:
                return None
            if len(parts) == 3:
                if method == "GET":
                    res = _call_module_fn(m, primary["list"], handler, user, body, query, {})
                else:
                    # FEATURE 9 FIX: only the read-only bare GET list
                    # is aliased. Bare POST used to create on the
                    # primary resource; bare PUT/DELETE on a bare
                    # collection URL were already unrouted. None of
                    # them is a generic route: fall through to the
                    # server's 404 (unknown routes are 404 JSON per
                    # API_CONTRACT). Use POST
                    # /api/v2/<slug>/<resource> to create instead.
                    return None
            else:
                item_id = parts[3]
                if method == "DELETE":
                    # FEATURE 9 FIX: a destructive DELETE must never
                    # be reachable through a bare /api/v2/<slug>/{id}
                    # path that names no resource — a mistyped id
                    # (e.g. a weather-alert id, or any wrong
                    # /zerotouch-daily/<n>) silently deleted a real
                    # birthday and got a 200. Not a generic route:
                    # the server answers 404 unknown-route. Use
                    # DELETE /api/v2/<slug>/<resource>/{id} instead.
                    return None
                op = {"GET": "get", "PUT": "update"}.get(method)
                if op is None:
                    # POST on an item URL is not a generic route.
                    return None
                if op in primary:
                    # Item handlers use different param names per module
                    # ({id}, {pid}, {cid}, ...); pass the id under every
                    # common name so the handler finds its own.
                    _params = {"id": item_id}
                    for _k in ("pid", "cid", "eid", "tid", "lid", "bid",
                               "nid", "did", "gid", "mid", "rid", "sid",
                               "vid", "aid", "fid", "hid", "oid", "qid"):
                        _params[_k] = item_id
                    res = _call_module_fn(m, primary[op], handler, user, body, query,
                                          _params)
                else:
                    res = _generic_item(m, user, body, method, item_id)
            if res is None:
                return 500, {"ok": False, "error": "module route missing"}, None
            status, payload = res
            return status, payload, None
    return None


def execute_preview(conn, user, kind, payload):
    """Runs a v2 module's approved preview. Returns result dict, or None
    if no module owns this kind (caller then raises unknown-kind)."""
    for m in _load_all():
        executors = getattr(m["module"], "PREVIEW_EXECUTORS", {})
        fn = executors.get(kind)
        if fn is not None:
            return fn(conn, user, payload)
    return None


def execute_scheduled(conn, user, kind, payload):
    """Runs a module's scheduled action (v3 scheduler). The action must
    have been approved by the user at scheduling time, or only create a
    preview/notification for later approval. Returns result dict, or
    None if no module owns this kind."""
    for m in _load_all():
        actions = getattr(m["module"], "SCHEDULED_ACTIONS", {})
        fn = actions.get(kind)
        if fn is not None:
            return fn(conn, user, payload)
    return None


_BN_SUFFIX = r"(?:গুলোর|গুলির|গুলো|গুলি|দের|য়ের|এরা|এর|ের|টার|টির|কে|তে|টা|টি|রা|র|ে|য়)"
_WORD = r"[\w\u0980-\u09FF]"
_TRIGGER_RE = {}


def _trigger_re(trigger):
    """Compiled trigger pattern, cached per trigger.

    Python's ``re`` cache holds only 512 patterns and this app has 584
    triggers, so compiling inside _trigger_hit recompiled every pattern
    on every message (~0.2s per chat message). Precompiling once per
    process keeps the scan at a few ms.
    """
    rx = _TRIGGER_RE.get(trigger)
    if rx is None:
        pat = (r"(?<!" + _WORD + r")" + re.escape(trigger) +
               r"(?:" + _BN_SUFFIX + r"(?!" + _WORD + r")"
               r"|(?:s|es)(?![A-Za-z])"
               r"|(?!" + _WORD + r"))")
        rx = re.compile(pat)
        _TRIGGER_RE[trigger] = rx
    return rx


def _trigger_hit(message, trigger):
    """Word-boundary-aware trigger match.

    A trigger must not match inside a longer word — e.g. "plan my day"
    must not fire inside "replan my day" (the "re" prefix is part of a
    different word). Plain ``\\b`` is wrong for Bengali: most Bengali
    words end in a vowel sign (non-\\w), so ``\\b`` fails on the common
    "ভর্তি পরীক্ষা" while matching "ভর্তির". So the boundary is a
    custom word-character class covering the whole Bengali block.

    Two same-word continuations still count as a hit:
    - Bengali inflection suffixes after a stem (ভর্তির, বিলের, কাজের,
      মিটিংয়ের, পরীক্ষায়, শিক্ষকদের, বইগুলো) — longest first;
    - a Latin plural s/es (crops, teachers, bills).
    """
    t = trigger.strip().lower()
    if not t:
        return False
    return _trigger_re(t).search(message.lower()) is not None


def try_ai_intents(user_id, message, lang):
    """Called by ai_engine after v1 intents. Returns a handle_chat-style
    dict or None. Each intent fn: fn(conn, user_id, message, lang)."""
    conn = db.get_conn()
    try:
        for m in _load_all():
            for intent in m["ai_intents"]:
                triggers = intent.get("bn", []) + intent.get("en", [])
                if not any(_trigger_hit(message, t) for t in triggers):
                    continue
                fn = getattr(m["module"], intent["fn"], None)
                if fn is None:
                    continue
                try:
                    res = fn(conn, user_id, message, lang)
                except Exception as e:
                    sys.stderr.write("AI INTENT FAILED %s: %r\n" % (intent.get("name"), e))
                    continue
                if res:
                    return res
        return None
    finally:
        conn.close()
