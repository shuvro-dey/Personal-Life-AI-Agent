#!/usr/bin/env python3
"""Regression tests for the wiki 'false offline' bug (v3.1, user bug #2).

Shuvro asked "বঙ্গবন্ধু শেখ মুজিবুর রহমানের জীবনী দাও" and got
"দুঃখিত, এখন ইন্টারনেটে সংযোগ করা যাচ্ছে না" even though the internet
worked: handle_wiki passed the full question as the page title, the
rest_v1 lookup 404'd, urllib raised HTTPError, and every exception was
reported as offline.

Calls handle_wiki directly (no server needed). Live cases hit the real
Wikipedia API; if the network is unavailable they are reported as SKIP,
never faked as passes. The error-classification cases are deterministic
(they monkeypatch ai_engine._http_json) and run even without a network.

Usage: python3 tests/test_wiki_fix.py
Prints PASS n/n and exits non-zero on any failure.
"""
import os
import sys
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")
import ai_engine  # noqa: E402

passed, failed, skipped = [], [], []


def check(name, cond, extra=""):
    (passed if cond else failed).append(name)
    print(("PASS " if cond else "FAIL ") + name +
          ((" :: " + extra) if extra and not cond else ""))


def skip(name, why):
    skipped.append(name)
    print("SKIP " + name + " :: " + why)


OFFLINE_BN = "সংযোগ করা যাচ্ছে না"
OFFLINE_EN = "can't reach the internet"
NOTFOUND_BN = "Wikipedia-তে কিছু পেলাম না"
NOTFOUND_EN = "couldn't find anything about"


def _live_available():
    try:
        ai_engine._http_json(
            "https://en.wikipedia.org/api/rest_v1/page/summary/Dhaka", timeout=8)
        return True
    except Exception as e:
        return False


# ---------- 1) topic cleaning (pure, no network) ----------

check("clean: Mujib biography question",
      ai_engine._clean_wiki_topic("বঙ্গবন্ধু শেখ মুজিবুর রহমানের জীবনী দাও")
      == "বঙ্গবন্ধু শেখ মুজিবুর রহমান",
      repr(ai_engine._clean_wiki_topic("বঙ্গবন্ধু শেখ মুজিবুর রহমানের জীবনী দাও")))
check("clean: Dhaka question",
      ai_engine._clean_wiki_topic("ঢাকা সম্পর্কে বলো") == "ঢাকা")
check("clean: English who-is",
      ai_engine._clean_wiki_topic("who is Sheikh Mujibur Rahman")
      == "Sheikh Mujibur Rahman")
check("clean: 'tell me about' + trailing 'please'",
      ai_engine._clean_wiki_topic("Please tell me about Dhaka, please") == "Dhaka",
      repr(ai_engine._clean_wiki_topic("Please tell me about Dhaka, please")))
check("clean: word inside a name is untouched",
      ai_engine._clean_wiki_topic("দিনাজপুর সম্পর্কে বলো") == "দিনাজপুর")
check("clean: real name ending in 'র' is untouched",
      ai_engine._clean_wiki_topic("বাবর সম্পর্কে বলো") == "বাবর")
check("clean: no genitive suffix -> single variant",
      ai_engine._wiki_title_variants("বঙ্গবন্ধু শেখ মুজিবুর রহমান")
      == ["বঙ্গবন্ধু শেখ মুজিবুর রহমান"],
      repr(ai_engine._wiki_title_variants("বঙ্গবন্ধু শেখ মুজিবুর রহমান")))
check("clean: genitive 'রহমানের' -> 'রহমান' variant exists",
      "বঙ্গবন্ধু শেখ মুজিবুর রহমান" in
      ai_engine._wiki_title_variants("বঙ্গবন্ধু শেখ মুজিবুর রহমানের"))

# ---------- 2) extract residue (finding #9, pure, no network) ----------

einstein = ai_engine._clean_extract(
    "আলবার্ট আইনস্টাইন ) জার্মানিতে জন্মগ্রহণকারী একজন নোবেল পুরস্কার "
    "বিজয়ী পদার্থবিজ্ঞানী।")
check("clean_extract: stray ')' after name is gone (finding #9)",
      einstein.startswith("আলবার্ট আইনস্টাইন জার্মানিতে"),
      repr(einstein[:60]))
check("clean_extract: balanced parens are kept",
      "(১৭ মার্চ ১৯২০ – ১৫ আগস্ট ১৯৭৫)" in ai_engine._clean_extract(
          "শেখ মুজিবুর রহমান (১৭ মার্চ ১৯২০ – ১৫ আগস্ট ১৯৭৫), সংক্ষেপে শেখ মুজিব।"))

# ---------- 3) error classification (deterministic, mocked _http_json) ----------

_real_http_json = ai_engine._http_json


