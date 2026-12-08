"""Local knowledge dataset v2 (2026-12-06) — runtime loader.

The dataset is a structured knowledge base the app READS at runtime
(like places.json / numbers.json) — NOT training material. Files live
in app/data/knowledge/ (runtime copy of
files/agent-knowledge-dataset-v1/); the deliverable originals stay in
files/. Stdlib only, zero cost, no API calls, fully offline.

Contents (measured 2026-12-06, dataset v2):
  - 10 intent files, 1,728 entries: BN+EN phrasings mapped to a
    630-feature-registry feature_id (reminders, documents, email,
    study/shopping, map/weather, media/storage, social,
    profile/settings, auto features, uncovered features).
  - 10 fact files, 1,354 entries: Bangladesh history / geography /
    government / education / culture (644) + science / health /
    farming / life skills (528) + world (182). Each entry has a
    topic, a BN+EN question, a BN+EN answer and a source URL.
  - news_sources.json: 37 outlets, 17 with verified live RSS feeds.
  - news_headlines_snapshot.json: 51 dated headlines (snapshot only).
  - analysis_500_part1/2.json: per-site USED / NOT USED analysis of
    the 500-link source list (398 USED / 99 NOT USED).

Never crashes the app: a missing / malformed file is logged in
_LOAD_ERRORS and skipped; lookups then simply find nothing.
"""

import json
import os
import re

_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "..", "data", "knowledge")

INTENT_FILES = (
    "intents_reminders.json",
    "intents_documents.json",
    "intents_email.json",
    "intents_study_shopping.json",
    "intents_map_weather.json",
    "intents_media_storage.json",
    "intents_social.json",
    "intents_profile_settings.json",
    "intents_auto_features.json",
    "intents_uncovered.json",
)
FACT_FILES = (
    "facts_bangladesh_history.json",
    "facts_bangladesh_geography.json",
    "facts_bangladesh_government.json",
    "facts_bangladesh_education.json",
    "facts_bangladesh_culture.json",
    "facts_science.json",
    "facts_health.json",
    "facts_farming.json",
    "facts_life_skills.json",
    "facts_world.json",
)
NEWS_FILE = "news_sources.json"
HEADLINES_FILE = "news_headlines_snapshot.json"
ANALYSIS_FILES = ("analysis_500_part1.json", "analysis_500_part2.json")

_CACHE = None
_LOAD_ERRORS = []

_TOKEN_RE = re.compile(r"[A-Za-z0-9\u0980-\u09FF]+")

# Words that carry no matching meaning (EN + BN + Banglish).
_STOPWORDS = frozenset("""
a an the of to in on at for and or is are was were be been am do does did
what who whom whose which when where why how is it its this that these
those there here i you he she we they me him her us them my your his our
their please tell give get make write show find know can could should
would will shall may might about paragraph essay composition words word
short long
কী কি কে কবে কখন কোথায় কোন কেন কিভাবে কীভাবে সম্পর্কে বলো বলুন জানাও
দাও দিন করো করুন চাই আমার তুমি আপনি আমি এটা ওটা এই সেই আর ও এবং বা
ki kobe kokhon kothay kothai kon keno kivabe bolo bolun janao dao din
koro korun chai amar tumi apni ami eta ota
""".split())


def _norm_text(s):
    """Casefolded, punctuation-stripped text for phrase matching."""
    s = (s or "").casefold()
    s = re.sub(r"[^\w\s\u0980-\u09FF]", " ", s, flags=re.UNICODE)
    return re.sub(r"\s+", " ", s).strip()


def _tokens(s):
    toks = [t for t in _TOKEN_RE.findall((s or "").casefold())
            if t not in _STOPWORDS]
    # Light Bengali genitive stemming, applied to BOTH sides of a
    # match: "বাংলাদেশের" -> "বাংলাদেশ", "স্বাধীনতার" -> "স্বাধীনতা",
    # so a question's genitive form matches a fact's base form.
    out = []
    for t in toks:
        if re.search(r"[\u0980-\u09FF]", t):
            if t.endswith("ের") and len(t) > 3:
                t = t[:-2]
            elif t.endswith("র") and len(t) > 3:
                t = t[:-1]
        out.append(t)
    return out


