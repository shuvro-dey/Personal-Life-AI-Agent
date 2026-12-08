# Small-Model Upgrade — Training Report (v3)

**Date:** 2026-12-01
**Files:**
- `app/small_model.py` — inference module (stdlib only)
- `app/training/train_small_model.py` — training + evaluation script
- `app/data/small_model_training.jsonl` — training data (750 examples)
- `app/data/small_model.json` — trained model (612.2 KB, v2)

## 0. v2 audit update (2026-12-01) — read this first

An independent audit re-ran training/evaluation from scratch and made two
changes. **v1 figures below (§4, §8) are preserved as history; the live
figures are these:**

- **Held-out 80/20 (seed 42) re-verified for v1: 0.9371 (134/143) — exact
  reproduction.** The 10/14 (71%) genuinely-new-phrasings figure also
  reproduced exactly.
- **v2 training data: 750 examples** (715 + 35 new `wiki` examples, topics
  taken only from `app/data/sample/*.jsonl` — verified leading words of
  real chunks; provenance in `training/wiki_topics_added.md`). No invented
  examples. Wiki is now 80 examples (BN 258 / EN 254 / Banglish 238).
- **v2 held-out 80/20 (seed 42): 0.9400 (141/150).** Wiki precision
  0.889 → 1.000, wiki F1 0.889 → 0.933. Held-out gain is small (+0.29 pp)
  and the new topics changed **nothing** on the new-phrasing sets — do not
  over-claim it.
- **Shipped model is now trained on 100% of the data** (the 80/20 model is
  measurement only; `train_small_model.py` retrains on all rows before
  saving, version `small-model-v2`, `trained_on_all_data: true` in the
  JSON). This fixed 2 genuinely-new phrasings by putting their tokens in
  the vocabulary: "do I have any reminders for tomorrow?" (plural
  `reminders`) and "how do I get to Cox's Bazar".
- **New-phrasing accuracy, shipped v2 model: 48/62 = 77.4%** — 37/48 on a
  new 48-item test set (`training/new_phrasings_test.jsonl`, my own
  paraphrases, test-only, never trained on) plus 11/14 on the original
  §8 set. Corrected figures: **the honest generalisation number is
  77.4%, not 71%** (71% was the v1 80/20 model on 14 items) — and the
  optimistic 93.7%/94.0% held-out figure still only measures template
  memorisation.
- **Confidence threshold: KEPT at 0.75** (the shipped gate in
  `ai_engine.py:1114`; the 0.55 in §9 below was a suggestion that was
  never shipped). Evidence in §10: raising to 0.99 would remove 4 of 11
  wrong dispatches with 0 correct lost on the 62-item set — suggestive
  but n=62 and self-written, so not enough to move a production gate.
  Revisit only with a larger real-user validation set.
- **Remaining failures (§10) need a tokenizer change** (English plural
  stemming, quoted-phrase handling) in `small_model.py` + the trainer's
  shared tokenizer — outside this audit's edit scope; listed as a
  follow-up for the code agent. No stemming was faked via training data.

## 1. What the model is

A **TF-IDF-weighted Multinomial Naive Bayes intent classifier**, written in
**pure Python stdlib** (`math`, `json`, `re`, `os`, `collections`, `random`).
No NumPy, no pip installs — it runs on a plain Python 3.12 install.

- **Tokeniser** (shared by trainer and inference, so they cannot drift):
  lowercases Latin text, normalises Bengali digits to ASCII (`৫০০` → `500`),
  extracts Bengali-script words, Latin words and numbers, and adds word
  bigrams (`total_expense`, `mone_koriye`). Bigrams are what separate
  `reminder_list` from `expense_list` and `expense_add` from `expense_total`.
- **Training:** per-label TF-IDF-weighted token counts, Laplace-style
  smoothing α = 0.5, log-priors from label frequencies.
- **Inference:** `classify(text) -> (label, confidence)`; confidence is the
  softmax probability of the top label over all 16 labels.