def _patch(fake):
    ai_engine._http_json = fake


def _restore():
    ai_engine._http_json = _real_http_json


def _raise_404(url, timeout=6):
    raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)


def _raise_urlerror(url, timeout=6):
    raise urllib.error.URLError("mocked: no route to host")


try:
    _patch(_raise_404)
    r = ai_engine.handle_wiki("asdfqwerzxc", "en")
    check("mock 404 -> not-found reply, NOT offline",
          NOTFOUND_EN in r["reply"] and OFFLINE_EN not in r["reply"],
          repr(r["reply"][:120]))
    r = ai_engine.handle_wiki("বঙ্গবন্ধু শেখ মুজিবুর রহমানের জীবনী দাও", "bn")
    check("mock 404 -> Mujib question is not-found, NOT offline",
          NOTFOUND_BN in r["reply"] and OFFLINE_BN not in r["reply"],
          repr(r["reply"][:120]))
finally:
    _restore()

try:
    _patch(_raise_urlerror)
    r = ai_engine.handle_wiki("ঢাকা সম্পর্কে বলো", "bn")
    check("mock URLError -> offline reply (genuine network error)",
          OFFLINE_BN in r["reply"], repr(r["reply"][:120]))
finally:
    _restore()


def _fake_fallback(url, timeout=6):
    """rest_v1 404s; opensearch finds a title; extracts returns a summary."""
    if "action=opensearch" in url:
        return ["x", ["Dhaka"], ["desc"], ["https://en.wikipedia.org/wiki/Dhaka"]]
    if "action=query" in url and "prop=extracts" in url:
        return {"query": {"pages": [{"pageid": 1, "ns": 0, "title": "Dhaka",
                                     "extract": "Dhaka is the capital of Bangladesh."}]}}
    raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)


try:
    _patch(_fake_fallback)
    r = ai_engine.handle_wiki("Dhaka", "en")
    check("mock fallback: opensearch + extracts returns a summary",
          "Dhaka is the capital" in r["reply"] and OFFLINE_EN not in r["reply"],
          repr(r["reply"][:120]))
finally:
    _restore()

# ---------- 3b) BLOCKER regression: a timeout on ONE endpoint or ONE
# language must NEVER abort the whole lookup (EN-profile false
# offline). With lang='en' the old code broke out of the language loop
# on an EN opensearch timeout, before ever trying Bengali, even though
# the BN REST call for the same topic succeeds in <1 s. ----------

def _fake_en_search_timeout(url, timeout=6):
    """REST 404s everywhere; EN opensearch times out; BN opensearch
    finds the title and BN extracts returns the summary."""
    if "action=opensearch" in url:
        if url.startswith("https://en.wikipedia.org/"):
            raise TimeoutError("mocked: EN opensearch timeout")
        return ["x", ["শেখ মুজিবুর রহমান"], ["desc"],
                ["https://bn.wikipedia.org/wiki/শেখ_মুজিবুর_রহমান"]]
    if "action=query" in url and "prop=extracts" in url:
        return {"query": {"pages": [{"pageid": 1, "ns": 0,
                                     "title": "শেখ মুজিবুর রহমান",
                                     "extract": "শেখ মুজিবুর রহমান ছিলেন "
                                                "বাংলাদেশের প্রথম রাষ্ট্রপতি।"}]}}
    raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)


try:
    _patch(_fake_en_search_timeout)
    r = ai_engine.handle_wiki("বঙ্গবন্ধু শেখ মুজিবুর রহমানের জীবনী দাও", "en")
    check("mock EN opensearch timeout -> continues to BN, returns biography",
          "প্রথম রাষ্ট্রপতি" in r["reply"] and OFFLINE_EN not in r["reply"],
          repr(r["reply"][:120]))
finally:
    _restore()


def _fake_all_search_timeout_bn_rest_ok(url, timeout=6):
    """Opensearch times out on BOTH languages; BN REST returns the
    summary. Mirrors the reported failure mode: a failed search must
    never hide a REST hit in the other language."""
    if "action=opensearch" in url:
        raise TimeoutError("mocked: opensearch timeout")
    if url.startswith("https://bn.wikipedia.org/api/rest_v1/"):
        return {"extract": "শেখ মুজিবুর রহমান ছিলেন বাংলাদেশের প্রথম রাষ্ট্রপতি।",
                "content_urls": {"desktop": {"page":
                    "https://bn.wikipedia.org/wiki/শেখ_মুজিবুর_রহমান"}}}
    raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)


try:
    _patch(_fake_all_search_timeout_bn_rest_ok)
    r = ai_engine.handle_wiki("বঙ্গবন্ধু শেখ মুজিবুর রহমানের জীবনী দাও", "en")
    check("mock all-opensearch timeout + BN REST ok -> returns biography",
          "প্রথম রাষ্ট্রপতি" in r["reply"] and OFFLINE_EN not in r["reply"],
          repr(r["reply"][:120]))