def _load_json(name):
    path = os.path.join(_DATA_DIR, name)
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:  # noqa: BLE001 - missing file must not crash
        _LOAD_ERRORS.append("%s: %s" % (name, e))
        return None


def load_all():
    """(intents, facts, news, headlines, analysis) — cached after first load.

    intents: [{id, feature_id, feature, section, text_bn, text_en, ...}]
    facts:   [{id, topic, question_bn, answer_bn, question_en,
               answer_en, source, ...}]
    news:    the news_sources.json dict (outlets list inside).
    """
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    intents, facts = [], []
    for name in INTENT_FILES:
        data = _load_json(name)
        if isinstance(data, dict):
            intents.extend(data.get("entries") or [])
    for name in FACT_FILES:
        data = _load_json(name)
        if isinstance(data, dict):
            facts.extend(data.get("entries") or [])
    news = _load_json(NEWS_FILE) or {}
    headlines = _load_json(HEADLINES_FILE) or {}
    analysis = []
    for name in ANALYSIS_FILES:
        data = _load_json(name)
        if isinstance(data, dict):
            analysis.append(data)
    _CACHE = (intents, facts, news, headlines, analysis)
    return _CACHE


def load_errors():
    """Files that failed to load (empty when the dataset is complete)."""
    load_all()
    return list(_LOAD_ERRORS)


def stats():
    """Measured counts of what actually loaded (not the spec sheet)."""
    intents, facts, news, headlines, analysis = load_all()
    used = not_used = 0
    for part in analysis:
        counts = (part or {}).get("counts") or {}
        used += int(counts.get("used", 0) or 0)
        not_used += int(counts.get("not_used", 0) or 0)
    outlets = (news or {}).get("outlets") or []
    return {
        "intents": len(intents),
        "facts": len(facts),
        "outlets": len(outlets),
        "verified_feeds": len([o for o in outlets
                               if o.get("verified") and o.get("rss_url")]),
        "headlines_snapshot": len((headlines or {}).get("entries") or []),
        "analysis_500_used": used,
        "analysis_500_not_used": not_used,
        "load_errors": list(_LOAD_ERRORS),
    }


def match_intent(message):
    """Best dataset intent for a message, or None.

    Scoring: an entry phrasing contained whole in the message scores
    1.0 (exact); otherwise token overlap between the message and the
    entry's BN+EN phrasings. A match needs score >= 0.5. Returns the
    entry dict plus 'score' and 'matched_text' (the phrasing that
    matched). The caller decides what to do with it — matching alone
    never executes anything.
    """
    intents, _facts, _news, _hl, _an = load_all()
    msg_norm = _norm_text(message)
    msg_toks = set(_tokens(message))
    if not msg_norm or not msg_toks:
        return None
    best = None
    best_score = 0.0
    best_text = ""
    for entry in intents:
        for key in ("text_bn", "text_en"):
            phrase = (entry.get(key) or "").strip()
            if len(phrase) < 4:
                continue
            ph_norm = _norm_text(phrase)
            if ph_norm and ph_norm in msg_norm:
                # Exact phrase: prefer the longest one (most specific).
                score = 1.0 + min(len(ph_norm), 60) / 1000.0
                if score > best_score:
                    best, best_score, best_text = entry, score, phrase
                continue
            ph_toks = set(_tokens(phrase))
            if not ph_toks:
                continue
            overlap = len(msg_toks & ph_toks) / len(ph_toks)
            if overlap > best_score:
                best, best_score, best_text = entry, overlap, phrase
    if best is None or best_score < 0.5:
        return None
    out = dict(best)
    out["score"] = round(min(best_score, 1.0), 3)
    out["matched_text"] = best_text
    return out