- **It only routes intents.** It does not generate text, answer questions,
  or look anything up. All real work stays in `ai_engine.py`.

## 2. Labels — exact `ai_engine.py` intent names (verified by grep)

The task brief listed `reminder`, `expense`, `task_add`, `flashcard_add`,
`post_create`, `message_send`. **Those last four do not exist in
`ai_engine.py`** — there are no such intents/handlers in the engine, so no
training data was invented for them. The engine's real intents are the 16
below (plus `unknown`, which is the fallback and has no sensible text form,
so it was skipped — see §7).

| Label | Train | Notes |
|---|---|---|
| assignment | 45 | |
| calc | 45 | |
| datetime | 45 | |
| expense_add | 45 | |
| expense_list | 45 | |
| expense_total | 45 | |
| greeting | 40 | 5 fewer: `hello`/`hi`/`hey`/`good morning`/`assalamu alaikum` are identical in EN and Banglish, deduped |
| help | 45 | |
| number | 45 | |
| place | 45 | |
| reminder_create | 45 | |
| reminder_done | 45 | |
| reminder_list | 45 | |
| translate | 45 | |
| weather | 45 | |
| wiki | 80 | incl. 8 sample-derived examples (below) + 35 added in v2 audit |
| **Total** | **750** | **bn 258 / en 254 / Banglish 238** |

## 3. Training data — where it came from

- **Mostly hand-written templates** (BN / EN / Banglish), expanded over slot
  values (places, services, topics, amounts, times). 15 examples per label
  per language, balanced by construction.
- **Sample-derived (wiki only, 8 examples in v1 + 35 in v2 = 43):**
  `app/data/sample/*.jsonl` are encyclopedic Wikipedia chunks, **not**
  user requests — no usable request sentences could be extracted from
  them, and the chunks have no titles. The only honest derivation was
  taking the leading proper-noun words of a chunk as a topic and forming
  a "tell me about X" request. v2 added 35 more topics the same way (18
  BN, 17 EN), each verified by reading its chunk; see
  `training/wiki_topics_added.md` for the full list, source chunks and
  the rejected candidates (truncated names, book tables of contents,
  sentence fragments). Sample chunk `id`s are not unique, so provenance
  is by leading chunk text, not id.
  The v1 8 topics were: BN — `সাংহাই ম্যাগলেভ`, `সাবিহ খাঁন`, `জেফ্রি ক্লার্ক`,
  `পরিবেশ সমাজবিজ্ঞান`, `প্রজেক্ট ২০২৫`; EN — `Charles II`, `May Sophie`,
  `St Helens`. One fragment topic (`ভর বি`) slipped through the filter and
  remains in the file as a single noisy example out of 750.
- Format: one JSON object per line,
  `{"text": ..., "label": ..., "lang": "bn"|"en"|"bg"}`.
  (`bg` = Banglish, Roman Bengali — the engine's `detect_lang` treats it
  as Bengali, so the tag is for bookkeeping, not for the model.)

## 4. Held-out test results (stratified 80/20 split, seed 42)

**v1 (715 examples, for history):** Train 572 / test 143.
**Overall accuracy: 0.9371 (134/143).** Model file was
`app/data/small_model.json`, **513,627 bytes (501.6 KB)**,
vocab **1,357 tokens**. Per-label table for v1:

| Label | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| assignment | 1.000 | 1.000 | 1.000 | 9 |
| calc | 1.000 | 1.000 | 1.000 | 9 |
| datetime | 1.000 | 0.778 | 0.875 | 9 |
| expense_add | 1.000 | 1.000 | 1.000 | 9 |
| expense_list | 0.727 | 0.889 | 0.800 | 9 |
| expense_total | 1.000 | 1.000 | 1.000 | 9 |
| greeting | 1.000 | 0.875 | 0.933 | 8 |
| help | 1.000 | 0.778 | 0.875 | 9 |
| number | 1.000 | 1.000 | 1.000 | 9 |
| place | 0.900 | 1.000 | 0.947 | 9 |
| reminder_create | 1.000 | 1.000 | 1.000 | 9 |
| reminder_done | 1.000 | 1.000 | 1.000 | 9 |
| reminder_list | 0.875 | 0.778 | 0.824 | 9 |
| translate | 1.000 | 1.000 | 1.000 | 9 |
| weather | 1.000 | 1.000 | 1.000 | 9 |
| wiki | 0.889 | 0.889 | 0.889 | 9 |