finally:
    _restore()


def _fake_slow_timeout(url, timeout=6):
    """Every call burns its timeout and then times out: the lookup
    must stay inside its global budget and still say offline."""
    import time as _time
    _time.sleep(min(timeout, 1.0))
    raise TimeoutError("mocked: slow timeout")


_real_budget = ai_engine._WIKI_BUDGET_SECS
try:
    ai_engine._WIKI_BUDGET_SECS = 3.0  # patched budget: worst case must stay ~3 s
    _patch(_fake_slow_timeout)
    import time as _time
    _t0 = _time.monotonic()
    r = ai_engine.handle_wiki("ঢাকা সম্পর্কে বলো", "bn")
    _elapsed = _time.monotonic() - _t0
    check("mock all-timeout: lookup stays in budget and says offline",
          _elapsed < 6.0 and OFFLINE_BN in r["reply"],
          "elapsed=%.2fs reply=%r" % (_elapsed, r["reply"][:80]))
finally:
    _restore()
    ai_engine._WIKI_BUDGET_SECS = _real_budget

# ---------- 4) live Wikipedia cases ----------

if _live_available():
    r = ai_engine.handle_wiki("বঙ্গবন্ধু শেখ মুজিবুর রহমানের জীবনী দাও", "bn")
    print("  live Mujib reply excerpt: " + r["reply"][:160].replace("\n", " "))
    check("live: Mujib biography returns a summary, NOT offline",
          "শেখ মুজিবুর রহমান" in r["reply"] and OFFLINE_BN not in r["reply"],
          repr(r["reply"][:120]))
    check("live: Mujib reply has no stray ')' residue",
          ") জার্মানিতে" not in r["reply"] and " ) " not in r["reply"][:200])

    r = ai_engine.handle_wiki("বঙ্গবন্ধু শেখ মুজিবুর রহমানের জীবনী দাও", "en")
    print("  live EN-profile Mujib reply excerpt: " + r["reply"][:160].replace("\n", " "))
    check("live: EN-profile Mujib question returns biography, NOT offline (blocker)",
          "শেখ মুজিবুর রহমান" in r["reply"] and "প্রথম রাষ্ট্রপতি" in r["reply"]
          and OFFLINE_EN not in r["reply"],
          repr(r["reply"][:120]))

    r = ai_engine.handle_wiki("ঢাকা সম্পর্কে বলো", "bn")
    print("  live Dhaka reply excerpt: " + r["reply"][:160].replace("\n", " "))
    check("live: Dhaka question returns Dhaka summary",
          "ঢাকা" in r["reply"] and OFFLINE_BN not in r["reply"],
          repr(r["reply"][:120]))

    r = ai_engine.handle_wiki("who is Sheikh Mujibur Rahman", "en")
    print("  live EN Mujib reply excerpt: " + r["reply"][:160].replace("\n", " "))
    check("live: English who-is returns English summary",
          "Mujibur Rahman" in r["reply"] and OFFLINE_EN not in r["reply"],
          repr(r["reply"][:120]))

    r = ai_engine.handle_wiki("asdfqwerzxc", "en")
    print("  live nonsense reply excerpt: " + r["reply"][:160].replace("\n", " "))
    check("live: nonsense topic -> not-found, NOT offline",
          NOTFOUND_EN in r["reply"] and OFFLINE_EN not in r["reply"],
          repr(r["reply"][:120]))

    r = ai_engine.handle_wiki("আলবার্ট আইনস্টাইন সম্পর্কে বলো", "bn")
    print("  live Einstein reply excerpt: " + r["reply"][:160].replace("\n", " "))
    check("live: Einstein reply has no stray ')' residue (finding #9)",
          not r["reply"].startswith("আলবার্ট আইনস্টাইন )")
          and "আইনস্টাইন )" not in r["reply"][:80],
          repr(r["reply"][:120]))
else:
    for name in ("live: Mujib biography returns a summary, NOT offline",
                 "live: Mujib reply has no stray ')' residue",
                 "live: EN-profile Mujib question returns biography, NOT offline (blocker)",
                 "live: Dhaka question returns Dhaka summary",
                 "live: English who-is returns English summary",
                 "live: nonsense topic -> not-found, NOT offline",
                 "live: Einstein reply has no stray ')' residue (finding #9)"):
        skip(name, "live Wikipedia unreachable from this environment")

print("\n%d passed, %d failed, %d skipped" % (len(passed), len(failed), len(skipped)))
if failed:
    print("FAILED: " + ", ".join(failed))
    sys.exit(1)
print("ALL PASS" if not skipped else "ALL RAN PASS (some skipped: no live network)")
