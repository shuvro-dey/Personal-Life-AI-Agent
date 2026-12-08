"""People trackers for all classes of people. Category 22, features 601-629.

One generic life-log engine (people_logs, typed rows per group) plus
dedicated tables where the group genuinely differs: farmer crop calendar
and user-recorded market prices, elderly check-ins, accessibility
settings, and pregnancy (week computed from the user's last-period
date). NEVER invents data: every price, wage, rate, date and shelter
is user-entered and labelled as such; health text is general
information, not medical advice.
"""
import json
import os
from datetime import date, datetime, timedelta

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_float, clean_date, clean_enum,
    page_params, own_row, audit_action, row_dicts,
)

META = {
    "slug": "people",
    "title_bn": "সবার জন্য",
    "title_en": "For Everyone",
    "group_bn": "সকল শ্রেণির মানুষ",
    "group_en": "All People",
    "icon": "👥",
    # 609 + 627 live in mod_travel, 628 in mod_disaster (their endpoints) —
    # listed once only, by the implementing module, so the manifest totals 630.
    "features": sorted(set(range(601, 630)) - {609, 627, 628}),
}

# kind -> feature id
KINDS = {
    "farmer_crop": 601, "farmer_price": 602, "labourer": 603,
    "driver": 604, "homemaker": 605, "elderly": 606,
    "accessibility": 607, "expat": 608, "fisherman": 609,
    "garment": 610, "shopkeeper": 611, "voice_only": 612,
    "jobseeker": 613, "married": 614, "pregnancy": 615,
    "baby": 616, "prayer": 617, "offline": 618,
    "domestic": 619, "vendor": 620, "single_mother": 621,
    "retired": 622, "livestock": 623, "construction": 624,
    "caregiver": 625, "disabled_child_parent": 626,
    "newcomer": 627, "hawker": 628, "weaver": 629,
}

LOG_STATUSES = ["open", "done", "paid", "unpaid", "pending", "applied",
                "interview", "rejected", "hired", "received", "planned"]

