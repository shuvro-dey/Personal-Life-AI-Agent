# Wiki topics added 2026-12-01 (small-model v2 audit)

35 new `wiki` training examples appended to
`app/data/small_model_training.jsonl` (715 → 750 rows). Method: the same
as the 8 sample-derived examples in SMALL_MODEL_REPORT.md §3 — take the
leading proper-noun words of a chunk in `app/data/sample/*.jsonl` as the
topic and form a "tell me about X" request. Each topic below was verified
by reading the chunk: the chunk is genuinely about that topic (person,
place, organisation or work). Rejected candidates are listed so nobody
re-adds them.

## Added (18 BN — "`<topic> সম্পর্কে বলো`")

| Topic | Source chunk (leading text) |
|---|---|
| কছিম উদ্দিন | bn_sample.jsonl, chunk starting "কছিম উদ্দিন (মৃত্যু: ২২ আগস্ট ১৯৯২) ছিলেন বাংলাদেশের উত্তরাঞ্চলে প্রচলিত ভাওয়াইয়া গানের…" |
| অগ্নিভ লাহিড়ী | bn_sample.jsonl, "অগ্নিভ লাহিড়ী (২২ আগস্ট ১৯৭৯ – ২০ সেপ্টেম্বর ২০১৬) ছিলেন কলকাতার একজন ভারতীয় এলজিবিটিকিউ সামাজিক কর্মী…" |
| অদ্বৈত আশ্রম | bn_sample.jsonl, "অদ্বৈত আশ্রম, মায়াবতী রামকৃষ্ণ মঠের একটি শাখা। ১৮৯৯ সালের…" |
| অভিজিৎ বন্দ্যোপাধ্যায় | bn_sample.jsonl, "অভিজিৎ বন্দ্যোপাধ্যায় (২৪ জুলাই ১৯৩১ – ২১ ফেব্রুয়ারি ২০২২) ছিলেন বাংলা গানের স্বর্ণযুগের একজন খ্যাতনামা সুরকার।" |
| সেলাঙ্গর | bn_sample.jsonl, "সেলাঙ্গর মালয়েশিয়ার ১৩টি রাজ্যের একটি।" |
| লল্লেশ্বরী | bn_sample.jsonl, "লল্লেশ্বরী বা লাল দেদ (১৩২০-১৩৯২), ছিলেন কাশ্মীরের শৈব হিন্দু দর্শন শিক্ষাকেন্দ্রের এক অতিন্দ্রিয়বাদী।" |
| স্যাভয়ের রাজকন্যা মারিয়া | bn_sample.jsonl, "স্যাভয়ের রাজকন্যা মারিয়া গ্যাব্রিয়েলা (…; জন্ম ২৪ ফেব্রুয়ার…" |
| আলী বিলাল | bn_sample.jsonl, "আলী বিলাল (উর্দু: علی بلال), যিনি জিলেহ শাহ নামে অধিক পরিচিত, পাকিস্তান তেহরিক-ই-ইনসাফের একজন রাজনৈতিক কর্মী…" |
| জোসেফ পিটস | bn_sample.jsonl, "জোসেফ পিটস (১৬৬২ বা ১৬৬৩–১৭৩৯) ছিলেন একজন ইংরেজ নাবিক…" |
| তেহরান | bn_sample.jsonl, "তেহরান (;) ইরান ও তেহরান প্রদেশের রাজধানী।" |
| কক্সবাজার সমুদ্র সৈকত | bn_sample.jsonl, "কক্সবাজার সমুদ্র সৈকত বাংলাদেশের কক্সবাজার জেলায় অবস্থিত একটি সৈকত।" |
| পুরুলিয়া সদর মহকুমা | bn_sample.jsonl, "পুরুলিয়া সদর মহকুমা হল ভারতের পশ্চিমবঙ্গ রাজ্যের পুরুলিয়া জেলার অন্তর্গত একটি মহকুমা।" |
| সুইডেন মুসলিম কাউন্সিল | bn_sample.jsonl, "সুইডেন মুসলিম কাউন্সিল (, SMR) একটি সংগঠন, যা সুইডেনের বিভিন্ন ইসলামী সংগঠনের প্রতিনিধিত্ব করে।" |
| স্পোর্ট ক্লাব লিউবলিয়ানা | bn_sample.jsonl, "স্পোর্ট ক্লাব লিউবলিয়ানা (), সাধারণত এসকে লুব্লজানা নামে পরিচিত, লুব্লজানার একটি স্লোভেনীয় ফুটবল ক্লাব ছিল।" |
| মৃণাল পাণ্ডে | bn_sample.jsonl, "মৃণাল পাণ্ডে (জন্ম ২৬ ফেব্রুয়ারি ১৯৪৬) একজন ভারতীয় টেলিভিশন ব্যক্তিত্ব, সাংবাদিক এবং লেখক।" |
| ফেদেরিকো গারসিয়া লোরকা | bn_sample.jsonl, "ফেদেরিকো গারসিয়া লোরকা () আধুনিক স্প্যানিশ সাহিত্যের অন্যতম কবি।" |
| উমেশচন্দ্র বিদ্যালঙ্কার বটব্যাল | bn_sample.jsonl, "উমেশচন্দ্র বিদ্যালঙ্কার বটব্যাল (১৮৫২-১৮৯৮) ছিলেন উনবিংশ শতাব্দীর একজন বাঙালি সাহিত্যিক ও ম্যাজিস্ট্রেট।" |
| মুহাম্মাদ | bn_sample.jsonl, "মুহাম্মাদ (;) ষষ্ঠ ও সপ্তম খ্রিষ্টীয় শতাব্দীর ধর্মীয়, সামাজিক ও রাজনৈতিক নেতা ছিলেন।" |