def lookup_facts(query, lang="en", limit=4, min_score=0.35):
    """Top-N dataset facts for a question/topic, best first.

    Same scoring as lookup_fact; used by the offline fallback so a
    broad question ("a paragraph about Bangladesh") is answered
    from several dataset facts, not a single sentence.
    """
    _intents, facts, _news, _hl, _an = load_all()
    q_norm = _norm_text(query)
    q_toks = set(_tokens(query))
    if not q_norm or not q_toks:
        return []
    scored = []
    for entry in facts:
        hay = " ".join([
            entry.get("topic") or "",
            entry.get("question_bn") or "",
            entry.get("question_en") or "",
        ])
        score = 0.0
        for qkey in ("question_bn", "question_en"):
            qtext = _norm_text(entry.get(qkey) or "")
            if qtext and qtext in q_norm:
                score = max(score, 1.0)
        hay_toks = set(_tokens(hay))
        if score < 1.0 and hay_toks:
            score = len(q_toks & hay_toks) / max(len(q_toks), 1)
            topic_toks = set(_tokens(entry.get("topic") or ""))
            if topic_toks and topic_toks <= q_toks:
                score = max(score, 0.6)
        if score >= min_score:
            # Tie-break (same chain as lookup_fact): when question/
            # topic overlap cannot distinguish tied facts, prefer the
            # fact whose ANSWER states the queried words, then the
            # fact whose TOPIC matches more query words, then the
            # shorter haystack. Answer/topic overlap never changes
            # the primary score, so a fact that merely mentions a
            # query word in its answer cannot outrank a question
            # match.
            ans_toks = set(_tokens(" ".join([
                entry.get("answer_bn") or "",
                entry.get("answer_en") or "",
            ])))
            ans_overlap = len(q_toks & ans_toks)
            topic_overlap = len(q_toks & set(_tokens(
                entry.get("topic") or "")))
            scored.append((score, ans_overlap, topic_overlap,
                           len(hay_toks), entry))
    scored.sort(key=lambda t: (-t[0], -t[1], -t[2], t[3]))
    out = []
    seen_topics = set()
    for score, _a, _t, _n, entry in scored:
        if entry.get("topic") in seen_topics:
            continue
        seen_topics.add(entry.get("topic"))
        d = dict(entry)
        d["score"] = round(score, 3)
        out.append(d)
        if len(out) >= limit:
            break
    return out


def lookup_fact(query, lang="en"):
    """Best dataset fact for a question/topic, or None.

    Scores token overlap between the query and each fact's topic +
    BN+EN questions (exact question containment scores 1.0). Returns
    the entry plus 'score'. Thresholds are the caller's job: the
    offline fallback wants a strong match (>= 0.6), enrichment is
    happy with a weaker topical one (>= 0.35).
    """
    _intents, facts, _news, _hl, _an = load_all()
    q_norm = _norm_text(query)
    q_toks = set(_tokens(query))
    if not q_norm or not q_toks:
        return None
    best = None
    best_score = 0.0
    best_hay_len = None
    best_ans_overlap = -1
    best_topic_overlap = -1
    for entry in facts:
        hay = " ".join([
            entry.get("topic") or "",
            entry.get("question_bn") or "",
            entry.get("question_en") or "",
        ])
        hay_norm = _norm_text(hay)
        score = 0.0
        for qkey in ("question_bn", "question_en"):
            qtext = _norm_text(entry.get(qkey) or "")
            if qtext and qtext in q_norm:
                score = max(score, 1.0)
        hay_toks = set(_tokens(hay))
        if score < 1.0:
            if hay_toks:
                score = len(q_toks & hay_toks) / max(len(q_toks), 1)
                # A fact whose TOPIC words all appear in the query is
                # a topical hit even when the query is longer.
                topic_toks = set(_tokens(entry.get("topic") or ""))
                if topic_toks and topic_toks <= q_toks:
                    score = max(score, 0.6)
        # Tie-break: when question/topic overlap cannot distinguish
        # tied facts, prefer the fact whose ANSWER states the queried
        # words — e.g. "Earth third planet" ties sci-029, sci-135,
        # wor-071 and wor-073 at 0.667 on question text ("third"
        # appears in none of them), but only sci-135 and wor-071
        # state "third planet" in the answer. If the answers tie
        # too, prefer the fact whose TOPIC matches more query words
        # (wor-071's topic is "Earth planet order"; sci-135's is
        # the Bengali for "solar system"), then the shorter haystack.
        # Answer/topic overlap never changes the primary score, so a
        # fact that merely mentions a query word in its answer cannot
        # outrank a question match.
        ans_toks = set(_tokens(" ".join([
            entry.get("answer_bn") or "",
            entry.get("answer_en") or "",
        ])))
        ans_overlap = len(q_toks & ans_toks)
        topic_overlap = len(q_toks & set(_tokens(
            entry.get("topic") or "")))
        if (score > best_score
                or (score == best_score and best is not None
                    and (ans_overlap > best_ans_overlap
                         or (ans_overlap == best_ans_overlap
                             and (topic_overlap > best_topic_overlap
                                  or (topic_overlap == best_topic_overlap
                                      and (best_hay_len is None
                                           or len(hay_toks)
                                           < best_hay_len))))))):
            best = entry
            best_score = score
            best_hay_len = len(hay_toks)
            best_ans_overlap = ans_overlap
            best_topic_overlap = topic_overlap
    if best is None or best_score < 0.35:
        return None
    out = dict(best)
    out["score"] = round(best_score, 3)
    return out