Confusions on the v1 held-out split (9 total):
`reminder_list → expense_list` (2), `expense_list → reminder_list` (1),
`datetime → wiki` (1), `datetime → None` (1), `wiki → place` (1),
`help → expense_list` (1), `greeting → None` (1), `help → None` (1).

**v2 (750 examples, live):** Train 600 / test 150.
**Overall accuracy: 0.9400 (141/150).** Shipped model file is
`app/data/small_model.json`, **626,925 bytes (612.2 KB)**,
vocab **1,648 tokens**, `version: small-model-v2`,
`trained_on: 750`, `trained_on_all_data: true` (see §0 — the shipped
model is retrained on all 750 after this measurement; the 0.9400 is the
accuracy of the 80/20 recipe, not of the shipped model itself).

| Label | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| assignment | 1.000 | 1.000 | 1.000 | 9 |
| calc | 1.000 | 1.000 | 1.000 | 9 |
| datetime | 1.000 | 0.889 | 0.941 | 9 |
| expense_add | 1.000 | 1.000 | 1.000 | 9 |
| expense_list | 0.727 | 0.889 | 0.800 | 9 |
| expense_total | 1.000 | 1.000 | 1.000 | 9 |
| greeting | 1.000 | 0.875 | 0.933 | 8 |
| help | 1.000 | 0.778 | 0.875 | 9 |
| number | 1.000 | 1.000 | 1.000 | 9 |
| place | 0.900 | 1.000 | 0.947 | 9 |
| reminder_create | 1.000 | 1.000 | 1.000 | 9 |
| reminder_done | 1.000 | 1.000 | 1.000 | 9 |
| reminder_list | 0.875 | 0.778 | 0.824 | 9 |
| translate | 1.000 | 1.000 | 1.000 | 9 |
| weather | 0.900 | 1.000 | 0.947 | 9 |
| wiki | 1.000 | 0.875 | 0.933 | 16 |

Confusions on the v2 held-out split (9 total):
`reminder_list → expense_list` (2), `wiki → place` (1),
`expense_list → reminder_list` (1), `datetime → None` (1),
`greeting → None` (1), `help → None` (1), `wiki → weather` (1),
`help → expense_list` (1). Changes vs v1: the `datetime → wiki` error
is gone (datetime recall 0.778 → 0.889); one new `wiki → weather`
error appears (a new wiki test item); wiki precision is now 1.000.

## 5. Weakest labels — and why

1. **`reminder_list` ↔ `expense_list` (worst pair, 3 of 9 errors).**
   Both share the same shell — "show my … / list my … / … দেখাও" — and only
   the single token `reminder`/`expense` (or `khoroch`) distinguishes them.
   When that token is missing or pluralised (`reminders`), the model flips.
   **No stemming:** `reminders` ≠ `reminder`, `expenses` ≠ `expense`.
2. **`datetime` / `help` recall 0.778 — the `None` cases.** Three test items
   returned `(None, 0.0)`: `আজকে কি বার?`, `সুপ্রভাত`, `কীভাবে ব্যবহার করব?`.
   Their tokens occur only in those single test examples, so they never
   entered the training vocabulary (vocab is built from the train split
   only). This is a small-data artefact, not a model bug — but it means
   rare phrasings silently fall through instead of guessing.
3. **`wiki` (F1 0.889):** `Sundarban ki?` → `place` (0.752) — a bare
   "X ki?" is genuinely ambiguous between "what is X?" (wiki) and
   "where is X?" (place). `আজ কী বার বলো` → `wiki` at 0.522 — below the
   0.55 wiring threshold, so the gate would correctly reject it.