## Added (17 EN — "`Tell me about <topic>`")

| Topic | Source chunk (leading text) |
|---|---|
| Ayresome | en_sample.jsonl, "Ayresome is an area of Middlesbrough, North Yorkshire, England." |
| Elizabeth Audrey Gordon | en_sample.jsonl, "Elizabeth Audrey Gordon (born 8 September 1955) is a former New Zealand politician." |
| Ter Doest Abbey | en_sample.jsonl, "Ter Doest Abbey () was a Cistercian abbey in Belgium…" |
| Sam Gellaitry | en_sample.jsonl, "Sam Gellaitry (born 6 January 1997) is a Scottish record producer, DJ, and songwriter." |
| Huw Price | en_sample.jsonl, "Huw Price (; born 17 May 1953) is a British-born Australian philosopher…" |
| Bouli | en_sample.jsonl, "Bouli is an animated television series originally produced in France from 1989 until 1991." |
| Aksa | en_sample.jsonl, "Aksa () is a Turkish company manufacturing carbon fiber…" |
| The Action Party | en_sample.jsonl, "The Action Party (, PdA) was a liberal-socialist political party in Italy." |
| The Official Gazette | en_sample.jsonl, "The Official Gazette, which is printed by the National Printing Office (NPO), is the public journal… of the government of the Phil…" |
| Hauterive Abbey | en_sample.jsonl, "Hauterive Abbey () is a Cistercian abbey in the Swiss municipality of Hauterive…" |
| Kate Bassett | en_sample.jsonl, "Kate Bassett (born 11 February 1967) is a British journalist, writer, dramaturg…" |
| Kelsey Wang | en_sample.jsonl, "Kelsey Wang (born December 29) is a Chinese-American actress." |
| Michael Colalillo | en_sample.jsonl, "Michael Colalillo (December 2, 1925 – December 30, 2011) was a United States Army soldier…" |
| Raymond Bernard Allen | en_sample.jsonl, "Raymond Bernard Allen (August 7, 1902 – March 15, 1986) was an American educator." |
| Soo Joo Park | en_sample.jsonl, "Soo Joo Park (born Park Suju; March 26, 1986) is an American fashion model and musician." |
| George Thorngate Weston | en_sample.jsonl, "George Thorngate Weston (21 October 1876 – 19 September 1957) was a New Zealand lawyer and cricketer." |
| Happiness Continues | en_sample.jsonl, "Happiness Continues: A Jonas Brothers Concert Film … is a 2020 concert film…" |

## Rejected (do NOT add — verified against the chunk)

- **Truncated names** (leading 3 words cut a longer name): `Count Johann Wenzel`
  (full: …Wratislaw of Mitrovice), `Eduardo Gabriel` (…dos Santos Bauermann),
  `Shammas Iqbal Qammar` (…Malik), `Ernest Francis Marie` (…Guéguen).
- **Chunk is a book table of contents, not about the topic:** `প্রবীর ঘোষ`,
  `ত্রৈলোক্যনাথ মুখোপাধ্যায়`, `প্রিয়নাথ মুখোপাধ্যায়`,
  `বাংলাদেশের স্বাধীনতা যুদ্ধ` (already covered by `মুক্তিযুদ্ধ` anyway).
- **Chunk is not about the leading words:** `Niger` (index entry),
  `Derbyshire` / `England` (cricket/policy sentences), `Prague` (chunk is
  about "Prague 6" district), `Venezuela` (chunk is about Venezuela at the
  1956 Olympics), `Mr Henry Bromley` (mid-sentence mention), `Franti`
  (truncated "František"), `জাতীয় শক্তি রোডম্যাপ` (sentence about it, not
  an article), `No State` / `Crowded` / `The New Orleans` / `The Gemini Solar`
  / `The East Siberian` / `The Never Ending` / `The Way` (fragments or
  truncated titles).
- **Sentence fragments, not topics:** `এই প্রকল্পের লক্ষ্য`, `জন্মের পর থেকে`,
  `না বোলনা এটি`, `বলা বাহুল্য`, `মিল`, `শৌচ`, `ভর বি` (already in training
  as a known noisy example — left as-is, 1 of 750), plus all glued
  title+year artefacts (`রবীন্দ্রনাথ ঠাকুররাজর্ষি১৯৬১` etc.).

## Provenance caveat

Sample chunk `id` values are NOT unique in `data/sample/*.jsonl` (32
duplicate ids in the BN file, 52 in EN — the same id labels different
chunks), so provenance here is by **leading chunk text**, verifiable with
`grep` on the sample file, not by id. The 8 original sample-derived wiki
examples (§3 of the report) have the same property.

## Measured effect (audit 2026-12-01)

- Held-out 80/20 (seed 42): 0.9371 (134/143) → **0.9400 (141/150)**;
  wiki precision 0.889 → 1.000, wiki F1 0.889 → 0.933.
- Genuinely-new-phrasings sets: **no change** (48-set 36/48, 14-set 10/14
  for the 80/20 model) — the new topics add topic tokens, not new
  phrasing patterns, so the plural/verb/quoted-phrase failures (§10)
  are untouched. The gain is real but small; do not over-claim it.