def fact_answer(fact, lang="en"):
    """The fact's answer text in the requested language."""
    if not fact:
        return ""
    if lang == "bn":
        return (fact.get("answer_bn") or fact.get("answer_en") or "")
    return (fact.get("answer_en") or fact.get("answer_bn") or "")


def fact_sentences(fact, lang="en", max_chars=350):
    """1-2 sentences of the fact's answer (for weaving into a reply).

    Returns (sentences, source_url). Sentences are split on . / ! / ?
    / । and capped so a woven sentence never dominates the answer.
    """
    ans = fact_answer(fact, lang)
    if not ans:
        return [], (fact or {}).get("source") or ""
    parts = [p.strip() for p in
             re.split(r"(?<=[.!?।])\s+", ans) if p.strip()]
    if not parts:
        parts = [ans.strip()]
    out = []
    total = 0
    for p in parts:
        if total + len(p) > max_chars and out:
            break
        out.append(p)
        total += len(p)
        if len(out) >= 2:
            break
    return out, (fact or {}).get("source") or ""


def dataset_source_entry(fact):
    """sources[] entry recording the dataset as ONE source among many."""
    if not fact:
        return None
    return {"title": "Local knowledge dataset",
            "url": fact.get("source") or "local dataset v1"}


def verified_feeds():
    """Verified live RSS feeds from news_sources.json.

    [{outlet, rss_url, lang, group}] — ONLY the 17 outlets the
    dataset verified live. The other 19 outlets have rss_url None
    and are never returned here (no invented feed URLs).
    """
    _i, _f, news, _hl, _an = load_all()
    feeds = []
    for outlet in (news or {}).get("outlets") or []:
        if outlet.get("verified") and outlet.get("rss_url"):
            feeds.append({
                "outlet": outlet.get("outlet"),
                "rss_url": outlet.get("rss_url"),
                "lang": outlet.get("language") or "en",
                "group": outlet.get("group") or "",
                "note": outlet.get("note") or "",
            })
    return feeds


def lookup_news_outlet(name):
    """Outlet registry entry by name (BN or EN), or None."""
    _i, _f, news, _hl, _an = load_all()
    low = (name or "").casefold().strip()
    if not low:
        return None
    for outlet in (news or {}).get("outlets") or []:
        if (outlet.get("outlet") or "").casefold() == low:
            return outlet
    return None


def headline_snapshot(topic=None, limit=8):
    """Dated snapshot headlines (headline + link + date only).

    A stale-by-construction snapshot — live news always comes from
    the RSS feeds; this is only a fallback when every feed is down.
    """
    _i, _f, _n, headlines, _an = load_all()
    entries = (headlines or {}).get("entries") or []
    if topic:
        tlow = topic.casefold()
        entries = [e for e in entries
                   if tlow in (e.get("headline") or "").casefold()]
    return entries[:limit]