## 6. Honest limits — read before quoting the accuracy

- **94.0% is optimistic.** Test examples come from the *same templates* as
  the training examples (different slot values, same phrasing), so the
  held-out split measures template memorisation more than real-world
  understanding. On **62 hand-picked messages with genuinely new phrasings**
  (not in the training data), accuracy was **48/62 (77.4%)** with the
  shipped v2 model — see §8 and §10. (v1: 93.7% held-out, 10/14 = 71% on
  the original 14-item set.)
- **Confidence is overconfident.** Naive Bayes saturates near 0 or 1, so
  wrong answers can carry 0.96–1.00 confidence (all four hand-picked misses
  below were ≥ 0.66, three were ≥ 0.96). The 0.55 threshold therefore only
  filters out *unknown/empty* inputs (which return `None`), not confident
  mistakes. **The rule engine must stay first** — this model is a fallback
  router, never an authority.
- **No stemming, no synonyms, no out-of-vocabulary handling.** A word the
  model has never seen contributes nothing. Template data covers ~1,357
  features; real user wording will drift outside it quickly.
- **It is NOT the 7B model.** It does not generate text, does not know
  facts, and cannot answer anything by itself. The 7B LoRA fine-tune
  (`training/finetune_lora.py`) remains a separate, GPU-only step.

## 7. Skipped labels

- `unknown` — the engine's fallback intent; there is no user sentence that
  *means* "unknown", so no examples were written for it.
- `task_add`, `flashcard_add`, `post_create`, `message_send` — named in the
  brief but **not present in `ai_engine.py`** (verified by grep: the engine
  has `reminder_*` / `expense_*` / `assignment` / `datetime` instead). If
  the coordinator wants these routed, the handlers must be added to the
  engine first, then training data can be written for them.

## 8. Verification (all run end-to-end, exact numbers)

**Training script** (`python3 training/train_small_model.py` from `app/`):
ran clean, printed the metrics in §4, saved the model (501.6 KB, < 2 MB).

**Smoke test** (`python3 small_model.py`):
| Message | → Label (confidence) |
|---|---|
| `ঢাকা বিশ্ববিদ্যালয় কোথায়?` | place (1.000) |
| `What is the weather in Dhaka?` | weather (1.000) |
| `kal sokal 9tay amake oshudh khawa mone koriye dio` | reminder_create (1.000) |
| `Spent 500 taka on food today` | expense_add (1.000) |
| `অনুবাদ করো: আমি ভালো আছি` | translate (1.000) |

**Hand-picked unseen phrasings — v1 80/20 model: 10/14 correct.**
Re-run from scratch in the v2 audit: exact reproduction (same 4 misses).
**Shipped v2 model (trained on all 750): 11/14 correct** — "do I have any
reminders for tomorrow?" now classifies `reminder_list` (the plural token
entered the vocabulary); the other 3 misses persist:

| Message | Expected | Got (conf) | |
|---|---|---|---|
| `ঢাকার আবহাওয়া কেমন আজ?` | weather | weather (1.000) | ✓ |
| `please remind me to drink water at 6pm` | reminder_create | reminder_create (1.000) | ✓ |
| `fire service er phone number ta dao` | number | number (1.000) | ✓ |
| `I bought a book for 350 taka` | expense_add | **number (0.960)** | ✗ — "bought" unseen; number words won |
| `What is the capital of France?` | wiki | **datetime (0.661)** | ✗ — no known topic token |
| `hi, good evening` | greeting | greeting (1.000) | ✓ |
| `translate 'good morning' into Bengali` | translate | **greeting (1.000)** | ✗ — quoted "good morning" outvotes "translate" |
| `25 * 4 equals?` | calc | calc (1.000) | ✓ |
| `do I have any reminders for tomorrow?` | reminder_list | **expense_list (1.000)** | ✗ — plural `reminders` ≠ `reminder` (no stemming) |
| `koto taka khoroch hoyeche ei mashe?` | expense_total | expense_total (1.000) | ✓ |
| `Sundarbans kothay?` | place | place (1.000) | ✓ |
| `tumi ki korte paro amake bolo` | help | help (1.000) | ✓ |
| `write an essay on pollution for my homework` | assignment | assignment (1.000) | ✓ |
| `what day is it?` | datetime | datetime (1.000) | ✓ |

