#!/usr/bin/env python3
"""Retrieval-expansion suite (v3.1.3) — Personal Life AI Agent.

Covers the widened sources wired into ai_engine.py only:
  Wikidata facts, World Bank country data, Overpass nearby places,
  OpenAlex research papers, dictionaryapi.dev word meanings, the
  space-insensitive place match, the capital-question parser, and the
  searched-list fallback (never a flat "I don't have this", never an
  invented answer).

Three parts:
  1. pure extractor tests (no network),
  2. live handler tests — SKIP (not FAIL) when the endpoint is
     unreachable / rate-limited from this machine (probe first),
  3. server-level regression tests on a snapshot copy
     (/tmp/v2test_retrieval, PORT=18117): the 6 NLU questions from
     the parent's 2026-12-01 live test, the known prompts, and one
     genuinely unfindable query.

Stdlib only. Run: python3 app/tests/test_retrieval.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import http.cookiejar

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, APP)
TMP = "/tmp/v2test_retrieval"
PORT = 18117
BASE = "http://127.0.0.1:%d" % PORT

passed, failed, skipped = [], [], []

# Same emoji/symbol ranges as ai_engine._EMOJI_RE (user style rule
# 2026-12-02: live replies must contain none of these by default).
_EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2300-\u23FF"
                       "\u2B00-\u2BFF\u2139\uFE0F\u200D]+")


def check(name, cond, extra=""):
    (passed if cond else failed).append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(extra)) if extra and not cond else ""))


def skip(name, why=""):
    skipped.append(name)
    print("SKIP " + name + ((" :: " + str(why)) if why else ""))


def _ignore(d, names):
    return [n for n in names if n in ("__pycache__", "app.db") or n.endswith(".pyc")]


def _probe(url, timeout=10):
    """True if the endpoint answers at all (any HTTP status)."""
    req = urllib.request.Request(url, headers={"User-Agent": "PersonalLifeAI/3.1 (test)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return True, r.status
    except urllib.error.HTTPError as e:
        return True, e.code
    except Exception as e:
        return False, str(e)


# ---------------------------------------------------------------- pure ----
def pure_tests(a):
    check("strip: কক্সবাজার কোথায় অবস্থিত",
          a._strip_question_words("কক্সবাজার কোথায় অবস্থিত") == "কক্সবাজার")
    check("strip: সেন্টমার্টিন কোথায় অবস্থিত",
          a._strip_question_words("সেন্টমার্টিন কোথায় অবস্থিত") == "সেন্টমার্টিন")
    check("strip: কক্সবাজার কোন জেলায় অবস্থিত",
          a._strip_question_words("কক্সবাজার কোন জেলায় অবস্থিত") == "কক্সবাজার")
    check("strip: ঢাকা বিশ্ববিদ্যালয় কোথায় অবস্থিত",
          a._strip_question_words("ঢাকা বিশ্ববিদ্যালয় কোথায় অবস্থিত") == "ঢাকা বিশ্ববিদ্যালয়")
    check("strip: where is Dhaka",
          a._strip_question_words("where is Dhaka") == "Dhaka")
    check("place candidates: ঢাকায় stripped first",
          a._place_candidates("ঢাকায়")[0] == "ঢাকা")
    check("place candidates: বাংলাদেশের stripped first",
          a._place_candidates("বাংলাদেশের")[0] == "বাংলাদেশ")
    check("place candidates: ঢাকার stripped first",
          a._place_candidates("ঢাকার")[0] == "ঢাকা")

    check("capital: বাংলাদেশের রাজধানী কোথায়",
          a._extract_capital_question("বাংলাদেশের রাজধানী কোথায়") == "বাংলাদেশ")
    check("capital: ভারতের রাজধানী কী",
          a._extract_capital_question("ভারতের রাজধানী কী") == "ভারত")
    check("capital: জাপানের রাজধানী কোথায়",
          a._extract_capital_question("জাপানের রাজধানী কোথায়") == "জাপান")
    check("capital: bare রাজধানী কোথায় defaults to Bangladesh",
          a._extract_capital_question("রাজধানী কোথায়") == "বাংলাদেশ")
    check("capital: what is the capital of France",
          a._extract_capital_question("what is the capital of France") == "France")
    check("capital: statement is not a question",
          a._extract_capital_question("ঢাকা বাংলাদেশের রাজধানী") is None)
    check("capital: plain place question is not capital",
          a._extract_capital_question("কক্সবাজার কোথায় অবস্থিত") is None)

    check("meaning: meaning of serendipity",
          a._extract_meaning_word("meaning of serendipity") == "serendipity")
    check("meaning: সুখ মানে কী",
          a._extract_meaning_word("সুখ মানে কী") == "সুখ")
    check("meaning: no word in plain question",
          a._extract_meaning_word("আজকের খবর কী") is None)

    check("research: quantum computing নিয়ে গবেষণা",
          a._extract_research_topic("quantum computing নিয়ে গবেষণা") == "quantum computing")
    check("research: latest research on climate change",
          a._extract_research_topic("latest research on climate change") == "climate change")
    check("research: plain question is not research",
          a._is_research_question("ঢাকা সম্পর্কে বলো") is False
          and a._is_research_question("quantum computing নিয়ে গবেষণা") is True)

    check("worldbank: বাংলাদেশের জনসংখ্যা কত",
          a._detect_worldbank("বাংলাদেশের জনসংখ্যা কত") == ("BD", "SP.POP.TOTL"))
    check("worldbank: what is the GDP of India",
          a._detect_worldbank("what is the GDP of India") == ("IN", "NY.GDP.MKTP.CD"))
    check("worldbank: what is the population of Japan",
          a._detect_worldbank("what is the population of Japan") == ("JP", "SP.POP.TOTL"))
    check("worldbank: unknown country is NOT guessed",
          a._detect_worldbank("what is the population of Atlantis") is None)
    check("worldbank: non-data question is not WB",
          a._detect_worldbank("ঢাকা সম্পর্কে বলো") is None)

    check("nearby: ধানমন্ডির আশেপাশে হাসপাতাল কোথায়",
          a._extract_nearby("ধানমন্ডির আশেপাশে হাসপাতাল কোথায়") is not None
          and a._extract_nearby("ধানমন্ডির আশেপাশে হাসপাতাল কোথায়")[1] == "ধানমন্ডি")
    check("nearby: no area returns None area (asks later)",
          a._extract_nearby("আশেপাশে হাসপাতাল কোথায়") is not None
          and a._extract_nearby("আশেপাশে হাসপাতাল কোথায়")[1] is None)
    check("nearby: plain sentence is not nearby",
          a._extract_nearby("আমার কাছে টাকা আছে") is None)

    check("fmt_number: 173562364 -> 173,562,364",
          a._fmt_number(173562364, "en") == "173,562,364")
    check("fmt_number: 125570246.0 -> 125,570,246",
          a._fmt_number(125570246.0, "en") == "125,570,246")
    check("fmt_number: 1.9e13 stays readable",
          "1" in a._fmt_number(1.9e13, "en") and "," in a._fmt_number(1.9e13, "en"))
    d = a._haversine_km(23.8103, 90.4125, 22.3569, 91.7832)
    check("haversine: Dhaka->Chattogram ~180-250 km", 180 <= d <= 250, "got %.1f" % d)

    check("fact topic: বাংলাদেশের জনসংখ্যা কত",
          a._extract_fact_topic("বাংলাদেশের জনসংখ্যা কত") == "বাংলাদেশ")
    check("fact topic: what is the population of Japan",
          a._extract_fact_topic("what is the population of Japan") == "Japan")

    fb = a._searched_fallback_reply("asdfqwerzxc", "bn",
                                    ["Wikipedia", "Wikidata", "DuckDuckGo"], True)
    check("fallback BN: names what was searched",
          "খুঁজেছি" in fb and "Wikipedia" in fb and "DuckDuckGo" in fb)
    check("fallback BN: asks for a hint, invents nothing",
          "asdfqwerzxc" in fb and "বানান" in fb)
    fb_en = a._searched_fallback_reply("asdfqwerzxc", "en",
                                       ["Wikipedia", "DuckDuckGo"], False)
    check("fallback EN: names what was searched",
          "searched" in fb_en.lower() and "Wikipedia" in fb_en)

    # --- detailed answers (v3.1.3) ---
    check("short: 'short paragraph' is a short request",
          a._is_short_request("give me a short paragraph of bangladesh") is True)
    check("short: 'সংক্ষেপে বলো' is a short request",
          a._is_short_request("বাংলাদেশ সম্পর্কে সংক্ষেপে বলো") is True)
    check("short: plain info question is NOT short",
          a._is_short_request("ঢাকা সম্পর্কে বলো") is False)
    check("detail: 'বিস্তারিত বলো' is a detail request",
          a._is_detail_request("বিস্তারিত বলো") is True)
    check("detail: 'আরও বলো' is a detail request",
          a._is_detail_request("আরও বলো") is True)
    check("detail: 'tell me more' is a detail request",
          a._is_detail_request("tell me more") is True)
    check("detail: plain question is NOT a detail request",
          a._is_detail_request("ঢাকা সম্পর্কে বলো") is False)
    check("sentences: dari without space still splits",
          a._split_sentences("সদর দপ্তর।কক্সবাজার বিখ্যাত। আরেকটি বাক্য।")
          == ["সদর দপ্তর।", "কক্সবাজার বিখ্যাত।", "আরেকটি বাক্য।"])
    check("sentences: decimals never split",
          a._split_sentences("দাম ৩.৫ টাকা। ভালো।") == ["দাম ৩.৫ টাকা।", "ভালো।"])
    check("topic: reminder is NOT an info topic",
          a._topic_of_message("আমাকে কাল সকাল ৯টায় মনে করিয়ে দাও") == ("none", None))
    check("topic: shopping sentence is NOT an info topic",
          a._topic_of_message("আমি কেনাকাটা করতে যাব") == ("none", None))
    check("topic: expense is NOT an info topic",
          a._topic_of_message("আজ ৫০০ টাকা খাবারে খরচ") == ("none", None))
    check("topic: place question",
          a._topic_of_message("কক্সবাজার কোথায় অবস্থিত") == ("place", "কক্সবাজার"))
    check("topic: capital question",
          a._topic_of_message("বাংলাদেশের রাজধানী কোথায়") == ("capital", "বাংলাদেশ"))
    check("topic: wiki question",
          a._topic_of_message("ঢাকা সম্পর্কে বলো") == ("wiki", "ঢাকা"))
    check("topic: fact question",
          a._topic_of_message("বাংলাদেশের জনসংখ্যা কত") == ("wiki", "বাংলাদেশ"))
    check("has_bn_word: 'কে' does not match 'আমাকে'",
          a._has_bn_word("আমাকে বলো", "কে") is False)
    check("has_bn_word: standalone 'কে' matches",
          a._has_bn_word("কে ছিলেন তিনি", "কে") is True)

    _fix = ("Cox's Bazar is a city in Bangladesh. It is famous for its beach.\n\n"
            "== History ==\n"
            "In the 9th century it was under Arakan kings. Later the Mughals conquered it in 1666.\n\n"
            "== Geography ==\n"
            "It is 152 km south of Chittagong. The beach is 120 km long.\n\n"
            "== References ==\n[1] Some source.\n")
    _r = a._structure_extract("Cox's Bazar", _fix, "en", "Wikipedia (en)",
                              "https://en.wikipedia.org/wiki/Cox%27s_Bazar")
    check("structure: summary is the intro",
          _r.startswith("Cox's Bazar\n\nCox's Bazar is a city in Bangladesh. It is famous for its beach."))
    check("structure: two real sections, References dropped",
          "\nHistory\n" in _r and "\nGeography\n" in _r and "References" not in _r)
    check("structure: 120 km fact kept, source cited",
          "120 km long" in _r and "https://en.wikipedia.org/wiki/Cox%27s_Bazar" in _r)
    _fix2 = ("Dhaka is the capital of Bangladesh. It is the largest city.\n\n"
             "Dhaka was founded in the 17th century. It grew rapidly.\n\n"
             "Today Dhaka is a megacity with over 20 million people.")
    _r2 = a._structure_extract("Dhaka", _fix2, "en", "Wikipedia (en)", "https://x")
    check("structure no-headings: key-facts bullets",
          "Key facts" in _r2 and _r2.count("•") >= 2)

    # --- answer style (user rules 2026-12-02): no emoji/symbols by
    # default; symbols ONLY when the question itself asks for them ---
    check("style: symbol gate off for a normal question",
          a._symbols_allowed("কক্সবাজার কোথায় অবস্থিত") is False)
    check("style: symbol gate off for a capital question",
          a._symbols_allowed("বাংলাদেশের রাজধানী কোথায়") is False)
    check("style: symbol gate on for an emoji request",
          a._symbols_allowed("give me some emojis") is True)
    check("style: symbol gate on for a symbol question (BN)",
          a._symbols_allowed("রুপির প্রতীক কী") is True)
    check("style: symbol gate on for a symbol question (EN)",
          a._symbols_allowed("what is the symbol for the rupee") is True)
    check("style: symbol gate on for a chemical formula question",
          a._symbols_allowed("H2O-এর রাসায়নিক সংকেত কী") is True)
    check("style: sanitizer strips emoji markers, keeps clean text",
          a._sanitize_reply("📖 Title\n🔗 Source: x") == " Title\n Source: x"
          and not a._EMOJI_RE.search(a._sanitize_reply("📖 Title")))
    check("style: sanitizer leaves clean text untouched",
          a._sanitize_reply("Cox's Bazar\nMap: https://x — 120 km") ==
          "Cox's Bazar\nMap: https://x — 120 km")
    check("style: sanitizer keeps bullets, dashes, degree, math",
          a._sanitize_reply("• item — 27°C, 12 + 8 = 20") ==
          "• item — 27°C, 12 + 8 = 20")
    # --- currency-symbol questions must SHOW the symbol (user rule
    # 2026-12-02; web extracts drop the glyph: 'প্রতীক ()') ---
    _cs = a._currency_symbol_answer("রুপির প্রতীক কী", "bn")
    check("symbol: rupee question shows ₹ and the generic ₨ note",
          _cs is not None and "₹" in _cs["reply"] and "₨" in _cs["reply"]
          and _cs["intent"] == "wiki", str(_cs)[:160] if _cs else "None")
    _cs = a._currency_symbol_answer("টাকার প্রতীক কী", "bn")
    check("symbol: taka question shows ৳",
          _cs is not None and "৳" in _cs["reply"], str(_cs)[:120] if _cs else "None")
    _cs = a._currency_symbol_answer("what is the symbol of the euro?", "en")
    check("symbol: euro question shows €",
          _cs is not None and "€" in _cs["reply"], str(_cs)[:120] if _cs else "None")
    check("symbol: no false trigger from 'country' (try) or 'কোন' (ওন)",
          a._currency_symbol_answer("what is the symbol of the country?", "en") is None
          and a._currency_symbol_answer("কোন দেশের মুদ্রার প্রতীক কী", "bn") is None
          and a._currency_symbol_answer("বাতাসের প্রতীক কী", "bn") is None)
    check("symbol: non-symbol question returns None",
          a._currency_symbol_answer("ঢাকা সম্পর্কে বলো", "bn") is None)
    # --- chemical-symbol questions must SHOW the formula (user rule
    # 2026-12-02; live search misses 'chemical symbol for water') ---
    _ch = a._chemical_formula_answer(
        "What is the chemical symbol for water?", "en")
    check("symbol: water question shows H2O",
          _ch is not None and "H2O" in _ch["reply"]
          and _ch["intent"] == "wiki", str(_ch)[:140] if _ch else "None")
    _ch = a._chemical_formula_answer("পানির রাসায়নিক সংকেত কী", "bn")
    check("symbol: Bengali water question shows H2O",
          _ch is not None and "H2O" in _ch["reply"],
          str(_ch)[:140] if _ch else "None")
    _ch = a._chemical_formula_answer("লবণের রাসায়নিক সংকেত কী", "bn")
    check("symbol: salt question shows NaCl",
          _ch is not None and "NaCl" in _ch["reply"],
          str(_ch)[:140] if _ch else "None")
    _ch = a._chemical_formula_answer(
        "what is the chemical symbol for oxygen?", "en")
    check("symbol: oxygen shows O with the O2 gas note",
          _ch is not None and _ch["reply"].startswith(
              "The chemical symbol for oxygen is O")
          and "O2" in _ch["reply"], str(_ch)[:160] if _ch else "None")
    check("symbol: no false trigger without a compound",
          a._chemical_formula_answer(
              "what is the symbol of the country?", "en") is None
          and a._chemical_formula_answer(
              "ঢাকা সম্পর্কে বলো", "bn") is None
          and a._chemical_formula_answer(
              "what is the chemical formula?", "en") is None)

    # --- OpenAlex parsing via fixture (live endpoint 429s from this
    # machine, so the wire format is verified with a canned payload) ---
    _real_json = a._http_json
    try:
        def _fake_oa(url, timeout=8):
            return {"results": [
                {"title": "Quantum Computing for Beginners", "publication_year": 2024,
                 "authorships": [{"author": {"display_name": "A. Rahman"}},
                                 {"author": {"display_name": "B. Karim"}}],
                 "doi": "https://doi.org/10.1234/qc2024"},
                {"title": "Quantum Error Correction", "publication_year": 2023,
                 "authorships": [],
                 "primary_location": {"landing_page_url": "https://openalex.org/W123"}}]}
        a._http_json = _fake_oa
        _r = a.handle_openalex("latest research on quantum computing", "en")
        check("openalex fixture: titles + year + authors + links parsed",
              _r is not None and "Quantum Computing for Beginners" in _r["reply"]
              and "2024" in _r["reply"] and "A. Rahman" in _r["reply"]
              and "https://doi.org/10.1234/qc2024" in _r["reply"]
              and "Quantum Error Correction" in _r["reply"]
              and "https://openalex.org/W123" in _r["reply"],
              (_r or {}).get("reply", "")[:240])

        def _fake_429(url, timeout=8):
            import urllib.error as _ue
            raise _ue.HTTPError(url, 429, "Too Many Requests", {}, None)
        a._http_json = _fake_429
        check("openalex fixture: 429 fails soft to None (chain moves on)",
              a.handle_openalex("latest research on quantum computing", "en") is None)
    finally:
        a._http_json = _real_json


# ------------------------------------------------------- live handlers ----
def live_handler_tests(a):
    ok, st = _probe("https://www.wikidata.org/w/api.php?action=wbsearchentities"
                    "&search=Japan&language=en&format=json")
    if not ok:
        skip("wikidata: capital Bangladesh (live)", "wikidata unreachable: %s" % st)
        skip("wikidata: capital France (live)", "wikidata unreachable: %s" % st)
        skip("wikidata: population Japan (live)", "wikidata unreachable: %s" % st)
    else:
        r = a.handle_wikidata_fact("বাংলাদেশ", "capital", "bn")
        check("wikidata: capital Bangladesh -> ঢাকা",
              r is not None and "ঢাকা" in r.get("reply", "") and "Wikidata" in r.get("reply", ""),
              (r or {}).get("reply", "")[:160])
        r = a.handle_wikidata_fact("France", "capital", "en")
        check("wikidata: capital France -> Paris",
              r is not None and "Paris" in r.get("reply", ""),
              (r or {}).get("reply", "")[:160])
        r = a.handle_wikidata_fact("Japan", "population", "en")
        # 2026-12-02 stabilise: the old expectation 125,570,246 was a
        # stale ~2021 figure (the pre-_wd_best_claim code returned the
        # first P1082 claim, not the latest). The latest Wikidata
        # P1082 value is 123,802,000 (2024), matching World Bank 2024
        # (123,975,371) within 0.2% — the audit's canonical figure.
        check("wikidata: population Japan -> 123,802,000",
              r is not None and "123,802,000" in r.get("reply", ""),
              (r or {}).get("reply", "")[:160])

    ok, st = _probe("https://api.worldbank.org/v2/country/BD/indicator/SP.POP.TOTL"
                    "?format=json&per_page=1")
    if not ok:
        skip("worldbank: Bangladesh population (live)", "world bank unreachable: %s" % st)
        skip("worldbank: India GDP (live)", "world bank unreachable: %s" % st)
    else:
        r = a.handle_worldbank("বাংলাদেশের জনসংখ্যা কত", "bn")
        check("worldbank: Bangladesh population 173,562,364 (2024)",
              r is not None and "173,562,364" in r.get("reply", "") and "2024" in r.get("reply", ""),
              (r or {}).get("reply", "")[:200])
        r = a.handle_worldbank("what is the GDP of India", "en")
        check("worldbank: India GDP returns a figure",
              r is not None and ("$" in r.get("reply", "") or "trillion" in r.get("reply", "").lower()),
              (r or {}).get("reply", "")[:200])

    ok, st = _probe("https://api.dictionaryapi.dev/api/v2/entries/en/serendipity")
    if not ok:
        skip("dictionary: serendipity (live)", "dictionaryapi.dev unreachable: %s" % st)
        skip("dictionary: Bengali word honest reply (live)", "dictionaryapi.dev unreachable: %s" % st)
    else:
        r = a.handle_dictionary("meaning of serendipity", "en")
        check("dictionary: serendipity -> definition by chance",
              r is not None and "chance" in r.get("reply", "").lower(),
              (r or {}).get("reply", "")[:200])
        r = a.handle_dictionary("সুখ মানে কী", "bn")
        check("dictionary: Bengali word -> honest English-only reply",
              r is not None and "ইংরেজি শব্দের অর্থ" in r.get("reply", ""),
              (r or {}).get("reply", "")[:200])

    ok, st = _probe("https://api.openalex.org/works?search=test&per-page=1")
    if not ok or st == 429:
        skip("openalex: research on quantum computing (live)",
             "openalex unreachable/rate-limited from this machine: %s" % st)
    else:
        r = a.handle_openalex("latest research on quantum computing", "en")
        check("openalex: research returns titles + links",
              r is not None and "openalex.org" in r.get("reply", ""),
              (r or {}).get("reply", "")[:200] if r else "None")

    ok, st = _probe("https://nominatim.openstreetmap.org/search?q=Dhanmondi&format=json&limit=1")
    if not ok:
        skip("nearby: Dhanmondi hospitals (live)", "nominatim unreachable: %s" % st)
        skip("nearby: no area asks for area (live)", "nominatim unreachable: %s" % st)
    else:
        r = a.handle_nearby("ধানমন্ডির আশেপাশে হাসপাতাল কোথায়", "bn")
        check("nearby: Dhanmondi hospitals list OR honest Overpass-down",
              r is not None and r.get("intent") == "nearby"
              and ("হাসপাতাল" in r.get("reply", "") or "সাড়া দিচ্ছে না" in r.get("reply", "")),
              (r or {}).get("reply", "")[:240] if r else "None")
        r = a.handle_nearby("আশেপাশে হাসপাতাল কোথায়", "bn")
        check("nearby: no area asks which area",
              r is not None and "এলাকা" in r.get("reply", ""),
              (r or {}).get("reply", "")[:200] if r else "None")


# ------------------------------------------------------------ server ------
class Client:
    def __init__(self):
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cj))
        self.csrf = None

    def req(self, method, path, body=None):
        h = {}
        if self.csrf and method in ("POST", "PUT", "DELETE"):
            h["X-CSRF-Token"] = self.csrf
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            h["Content-Type"] = "application/json"
        r = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
        try:
            with self.opener.open(r, timeout=30) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
        except Exception as e:
            return 0, str(e).encode()

    def get_csrf(self):
        s, b = self.req("GET", "/api/csrf")
        if s == 200:
            self.csrf = json.loads(b).get("csrf_token")
        return s == 200

    def login(self, email, password):
        s, b = self.req("POST", "/api/auth/login", {"email": email, "password": password})
        self.get_csrf()
        return s, b

    def chat(self, message):
        s, b = self.req("POST", "/api/ai/chat", {"message": message})
        try:
            return s, json.loads(b)
        except Exception:
            return s, {"reply": b.decode("utf-8", "replace")}


def _ignore2(d, names):
    return [n for n in names if n in ("__pycache__", "app.db") or n.endswith(".pyc")]


def start_server():
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    errf = open(os.path.join(TMP, "server.err"), "w")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=TMP, env=env,
                            stdout=subprocess.DEVNULL, stderr=errf)
    for _ in range(60):
        try:
            with urllib.request.urlopen(BASE + "/", timeout=2) as r:
                if r.status == 200:
                    return proc
        except Exception:
            time.sleep(0.5)
    return None


def server_tests():
    if os.path.exists(TMP):
        shutil.rmtree(TMP)
    shutil.copytree(APP, TMP, ignore=_ignore2)
    for p in (os.path.join(TMP, "data", "app.db"),):
        if os.path.exists(p):
            os.remove(p)
    proc = start_server()
    if proc is None:
        check("server started on %d" % PORT, False)
        return 1
    try:
        c = Client()
        c.get_csrf()
        s, b = c.req("POST", "/api/auth/register",
                     {"name": "Retrieval", "email": "retr@test.local",
                      "password": "TestPass123", "lang": "bn"})
        check("server: register", s in (200, 201), "%s %s" % (s, b[:120]))
        s, b = c.login("retr@test.local", "TestPass123")
        check("server: login", s == 200, "%s" % s)

        def ask(q):
            s, d = c.chat(q)
            return s, d.get("reply", ""), d.get("intent", ""), d.get("sources", [])

        # --- the 6 NLU regression questions (parent live test 2026-12-01) ---
        nlu = [
            ("কক্সবাজার কোথায় অবস্থিত", "কক্সবাজার"),
            ("সেন্টমার্টিন কোথায় অবস্থিত", "সেন্ট মার্টিন"),
            ("বাংলাদেশের রাজধানী কোথায়", "ঢাকা"),
            ("কক্সবাজার কোথায়?", "কক্সবাজার"),
            ("ঢাকা বিশ্ববিদ্যালয় কোথায় অবস্থিত", "ঢাকা বিশ্ববিদ্যালয়"),
            ("সুন্দরবন কোথায় অবস্থিত", "সুন্দরবন"),
        ]
        for q, must in nlu:
            s, reply, intent, srcs = ask(q)
            ok = (s == 200 and must in reply
                  and "পেলাম না" not in reply and "not found" not in reply.lower()
                  and ("openstreetmap.org" in reply or "উৎস" in reply or "Source" in reply))
            check("NLU server: %s" % q, ok, reply[:220])
        # Saint Martin must be the island, not the Raozan community centre.
        s, reply, _, _ = ask("সেন্টমার্টিন কোথায় অবস্থিত")
        check("NLU server: Saint Martin is the island, not a community centre",
              "কমিউনিটি সেন্টার" not in reply, reply[:220])
        s, reply, _, _ = ask("বাংলাদেশের রাজধানী কোথায়")
        check("NLU server: capital answer cites Wikidata",
              "Wikidata" in reply, reply[:220])

        # --- known prompts ---
        s, reply, _, _ = ask("ঢাকায় আজকের আবহাওয়া কেমন?")
        check("known: Dhaka weather — data or honest down, never place-not-found",
              "পেলাম না" not in reply
              and ("°C" in reply or "আবহাওয়া" in reply or "সাড়া দিচ্ছে না" in reply
                   or "পাওয়া যাচ্ছে না" in reply),
              reply[:220])
        s, reply, _, srcs = ask("give me a short paragraph of bangladesh")
        check("known: paragraph of Bangladesh — real text, not the 999 nonsense",
              ("বাংলাদেশ" in reply or "bangladesh" in reply.lower())
              and "999" not in reply
              and ("wikipedia" in reply.lower() or "উইকিপিডিয়া" in reply or srcs),
              reply[:220])
        s, reply, _, _ = ask("বাংলাদেশের আজকের খবর কী")
        check("known: today's news — headlines or honest RSS-down",
              any(k in reply for k in ("প্রথম আলো", "BBC", "Daily Star", "Al Jazeera",
                                       "শিরোনাম", "সাড়া দিচ্ছে না")),
              reply[:220])
        # --- answer style (user rules 2026-12-02): live ---
        # Normal replies must contain ZERO emoji/decorative symbols;
        # a request for emojis must actually return them.
        s, reply, _, _ = ask("কক্সবাজার কোথায় অবস্থিত")
        check("style live: place reply has zero emoji/symbols",
              s == 200 and not _EMOJI_RE.search(reply), reply[:250])
        s, reply, _, _ = ask("বাংলাদেশের রাজধানী কোথায়")
        check("style live: capital reply has zero emoji/symbols",
              s == 200 and "ঢাকা" in reply and not _EMOJI_RE.search(reply), reply[:250])
        s, reply, _, _ = ask("hi")
        check("style live: greeting has zero emoji/symbols",
              s == 200 and not _EMOJI_RE.search(reply), reply[:250])
        s, reply, _, _ = ask("give me some emojis")
        check("style live: emoji request returns emojis",
              s == 200 and "😀" in reply and "😂" in reply, reply[:250])
        s, reply, _, _ = ask("রুপির প্রতীক কী")
        check("style live: rupee-symbol question shows ₹ (not an empty ())",
              s == 200 and "₹" in reply, reply[:250])
        s, reply, _, _ = ask("টাকার প্রতীক কী")
        check("style live: taka-symbol question shows ৳",
              s == 200 and "৳" in reply, reply[:250])

        # --- news-first routing (user rule 2026-12-02, best-data) ---
        # "ক্রিকেটের খবর কী" must reach the news feeds, not the
        # Wikipedia history-of-cricket article. Strict only when a
        # feed is reachable (probe first; SKIP when feeds are down).
        _feed_up = False
        try:
            _req = urllib.request.Request(
                "https://feeds.bbci.co.uk/bengali/rss.xml",
                headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(_req, timeout=8) as _r:
                _feed_up = _r.status == 200 and len(_r.read(200)) > 0
        except Exception:
            _feed_up = False
        if _feed_up:
            s, reply, intent, _ = ask("ক্রিকেটের খবর কী")
            check("news-first: cricket news -> news feeds, not wiki history",
                  s == 200 and intent in ("news", "web_search")
                  and "ষোড়শ শতাব্দী" not in reply, reply[:220])
        else:
            skip("news-first: cricket news (feeds unreachable from this machine)")

        s, reply, _, _ = ask("asdfqwerzxc সম্পর্কে বলো")
        check("known: nonsense query -> searched-list fallback, no hallucination",
              "খুঁজেছি" in reply and "Wikipedia" in reply, reply[:240])
        # Pure-nonsense query: no real word for any source to match, so
        # the searched-list fallback (not a hallucination, not a generic
        # article about the one real word in the query) must appear.
        s, reply, _, _ = ask("Xyzqwerty qwertzplok সম্পর্কে বলো")
        check("unfindable: searched-list fallback, no invented figure",
              "খুঁজেছি" in reply and "Xyzqwerty" in reply, reply[:240])

        # --- detailed answers (v3.1.3, regression tests a-e) ---
        # (a) info question -> detailed structured answer
        # (sections are plain headings now — user rule 2026-12-02: no
        # emoji markers; a multi-section reply has 4+ blank-line blocks)
        s, reply, _, _ = ask("কক্সবাজার সম্পর্কে বলো")
        check("detail (a): Cox's Bazar about -> structured, multi-section",
              s == 200 and len(reply) > 1000 and reply.count("\n\n") >= 4
              and "কক্সবাজার" in reply
              and ("উৎস" in reply or "সূত্র" in reply or "Wikipedia" in reply),
              "len=%d blocks=%d :: %s" % (len(reply), reply.count("\n\n"), reply[:200]))
        # (b) explicit short request stays short (extends the known check)
        s, reply, _, srcs = ask("give me a short paragraph of bangladesh")
        check("detail (b): short paragraph stays short",
              len(reply) < 1200 and "999" not in reply, "len=%d" % len(reply))
        # (c) place, then 'বিস্তারিত বলো' -> clearly longer expansion
        s, r1, _, _ = ask("কক্সবাজার কোথায় অবস্থিত")
        s, r2, intent2, _ = ask("বিস্তারিত বলো")
        check("detail (c): 'বিস্তারিত বলো' expands Cox's Bazar, much longer",
              len(r2) > len(r1) * 1.5 and "কক্সবাজার" in r2
              and r2.count("\n\n") >= 4 and intent2 == "detail",
              "L1=%d L2=%d intent=%s :: %s" % (len(r1), len(r2), intent2, r2[:200]))
        # (d) number lookup stays compact
        s, reply, _, _ = ask("999 নম্বর কী?")
        check("detail (d): 999 number stays compact",
              len(reply) < 500, "len=%d :: %s" % (len(reply), reply[:160]))
        # (e) detail request with NO history -> asks which topic
        c2 = Client()
        c2.get_csrf()
        s, b = c2.req("POST", "/api/auth/register",
                      {"name": "Detail0", "email": "detail0@test.local",
                       "password": "TestPass123", "lang": "bn"})
        check("detail (e): fresh user registers", s in (200, 201), "%s" % s)
        s, b = c2.login("detail0@test.local", "TestPass123")
        check("detail (e): fresh user logs in", s == 200, "%s" % s)
        s, d = c2.chat("বিস্তারিত বলো")
        check("detail (e): no history -> asks which topic",
              "কোন বিষয়ে" in d.get("reply", ""), d.get("reply", "")[:200])
        # detail request naming its own topic (no history needed)
        s, d = c2.chat("কক্সবাজার সম্পর্কে বিস্তারিত বলো")
        check("detail: topic named in the message expands directly",
              len(d.get("reply", "")) > 1000 and "কক্সবাজার" in d.get("reply", ""),
              d.get("reply", "")[:200])
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()


def main():
    import ai_engine as a
    pure_tests(a)
    live_handler_tests(a)
    rc = server_tests()
    print("\n==== retrieval suite: %d PASS, %d FAIL, %d SKIP ===="
          % (len(passed), len(failed), len(skipped)))
    if failed:
        print("FAILED:", failed)
    return 1 if failed or rc else 0


if __name__ == "__main__":
    sys.exit(main())