TABLES = [
    """CREATE TABLE IF NOT EXISTS people_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL,
        title TEXT NOT NULL,
        amount REAL,
        log_date TEXT,
        status TEXT NOT NULL DEFAULT 'open',
        notes TEXT NOT NULL DEFAULT '',
        detail1 TEXT NOT NULL DEFAULT '',
        detail2 TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS people_crops (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        crop TEXT NOT NULL,
        field TEXT NOT NULL DEFAULT '',
        sowing_date TEXT,
        harvest_date TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS people_prices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        item TEXT NOT NULL,
        market TEXT NOT NULL DEFAULT '',
        price REAL NOT NULL,
        unit TEXT NOT NULL DEFAULT '',
        price_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS people_checkins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        check_date TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'ok',
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS people_settings (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        large_text INTEGER NOT NULL DEFAULT 0,
        high_contrast INTEGER NOT NULL DEFAULT 0,
        voice_first INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS people_pregnancy (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        lmp_date TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS people_work_board (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        work_type TEXT NOT NULL DEFAULT '',
        area TEXT NOT NULL DEFAULT '',
        wage TEXT NOT NULL DEFAULT '',
        contact TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

ROUTES = [
    ("GET", "/api/v2/people/summary", "summary"),
    ("GET", "/api/v2/people/logs", "list_logs"),
    ("POST", "/api/v2/people/logs", "create_log"),
    ("GET", "/api/v2/people/logs/{id}", "get_log"),
    ("PUT", "/api/v2/people/logs/{id}", "update_log"),
    ("DELETE", "/api/v2/people/logs/{id}", "delete_log"),
    ("GET", "/api/v2/people/crops", "list_crops"),
    ("POST", "/api/v2/people/crops", "create_crop"),
    ("DELETE", "/api/v2/people/crops/{id}", "delete_crop"),
    ("GET", "/api/v2/people/prices", "list_prices"),
    ("POST", "/api/v2/people/prices", "create_price"),
    ("DELETE", "/api/v2/people/prices/{id}", "delete_price"),
    ("GET", "/api/v2/people/checkins", "list_checkins"),
    ("POST", "/api/v2/people/checkins", "create_checkin"),
    ("GET", "/api/v2/people/checkins/status", "checkin_status"),
    ("DELETE", "/api/v2/people/checkins/{id}", "delete_checkin"),
    ("GET", "/api/v2/people/settings", "get_settings"),
    ("PUT", "/api/v2/people/settings", "update_settings"),
    ("GET", "/api/v2/people/pregnancy", "get_pregnancy"),
    ("POST", "/api/v2/people/pregnancy", "save_pregnancy"),
    ("DELETE", "/api/v2/people/pregnancy", "delete_pregnancy"),
    ("GET", "/api/v2/people/pregnancy/info", "pregnancy_info"),
    ("GET", "/api/v2/people/places", "list_places"),
    ("GET", "/api/v2/people/crop-advice", "crop_advice"),
    ("GET", "/api/v2/people/work-board", "list_work_board"),
    ("POST", "/api/v2/people/work-board", "create_work_board"),
    ("DELETE", "/api/v2/people/work-board/{id}", "delete_work_board"),
    ("GET", "/api/v2/people/skill-paths", "list_skill_paths"),
    ("GET", "/api/v2/people/skill-paths/{id}", "get_skill_path"),
    ("GET", "/api/v2/people/benefits", "list_benefits"),
    ("GET", "/api/v2/people/disability-help", "disability_help"),
]

# --- general week-by-week pregnancy information (public health
# knowledge, general information only — never medical advice) ---
PREGNANCY_BANDS = [
    (1, 4, "bn", "প্রথম সপ্তাহগুলো: বিশ্রাম নিন, ফলিক অ্যাসিড ও আয়রন সমৃদ্ধ খাবার খান, ডাক্তারের কাছে প্রথম চেকআপের তারিখ ঠিক করুন।"),
    (1, 4, "en", "Early weeks: rest well, eat iron-rich food, and book your first antenatal check-up."),
    (5, 8, "bn", "বমি ভাব হতে পারে — অল্প অল্প করে খান, প্রচুর পানি পান করুন। ডাক্তারের পরামর্শ ছাড়া ওষুধ খাবেন না।"),
    (5, 8, "en", "Nausea is common — eat small frequent meals and drink plenty of water. Do not take medicine without a doctor's advice."),
    (9, 13, "bn", "প্রথম তিন মাসের শেষ: নিয়মিত চেকআপ, টিকা ও রক্ত পরীক্ষার তারিখ ডাক্তারের কাছ থেকে জেনে রাখুন।"),
    (9, 13, "en", "End of the first trimester: keep regular check-ups and note blood-test and vaccination dates from your doctor."),
    (14, 17, "bn", "দ্বিতীয় তিন মাস শুরু: হালকা হাঁটা ও ব্যায়াম করুন, পুষ্টিকর খাবার খান, পর্যাপ্ত ঘুমান।"),
    (14, 17, "en", "Second trimester begins: walk gently, eat nutritious food and get enough sleep."),
    (18, 22, "bn", "শিশুর নড়াচড়া টের পেতে পারেন। আল্ট্রাসাউন্ডের তারিখ মনে রাখুন, ভারী কাজ এড়িয়ে চলুন।"),
    (18, 22, "en", "You may feel the baby move. Keep your ultrasound date, and avoid heavy work."),
    (23, 27, "bn", "পিঠে ব্যথা বা পা ফুলতে পারে — পা উঁচু করে বিশ্রাম নিন, লবণ কম খান। অস্বাভাবিক কিছু হলে ডাক্তারকে জানান।"),
    (23, 27, "en", "Back pain or swollen feet can appear — rest with feet raised. Tell your doctor about anything unusual."),
    (28, 31, "bn", "তৃতীয় তিন মাস: হাসপাতালের ব্যাগ গোছাতে শুরু করুন, প্রসবের পরিকল্পনা পরিবারের সঙ্গে আলোচনা করুন।"),
    (28, 31, "en", "Third trimester: start packing your hospital bag and discuss the birth plan with your family."),
    (32, 36, "bn", "প্রসবের তারিখ কাছে: হাসপাতালে যাওয়ার ব্যবস্থা, জরুরি নম্বর ও পরিবারের যোগাযোগ ঠিক রাখুন।"),
    (32, 36, "en", "Birth is near: keep transport, emergency numbers and family contacts ready."),
    (37, 42, "bn", "যেকোনো সময় প্রসব হতে পারে — হাসপাতালের ব্যাগ, কাগজপত্র ও জরুরি নম্বর হাতের কাছে রাখুন।"),
    (37, 42, "en", "Birth can happen any time — keep your hospital bag, papers and emergency numbers at hand."),
]

PLACES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "..", "data", "places.json")

# --- 601: crop symptom guide (fix round 2) ---
# SMALL hand-written set of common symptoms -> possible causes, from
# widely-known general agricultural knowledge only. General cultural
# advice only: NO chemical/pesticide names, NO doses, NO invented
# treatments. Every result carries the consult-officer note. Photo or
# voice disease identification is NOT possible here.
CROP_ADVICE_NOTE_BN = ("এটি রোগ নির্ণয় নয় — শুধু সাধারণ ধারণা। সঠিক পরামর্শের জন্য "
                       "আপনার উপজেলা কৃষি অফিসের কৃষি কর্মকর্তার সঙ্গে যোগাযোগ করুন।")
CROP_ADVICE_NOTE_EN = ("This is not a diagnosis — only general guidance. For correct "
                       "advice, consult your local agriculture officer "
                       "(upazila agriculture office).")
CROP_ADVICE = [
    {"id": "yellow_leaves",
     "keywords_en": ["yellow", "yellowing"],
     "keywords_bn": ["হলুদ"],
     "symptom_bn": "পাতা হলুদ হয়ে যাওয়া, গাছ ছোট থাকা",
     "symptom_en": "Yellowing leaves, stunted growth",
     "cause_bn": "সম্ভাব্য কারণ: পুষ্টির অভাব বা বেশি পানি দেওয়া।",
     "cause_en": "Possible cause: nutrient deficiency or overwatering.",
     "advice_bn": "খারাপ হলুদ পাতা ছিঁড়ে ফেলুন, গাছের গোড়ায় পানি জমতে দেবেন না, পচা গোবর/কম্পোস্ট দিন, পরের মৌসুমে ফসল বদলে লাগান।",
     "advice_en": "Remove badly yellowed leaves, do not let water stand at the base, add well-rotted compost, and rotate crops next season."},
    {"id": "wilting_wet_soil",
     "keywords_en": ["wilt", "wilting"],
     "keywords_bn": ["নেতিয়ে", "ঢলে"],
     "symptom_bn": "মাটি ভেজা থাকলেও গাছ নেতিয়ে পড়া",
     "symptom_en": "Wilting even though the soil is wet",
     "cause_bn": "সম্ভাব্য কারণ: শিকড় পচা (বেশি পানি ও পানি না সরায়)।",
     "cause_en": "Possible cause: root rot from too much water and poor drainage.",
     "advice_bn": "পানি দেওয়া বন্ধ রাখুন যতক্ষণ মাটি না শুকায়, নালা করে পানি সরানোর ব্যবস্থা করুন, পচে যাওয়া গাছ তুলে ফেলুন।",
     "advice_en": "Stop watering until the soil dries, improve drainage so water runs off, and remove rotted plants."},
    {"id": "leaf_spots",
     "keywords_en": ["spot", "spots"],
     "keywords_bn": ["দাগ"],
     "symptom_bn": "পাতায় গাঢ় দাগ পড়া",
     "symptom_en": "Dark spots on leaves",
     "cause_bn": "সম্ভাব্য কারণ: পাতার দাগ রোগ (ছত্রাক/ব্যাকটেরিয়া)।",
     "cause_en": "Possible cause: leaf spot disease (fungal or bacterial).",
     "advice_bn": "দাগযুক্ত পাতা ছিঁড়ে দূরে ফেলুন, পাতা ভিজিয়ে পানি দেবেন না, গাছের মাঝে ফাঁক রাখুন যাতে বাতাস চলে।",
     "advice_en": "Remove spotted leaves and dispose of them away from the field, avoid wetting the leaves when watering, and space plants so air can move."},
    {"id": "chewed_leaves",
     "keywords_en": ["hole", "holes", "chewed", "eaten"],
     "keywords_bn": ["ছিদ্র", "খাওয়া", "কাটা"],
     "symptom_bn": "পাতায় ছিদ্র বা কাটা দাগ, পাতা খাওয়া",
     "symptom_en": "Holes or chewed marks in leaves",
     "cause_bn": "সম্ভাব্য কারণ: পোকা পাতা খাচ্ছে।",
     "cause_en": "Possible cause: insects feeding on the leaves.",
     "advice_bn": "সকালে পোকা হাতে তুলে ফেলুন, বেশি ক্ষতিগ্রস্ত পাতা ছিঁড়ে ফেলুন, নিয়মিত গাছ দেখুন।",
     "advice_en": "Hand-pick insects in the morning, remove badly damaged leaves, and check the plants regularly."},
    {"id": "white_powder",
     "keywords_en": ["white powder", "powdery", "powder"],
     "keywords_bn": ["সাদা গুঁড়া", "সাদা পাউডার"],
     "symptom_bn": "পাতায় সাদা গুঁড়ার মতো আস্তরণ",
     "symptom_en": "White powdery coating on leaves",
     "cause_bn": "সম্ভাব্য কারণ: পাউডারি মিলডিউ (ছত্রাক)।",
     "cause_en": "Possible cause: powdery mildew (fungal).",
     "advice_bn": "আক্রান্ত পাতা ছিঁড়ে ফেলুন, গাছের মাঝে বাতাস চলার জায়গা রাখুন, পাতায় পানি ছিটাবেন না।",
     "advice_en": "Remove affected leaves, keep space between plants for air flow, and do not splash water on the leaves."},
    {"id": "curling_leaves",
     "keywords_en": ["curl", "curling", "curled"],
     "keywords_bn": ["কুঁকড়ে", "মোড়ানো"],
     "symptom_bn": "পাতা কুঁকড়ে যাওয়া",
     "symptom_en": "Curling leaves",
     "cause_bn": "সম্ভাব্য কারণ: পোকা বা পানির অভাব/অসমতা।",
     "cause_en": "Possible cause: pests or uneven watering.",
     "advice_bn": "পাতার নিচের দিক দেখুন পোকা আছে কি না, নিয়মিত সমানভাবে পানি দিন, বেশি কুঁকড়ানো পাতা ছিঁড়ে ফেলুন।",
     "advice_en": "Check the underside of leaves for pests, water evenly and regularly, and remove badly curled leaves."},
]


def _crop_entry_public(e):
    return {"id": e["id"], "symptom_bn": e["symptom_bn"],
            "symptom_en": e["symptom_en"], "cause_bn": e["cause_bn"],
            "cause_en": e["cause_en"], "advice_bn": e["advice_bn"],
            "advice_en": e["advice_en"]}


# --- 613: skill -> work learning paths (fix round 2) ---
# Hand-written, generic, honest learning guides. NO live job listings,
# NO invented employers, NO salaries. Each path: ordered steps.
SKILL_PATHS = [
    {"id": "excel_data_entry",
     "title_bn": "এক্সেল শিখুন → ডেটা এন্ট্রির কাজ",
     "title_en": "Learn Excel → data-entry work",
     "goal_bn": "দোকান, অফিস বা স্কুলের হিসাব-খাতা কম্পিউটারে লেখার কাজ",
     "goal_en": "Recording accounts for shops, offices or schools on a computer",
     "steps": [
        {"bn": "কম্পিউটারের বেসিক শিখুন: মাউস, কিবোর্ড, ফাইল খোলা ও সংরক্ষণ করা।",
         "en": "Learn computer basics: mouse, keyboard, opening and saving files."},
        {"bn": "স্প্রেডশিট শিখুন: সারি-কলাম, যোগ-বিয়োগের সূত্র (SUM, AVERAGE)।",
         "en": "Learn spreadsheets: rows and columns, simple formulas (SUM, AVERAGE)."},
        {"bn": "প্রতিদিন ৩০ মিনিট টাইপিং অভ্যাস করুন — বাংলা ও ইংরেজি।",
         "en": "Practise typing 30 minutes a day — Bangla and English."},
        {"bn": "নমুনা কাজ বানান: একটি দোকানের এক মাসের বিক্রির হিসাবের শিট।",
         "en": "Build a sample: one month's sales sheet for a shop."},
        {"bn": "আশেপাশের দোকান, অফিস বা স্কুলে গিয়ে সাধারণভাবে জিজ্ঞেস করুন ডেটা লেখার কাজ আছে কি না।",
         "en": "Ask nearby shops, offices or schools in general terms whether they need data-entry help."},
     ]},
    {"id": "sewing_tailoring",
     "title_bn": "সেলাই শিখুন → দর্জির কাজ",
     "title_en": "Learn sewing → tailoring work",
     "goal_bn": "জামা-কাপড় সেলাই ও মেরামতের কাজ",
     "goal_en": "Stitching and repairing clothes",
     "steps": [
        {"bn": "হাতের সেলাই শিখুন: সোজা সেলাই, বোতাম লাগানো, হেম করা।",
         "en": "Learn hand stitching: straight stitch, sewing buttons, hemming."},
        {"bn": "সেলাই মেশিন চালানো শিখুন — ধীরে ধীরে, পুরনো কাপড়ে অভ্যাস করুন।",
         "en": "Learn to run a sewing machine — slowly, practising on old cloth."},
        {"bn": "সহজ জিনিস বানান: বালিশের কভার, সালোয়ার, সাধারণ কামিজ।",
         "en": "Make simple items: pillow covers, salwar, a plain kameez."},
        {"bn": "পরিবার ও প্রতিবেশীর ছোট কাজ নিন — হেম করা, বোতাম, ছোট মেরামত।",
         "en": "Take small jobs from family and neighbours — hems, buttons, small repairs."},
        {"bn": "ভালো কাজের নমুনা জমিয়ে রাখুন, যাতে নতুন ক্রেতাকে দেখাতে পারেন।",
         "en": "Keep samples of your good work to show new customers."},
     ]},
    {"id": "english_computer_office",
     "title_bn": "সাধারণ ইংরেজি + কম্পিউটার শিখুন → অফিস সহকারী",
     "title_en": "Basic English + computer → office assistant",
     "goal_bn": "অফিসের সাধারণ কাজ: চিঠি লেখা, ফাইল সাজানো, ফোন ধরা",
     "goal_en": "General office work: writing letters, filing, answering phones",
     "steps": [
        {"bn": "কম্পিউটার টাইপিং শিখুন — ইংরেজি অক্ষর ও সংখ্যা দ্রুত লেখা।",
         "en": "Learn computer typing — English letters and numbers, quickly."},
        {"bn": "ওয়ার্ড প্রসেসরে চিঠি লেখা শিখুন: ঠিকানা, তারিখ, বিষয়, স্বাক্ষর।",
         "en": "Learn to write a letter in a word processor: address, date, subject, signature."},
        {"bn": "সাধারণ ইংরেজি কথোপকথন অভ্যাস করুন: শুভেচ্ছা, পরিচয়, ফোনে কথা বলা।",
         "en": "Practise everyday English conversation: greetings, introductions, talking on the phone."},
        {"bn": "নমুনা বানান: একটি আবেদনপত্র ও একটি সাধারণ হিসাবের শিট।",
         "en": "Build samples: one application letter and one simple accounts sheet."},
        {"bn": "স্থানীয় অফিস, স্কুল বা এনজিওতে সাধারণভাবে জিজ্ঞেস করুন সহকারীর কাজ আছে কি না।",
         "en": "Ask local offices, schools or NGOs in general terms whether they need an assistant."},
     ]},
    {"id": "mobile_servicing",
     "title_bn": "মোবাইল সার্ভিসিং শিখুন → মেরামতের কাজ",
     "title_en": "Learn mobile servicing → repair work",
     "goal_bn": "মোবাইলের সাধারণ সমস্যা ঠিক করা: সফটওয়্যার, ব্যাটারি, স্ক্রিন",
     "goal_en": "Fixing common phone problems: software, battery, screen",
     "steps": [
        {"bn": "মোবাইলের অংশগুলোর নাম ও কাজ শিখুন: ব্যাটারি, স্ক্রিন, চার্জিং পোর্ট।",
         "en": "Learn phone parts and what they do: battery, screen, charging port."},
        {"bn": "পুরনো/নষ্ট ফোন খুলে-লাগিয়ে অভ্যাস করুন — অন্যের ভালো ফোনে নয়।",
         "en": "Practise opening and reassembling old or broken phones — never someone else's good phone."},
        {"bn": "সফটওয়্যার শিখুন: ফোন রিসেট করা, অ্যাপ ইনস্টল করা, ডেটা ব্যাকআপ।",
         "en": "Learn the software side: resetting a phone, installing apps, backing up data."},
        {"bn": "এলাকার মোবাইল দোকানে শিক্ষানবিশ হিসেবে কাজ শিখুন।",
         "en": "Learn as an apprentice at a local mobile shop."},
        {"bn": "ছোট কাজ দিয়ে শুরু করুন — স্ক্রিন প্রটেক্টর লাগানো, সফটওয়্যার ঠিক করা।",
         "en": "Start with small jobs — fitting screen protectors, fixing software problems."},
     ]},
    {"id": "cooking_catering",
     "title_bn": "রান্না শিখুন → ঘরোয়া ক্যাটারিং / খাবারের দোকান",
     "title_en": "Learn cooking → home catering / food stall",
     "goal_bn": "অনুষ্ঠান ও প্রতিবেশীদের জন্য খাবার রান্না করে আয়",
     "goal_en": "Earning by cooking for events and neighbours",
     "steps": [
        {"bn": "৫টি জনপ্রিয় খাবার ভালো করে রান্না শিখুন — ভাত, ডাল, মাংস, সবজি, পিঠা।",
         "en": "Master 5 popular dishes well — rice, dal, meat, vegetables, pitha."},
        {"bn": "পরিষ্কার-পরিচ্ছন্নতা শিখুন: হাত ধোয়া, খাবার ঢেকে রাখা, পানি ফুটিয়ে ব্যবহার।",
         "en": "Learn hygiene: washing hands, covering food, using boiled water."},
        {"bn": "পরিবারের অনুষ্ঠানে রান্না করে অভ্যাস করুন ও মতামত নিন।",
         "en": "Cook for family events, practise, and ask for honest feedback."},
        {"bn": "খরচের হিসাব শিখুন: একজনের খাবারে কত খরচ, কত দাম নিলে লাভ থাকে।",
         "en": "Learn costing: what one plate costs, and what price leaves a profit."},
        {"bn": "ছোট অর্ডার দিয়ে শুরু করুন — প্রতিবেশীর অনুষ্ঠান, মসজিদ/মন্দিরের অনুষ্ঠান।",
         "en": "Start with small orders — a neighbour's event, a mosque or temple gathering."},
     ]},
]
SKILL_PATH_NOTE_BN = ("এটি একটি শেখার গাইড — চাকরির বিজ্ঞাপন নয়। এখানে কোনো নিয়োগকর্তা, "
                      "বেতন বা চাকরির নিশ্চয়তা দেওয়া হয়নি।")
SKILL_PATH_NOTE_EN = ("This is a learning guide, not a job listing. No employer, "
                      "salary or job is promised here.")

# --- 621: support & benefits finder (fix round 2) ---
# ONLY well-known public programs, in general terms. NO invented
# addresses, NO invented phone numbers, NO payment amounts (amounts
# change — the user is told to confirm at the office).
BENEFITS_OFFICE_BN = "যোগ্যতা যাচাই ও আবেদন: আপনার ইউনিয়ন পরিষদ / উপজেলা সমাজসেবা কার্যালয়"
BENEFITS_OFFICE_EN = ("Verify eligibility and apply at your union parishad / "
                      "upazila social services office")
BENEFITS = [
    {"id": "widow_allowance", "groups": ["widow", "single_mother"],
     "name_bn": "বিধবা ভাতা", "name_en": "Widow Allowance",
     "for_bn": "স্বামী মারা গেছেন এমন নারীদের জন্য সরকারি সহায়তা।",
     "for_en": "Government support for women whose husband has died."},
    {"id": "old_age_allowance", "groups": ["elderly"],
     "name_bn": "বয়স্ক ভাতা", "name_en": "Old-Age Allowance",
     "for_bn": "বয়স্ক ও আর্থিকভাবে অসহায় নাগরিকদের জন্য সরকারি সহায়তা।",
     "for_en": "Government support for elderly citizens in financial need."},
    {"id": "maternity_allowance", "groups": ["mother", "single_mother"],
     "name_bn": "মাতৃত্বকালীন ভাতা", "name_en": "Maternity Allowance",
     "for_bn": "গরিব পরিবারের গর্ভবতী মায়েদের জন্য সরকারি সহায়তা।",
     "for_en": "Government support for pregnant mothers from poor families."},
    {"id": "vgd", "groups": ["woman", "single_mother"],
     "name_bn": "ভিজিডি (ভালনারেবল গ্রুপ ডেভেলপমেন্ট)",
     "name_en": "VGD (Vulnerable Group Development)",
     "for_bn": "অসহায় নারীদের খাদ্য সহায়তা ও দক্ষতা উন্নয়নের সরকারি কর্মসূচি।",
     "for_en": "Government food support and skills programme for vulnerable women."},
    {"id": "vgf", "groups": ["woman", "single_mother", "elderly"],
     "name_bn": "ভিজিএফ (ভালনারেবল গ্রুপ ফিডিং)",
     "name_en": "VGF (Vulnerable Group Feeding)",
     "for_bn": "দুর্যোগ বা অভাবের সময় অসহায় পরিবারকে খাদ্য সহায়তার সরকারি কর্মসূচি।",
     "for_en": "Government food support for vulnerable families in disaster or hardship."},
]
BENEFITS_NOTE_BN = ("ভাতার পরিমাণ ও শর্ত সময়ে সময়ে বদলায় — এখানে কোনো টাকার অঙ্ক দেওয়া "
                    "হয়নি। সঠিক তথ্য অফিস থেকে জেনে নিন।")
BENEFITS_NOTE_EN = ("Allowance amounts and conditions change over time — no amount is "
                    "given here. Confirm the correct details at the office.")

# --- 626: parents of a disabled child (fix round 2) ---
# General guidance + official channels ONLY. NO invented therapy-centre
# or special-school listings. Only one well-known institution is named
# (CRP), with NO address and NO phone number.
DISABILITY_STEPS = [
    {"bn": "মূল্যায়ন করান: শিশুকে উপজেলা স্বাস্থ্য কমপ্লেক্স বা জেলা হাসপাতালে নিয়ে ডাক্তারের মূল্যায়ন করান।",
     "en": "Get an assessment: take your child to the upazila health complex or district hospital for a doctor's assessment."},
    {"bn": "সমাজসেবা অফিসে জিজ্ঞেস করুন: জেলা/উপজেলা সমাজসেবা কার্যালয়ে প্রতিবন্ধী ভাতা ও সহায়তা সম্পর্কে জানুন।",
     "en": "Ask the social services office: ask the district/upazila social services office about disability allowance and support."},
    {"bn": "স্কুলের বিষয়ে জানুন: কাছের সরকারি প্রাথমিক বিদ্যালয় ও জেলা শিক্ষা অফিসে অন্তর্ভুক্তিমূলক শিক্ষার সুযোগ জিজ্ঞেস করুন।",
     "en": "Ask about schooling: ask the nearest government primary school and the district education office about inclusive education options."},
    {"bn": "বাড়িতে অনুশীলন: ডাক্তার বা থেরাপিস্ট যেসব ব্যায়াম দেখিয়ে দেন, সেগুলো নিয়মিত করান এবং অগ্রগতির নোট রাখুন।",
     "en": "Practise at home: do the exercises your doctor or therapist shows you regularly, and keep a simple progress note."},
]
DISABILITY_INSTITUTION_BN = ("সিআরপি — সেন্টার ফর দ্য রিহ্যাবিলিটেশন অব দ্য প্যারালাইজড "
                             "(পক্ষাঘাতগ্রস্তদের পুনর্বাসন কেন্দ্র)। ঠিকানা বা ফোন নম্বর এখানে "
                             "দেওয়া হয়নি — সরকারি চ্যানেলের মাধ্যমে যোগাযোগ করুন।")
DISABILITY_INSTITUTION_EN = ("CRP — Centre for the Rehabilitation of the Paralysed. "
                             "No address or phone number is listed here — "
                             "contact through official channels.")
DISABILITY_NOTE_BN = "এটি সাধারণ নির্দেশনা, চিকিৎসা পরামর্শ নয় — ডাক্তারকে জিজ্ঞেস করুন।"
DISABILITY_NOTE_EN = "General guidance only, not medical advice — ask your doctor."


def _today():
    return date.today().isoformat()


def _bool(v, name):
    if isinstance(v, bool):
        return 1 if v else 0
    if v in (0, 1, "0", "1"):
        return int(v)
    raise ValueError("%s must be true or false" % name)


def _log_row(body, partial=False):
    """Validate a generic log payload. Returns dict of clean fields."""
    out = {}
    if not partial or body.get("kind") is not None:
        out["kind"] = clean_enum(body.get("kind"), list(KINDS),
                                 name="kind")
    if not partial or body.get("title") is not None:
        out["title"] = clean_str(body.get("title"), 200,
                                 required=not partial, name="title")
    if body.get("amount") is not None and body.get("amount") != "":
        out["amount"] = clean_float(body.get("amount"), "amount",
                                    minimum=0, maximum=100000000)
    elif not partial:
        out["amount"] = None
    if body.get("log_date") not in (None, ""):
        out["log_date"] = clean_date(body.get("log_date"), "log_date")
    elif not partial:
        out["log_date"] = _today()
    if body.get("status") not in (None, ""):
        out["status"] = clean_enum(body.get("status"), LOG_STATUSES,
                                   name="status")
    elif not partial:
        out["status"] = "open"
    if body.get("notes") is not None:
        out["notes"] = clean_str(body.get("notes"), 2000, name="notes")
    if body.get("detail1") is not None:
        out["detail1"] = clean_str(body.get("detail1"), 200, name="detail1")
    if body.get("detail2") is not None:
        out["detail2"] = clean_str(body.get("detail2"), 200, name="detail2")
    return out


def _insert_log(conn, user_id, fields):
    cur = conn.execute(
        "INSERT INTO people_logs (user_id, kind, title, amount, log_date,"
        " status, notes, detail1, detail2) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (user_id, fields.get("kind"), fields.get("title"),
         fields.get("amount"), fields.get("log_date", _today()),
         fields.get("status", "open"), fields.get("notes", ""),
         fields.get("detail1", ""), fields.get("detail2", "")))
    conn.commit()
    row = conn.execute("SELECT * FROM people_logs WHERE id=?",
                       (cur.lastrowid,)).fetchone()
    return dict(row)


# ---------------- summary ----------------

def summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        counts = {}
        for r in conn.execute(
                "SELECT kind, COUNT(*) c FROM people_logs WHERE user_id=?"
                " GROUP BY kind", (user["id"],)):
            counts[r["kind"]] = r["c"]
        exp = conn.execute(
            "SELECT COALESCE(SUM(amount),0) t FROM expenses WHERE user_id=?"
            " AND created_at >= date('now','-30 days')",
            (user["id"],)).fetchone()
        last = conn.execute(
            "SELECT * FROM people_checkins WHERE user_id=? ORDER BY"
            " check_date DESC, id DESC LIMIT 1", (user["id"],)).fetchone()
        crops = conn.execute(
            "SELECT COUNT(*) c FROM people_crops WHERE user_id=?",
            (user["id"],)).fetchone()["c"]
        return ok({"counts": counts, "expenses_30d": exp["t"],
                   "crops": crops,
                   "last_checkin": dict(last) if last else None,
                   "today": _today(),
                   "kinds": KINDS})
    finally:
        conn.close()


# ---------------- generic logs ----------------

def list_logs(h, user, body, query, params):
    kind = query.get("kind", [""])[0]
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM people_logs WHERE user_id=?"
        args = [user["id"]]
        if kind:
            if kind not in KINDS:
                raise ValueError("kind is not allowed")
            sql += " AND kind=?"
            args.append(kind)
        sql += " ORDER BY COALESCE(log_date, created_at) DESC, id DESC LIMIT ? OFFSET ?"
        args += [limit, offset]
        rows = conn.execute(sql, args).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_log(h, user, body, query, params):
    fields = _log_row(body)
    conn = db.get_conn()
    try:
        row = _insert_log(conn, user["id"], fields)
        audit_action(conn, user["id"], "people_log_create",
                     "%s: %s" % (fields["kind"], fields["title"]))
        conn.commit()
        return ok({"item": row}, status=201)
    finally:
        conn.close()


def get_log(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        return ok({"item": own_row(conn, "people_logs", rid, user["id"])})
    finally:
        conn.close()


def update_log(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    fields = _log_row(body, partial=True)
    if not fields:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "people_logs", rid, user["id"])
        sets = ", ".join("%s=?" % k for k in fields)
        conn.execute("UPDATE people_logs SET %s WHERE id=? AND user_id=?"
                     % sets, list(fields.values()) + [rid, user["id"]])
        conn.commit()
        row = conn.execute("SELECT * FROM people_logs WHERE id=?",
                           (rid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_log(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "people_logs", rid, user["id"])
        conn.execute("DELETE FROM people_logs WHERE id=? AND user_id=?",
                     (rid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- farmer crops (601) ----------------

def list_crops(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM people_crops WHERE user_id=? ORDER BY"
            " COALESCE(sowing_date, created_at) DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_crop(h, user, body, query, params):
    crop = clean_str(body.get("crop"), 100, required=True, name="crop")
    field = clean_str(body.get("field"), 100, name="field")
    sowing = clean_date(body.get("sowing_date"), "sowing_date")
    harvest = clean_date(body.get("harvest_date"), "harvest_date")
    notes = clean_str(body.get("notes"), 2000, name="notes")
    if sowing and harvest and harvest < sowing:
        raise ValueError("harvest_date must be after sowing_date")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO people_crops (user_id, crop, field, sowing_date,"
            " harvest_date, notes) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], crop, field, sowing, harvest, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM people_crops WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def delete_crop(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "people_crops", rid, user["id"])
        conn.execute("DELETE FROM people_crops WHERE id=? AND user_id=?",
                     (rid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- market prices, user-recorded (602) ----------------

def list_prices(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM people_prices WHERE user_id=? ORDER BY"
            " COALESCE(price_date, created_at) DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_price(h, user, body, query, params):
    item = clean_str(body.get("item"), 100, required=True, name="item")
    market = clean_str(body.get("market"), 100, name="market")
    price = clean_float(body.get("price"), "price", minimum=0,
                        maximum=100000000)
    unit = clean_str(body.get("unit"), 50, name="unit")
    pdate = clean_date(body.get("price_date"), "price_date") or _today()
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO people_prices (user_id, item, market, price, unit,"
            " price_date) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], item, market, price, unit, pdate))
        conn.commit()
        row = conn.execute("SELECT * FROM people_prices WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def delete_price(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "people_prices", rid, user["id"])
        conn.execute("DELETE FROM people_prices WHERE id=? AND user_id=?",
                     (rid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- elderly check-ins (606) ----------------

def list_checkins(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM people_checkins WHERE user_id=? ORDER BY"
            " check_date DESC, id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_checkin(h, user, body, query, params):
    cdate = clean_date(body.get("check_date"), "check_date") or _today()
    status = clean_enum(body.get("status"), ["ok", "no_answer"],
                        name="status", default="ok")
    note = clean_str(body.get("note"), 500, name="note")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO people_checkins (user_id, check_date, status, note)"
            " VALUES (?, ?, ?, ?)", (user["id"], cdate, status, note))
        conn.commit()
        row = conn.execute("SELECT * FROM people_checkins WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def checkin_status(h, user, body, query, params):
    conn = db.get_conn()
    try:
        last = conn.execute(
            "SELECT * FROM people_checkins WHERE user_id=? ORDER BY"
            " check_date DESC, id DESC LIMIT 1", (user["id"],)).fetchone()
        today = _today()
        missed = True
        if last and last["check_date"] == today and last["status"] == "ok":
            missed = False
        return ok({"today": today,
                   "last_checkin": dict(last) if last else None,
                   "checked_in_today": not missed,
                   "missed_alert": missed})
    finally:
        conn.close()


def delete_checkin(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "people_checkins", rid, user["id"])
        conn.execute("DELETE FROM people_checkins WHERE id=? AND user_id=?",
                     (rid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- accessibility settings (607 + 612) ----------------

def get_settings(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT * FROM people_settings WHERE user_id=?",
                           (user["id"],)).fetchone()
        if row is None:
            return ok({"item": {"user_id": user["id"], "large_text": 0,
                                "high_contrast": 0, "voice_first": 0}})
        return ok({"item": dict(row)})
    finally:
        conn.close()


def update_settings(h, user, body, query, params):
    fields = {}
    for key in ("large_text", "high_contrast", "voice_first"):
        if body.get(key) is not None:
            fields[key] = _bool(body.get(key), key)
    if not fields:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO people_settings (user_id, large_text, high_contrast,"
            " voice_first) VALUES (?, 0, 0, 0) ON CONFLICT(user_id) DO NOTHING",
            (user["id"],))
        sets = ", ".join("%s=?" % k for k in fields)
        conn.execute("UPDATE people_settings SET %s, updated_at=datetime('now')"
                     " WHERE user_id=?" % sets,
                     list(fields.values()) + [user["id"]])
        conn.commit()
        row = conn.execute("SELECT * FROM people_settings WHERE user_id=?",
                           (user["id"],)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


# ---------------- pregnancy (615) ----------------

def _pregnancy_calc(lmp):
    lmp_d = datetime.strptime(lmp, "%Y-%m-%d").date()
    today = date.today()
    if lmp_d > today:
        raise ValueError("lmp_date cannot be in the future")
    days = (today - lmp_d).days
    week = days // 7 + 1
    edd = lmp_d + timedelta(days=280)
    return week, edd.isoformat()


def _week_info(week, lang):
    for lo, hi, lg, text in PREGNANCY_BANDS:
        if lo <= week <= hi and lg == lang:
            return text
    for lo, hi, lg, text in PREGNANCY_BANDS:
        if lo <= week <= hi and lg == "en":
            return text
    return ""


def get_pregnancy(h, user, body, query, params):
    lang = "bn" if (user.get("lang") == "bn") else "en"
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT * FROM people_pregnancy WHERE user_id=?",
                           (user["id"],)).fetchone()
        if row is None:
            return ok({"item": None})
        d = dict(row)
        week, edd = _pregnancy_calc(d["lmp_date"])
        d["week"] = week
        d["due_date"] = edd
        d["info"] = _week_info(week, lang)
        return ok({"item": d})
    finally:
        conn.close()


def save_pregnancy(h, user, body, query, params):
    lmp = clean_date(body.get("lmp_date"), "lmp_date", required=True)
    notes = clean_str(body.get("notes"), 2000, name="notes")
    _pregnancy_calc(lmp)  # validates: not in the future
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO people_pregnancy (user_id, lmp_date, notes)"
            " VALUES (?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET"
            " lmp_date=excluded.lmp_date, notes=excluded.notes,"
            " updated_at=datetime('now')", (user["id"], lmp, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM people_pregnancy WHERE user_id=?",
                           (user["id"],)).fetchone()
        d = dict(row)
        week, edd = _pregnancy_calc(d["lmp_date"])
        d["week"] = week
        d["due_date"] = edd
        return ok({"item": d}, status=201)
    finally:
        conn.close()


def delete_pregnancy(h, user, body, query, params):
    conn = db.get_conn()
    try:
        conn.execute("DELETE FROM people_pregnancy WHERE user_id=?",
                     (user["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def pregnancy_info(h, user, body, query, params):
    lang = "bn" if (user.get("lang") == "bn") else "en"
    week = clean_int(query.get("week", ["1"])[0], "week", minimum=1,
                     maximum=42)
    return ok({"week": week, "info": _week_info(week, lang),
               "disclaimer_bn": "এটি সাধারণ তথ্য, চিকিৎসা পরামর্শ নয় — ডাক্তারকে জিজ্ঞেস করুন।",
               "disclaimer_en": "General information, not medical advice — ask your doctor."})


# ---------------- newcomer places (627, 192-place DB) ----------------

def list_places(h, user, body, query, params):
    q = (query.get("q", [""])[0] or "").strip().lower()
    cat = (query.get("category", [""])[0] or "").strip()
    limit, _off = page_params(query, default_limit=50)
    try:
        with open(PLACES_PATH, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return ok({"items": [], "note": "places database unavailable offline"})
    out = []
    for p in data.get("places", []):
        if cat and p.get("category") != cat:
            continue
        if q and q not in (p.get("name_bn", "") + " " + p.get("name_en", "")
                           + " " + p.get("district", "")).lower():
            continue
        out.append({"name_bn": p.get("name_bn"), "name_en": p.get("name_en"),
                    "category": p.get("category"),
                    "district": p.get("district"), "city": p.get("city"),
                    "lat": p.get("lat"), "lon": p.get("lon"),
                    "coords_verified": bool(p.get("lat") is not None
                                            and p.get("lon") is not None)})
        if len(out) >= limit:
            break
    return ok({"items": out, "total_places": data.get("total", len(out))})


# ---------------- crop symptom guide (601, fix round 2) ----------------

def crop_advice(h, user, body, query, params):
    """Typed-symptom checker from a small hand-written general-knowledge
    set. Unknown symptoms get an honest no-match — never a guessed
    disease. Photo/voice disease ID is NOT possible here."""
    symptoms = (query.get("symptoms", [""])[0] or "").strip()
    if not symptoms:
        return ok({"entries": [_crop_entry_public(e) for e in CROP_ADVICE],
                   "note_bn": CROP_ADVICE_NOTE_BN,
                   "note_en": CROP_ADVICE_NOTE_EN,
                   "photo_note_bn": "ছবি বা ভয়েস দিয়ে রোগ শনাক্ত করা এই অ্যাপে সম্ভব নয়।",
                   "photo_note_en": "Disease identification from a photo or voice is not possible in this app."})
    low = symptoms.lower()
    matched = [e for e in CROP_ADVICE
               if any(k in low for k in e["keywords_en"])
               or any(k in symptoms for k in e["keywords_bn"])]
    if not matched:
        return ok({"matched": [], "no_match": True,
                   "message_bn": "এই লক্ষণের জন্য এখানে কোনো সাধারণ নির্দেশনা নেই — অনুমান করে রোগের নাম বলা হবে না।",
                   "message_en": "There is no general guidance here for these symptoms — no disease will be guessed.",
                   "note_bn": CROP_ADVICE_NOTE_BN,
                   "note_en": CROP_ADVICE_NOTE_EN})
    return ok({"matched": [_crop_entry_public(e) for e in matched],
               "no_match": False,
               "note_bn": CROP_ADVICE_NOTE_BN,
               "note_en": CROP_ADVICE_NOTE_EN})


# ---------------- work board (603, fix round 2) ----------------

WORK_BOARD_NOTE_BN = ("এটি শুধু অ্যাপের ভেতরের একটি বোর্ড — এখানে অ্যাপের ব্যবহারকারীরা "
                      "নিজেরা কাজের খবর লেখেন। এটি লাইভ বা কাছাকাছি কাজ খোঁজার ব্যবস্থা নয়।")
WORK_BOARD_NOTE_EN = ("This is an in-app board only — app users post work here "
                      "themselves. It is NOT live or nearby-work discovery.")


def list_work_board(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT w.*, u.name AS poster_name FROM people_work_board w"
            " LEFT JOIN users u ON u.id = w.user_id"
            " ORDER BY w.created_at DESC, w.id DESC LIMIT ? OFFSET ?",
            (limit, offset)).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["is_mine"] = (d["user_id"] == user["id"])
            items.append(d)
        return ok({"items": items, "note_bn": WORK_BOARD_NOTE_BN,
                   "note_en": WORK_BOARD_NOTE_EN})
    finally:
        conn.close()


def create_work_board(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    work_type = clean_str(body.get("work_type"), 100, name="work_type")
    area = clean_str(body.get("area"), 100, name="area")
    wage = clean_str(body.get("wage"), 100, name="wage")
    contact = clean_str(body.get("contact"), 100, name="contact")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO people_work_board (user_id, title, work_type, area,"
            " wage, contact) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], title, work_type, area, wage, contact))
        conn.commit()
        row = conn.execute(
            "SELECT w.*, u.name AS poster_name FROM people_work_board w"
            " LEFT JOIN users u ON u.id = w.user_id WHERE w.id=?",
            (cur.lastrowid,)).fetchone()
        d = dict(row)
        d["is_mine"] = True
        return ok({"item": d, "note_bn": WORK_BOARD_NOTE_BN,
                   "note_en": WORK_BOARD_NOTE_EN}, status=201)
    finally:
        conn.close()


def delete_work_board(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "people_work_board", rid, user["id"])
        conn.execute("DELETE FROM people_work_board WHERE id=? AND user_id=?",
                     (rid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- skill paths (613, fix round 2) ----------------

def list_skill_paths(h, user, body, query, params):
    return ok({"items": [{"id": p["id"], "title_bn": p["title_bn"],
                          "title_en": p["title_en"],
                          "goal_bn": p["goal_bn"], "goal_en": p["goal_en"]}
                         for p in SKILL_PATHS],
               "note_bn": SKILL_PATH_NOTE_BN,
               "note_en": SKILL_PATH_NOTE_EN})


def get_skill_path(h, user, body, query, params):
    pid = (params.get("id") or "").strip()
    for p in SKILL_PATHS:
        if p["id"] == pid:
            return ok({"item": p, "note_bn": SKILL_PATH_NOTE_BN,
                       "note_en": SKILL_PATH_NOTE_EN})
    return err("skill path not found", 404)


# ---------------- benefits finder (621, fix round 2) ----------------

def list_benefits(h, user, body, query, params):
    group = (query.get("group", [""])[0] or "").strip()
    items = []
    for b in BENEFITS:
        if group and group not in b["groups"]:
            continue
        items.append({"id": b["id"], "name_bn": b["name_bn"],
                      "name_en": b["name_en"], "for_bn": b["for_bn"],
                      "for_en": b["for_en"],
                      "office_bn": BENEFITS_OFFICE_BN,
                      "office_en": BENEFITS_OFFICE_EN})
    return ok({"items": items, "note_bn": BENEFITS_NOTE_BN,
               "note_en": BENEFITS_NOTE_EN})


# ---------------- disability help (626, fix round 2) ----------------

def disability_help(h, user, body, query, params):
    return ok({"steps": DISABILITY_STEPS,
               "institution_bn": DISABILITY_INSTITUTION_BN,
               "institution_en": DISABILITY_INSTITUTION_EN,
               "note_bn": DISABILITY_NOTE_BN,
               "note_en": DISABILITY_NOTE_EN})


# ---------------- AI intents ----------------

def _ai_log_preview(conn, user_id, message, lang, kind, title):
    import re as _re
    m = _re.search(r"(\d+(?:\.\d+)?)", message.replace(",", ""))
    amount = float(m.group(1)) if m else None
    summary = ("প্রিভিউ: %s — %s%s। অনুমোদন দিলে তবেই খাতায় লেখা হবে।"
               % (title, ("৳%s " % amount) if amount else "", ""))
    if lang != "bn":
        summary = ("Preview: %s — %s. It will be written to your log only"
                   " after you approve." % (title,
                                             ("৳%s " % amount) if amount else ""))
    return {"intent": "people_log_create", "reply": summary, "sources": [],
            "preview": {"kind": "people_log_create",
                        "summary": summary,
                        "payload": {"kind": kind, "title": title,
                                    "amount": amount,
                                    "log_date": _today(),
                                    "status": "open", "notes": "",
                                    "detail1": "", "detail2": ""}}}


def ai_log_sale(conn, user_id, message, lang):
    low = message.lower()
    if "বিক্রি" not in message and "sale" not in low:
        return None
    title = message.strip()[:200]
    return _ai_log_preview(conn, user_id, message, lang, "shopkeeper", title)


def ai_crop(conn, user_id, message, lang):
    if "ফসল" not in message and "crop" not in message.lower():
        return None
    return _ai_log_preview(conn, user_id, message, lang, "farmer_crop",
                           message.strip()[:200])


def ai_checkin(conn, user_id, message, lang):
    if "ভালো আছি" not in message and "check-in" not in message.lower() \
            and "check in" not in message.lower():
        return None
    summary = ("প্রিভিউ: আজকের চেক-ইন ‘ভালো আছি’ হিসেবে লেখা হবে।"
               if lang == "bn" else
               "Preview: today's check-in will be saved as 'I am fine'.")
    return {"intent": "people_checkin", "reply": summary, "sources": [],
            "preview": {"kind": "people_checkin_create", "summary": summary,
                        "payload": {"status": "ok", "check_date": _today(),
                                    "note": ""}}}


AI_INTENTS = [
    {"name": "people_log_sale",
     "bn": ["আজকের বিক্রি", "বিক্রি লিখে রাখো", "বিক্রি লিখো"],
     "en": ["record today's sale", "record my sale", "today's sale"],
     "fn": "ai_log_sale"},
    {"name": "people_crop",
     "bn": ["ফসল"], "en": ["my crop", "crop"],
     "fn": "ai_crop"},
    {"name": "people_checkin",
     "bn": ["ভালো আছি"], "en": ["check-in", "check in"],
     "fn": "ai_checkin"},
]


def execute_people_log_create(conn, user, payload):
    fields = _log_row(payload)
    row = _insert_log(conn, user["id"], fields)
    audit_action(conn, user["id"], "people_log_create",
                 "%s: %s" % (fields["kind"], fields["title"]))
    conn.commit()
    return {"log": row}


def execute_people_checkin_create(conn, user, payload):
    cdate = clean_date(payload.get("check_date"), "check_date") or _today()
    status = clean_enum(payload.get("status"), ["ok", "no_answer"],
                        name="status", default="ok")
    note = clean_str(payload.get("note"), 500, name="note")
    cur = conn.execute(
        "INSERT INTO people_checkins (user_id, check_date, status, note)"
        " VALUES (?, ?, ?, ?)", (user["id"], cdate, status, note))
    conn.commit()
    row = conn.execute("SELECT * FROM people_checkins WHERE id=?",
                       (cur.lastrowid,)).fetchone()
    return {"checkin": dict(row)}


PREVIEW_EXECUTORS = {
    "people_log_create": execute_people_log_create,
    "people_checkin_create": execute_people_checkin_create,
}