**Missing-model safety:** with the model file absent, `load()` returns
`False` and `classify()` returns `(None, 0.0)` — no exception, so the app
keeps working on the rule engine alone. **Model file loads with plain
`json.load`** (verified) and is **513,627 bytes < 2 MB**.

**Reproduce:** `cd app && python3 training/train_small_model.py`
(retrains from the same seed; accuracy should reproduce exactly).

## 9. How the coordinator should wire it into `ai_engine.py`

Do **not** replace the rule engine. Call the model only after the rule
engine returns `unknown` (or when a rule match is weak), and use the
result only when confidence ≥ **0.75**; otherwise fall back to the
existing `unknown` reply. (v1 of this report suggested 0.55; the shipped
wiring in `ai_engine.py` uses **0.75**, and the v2 audit kept it — see
§10 for the threshold evidence.) Only the returned intent name is used — the
existing handler for that intent then runs unchanged, so preview-before-
submit behaviour is untouched.

```python
# ai_engine.py — near the end of handle_chat(), just before the final
# "unknown" return. Do NOT move it above the rule checks: rules first.
from small_model import classify as _small_classify

# ... existing rule checks ...
# Fallback: small trained model (TF-IDF + Naive Bayes intent router).
label, confidence = _small_classify(message)
if label is not None and confidence >= 0.75:
    # Re-dispatch to the EXISTING handler for that intent, e.g.:
    #   place   -> handle_place(query, lang)
    #   number  -> handle_number(query, lang)
    #   wiki    -> handle_wiki(topic, lang)
    #   weather -> handle_weather(query, lang)
    #   ...etc, using the same query-stripping the rule branch uses.
    # If no handler mapping exists for the label, fall through to unknown.
    ...
return {"intent": "unknown", "reply": ..., "sources": [], "preview": None}
```

Suggested dispatch (intent → existing handler; the query passed in is the
same stripped query each rule branch already builds):
`place → handle_place`, `number → handle_number`, `wiki → handle_wiki`,
`weather → handle_weather`, `reminder_create → parse_reminder` + preview,
`reminder_list` / `reminder_done` / `expense_*` → their existing DB-backed
branches, `assignment` / `translate` / `calc` → their existing branches,
`greeting` / `help` / `datetime` → their existing static replies.
Labels the model can return are exactly the 16 in §2; `unknown` is never
returned by the model (it returns `None` instead).

**Follow-ups worth doing later (not in this delivery):** add a light
stemmer for English plurals (`reminders` → `reminder`) and Bengali
inflections — see §10 for the exact failure list this would fix; grow
the training set with real user messages (the template set will overfit
fast); re-train and re-check the §8/§10 hand-picked sets.

## 10. v2 audit — 48-item new-phrasings set, threshold decision, alpha sweep

**New test set** (`training/new_phrasings_test.jsonl`, 48 items, 3 per
label, written by the auditor as paraphrases — **test inputs only, never
added to training data**; each line is labelled as such). It deliberately
uses unseen verbs/nouns, plurals, quoted phrases and indirect phrasing
("I need a paragraph on the importance of trees for my class work",
"paid 120 taka for rickshaw fare", "what am I supposed to remember
today", "who was Kazi Nazrul Islam", "how do you say thank you in
Bangla"). Results, exact:

| Model | 48-set | 14-set (§8) | Combined (62) |
|---|---|---|---|
| v1 80/20 model (715, α=0.5) | 36/48 (75.0%) | 10/14 (71.4%) | 46/62 (74.2%) |
| v2 80/20 model (750, α=0.5) | 36/48 (75.0%) | 10/14 (71.4%) | 46/62 (74.2%) |
| **v2 shipped model (750, all data)** | **37/48 (77.1%)** | **11/14 (78.6%)** | **48/62 (77.4%)** |

The 35 wiki topics changed nothing on either new-phrasing set (they add
topic tokens, not phrasing patterns). The full-data retrain fixed 2 items
("do I have any reminders for tomorrow?", "how do I get to Cox's
Bazar") and moved "What is the capital of France?" from `datetime`
(0.661) to `place` (0.680) — still wrong, but now below the 0.75 gate so
it is correctly rejected instead of mis-dispatched.

**Remaining 14 misses of the shipped v2 model (62-set), by cause:**

| Cause | Misses |
|---|---|
| Unseen verb/noun carries the intent (`bought`/`paid` → expense_add, `draft`/`paragraph` → assignment, `percent` → calc) | 5: "I bought a book for 350 taka" → number (0.973); "paid 120 taka for rickshaw fare" → number (0.942); "I need a paragraph on the importance of trees…" → help (1.000); "help me draft my physics lab report" → help (1.000); "what is 15 percent of 2400" → place (0.981) |
| Quoted phrase outvotes the trigger ("good morning" inside a translate request) | 1: "translate 'good morning' into Bengali" → greeting (1.000) |
| Shell shared between two labels, distinguishing token weak/absent | 3: "show me everything I spent money on this week" expense_list → expense_total (1.000); "add up all my spending" expense_total → expense_list (0.665, below gate); "where can I find the National Museum" place → help (1.000) |
| Indirect / idiomatic phrasing | 3: "do not let me forget my 3pm meeting" reminder_create → reminder_list (0.785); "what am I supposed to remember today" reminder_list → translate (1.000); "who was Kazi Nazrul Islam" wiki → expense_total (1.000) |
| Out-of-vocabulary topic + pattern | 1: "বঙ্গবন্ধু কে ছিলেন" wiki → None (0.0) — neither the topic nor "কে ছিলেন" is in the vocabulary |
| Ambiguous bare "X ki?" shape | 1: "What is the capital of France?" wiki → place (0.680, below gate) |

**Threshold decision — KEPT at 0.75.** On the shipped v2 model over the
62-item set, dispatch counts by gate: ≥0.55 → 48 correct / 13 wrong pass;
**≥0.75 → 47 correct / 11 wrong**; ≥0.90 → 47 correct / 10 wrong;
≥0.99 → 47 correct / **7 wrong**. Raising to 0.99 would remove 4 wrong
dispatches with zero correct lost *on this set* — suggestive, but the set
is 62 hand-written items and the 7 remaining wrongs are all ≥0.9999
confidence, so no threshold fixes them. A 0.99 gate also risks rejecting
correct-but-moderate-confidence real user phrasings that this small set
cannot measure. **Do not move the gate on this evidence.** Revisit only
after a ≥200-item validation set of real user messages exists; the gate
lives in `ai_engine.py` (outside this audit's edit scope) in any case.

**Alpha sweep (80/20 split, α ∈ {0.1, 0.3, 0.5, 1.0, 2.0}):** held-out
0.9441 at α=0.1/0.3 vs 0.9371 at α=0.5/1.0/2.0 (v1 data); on the 62-item
new-phrasing set the differences were ±1 item — noise. **α kept at 0.5.**
Changing it on ±1 item of a self-written test set would be overfitting.

**What would actually fix the remaining misses (for the code agent —
NOT done here, needs `small_model.py` + trainer changes, outside this
audit's edit scope):**
1. Light English plural stemming in the shared `tokenize()` (`reminders`
   → `reminder`, `expenses` → `expense`, `spending` handling) — fixes the
   plural class of errors without any new training data.
2. A quoted-span rule in the tokenizer or dispatcher: down-weight tokens
   inside quotes, so "translate 'good morning'…" routes on `translate`.
3. Real user messages as training data (the template set is exhausted —
   the sample Wikipedia chunks yield only wiki topics, and all clean ones
   are now used; see `wiki_topics_added.md`).
