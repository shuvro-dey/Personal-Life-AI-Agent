'use strict';
/* People trackers — Category 22, features 601-629.
   Hub of 29 group trackers. Generic trackers share one form + one list
   backed by /api/v2/people/logs (kind=...). Dedicated trackers use
   their own routes: crops, prices, check-ins, settings, pregnancy,
   places. All money/prices shown are user-entered. */
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["people"] = {
  group_bn: "সকল শ্রেণির মানুষ", group_en: "All People",
  title_bn: "সবার জন্য", title_en: "For Everyone", icon: "👥",
  render: async function (parts) {
    const view = document.getElementById('view');
    const L = {
      bn: {
        sub: "কৃষক, দিনমজুর, চালক, গৃহিণী, বয়স্ক, প্রবাসী — সবার নিজের খাতা। সব টাকা, দাম ও তারিখ আপনি নিজে লিখবেন।",
        back: "← সব ট্র্যাকার", save: "সংরক্ষণ করুন", del: "মুছুন",
        title: "বিবরণ", amount: "টাকা (৳)", date: "তারিখ", status: "অবস্থা",
        notes: "নোট", empty: "এখনো কিছু লেখা হয়নি।",
        saved: "সংরক্ষিত হয়েছে", deleted: "মুছে ফেলা হয়েছে",
        confirmDel: "মুছে ফেলবেন?", userEntered: "আপনার লেখা দাম — লাইভ বাজারদর নয়",
        d1: "বিস্তারিত ১", d2: "বিস্তারিত ২",
        open: "চলমান", done: "শেষ", paid: "পাওনা দেওয়া হয়েছে", unpaid: "বাকি",
        pending: "অপেক্ষায়", applied: "আবেদন করা", interview: "ইন্টারভিউ",
        rejected: "হয়নি", hired: "চাকরি হয়েছে", received: "পেয়েছি", planned: "পরিকল্পনা",
        budget30: "গত ৩০ দিনের মোট খরচ (আসল খরচের খাতা থেকে)",
        voiceBtn: "🎤 ভয়েসে বলুন", voiceNo: "এই ব্রাউজারে ভয়েস ইনপুট নেই — টাইপ করে লিখুন।",
        voiceListening: "শুনছি… বলুন", voiceDone: "শোনা হয়েছে",
        settingsNote: "এই সেটিং শুধু আপনার অ্যাকাউন্টে থাকে।",
        largeText: "বড় অক্ষর", highContrast: "বেশি আলো (হাই কনট্রাস্ট)",
        voiceFirst: "ভয়েস-ফার্স্ট মোড", apply: "প্রয়োগ করুন",
        checkinToday: "আজকের চেক-ইন হয়েছে ✓", missed: "⚠ আজ এখনো চেক-ইন হয়নি — পরিবারকে জানানো দরকার হতে পারে।",
        checkinBtn: "আমি ভালো আছি ✓", checkinNo: "সাড়া পাইনি",
        lmp: "শেষ মাসিকের তারিখ", week: "সপ্তাহ", due: "সম্ভাব্য প্রসবের তারিখ",
        generalInfo: "সাধারণ তথ্য, চিকিৎসা পরামর্শ নয় — ডাক্তারকে জিজ্ঞেস করুন।",
        placesPh: "জায়গার নাম বা জেলা লিখুন…", search: "খুঁজুন",
        coordsNo: "অবস্থান এখনো যাচাই হয়নি", offlineNote: "ইন্টারনেট ছাড়াই কাজ করে — আপনার সব তথ্য এই ফোনেই থাকে।",
        crop: "ফসল", field: "জমি / ক্ষেত", sowing: "বোনার তারিখ", harvest: "তোলার তারিখ",
        item: "জিনিস", market: "বাজার / হাট", price: "দাম (৳)", unit: "একক (যেমন: কেজি)",
        name: "নাম", phone: "ফোন নম্বর",
        readAloud: "🔊 পাতাটি পড়ে শোনান", stopReading: "⏹ থামান",
        readAloudNote: "পড়ে শোনানো আপনার ব্রাউজারের নিজের ভয়েসে হয় — কিছু রেকর্ড বা পাঠানো হয় না। বাংলা ভয়েস পাওয়া আপনার ডিভাইসের উপর নির্ভর করে।",
        readAloudNo: "এই ব্রাউজারে পড়ে শোনানো যায় না।",
        symptomPh: "লক্ষণ লিখুন, যেমন: পাতা হলুদ…", checkSymptoms: "পরামর্শ দেখুন",
        workBoard: "কাজের বোর্ড (অ্যাপের ভেতরে)", workType: "কাজের ধরন",
        area: "এলাকা", wage: "মজুরি", contact: "যোগাযোগ",
        skillPaths: "কাজ শেখার পথ", benefits: "সহায়তা ও ভাতা",
        disabilityHelp: "থেরাপি ও স্কুলের সাহায্য", postedBy: "পোস্ট করেছেন",
        noMatch: "এই লক্ষণের জন্য এখানে কোনো সাধারণ নির্দেশনা নেই।",
        farmHeroTitle: "আমার ক্ষেত, আমার ফসল",
        farmHeroSub: "ফসলের ক্যালেন্ডার, আজকের আবহাওয়া আর হাটের দাম — সব এক জায়গায়।",
        farmPriceHeroTitle: "হাটের দাম — আমার লেখা",
        farmPriceHeroSub: "আজ হাটে যা দাম দেখলেন, লিখে রাখুন — পরে তুলনা করতে পারবেন।",
        wxTitle: "আজকের আবহাওয়া",
        wxDown: "আবহাওয়ার সেবা (Open-Meteo) এখন সাড়া দিচ্ছে না — একটু পরে আবার চেষ্টা করুন। আন্দাজে আবহাওয়া দেখানো হয় না।",
        humidity: "আর্দ্রতা", wind: "বাতাস", precip: "বৃষ্টিপাত", uv: "ইউভি",
        feels: "অনুভূত হয়", highLow: "সর্বোচ্চ / সর্বনিম্ন", rainChance: "বৃষ্টির সম্ভাবনা",
        next24: "পরের ২৪ ঘণ্টা",
        commodities: "ফসল ও দাম", myFields: "আমার ক্ষেত",
        emptyCrops: "এখনো কোনো ফসল লেখা হয়নি — নিচের ফর্মে আপনার প্রথম ফসল যোগ করুন।",
        emptyPrices: "এখনো কোনো দাম লেখা হয়নি — আজকের হাটের দাম লিখে রাখুন।",
        emptyChips: "এখনো কোনো ফসল বা দাম লেখা হয়নি — নিচে আপনার প্রথম ফসল যোগ করুন।",
        noPriceYet: "দাম লেখা হয়নি",
        harvestIn: "তোলার আর {n} দিন বাকি", harvestToday: "আজই তোলার দিন",
        harvestPassed: "তোলার তারিখ পেরিয়ে গেছে",
        photoNote: "ছবিগুলো শুধু সাজানোর জন্য — আপনার আসল ক্ষেতের ছবি নয়। ছবি: Wikimedia Commons (CC BY / CC BY-SA)",
        addCrop: "নতুন ফসল যোগ করুন", addPrice: "আজকের দাম লিখুন",
        cropCount: "টি ফসল", priceCount: "টি দাম",
        priceList: "আমার লেখা দাম", wxSource: "উৎস: Open-Meteo (ফ্রি) + OpenStreetMap"
      },
      en: {
        sub: "Farmers, day labourers, drivers, homemakers, elderly, expatriates — everyone's own notebook. Every amount, price and date is entered by you.",
        back: "← All trackers", save: "Save", del: "Delete",
        title: "Description", amount: "Amount (৳)", date: "Date", status: "Status",
        notes: "Notes", empty: "Nothing written yet.",
        saved: "Saved", deleted: "Deleted",
        confirmDel: "Delete this?", userEntered: "Your recorded price — not a live market rate",
        d1: "Detail 1", d2: "Detail 2",
        open: "Open", done: "Done", paid: "Paid", unpaid: "Unpaid",
        pending: "Pending", applied: "Applied", interview: "Interview",
        rejected: "Rejected", hired: "Hired", received: "Received", planned: "Planned",
        budget30: "Total expenses, last 30 days (from your real expense book)",
        voiceBtn: "🎤 Speak", voiceNo: "Voice input is not available in this browser — please type.",
        voiceListening: "Listening… please speak", voiceDone: "Heard",
        settingsNote: "These settings are saved only for your account.",
        largeText: "Large text", highContrast: "High contrast",
        voiceFirst: "Voice-first mode", apply: "Apply",
        checkinToday: "Today's check-in is done ✓", missed: "⚠ No check-in yet today — your family may need to be told.",
        checkinBtn: "I am fine ✓", checkinNo: "No answer",
        lmp: "Last period date", week: "Week", due: "Expected due date",
        generalInfo: "General information, not medical advice — ask your doctor.",
        placesPh: "Place name or district…", search: "Search",
        coordsNo: "Location not verified yet", offlineNote: "Works without internet — all your data stays on this phone.",
        crop: "Crop", field: "Field", sowing: "Sowing date", harvest: "Harvest date",
        item: "Item", market: "Market", price: "Price (৳)", unit: "Unit (e.g. kg)",
        name: "Name", phone: "Phone number",
        readAloud: "🔊 Read this page aloud", stopReading: "⏹ Stop",
        readAloudNote: "Read-aloud uses your browser's built-in voice — nothing is recorded or sent. Whether a Bengali voice is available depends on your device.",
        readAloudNo: "Read-aloud is not available in this browser.",
        symptomPh: "Type symptoms, e.g. yellowing leaves…", checkSymptoms: "Check advice",
        workBoard: "Work board (in-app)", workType: "Work type",
        area: "Area", wage: "Wage", contact: "Contact",
        skillPaths: "Skill learning paths", benefits: "Support & allowances",
        disabilityHelp: "Therapy & school help", postedBy: "Posted by",
        noMatch: "There is no general guidance here for these symptoms.",
        farmHeroTitle: "My Fields, My Crops",
        farmHeroSub: "Crop calendar, today's weather and haat prices — all in one place.",
        farmPriceHeroTitle: "Haat Prices — My Records",
        farmPriceHeroSub: "Write down the prices you saw at the haat today — compare them later.",
        wxTitle: "Today's weather",
        wxDown: "Weather service (Open-Meteo) is not responding right now — please try again in a bit. We never guess the weather.",
        humidity: "Humidity", wind: "Wind", precip: "Precipitation", uv: "UV index",
        feels: "Feels like", highLow: "High / Low", rainChance: "Rain chance",
        next24: "Next 24 hours",
        commodities: "Crops & prices", myFields: "My fields",
        emptyCrops: "No crop added yet — add your first crop in the form below.",
        emptyPrices: "No price recorded yet — write down today's haat price.",
        emptyChips: "No crop or price recorded yet — add your first crop below.",
        noPriceYet: "No price recorded",
        harvestIn: "{n} days to harvest", harvestToday: "Harvest day is today",
        harvestPassed: "Harvest date has passed",
        photoNote: "Photos are decorative only — not photos of your actual fields. Photos: Wikimedia Commons (CC BY / CC BY-SA)",
        addCrop: "Add a new crop", addPrice: "Record today's price",
        cropCount: "crops", priceCount: "prices recorded",
        priceList: "My recorded prices", wxSource: "Source: Open-Meteo (free) + OpenStreetMap"
      }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    const stLabel = (s) => lt(s) || s;
    /* CARDKIT (shared card system) + defensive fallback if it failed to load.
       Used ONLY by the farm sections (renderCrops / renderPrices + farm
       helpers); the People persona hub and generic trackers are untouched. */
    const K = window.__CARDKIT__ || {
      icon: function () { return ''; },
      tile: function () { return ''; },
      cardHead: function (i, t, s, c) { return '<div class="crd-head"><div class="crd-head-text"><h3 class="crd-title">' + esc(t) + '</h3>' + (s ? '<div class="crd-sub">' + esc(s) + '</div>' : '') + '</div>' + (c != null && c !== '' ? '<div class="crd-head-side"><span class="badge">' + esc(c) + '</span></div>' : '') + '</div>'; },
      empty: function (i, tx, cta) { return '<div class="crd-empty"><p>' + esc(tx) + '</p>' + (cta || '') + '</div>'; },
      chip: function (tx, k) { return '<span class="chip chip-' + (k || 'neutral') + '">' + esc(tx) + '</span>'; },
      bar: function (p, k) { return '<div class="crd-bar"><i data-w="' + p + '" class="' + (k || '') + '"></i></div>'; }
    };
    const today = () => new Date().toISOString().slice(0, 10);

    /* kind, icon, bn, en, feature, detail1 label, detail2 label */
    const TRACKERS = [
      {k:'farmer_crop', i:'🌾', bn:'কৃষক — ফসলের ক্যালেন্ডার', en:'Farmer — crop calendar', f:601, d1:'জমির নাম', d2:'রোগের নোট', special:'crops'},
      {k:'farmer_price', i:'💰', bn:'কৃষক — বাজারদর (নিজের লেখা)', en:'Farmer — market prices (your records)', f:602, special:'prices'},
      {k:'labourer', i:'👷', bn:'দিনমজুর — কাজ ও মজুরি', en:'Day labourer — work & wage', f:603, d1:'মালিক / নিয়োগকর্তা', d2:'কাজের জায়গা'},
      {k:'driver', i:'🛺', bn:'চালক — ট্রিপ ও আয়', en:'Driver — trips & income', f:604, d1:'রুট (কোথা থেকে কোথায়)', d2:'জ্বালানি খরচ (৳)'},
      {k:'homemaker', i:'🏠', bn:'গৃহিণী — সংসার ও বাজেট', en:'Homemaker — household & budget', f:605, d1:'কাজের সময়', d2:'বাজার / দোকান'},
      {k:'elderly', i:'👴', bn:'একা থাকা বয়স্ক — প্রতিদিন খোঁজ', en:'Elderly living alone — daily check-in', f:606, special:'checkins'},
      {k:'accessibility', i:'♿', bn:'সহজ মোড — বড় অক্ষর ও ভয়েস', en:'Accessibility — large text & voice', f:607, special:'settings'},
      {k:'expat', i:'✈️', bn:'প্রবাসী — টাকা পাঠানোর হিসাব', en:'Expatriate — remittance record', f:608, d1:'যাকে পাঠালেন', d2:'বিনিময় হার (আপনার লেখা)'},
      {k:'fisherman', i:'🎣', bn:'জেলে — মাছ ধরার লগ', en:'Fisherman — catch log', f:609, d1:'মাছ ধরার জায়গা', d2:'মৌসুমের নোট'},
      {k:'garment', i:'🧵', bn:'গার্মেন্টস — শিফট ও বেতন', en:'Garment worker — shifts & salary', f:610, d1:'কারখানা', d2:'ওভারটাইম (ঘণ্টা)'},
      {k:'shopkeeper', i:'🏪', bn:'ছোট দোকানদার — বিক্রি ও বাকি', en:'Shopkeeper — sales & credit', f:611, d1:'ক্রেতা', d2:'বাকি / নগদ'},
      {k:'voice_only', i:'🎙️', bn:'শুধু-ভয়েস মোড', en:'Voice-only mode', f:612, special:'voice'},
      {k:'jobseeker', i:'💼', bn:'বেকার যুবক — চাকরির আবেদন', en:'Unemployed youth — job applications', f:613, d1:'প্রতিষ্ঠান', d2:'পদ'},
      {k:'married', i:'💍', bn:'নববিবাহিত — সংসার বাজেট', en:'Newly married — household budget', f:614, d1:'খরচের ধরন', d2:'যৌথ / একক'},
      {k:'pregnancy', i:'🤰', bn:'গর্ভবতী মা — সপ্তাহের যত্ন', en:'Pregnant mother — week tracker', f:615, special:'pregnancy'},
      {k:'baby', i:'👶', bn:'নবজাতকের বাবা-মা — খাওয়ানো ও ঘুম', en:'New parents — feeding & sleep', f:616, d1:'খাওয়ানো / ঘুম / ডায়াপার', d2:'ওজন (কেজি)'},
      {k:'prayer', i:'🕌', bn:'নামাজ / পূজা / রোজা ক্যালেন্ডার', en:'Prayer / puja / fasting calendar', f:617, d1:'ধর্ম / অনুষ্ঠান', d2:'সময়'},
      {k:'offline', i:'📶', bn:'গ্রামে কম ইন্টারনেট — অফলাইন নোট', en:'Village low-internet — offline notes', f:618, d1:'জায়গা', d2:''},
      {k:'domestic', i:'🧹', bn:'গৃহকর্মী — কাজ ও বেতন', en:'Domestic worker — work & salary', f:619, d1:'বাড়ি / মালিক', d2:'কাজের ধরন'},
      {k:'vendor', i:'🍢', bn:'রাস্তার খাবার বিক্রেতা — বিক্রি', en:'Street food vendor — daily sales', f:620, d1:'খাবারের নাম', d2:'কাঁচামালের খরচ (৳)'},
      {k:'single_mother', i:'👩‍👧', bn:'একা মা / বিধবা — সহায়তা', en:'Single mother / widow — support', f:621, d1:'সহায়তার উৎস', d2:'সন্তানের প্রয়োজন'},
      {k:'retired', i:'🧓', bn:'অবসরপ্রাপ্ত — পেনশন ও ওষুধ', en:'Retired — pension & medicine', f:622, d1:'ওষুধের নাম', d2:'খাওয়ার সময়'},
      {k:'livestock', i:'🐄', bn:'পশুপালন / মাছ চাষ — যত্ন', en:'Livestock / fish farmer — care log', f:623, d1:'পশু / পুকুর', d2:'টিকার তারিখ'},
      {k:'construction', i:'🏗️', bn:'নির্মাণ শ্রমিক — মজুরি', en:'Construction worker — wage log', f:624, d1:'সাইটের নাম', d2:'কাজের ধরন'},
      {k:'caregiver', i:'🩺', bn:'অসুস্থ স্বজনের দেখাশোনা', en:'Caregiver — care log', f:625, d1:'রোগীর নাম', d2:'ওষুধের নাম ও সময়'},
      {k:'disabled_child_parent', i:'🧩', bn:'প্রতিবন্ধী শিশুর বাবা-মা — থেরাপি', en:'Parents of disabled child — therapy', f:626, d1:'থেরাপি কেন্দ্র', d2:'অগ্রগতির নোট'},
      {k:'newcomer', i:'🏙️', bn:'নতুন শহরে আসা — গাইড', en:'Newcomer to a city — guide', f:627, special:'newcomer'},
      {k:'hawker', i:'🧺', bn:'ফুটপাতের হকার — বিক্রি', en:'Street hawker — sales log', f:628, d1:'বিক্রির জায়গা', d2:'সময়'},
      {k:'weaver', i:'🧶', bn:'তাঁতী / হস্তশিল্পী — অর্ডার', en:'Weaver / artisan — orders', f:629, d1:'ক্রেতা', d2:'ডেলিভারির তারিখ'}
    ];
    const byKey = (k) => TRACKERS.find((x) => x.k === k);

    /* ---- accessibility classes (applied to the page, from saved settings) ---- */
    function applyA11y(s) {
      let st = document.getElementById('v2-a11y-style');
      if (!st) {
        st = document.createElement('style'); st.id = 'v2-a11y-style';
        st.textContent = '.v2-large-text{font-size:118%!important}.v2-large-text input,.v2-large-text textarea,.v2-large-text select,.v2-large-text button{font-size:1.05rem!important}.v2-high-contrast{--text:#000!important;--muted:#222!important;--border:#000!important;--border-strong:#000!important}.v2-voice-first .btn{padding:14px 24px;font-size:1.1rem}';
        document.head.appendChild(st);
      }
      document.body.classList.toggle('v2-large-text', !!s.large_text);
      document.body.classList.toggle('v2-high-contrast', !!s.high_contrast);
      document.body.classList.toggle('v2-voice-first', !!s.voice_first);
    }
    try { const s = await api('/api/v2/people/settings'); applyA11y(s.item || {}); } catch (e) { /* settings optional */ }

    /* ---- 607 read-aloud (fix round 2): window.speechSynthesis only.
       Client-side built-in browser voice — no audio is recorded or sent
       anywhere. This is NOT SpeechRecognition (which sends audio to
       Google and is forbidden). Bengali voice availability depends on
       the user's device/browser. ---- */
    function speakPage() {
      if (!('speechSynthesis' in window)) { toast(lt('readAloudNo')); return; }
      window.speechSynthesis.cancel();
      const el = document.getElementById('view');
      const text = ((el && el.innerText) || document.body.innerText || '')
        .replace(/\s+/g, ' ').trim().slice(0, 5000);
      if (!text) return;
      const u = new SpeechSynthesisUtterance(text);
      u.lang = LANG === 'bn' ? 'bn-BD' : 'en-US';
      window.speechSynthesis.speak(u);
    }
    function stopSpeak() {
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    }
    function readAloudBar() {
      return '<div class="card"><div class="field-row">' +
        '<button class="btn btn-outline" id="readaloud">' + esc(lt('readAloud')) + '</button>' +
        '<button class="btn btn-outline" id="stopread">' + esc(lt('stopReading')) + '</button></div>' +
        '<p class="muted">' + esc(lt('readAloudNote')) + '</p></div>';
    }
    function bindReadAloud() {
      const r = view.querySelector('#readaloud');
      if (r) r.addEventListener('click', speakPage);
      const s = view.querySelector('#stopread');
      if (s) s.addEventListener('click', stopSpeak);
    }

    function head(t, sub) {
      return '<div class="page-head"><h1>' + esc(t) + '</h1><p class="muted">' + esc(sub || '') + '</p></div>';
    }
    function listHtml(items, fmt) {
      if (!items.length) return '<p class="empty">' + esc(lt('empty')) + '</p>';
      return items.map((it) => '<div class="card card-flat">' + fmt(it) +
        '<div style="margin-top:8px"><button class="btn btn-danger btn-sm" data-del="' + it.id + '">' + esc(lt('del')) + '</button></div></div>').join('');
    }
    async function delItem(base, id) {
      if (!confirm(lt('confirmDel'))) return false;
      await api(base + '/' + id, {method: 'DELETE'});
      toast(lt('deleted')); return true;
    }
    function bindDeletes(base, rerender) {
      Array.from(view.querySelectorAll('[data-del]')).forEach((b) => {
        b.addEventListener('click', async () => { if (await delItem(base, b.getAttribute('data-del'))) rerender(); });
      });
    }

    /* ---- farmer premium treatment (601/602) — scoped #farm-style,
       olive accent, warm cream tint, local 4K photos only. Never invents
       a field, yield, price or date: everything shown comes from the
       user's own crops/prices or the live Open-Meteo endpoint. ---- */
    const FARM_PHOTOS = ['/static/img/farm-aerial-punjab.jpg', '/static/img/farm-potato-gavar.jpg', '/static/img/farm-rice-blond.jpg'];
    function ensureFarmStyle() {
      if (document.getElementById('farm-style')) return;
      const st = document.createElement('style'); st.id = 'farm-style';
      st.textContent =
        '.farm-wrap{background:#FAF6EF;border-radius:20px;padding:18px;margin-top:10px}'
        + '.farm-hero{position:relative;border-radius:20px;overflow:hidden;min-height:270px;display:flex;align-items:flex-end;box-shadow:0 14px 34px rgba(85,107,47,.28)}'
        + '.farm-hero>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}'
        + '.farm-hero-shade{position:absolute;inset:0;background:linear-gradient(180deg,rgba(24,34,10,0) 26%,rgba(24,34,10,.52) 72%,rgba(24,34,10,.78))}'
        + '.farm-hero-text{position:relative;padding:24px 26px;color:#fff}'
        + '.farm-hero-text h2{margin:0 0 6px;font-size:2rem;line-height:1.12;color:#fff;text-shadow:0 1px 10px rgba(0,0,0,.4)}'
        + '.farm-hero-text p{margin:0;color:rgba(255,255,255,.93);max-width:580px;font-size:1.02rem}'
        + '.farm-hero-chips{margin-top:14px;display:flex;gap:8px;flex-wrap:wrap}'
        + '.farm-hero-chip{display:inline-block;background:rgba(255,255,255,.94);color:#556B2F;border-radius:99px;padding:6px 13px;font-weight:800;font-size:.86rem}'
        + '.farm-sec{margin-top:24px}'
        + '.farm-sec>h3{color:#556B2F;font-size:1.25rem;margin:0 0 4px}'
        + '.farm-sec-note{color:var(--muted,#666);margin:0 0 12px;font-size:.92rem}'
        + '.farm-wx{background:#fff;border:1px solid #E7E2D2;border-radius:20px;padding:20px 22px;box-shadow:0 10px 26px rgba(85,107,47,.10)}'
        + '.farm-wx-top{display:flex;justify-content:space-between;gap:14px;flex-wrap:wrap;align-items:flex-start}'
        + '.farm-wx-place{font-weight:800;color:#556B2F;font-size:1.05rem}'
        + '.farm-wx-cond{color:var(--muted,#666);margin-top:2px}'
        + '.farm-wx-live{font-size:.78rem;font-weight:800;color:#6B7F3E;background:#EFF2E4;border-radius:99px;padding:4px 10px;white-space:nowrap}'
        + '.farm-wx-temp{font-size:3.1rem;font-weight:800;color:#2F3A1C;line-height:1}'
        + '.farm-wx-stats{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:16px}'
        + '.farm-wx-stat{background:#EFF2E4;border-radius:14px;padding:11px 12px;text-align:center}'
        + '.farm-wx-stat .k{font-size:.8rem;color:#6B7F3E;font-weight:800}'
        + '.farm-wx-stat .v{font-size:1.06rem;font-weight:800;color:#2F3A1C;margin-top:2px}'
        + '.farm-wx-sub{display:flex;gap:18px;flex-wrap:wrap;margin-top:13px;color:var(--muted,#666);font-size:.93rem}'
        + '.farm-wx-sub b{color:var(--text,#222)}'
        + '.farm-wx-curve{margin-top:14px}'
        + '.farm-wx-curve .t{font-size:.82rem;font-weight:800;color:#6B7F3E;margin-bottom:6px}'
        + '.farm-wx-src{margin-top:12px;font-size:.8rem;color:var(--muted,#888)}'
        + '.farm-wx-down{background:#FFF7E6;border:1px solid #E8D9A8;border-radius:20px;padding:20px 22px;color:#6B4E00}'
        + '.farm-wx-down p{margin:8px 0 0}'
        + '.farm-chips{display:flex;gap:10px;overflow-x:auto;padding:4px 2px 10px;scroll-snap-type:x mandatory;-webkit-mask-image:linear-gradient(90deg,#000 86%,transparent);mask-image:linear-gradient(90deg,#000 86%,transparent)}'
        + '.farm-chip-card{flex:0 0 auto;scroll-snap-align:start;min-width:158px;max-width:220px;background:#fff;border:1px solid #E7E2D2;border-radius:16px;padding:13px 15px;box-shadow:0 4px 14px rgba(85,107,47,.07)}'
        + '.farm-chip-card .nm{font-weight:800;color:#2F3A1C;font-size:1.02rem}'
        + '.farm-chip-card .pr{color:#556B2F;font-weight:800;margin-top:3px}'
        + '.farm-chip-card .np{color:var(--muted,#888);font-size:.86rem;margin-top:3px}'
        + '.farm-fields{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}'
        + '.farm-field{border-radius:18px;overflow:hidden;background:#fff;border:1px solid #E7E2D2;box-shadow:0 10px 24px rgba(85,107,47,.12)}'
        + '.farm-field .ph{height:150px;position:relative}'
        + '.farm-field .ph img{width:100%;height:100%;object-fit:cover;display:block}'
        + '.farm-field .ph .badge{position:absolute;top:10px;left:10px;background:rgba(255,255,255,.95);color:#556B2F;border-radius:99px;padding:5px 11px;font-size:.8rem;font-weight:800;box-shadow:0 2px 8px rgba(0,0,0,.18)}'
        + '.farm-field .bd{padding:14px 15px 15px}'
        + '.farm-field h4{margin:0 0 2px;color:#2F3A1C;font-size:1.15rem}'
        + '.farm-field .fld{color:var(--muted,#666);font-size:.92rem}'
        + '.farm-field .meta{color:var(--muted,#666);font-size:.9rem;line-height:1.65;margin-top:8px}'
        + '.farm-field .meta b{color:var(--text,#222)}'
        + '.farm-field .notes{margin-top:8px;font-size:.9rem;color:var(--muted,#666)}'
        + '.farm-empty{background:#fff;border:1px dashed #B9C49A;border-radius:16px;padding:20px;color:#556B2F;font-weight:600}'
        + '.farm-form{background:#fff;border:1px solid #E7E2D2;border-radius:18px}'
        + '.farm-form h3{color:#556B2F}'
        + '.farm-btn{background:#556B2F!important;border-color:#556B2F!important;color:#fff!important;white-space:nowrap}'
        + '.farm-btn:hover{background:#465A26!important;border-color:#465A26!important}'
        + '.farm-credit{margin-top:20px;font-size:.8rem;color:var(--muted,#888)}'
        + '.farm-back{color:#556B2F;font-weight:700;text-decoration:none}'
        + '.farm-back:hover{text-decoration:underline}'
        + '.farm-hub{border:1px solid #DCE3C8!important;background:linear-gradient(180deg,#FAF6EF,#fff)!important}'
        + '.farm-accent{border-top:3px solid #556B2F!important}'
        + '.farm-accent h3{color:#556B2F}'
        + '.farm-price-row{display:flex;justify-content:space-between;gap:10px;align-items:baseline;flex-wrap:wrap}'
        + '.farm-price-row .amt{font-size:1.25rem;font-weight:800;color:#556B2F}'
        + '@media (max-width:700px){.farm-wrap{padding:12px}.farm-hero{min-height:225px}.farm-hero-text{padding:18px}.farm-hero-text h2{font-size:1.55rem}.farm-wx-stats{grid-template-columns:repeat(2,1fr)}.farm-wx-temp{font-size:2.5rem}}'
        + '@media (min-width:901px){#view:has(.farm-wrap){max-width:960px}.farm-hero{min-height:320px}}'
        + 'html[data-theme="dark"] .farm-wrap{background:#20261A}'
        + 'html[data-theme="dark"] .farm-wx,html[data-theme="dark"] .farm-chip-card,html[data-theme="dark"] .farm-field,html[data-theme="dark"] .farm-form,html[data-theme="dark"] .farm-empty{background:#2A3122;border-color:#3D4A2E}'
        + 'html[data-theme="dark"] .farm-wx-stat{background:#39452A}'
        + 'html[data-theme="dark"] .farm-wx-stat .v,html[data-theme="dark"] .farm-field h4,html[data-theme="dark"] .farm-chip-card .nm{color:#EDEBD9}'
        + 'html[data-theme="dark"] .farm-chip-card .pr,html[data-theme="dark"] .farm-price-row .amt{color:#A9BC7E}'
        + 'html[data-theme="dark"] .farm-wx-temp{color:#F2EFE0}'
        + 'html[data-theme="dark"] .farm-sec>h3,html[data-theme="dark"] .farm-form h3,html[data-theme="dark"] .farm-wx-place,html[data-theme="dark"] .farm-wx-live,html[data-theme="dark"] .farm-wx-stat .k,html[data-theme="dark"] .farm-wx-curve .t{color:#A9BC7E}'
        + 'html[data-theme="dark"] .farm-wx-live{background:#39452A}'
        + 'html[data-theme="dark"] .farm-empty{color:#C9D6A8}'
        + 'html[data-theme="dark"] .farm-hub{background:linear-gradient(180deg,#2A3122,#232A1C)!important;border-color:#3D4A2E!important}'
        + 'html[data-theme="dark"] .farm-wx-down{background:#3A2F14;border-color:#6B5A1E;color:#F0D9A0}'
        + 'html[data-theme="dark"] .farm-back{color:#A9BC7E}';
      document.head.appendChild(st);
    }
    function farmCompass(deg) {
      if (deg == null || isNaN(Number(deg))) return '';
      return ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'][Math.round(Number(deg) / 45) % 8];
    }
    function farmNum(v, digits) {
      if (v == null || isNaN(Number(v))) return '—';
      return Number(v).toFixed(digits == null ? 0 : digits);
    }
    function farmDay(s) {
      if (!s) return '—';
      try {
        const p = String(s).split('-');
        return new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2]))
          .toLocaleDateString(LANG === 'bn' ? 'bn-BD' : 'en-GB', {day: 'numeric', month: 'short', year: 'numeric'});
      } catch (e) { return String(s); }
    }
    function farmDaysUntil(s) {
      if (!s) return null;
      const p = String(s).split('-');
      const t = new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2]));
      const now = new Date(); now.setHours(0, 0, 0, 0);
      return Math.round((t - now) / 86400000);
    }
    function farmHarvestBadge(it) {
      if (!it.harvest_date) return '';
      const d = farmDaysUntil(it.harvest_date);
      if (d == null) return '';
      if (d > 0) return lt('harvestIn').replace('{n}', String(d));
      if (d === 0) return lt('harvestToday');
      return lt('harvestPassed');
    }
    async function farmWeather() {
      /* GET /api/v2/weather/current?place=Dhaka — read-only call, no
         re-implementation. The endpoint returns NO soil temperature and
         NO sunrise/sunset, so this card never shows them. */
      try {
        const d = await api('/api/v2/weather/current?place=Dhaka');
        return {ok: true, data: d};
      } catch (e) {
        /* Show the designed down-state text, not the generic network
           error: the card must say the weather service is not
           responding, and never guess a condition. */
        return {ok: false, msg: lt('wxDown')};
      }
    }
    function farmCurve(hours) {
      const pts = (hours || []).filter((h) => h.temperature_c != null).slice(0, 24);
      if (pts.length < 2) return '';
      const temps = pts.map((h) => Number(h.temperature_c));
      const lo = Math.min.apply(null, temps), hi = Math.max.apply(null, temps);
      const span = (hi - lo) || 1;
      const xy = pts.map((h, i) => {
        const x = 12 + (i / (pts.length - 1)) * 456;
        const y = 74 - ((Number(h.temperature_c) - lo) / span) * 56;
        return [x.toFixed(1), y.toFixed(1)];
      });
      const labels = pts.map((h, i) => {
        if (i % 6 !== 0 && i !== pts.length - 1) return '';
        return '<text x="' + xy[i][0] + '" y="88" font-size="10" text-anchor="middle" style="fill:var(--muted,#888)">' + esc(h.hour || '') + '</text>';
      }).join('');
      return '<div class="farm-wx-curve"><div class="t">' + esc(lt('next24')) + ' · ' + esc(String(lo)) + '° – ' + esc(String(hi)) + '°</div>' +
        '<svg viewBox="0 0 480 92" style="width:100%;height:auto;display:block" role="img" aria-label="' + esc(lt('next24')) + '">' +
        '<polyline points="' + xy.map((p) => p.join(',')).join(' ') + '" fill="none" stroke="#556B2F" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>' +
        xy.map((p) => '<circle cx="' + p[0] + '" cy="' + p[1] + '" r="3" fill="#6B7F3E"/>').join('') + labels + '</svg></div>';
    }
    function farmWxHtml(w) {
      if (!w.ok) {
        return '<section class="farm-sec"><h3>🌦 ' + esc(lt('wxTitle')) + '</h3>' +
          '<div class="farm-wx-down"><strong>' + esc(lt('wxTitle')) + ' — Dhaka / ঢাকা</strong><p>' + esc(w.msg || lt('wxDown')) + '</p></div></section>';
      }
      const d = w.data, c = d.current || {}, cond = c.condition || {};
      const label = LANG === 'bn' ? (cond.label_bn || cond.label_en || '') : (cond.label_en || cond.label_bn || '');
      /* The endpoint resolves "Dhaka" to its first places.json substring
         hit ("University of Dhaka") for coordinates — the weather itself
         is Dhaka's, so label the place as Dhaka, and keep the coordinate
         source in the footer instead of the headline. */
      const placeLabel = String(d.place || '').toLowerCase() === 'dhaka'
        ? 'Dhaka / ঢাকা' : (d.resolved_as || d.place || 'Dhaka');
      const stat = (k, v) => '<div class="farm-wx-stat"><div class="k">' + esc(k) + '</div><div class="v">' + v + '</div></div>';
      return '<section class="farm-sec"><h3>🌦 ' + esc(lt('wxTitle')) + '</h3>' +
        '<div class="farm-wx"><div class="farm-wx-top"><div>' +
        '<div class="farm-wx-place">📍 ' + esc(placeLabel) + '</div>' +
        '<div class="farm-wx-cond">' + esc(label) + '</div></div>' +
        '<div style="text-align:right"><div class="farm-wx-temp">' + esc(farmNum(c.temperature_c)) + '°</div>' +
        '<div><span class="farm-wx-live">● LIVE · Open-Meteo</span></div></div></div>' +
        '<div class="farm-wx-stats">' +
        stat(lt('humidity'), esc(farmNum(c.humidity_pct)) + ' <small>%</small>') +
        stat(lt('wind'), esc(farmNum(c.wind_speed_kmh)) + ' <small>km/h ' + esc(farmCompass(c.wind_direction_deg)) + '</small>') +
        stat(lt('precip'), esc(farmNum(c.precipitation_mm, 1)) + ' <small>mm</small>') +
        stat(lt('uv'), esc(farmNum(c.uv_index, 1))) +
        '</div>' +
        '<div class="farm-wx-sub"><span>' + esc(lt('feels')) + ': <b>' + esc(farmNum(c.feels_like_c)) + '°</b></span>' +
        '<span>' + esc(lt('highLow')) + ': <b>' + esc(farmNum(d.today && d.today.max_c)) + '° / ' + esc(farmNum(d.today && d.today.min_c)) + '°</b></span>' +
        (d.today && d.today.precipitation_probability_max_pct != null ? '<span>' + esc(lt('rainChance')) + ': <b>' + esc(farmNum(d.today.precipitation_probability_max_pct)) + '%</b></span>' : '') +
        '</div>' +
        farmCurve(d.next_24h) +
        '<div class="farm-wx-src">' + esc(lt('wxSource')) + (d.coords_source ? ' · ' + esc(d.coords_source) : '') + '</div></div></section>';
    }
    function farmHero(titleKey, subKey, img, crops, prices) {
      const chips = [];
      if (crops && crops.length) chips.push('<span class="farm-hero-chip">🌾 ' + esc(String(crops.length)) + ' ' + esc(lt('cropCount')) + '</span>');
      if (prices && prices.length) chips.push('<span class="farm-hero-chip">💰 ' + esc(String(prices.length)) + ' ' + esc(lt('priceCount')) + '</span>');
      return '<div class="farm-hero"><img src="' + img + '" alt="" loading="lazy">' +
        '<div class="farm-hero-shade"></div><div class="farm-hero-text">' +
        '<h2>' + esc(lt(titleKey)) + '</h2><p>' + esc(lt(subKey)) + '</p>' +
        (chips.length ? '<div class="farm-hero-chips">' + chips.join('') + '</div>' : '') +
        '</div></div>';
    }
    function farmChipsHtml(crops, prices) {
      const latest = {};
      (prices || []).forEach((p) => {
        const k = String(p.item || '').trim().toLowerCase();
        if (!k) return;
        if (!latest[k] || String(p.price_date || '') >= String(latest[k].price_date || '')) latest[k] = p;
      });
      const seen = {};
      let cards = '';
      const chip = (name) => {
        const k = String(name || '').trim().toLowerCase();
        if (!k || seen[k]) return '';
        seen[k] = 1;
        const pr = latest[k];
        return '<div class="farm-chip-card"><div class="nm"><span style="color:#6B7F3E;display:inline-flex;vertical-align:-2px">' + K.icon('leaf', 15) + '</span> ' + esc(name) + '</div>' +
          (pr ? '<div class="pr">' + esc(fmtMoney(pr.price)) + (pr.unit ? ' / ' + esc(pr.unit) : '') + '</div>' +
            '<div class="np">' + esc(pr.market || '') + (pr.market && pr.price_date ? ' · ' : '') + esc(pr.price_date ? farmDay(pr.price_date) : '') + '</div>'
            : '<div class="np">' + esc(lt('noPriceYet')) + '</div>') + '</div>';
      };
      (crops || []).forEach((c) => { cards += chip(c.crop); });
      (prices || []).forEach((p) => { cards += chip(p.item); });
      if (!cards) return K.empty('leaf', lt('emptyChips'), '<button type="button" class="btn btn-primary farm-btn" onclick="var f=document.querySelector(\'#f-crop\')||document.querySelector(\'#f-item\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">' + esc(lt('addCrop')) + '</button>', 'olive');
      return '<div class="farm-chips">' + cards + '</div>';
    }
    function farmFieldCards(items) {
      if (!items.length) return K.empty('leaf', lt('emptyCrops'), '<button type="button" class="btn btn-primary farm-btn" onclick="var f=document.querySelector(\'#f-crop\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">' + esc(lt('addCrop')) + '</button>', 'olive');
      return '<div class="farm-fields">' + items.map((it, i) => {
        const badge = farmHarvestBadge(it);
        const dLeft = farmDaysUntil(it.harvest_date);
        const hKind = dLeft == null ? 'neutral' : dLeft < 0 ? 'danger' : dLeft === 0 ? 'warn' : dLeft <= 7 ? 'warn' : 'ok';
        return '<article class="farm-field"><div class="ph"><img src="' + FARM_PHOTOS[i % FARM_PHOTOS.length] + '" alt="" loading="lazy">' +
          (badge ? '<span class="badge">🌾 ' + esc(badge) + '</span>' : '') + '</div>' +
          '<div class="bd"><div style="display:flex;gap:10px;align-items:center;margin-bottom:2px">' + K.tile('leaf', 'olive') + '<h4>' + esc(it.crop) + '</h4></div>' +
          (it.field ? '<div class="fld">📍 ' + esc(it.field) + '</div>' : '') +
          '<div class="meta">' + esc(lt('sowing')) + ': <b>' + esc(farmDay(it.sowing_date)) + '</b><br>' +
          esc(lt('harvest')) + ': <b>' + esc(farmDay(it.harvest_date)) + '</b></div>' +
          (badge ? '<div class="crd-chips">' + K.chip(badge, hKind) + '</div>' : '') +
          (it.notes ? '<div class="notes">' + esc(it.notes) + '</div>' : '') +
          '<div style="margin-top:10px"><button class="btn btn-danger btn-sm" data-del="' + it.id + '">' + esc(lt('del')) + '</button></div>' +
          '</div></article>';
      }).join('') + '</div>';
    }
    function fieldRow(label, inner) {
      return '<div class="field"><label>' + esc(label) + '</label>' + inner + '</div>';
    }
    function inp(id, type, val, extra) {
      return '<input id="' + id + '" type="' + type + '" value="' + esc(val || '') + '" ' + (extra || '') + '>';
    }
    function statusSelect(id) {
      const opts = ['open','done','paid','unpaid','pending','applied','interview','rejected','hired','received','planned'];
      return '<select id="' + id + '">' + opts.map((o) => '<option value="' + o + '">' + esc(stLabel(o)) + '</option>').join('') + '</select>';
    }

    /* ================= hub ================= */
    function renderHub(sum) {
      ensureFarmStyle();
      let html = head(lt('sub') === '' ? '' : (LANG === 'bn' ? 'সবার জন্য' : 'For Everyone'), lt('sub'));
      html += '<div class="card"><strong>' + esc(lt('budget30')) + ': </strong>' + esc(fmtMoney(sum ? sum.expenses_30d : 0)) + '</div>';
      html += readAloudBar();
      html += '<div class="grid">';
      TRACKERS.forEach((tr) => {
        const n = sum && sum.counts ? (sum.counts[tr.k] || 0) : 0;
        const farmCls = (tr.k === 'farmer_crop' || tr.k === 'farmer_price') ? ' farm-hub' : '';
        html += '<a class="card' + farmCls + '" style="text-decoration:none;color:inherit" href="javascript:void(0)" data-tr="' + tr.k + '">' +
          '<div style="font-size:1.6rem" aria-hidden="true">' + tr.i + '</div><h3>' + esc(LANG === 'bn' ? tr.bn : tr.en) + '</h3>' +
          '<p class="muted">' + esc(String(n)) + ' ' + esc(LANG === 'bn' ? 'টি লেখা' : 'entries') + '</p></a>';
      });
      html += '</div><p class="muted">' + esc(lt('offlineNote')) + '</p>';
      view.innerHTML = html;
      bindReadAloud();
      Array.from(view.querySelectorAll('[data-tr]')).forEach((a) => {
        a.addEventListener('click', () => renderTracker(a.getAttribute('data-tr')));
      });
    }

    /* ================= generic tracker ================= */
    async function renderGeneric(tr) {
      const d = await api('/api/v2/people/logs?kind=' + tr.k + '&limit=100');
      const items = d.items || [];
      let html = '<p><a href="javascript:void(0)" id="bk">' + esc(lt('back')) + '</a></p>';
      html += head(LANG === 'bn' ? tr.bn : tr.en, '');
      if (tr.k === 'homemaker') {
        try { const s = await api('/api/v2/people/summary'); html += '<div class="card"><strong>' + esc(lt('budget30')) + ': </strong>' + esc(fmtMoney(s.expenses_30d)) + '</div>'; } catch (e) {}
      }
      if (tr.k === 'offline') html += '<div class="card">' + esc(lt('offlineNote')) + '</div>';
      html += '<div class="card"><form id="f">' +
        fieldRow(lt('title'), inp('f-title', 'text', '')) +
        '<div class="field-row">' +
        fieldRow(lt('amount'), inp('f-amount', 'number', '', 'min="0" step="any"')) +
        fieldRow(lt('date'), inp('f-date', 'date', today())) + '</div>' +
        fieldRow(lt('status'), statusSelect('f-status')) +
        (tr.d1 ? fieldRow(tr.d1, inp('f-d1', 'text', '')) : '') +
        (tr.d2 ? fieldRow(tr.d2, inp('f-d2', 'text', '')) : '') +
        fieldRow(lt('notes'), '<textarea id="f-notes"></textarea>') +
        '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form></div>';
      /* fix round 2 sections: 603 work board, 613 skill paths,
         621 benefits, 626 disability help */
      if (tr.k === 'labourer') {
        ensureFarmStyle();
        html += '<div class="card farm-accent" id="wbsec"><h3>' + esc(lt('workBoard')) + '</h3>' +
          '<form id="wbf">' +
          fieldRow(lt('title'), inp('wb-title', 'text', '')) +
          '<div class="field-row">' + fieldRow(lt('workType'), inp('wb-type', 'text', '')) + fieldRow(lt('area'), inp('wb-area', 'text', '')) + '</div>' +
          '<div class="field-row">' + fieldRow(lt('wage'), inp('wb-wage', 'text', '')) + fieldRow(lt('contact'), inp('wb-contact', 'text', '')) + '</div>' +
          '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form>' +
          '<div id="wblist"></div></div>';
      }
      if (tr.k === 'jobseeker') {
        html += '<div class="card" id="spsec"><h3>' + esc(lt('skillPaths')) + '</h3><div id="splist"></div><div id="spdetail"></div></div>';
      }
      if (tr.k === 'single_mother') {
        html += '<div class="card" id="bensec"><h3>' + esc(lt('benefits')) + '</h3><div id="benlist"></div></div>';
      }
      if (tr.k === 'disabled_child_parent') {
        html += '<div class="card" id="dissec"><h3>' + esc(lt('disabilityHelp')) + '</h3><div id="dislist"></div></div>';
      }
      html += '<div id="list">' + listHtml(items, (it) =>
        '<strong>' + esc(it.title) + '</strong> <span class="muted">' + esc(it.log_date || '') + ' · ' + esc(stLabel(it.status)) + '</span>' +
        (it.amount != null ? '<div>' + esc(fmtMoney(it.amount)) + '</div>' : '') +
        (it.detail1 ? '<div>' + esc(tr.d1 || '') + ': ' + esc(it.detail1) + '</div>' : '') +
        (it.detail2 ? '<div>' + esc(tr.d2 || '') + ': ' + esc(it.detail2) + '</div>' : '') +
        (it.notes ? '<div class="muted">' + esc(it.notes) + '</div>' : '')) + '</div>';
      view.innerHTML = html;
      view.querySelector('#bk').addEventListener('click', () => init());
      view.querySelector('#f').addEventListener('submit', async (e) => {
        e.preventDefault();
        await api('/api/v2/people/logs', {method: 'POST', body: JSON.stringify({
          kind: tr.k, title: view.querySelector('#f-title').value,
          amount: view.querySelector('#f-amount').value === '' ? null : Number(view.querySelector('#f-amount').value),
          log_date: view.querySelector('#f-date').value,
          status: view.querySelector('#f-status').value,
          notes: view.querySelector('#f-notes').value,
          detail1: tr.d1 ? view.querySelector('#f-d1').value : '',
          detail2: tr.d2 ? view.querySelector('#f-d2').value : ''})});
        toast(lt('saved')); renderGeneric(tr);
      });
      bindDeletes('/api/v2/people/logs', () => renderGeneric(tr));

      /* ---- 603 work board ---- */
      const wbsec = view.querySelector('#wbsec');
      if (wbsec) {
        const loadBoard = async () => {
          const d = await api('/api/v2/people/work-board?limit=50');
          view.querySelector('#wblist').innerHTML =
            '<p class="muted">' + esc(LANG === 'bn' ? d.note_bn : d.note_en) + '</p>' +
            ((d.items || []).length ? (d.items || []).map((it) =>
              '<div class="card card-flat"><strong>' + esc(it.title) + '</strong> <span class="muted">' + esc(it.area || '') + ' · ' + esc(it.work_type || '') + '</span>' +
              '<div>' + esc(lt('wage')) + ': ' + esc(it.wage || '—') + ' · ' + esc(lt('contact')) + ': ' + esc(it.contact || '—') + '</div>' +
              '<div class="muted">' + esc(lt('postedBy')) + ': ' + esc(it.poster_name || '') + '</div>' +
              (it.is_mine ? '<div style="margin-top:8px"><button class="btn btn-danger btn-sm" data-wbdel="' + it.id + '">' + esc(lt('del')) + '</button></div>' : '') +
              '</div>').join('') : '<p class="empty">' + esc(lt('empty')) + '</p>');
          Array.from(view.querySelectorAll('[data-wbdel]')).forEach((b) => {
            b.addEventListener('click', async () => {
              if (!confirm(lt('confirmDel'))) return;
              await api('/api/v2/people/work-board/' + b.getAttribute('data-wbdel'), {method: 'DELETE'});
              toast(lt('deleted')); loadBoard();
            });
          });
        };
        loadBoard();
        view.querySelector('#wbf').addEventListener('submit', async (e) => {
          e.preventDefault();
          await api('/api/v2/people/work-board', {method: 'POST', body: JSON.stringify({
            title: view.querySelector('#wb-title').value,
            work_type: view.querySelector('#wb-type').value,
            area: view.querySelector('#wb-area').value,
            wage: view.querySelector('#wb-wage').value,
            contact: view.querySelector('#wb-contact').value})});
          toast(lt('saved')); loadBoard();
        });
      }
      /* ---- 613 skill paths ---- */
      const spsec = view.querySelector('#spsec');
      if (spsec) {
        const d = await api('/api/v2/people/skill-paths');
        view.querySelector('#splist').innerHTML =
          '<p class="muted">' + esc(LANG === 'bn' ? d.note_bn : d.note_en) + '</p>' +
          (d.items || []).map((p) =>
            '<div class="card card-flat"><a href="javascript:void(0)" data-sp="' + p.id + '"><strong>' +
            esc(LANG === 'bn' ? p.title_bn : p.title_en) + '</strong></a><div class="muted">' +
            esc(LANG === 'bn' ? p.goal_bn : p.goal_en) + '</div></div>').join('');
        Array.from(view.querySelectorAll('[data-sp]')).forEach((a) => {
          a.addEventListener('click', async () => {
            const pd = await api('/api/v2/people/skill-paths/' + a.getAttribute('data-sp'));
            const p = pd.item;
            view.querySelector('#spdetail').innerHTML =
              '<div class="card card-flat"><h3>' + esc(LANG === 'bn' ? p.title_bn : p.title_en) + '</h3>' +
              '<ol>' + p.steps.map((s) => '<li>' + esc(LANG === 'bn' ? s.bn : s.en) + '</li>').join('') + '</ol>' +
              '<p class="muted">' + esc(LANG === 'bn' ? pd.note_bn : pd.note_en) + '</p></div>';
          });
        });
      }
      /* ---- 621 benefits ---- */
      const bensec = view.querySelector('#bensec');
      if (bensec) {
        const d = await api('/api/v2/people/benefits');
        view.querySelector('#benlist').innerHTML =
          '<p class="muted">' + esc(LANG === 'bn' ? d.note_bn : d.note_en) + '</p>' +
          (d.items || []).map((b) =>
            '<div class="card card-flat"><strong>' + esc(LANG === 'bn' ? b.name_bn : b.name_en) + '</strong>' +
            '<div>' + esc(LANG === 'bn' ? b.for_bn : b.for_en) + '</div>' +
            '<div class="muted">' + esc(LANG === 'bn' ? b.office_bn : b.office_en) + '</div></div>').join('');
      }
      /* ---- 626 disability help ---- */
      const dissec = view.querySelector('#dissec');
      if (dissec) {
        const d = await api('/api/v2/people/disability-help');
        view.querySelector('#dislist').innerHTML =
          '<ol>' + (d.steps || []).map((s) => '<li>' + esc(LANG === 'bn' ? s.bn : s.en) + '</li>').join('') + '</ol>' +
          '<p><strong>' + esc(LANG === 'bn' ? d.institution_bn : d.institution_en) + '</strong></p>' +
          '<p class="muted">' + esc(LANG === 'bn' ? d.note_bn : d.note_en) + '</p>';
      }
    }

    /* ================= dedicated trackers ================= */
    async function renderCrops(tr) {
      ensureFarmStyle();
      const d = await api('/api/v2/people/crops?limit=100');
      const crops = d.items || [];
      let prices = [];
      try { const pd = await api('/api/v2/people/prices?limit=100'); prices = pd.items || []; } catch (e) { prices = []; }
      const w = await farmWeather();
      let html = '<p><a class="farm-back" href="javascript:void(0)" id="bk">' + esc(lt('back')) + '</a></p>';
      html += '<div class="farm-wrap">';
      html += farmHero('farmHeroTitle', 'farmHeroSub', '/static/img/farm-hero-sunlit.jpg', crops, prices);
      html += farmWxHtml(w);
      html += '<section class="farm-sec"><h3>🌾 ' + esc(lt('commodities')) + '</h3>' +
        '<p class="farm-sec-note">' + esc(lt('userEntered')) + '</p>' + farmChipsHtml(crops, prices) + '</section>';
      html += '<section class="farm-sec"><h3>🌱 ' + esc(lt('myFields')) + '</h3>' +
        '<p class="farm-sec-note">' + esc(lt('photoNote')) + '</p>' + farmFieldCards(crops) + '</section>';
      html += '<section class="farm-sec"><div class="crd farm-form">' + K.cardHead('plus', lt('addCrop'), null, null, 'olive') + '<div class="crd-body"><form id="f">' +
        fieldRow(lt('crop'), inp('f-crop', 'text', '')) +
        fieldRow(lt('field'), inp('f-field', 'text', '')) +
        '<div class="field-row">' + fieldRow(lt('sowing'), inp('f-sow', 'date', '')) + fieldRow(lt('harvest'), inp('f-har', 'date', '')) + '</div>' +
        fieldRow(lt('notes'), '<textarea id="f-notes"></textarea>') +
        '<button class="btn btn-primary farm-btn" type="submit">' + esc(lt('save')) + '</button></form></div></div></section>';
      /* 601 symptom checker — typed symptoms only, general guidance */
      html += '<section class="farm-sec"><div class="crd farm-form">' + K.cardHead('search', LANG === 'bn' ? 'রোগের লক্ষণ দেখুন' : 'Check crop symptoms', null, null, 'olive') + '<div class="crd-body">' +
        '<div class="field-row"><input id="sym" type="text" placeholder="' + esc(lt('symptomPh')) + '" style="flex:1">' +
        '<button class="btn btn-primary farm-btn" id="symbtn">' + esc(lt('checkSymptoms')) + '</button></div>' +
        '<div id="symres"></div></div></div></section>';
      html += '<p class="farm-credit">' + esc(lt('photoNote')) + '</p>';
      html += '</div>';
      view.innerHTML = html;
      view.querySelector('#bk').addEventListener('click', () => init());
      view.querySelector('#symbtn').addEventListener('click', async () => {
        const q = view.querySelector('#sym').value.trim();
        const d = await api('/api/v2/people/crop-advice?symptoms=' + encodeURIComponent(q));
        const box = view.querySelector('#symres');
        const note = LANG === 'bn' ? d.note_bn : d.note_en;
        if (d.no_match) {
          box.innerHTML = K.empty('search', LANG === 'bn' ? d.message_bn : d.message_en, '', 'olive') + '<p class="muted">' + esc(note) + '</p>';
          return;
        }
        box.innerHTML = '<div class="crd"><div class="crd-body">' + (d.matched || []).map((m) =>
          '<div class="crd-row">' + K.tile('leaf', 'olive') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(LANG === 'bn' ? m.symptom_bn : m.symptom_en) + '</div>' +
          '<div class="crd-row-s">' + esc(LANG === 'bn' ? m.cause_bn : m.cause_en) + '</div>' +
          '<div class="crd-row-s">' + esc(LANG === 'bn' ? m.advice_bn : m.advice_en) + '</div></div></div>').join('') + '</div></div>' +
          '<p class="muted">' + esc(note) + '</p>';
      });
      view.querySelector('#f').addEventListener('submit', async (e) => {
        e.preventDefault();
        await api('/api/v2/people/crops', {method: 'POST', body: JSON.stringify({
          crop: view.querySelector('#f-crop').value, field: view.querySelector('#f-field').value,
          sowing_date: view.querySelector('#f-sow').value || null,
          harvest_date: view.querySelector('#f-har').value || null,
          notes: view.querySelector('#f-notes').value})});
        toast(lt('saved')); renderCrops(tr);
      });
      bindDeletes('/api/v2/people/crops', () => renderCrops(tr));
    }

    async function renderPrices(tr) {
      ensureFarmStyle();
      const d = await api('/api/v2/people/prices?limit=100');
      const prices = d.items || [];
      let crops = [];
      try { const cd = await api('/api/v2/people/crops?limit=100'); crops = cd.items || []; } catch (e) { crops = []; }
      const w = await farmWeather();
      let html = '<p><a class="farm-back" href="javascript:void(0)" id="bk">' + esc(lt('back')) + '</a></p>';
      html += '<div class="farm-wrap">';
      html += farmHero('farmPriceHeroTitle', 'farmPriceHeroSub', '/static/img/farm-rice-blond.jpg', crops, prices);
      html += farmWxHtml(w);
      html += '<section class="farm-sec"><h3>🌾 ' + esc(lt('commodities')) + '</h3>' +
        '<p class="farm-sec-note">' + esc(lt('userEntered')) + '</p>' + farmChipsHtml(crops, prices) + '</section>';
      html += '<section class="farm-sec"><div class="crd farm-form">' + K.cardHead('plus', lt('addPrice'), null, null, 'olive') + '<div class="crd-body"><form id="f">' +
        fieldRow(lt('item'), inp('f-item', 'text', '')) +
        fieldRow(lt('market'), inp('f-market', 'text', '')) +
        '<div class="field-row">' + fieldRow(lt('price'), inp('f-price', 'number', '', 'min="0" step="any" required')) + fieldRow(lt('unit'), inp('f-unit', 'text', '')) + '</div>' +
        fieldRow(lt('date'), inp('f-date', 'date', today())) +
        '<button class="btn btn-primary farm-btn" type="submit">' + esc(lt('save')) + '</button></form></div></div></section>';
      html += '<section class="farm-sec"><h3>💰 ' + esc(lt('priceList')) + '</h3>' +
        '<p class="farm-sec-note">' + esc(lt('userEntered')) + '</p>';
      if (!prices.length) {
        html += K.empty('money', lt('emptyPrices'), '<button type="button" class="btn btn-primary farm-btn" onclick="var f=document.querySelector(\'#f-item\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">' + esc(lt('addPrice')) + '</button>', 'olive');
      } else {
        html += '<div class="crd"><div class="crd-body">' + prices.map((it) =>
          '<div class="crd-row">' + K.tile('tag', 'olive') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(it.item) + '</div>' +
          '<div class="crd-row-s">' + esc(it.market || '') + ' · ' + esc(farmDay(it.price_date)) + '</div>' +
          '<div class="crd-row-s">' + esc(lt('userEntered')) + '</div></div>' +
          '<div class="crd-row-side"><span style="font-size:1.15rem;font-weight:800;color:#556B2F">' + esc(fmtMoney(it.price)) + (it.unit ? ' / ' + esc(it.unit) : '') + '</span>' +
          '<button class="btn btn-danger btn-sm" data-del="' + it.id + '">' + esc(lt('del')) + '</button></div></div>').join('') + '</div></div>';
      }
      html += '</section>';
      html += '<p class="farm-credit">' + esc(lt('photoNote')) + '</p>';
      html += '</div>';
      view.innerHTML = html;
      view.querySelector('#bk').addEventListener('click', () => init());
      view.querySelector('#f').addEventListener('submit', async (e) => {
        e.preventDefault();
        await api('/api/v2/people/prices', {method: 'POST', body: JSON.stringify({
          item: view.querySelector('#f-item').value, market: view.querySelector('#f-market').value,
          price: Number(view.querySelector('#f-price').value),
          unit: view.querySelector('#f-unit').value,
          price_date: view.querySelector('#f-date').value || null})});
        toast(lt('saved')); renderPrices(tr);
      });
      bindDeletes('/api/v2/people/prices', () => renderPrices(tr));
    }

    async function renderCheckins(tr) {
      const st = await api('/api/v2/people/checkins/status');
      const d = await api('/api/v2/people/checkins?limit=100');
      let html = '<p><a href="javascript:void(0)" id="bk">' + esc(lt('back')) + '</a></p>' + head(LANG === 'bn' ? tr.bn : tr.en, '');
      html += st.missed_alert
        ? '<div class="error-box">' + esc(lt('missed')) + '</div>'
        : '<div class="success-box">' + esc(lt('checkinToday')) + '</div>';
      html += '<div class="card"><form id="f"><input type="hidden" id="f-date" value="' + today() + '">' +
        '<div class="field-row"><button class="btn btn-primary" type="submit" data-st="ok">' + esc(lt('checkinBtn')) + '</button>' +
        '<button class="btn btn-outline" type="button" id="noans">' + esc(lt('checkinNo')) + '</button></div>' +
        fieldRow(lt('notes'), '<textarea id="f-notes"></textarea>') + '</form></div>';
      html += '<div id="list">' + listHtml(d.items || [], (it) =>
        '<strong>' + esc(it.check_date) + '</strong> — ' + esc(it.status === 'ok' ? lt('checkinBtn') : lt('checkinNo')) +
        (it.note ? '<div class="muted">' + esc(it.note) + '</div>' : '')) + '</div>';
      view.innerHTML = html;
      view.querySelector('#bk').addEventListener('click', () => init());
      const save = async (status) => {
        await api('/api/v2/people/checkins', {method: 'POST', body: JSON.stringify({
          check_date: today(), status: status, note: view.querySelector('#f-notes').value})});
        toast(lt('saved')); renderCheckins(tr);
      };
      view.querySelector('#f').addEventListener('submit', (e) => { e.preventDefault(); save('ok'); });
      view.querySelector('#noans').addEventListener('click', () => save('no_answer'));
      bindDeletes('/api/v2/people/checkins', () => renderCheckins(tr));
    }

    async function renderSettings(tr) {
      const s = await api('/api/v2/people/settings');
      const it = s.item || {};
      let html = '<p><a href="javascript:void(0)" id="bk">' + esc(lt('back')) + '</a></p>' + head(LANG === 'bn' ? tr.bn : tr.en, '');
      html += '<p class="muted">' + esc(lt('settingsNote')) + '</p><div class="card"><form id="f">';
      [['large_text', lt('largeText')], ['high_contrast', lt('highContrast')], ['voice_first', lt('voiceFirst')]].forEach(([k, label]) => {
        html += '<div class="check-row"><input type="checkbox" id="f-' + k + '"' + (it[k] ? ' checked' : '') + '><label for="f-' + k + '">' + esc(label) + '</label></div>';
      });
      html += '<button class="btn btn-primary" type="submit">' + esc(lt('apply')) + '</button></form></div>';
      html += readAloudBar();
      view.innerHTML = html;
      bindReadAloud();
      view.querySelector('#bk').addEventListener('click', () => init());
      view.querySelector('#f').addEventListener('submit', async (e) => {
        e.preventDefault();
        const payload = {};
        ['large_text', 'high_contrast', 'voice_first'].forEach((k) => { payload[k] = view.querySelector('#f-' + k).checked ? 1 : 0; });
        const r = await api('/api/v2/people/settings', {method: 'PUT', body: JSON.stringify(payload)});
        applyA11y(r.item); toast(lt('saved'));
      });
    }

    async function renderVoice(tr) {
      let html = '<p><a href="javascript:void(0)" id="bk">' + esc(lt('back')) + '</a></p>' + head(LANG === 'bn' ? tr.bn : tr.en, '');
      html += '<div class="card"><button class="btn btn-primary btn-block" id="vbtn" style="font-size:1.2rem;padding:16px">' + esc(lt('voiceBtn')) + '</button>' +
        '<p class="muted" id="vstat"></p>' +
        '<form id="f">' + fieldRow(lt('title'), inp('f-title', 'text', '')) +
        fieldRow(lt('amount'), inp('f-amount', 'number', '', 'min="0" step="any"')) +
        fieldRow(lt('date'), inp('f-date', 'date', today())) +
        fieldRow(lt('notes'), '<textarea id="f-notes"></textarea>') +
        '<button class="btn btn-primary btn-block" type="submit">' + esc(lt('save')) + '</button></form></div><div id="list"></div>';
      view.innerHTML = html;
      view.querySelector('#bk').addEventListener('click', () => init());
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      const stat = view.querySelector('#vstat');
      view.querySelector('#vbtn').addEventListener('click', () => {
        if (!SR) { stat.textContent = lt('voiceNo'); return; }
        const rec = new SR(); rec.lang = LANG === 'bn' ? 'bn-BD' : 'en-US';
        rec.interimResults = false; stat.textContent = lt('voiceListening');
        rec.onresult = (ev) => {
          const txt = ev.results[0][0].transcript;
          view.querySelector('#f-title').value = txt; stat.textContent = lt('voiceDone') + ': ' + txt;
        };
        rec.onerror = () => { stat.textContent = lt('voiceNo'); };
        rec.start();
      });
      view.querySelector('#f').addEventListener('submit', async (e) => {
        e.preventDefault();
        await api('/api/v2/people/logs', {method: 'POST', body: JSON.stringify({
          kind: 'voice_only', title: view.querySelector('#f-title').value,
          amount: view.querySelector('#f-amount').value === '' ? null : Number(view.querySelector('#f-amount').value),
          log_date: view.querySelector('#f-date').value, status: 'done',
          notes: view.querySelector('#f-notes').value, detail1: '', detail2: ''})});
        toast(lt('saved')); renderVoice(tr);
      });
      const d = await api('/api/v2/people/logs?kind=voice_only&limit=50');
      view.querySelector('#list').innerHTML = listHtml(d.items || [], (it) =>
        '<strong>' + esc(it.title) + '</strong> <span class="muted">' + esc(it.log_date || '') + '</span>' +
        (it.amount != null ? '<div>' + esc(fmtMoney(it.amount)) + '</div>' : ''));
      bindDeletes('/api/v2/people/logs', () => renderVoice(tr));
    }

    async function renderPregnancy(tr) {
      const d = await api('/api/v2/people/pregnancy');
      const it = d.item;
      let html = '<p><a href="javascript:void(0)" id="bk">' + esc(lt('back')) + '</a></p>' + head(LANG === 'bn' ? tr.bn : tr.en, '');
      html += '<p class="muted">' + esc(lt('generalInfo')) + '</p>';
      if (it) {
        html += '<div class="card"><strong>' + esc(lt('week')) + ': ' + esc(String(it.week)) + '</strong><br>' +
          esc(lt('due')) + ': ' + esc(it.due_date) + '<p>' + esc(it.info || '') + '</p>' +
          '<button class="btn btn-danger btn-sm" id="pdel">' + esc(lt('del')) + '</button></div>';
      }
      html += '<div class="card"><form id="f">' + fieldRow(lt('lmp'), inp('f-lmp', 'date', it ? it.lmp_date : '')) +
        fieldRow(lt('notes'), '<textarea id="f-notes">' + esc(it ? it.notes : '') + '</textarea>') +
        '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form></div>';
      view.innerHTML = html;
      view.querySelector('#bk').addEventListener('click', () => init());
      view.querySelector('#f').addEventListener('submit', async (e) => {
        e.preventDefault();
        await api('/api/v2/people/pregnancy', {method: 'POST', body: JSON.stringify({
          lmp_date: view.querySelector('#f-lmp').value,
          notes: view.querySelector('#f-notes').value})});
        toast(lt('saved')); renderPregnancy(tr);
      });
      const pd = view.querySelector('#pdel');
      if (pd) pd.addEventListener('click', async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/people/pregnancy', {method: 'DELETE'}); renderPregnancy(tr);
      });
    }

    async function renderNewcomer(tr) {
      let html = '<p><a href="javascript:void(0)" id="bk">' + esc(lt('back')) + '</a></p>' + head(LANG === 'bn' ? tr.bn : tr.en, '');
      html += '<div class="card"><div class="field-row"><input id="pq" type="text" placeholder="' + esc(lt('placesPh')) + '" style="flex:1"><button class="btn btn-primary" id="psearch">' + esc(lt('search')) + '</button></div><div id="plist"></div></div>';
      html += '<div id="logsec"></div>';
      view.innerHTML = html;
      view.querySelector('#bk').addEventListener('click', () => init());
      const doSearch = async () => {
        const q = view.querySelector('#pq').value.trim();
        const d = await api('/api/v2/people/places?q=' + encodeURIComponent(q) + '&limit=20');
        view.querySelector('#plist').innerHTML = (d.items || []).length
          ? (d.items || []).map((p) => '<div class="card card-flat"><strong>' + esc(LANG === 'bn' ? p.name_bn : p.name_en) + '</strong> <span class="muted">' + esc(p.district || '') + ' · ' + esc(p.category || '') + (p.coords_verified ? '' : ' · ' + esc(lt('coordsNo'))) + '</span></div>').join('')
          : '<p class="empty">' + esc(lt('empty')) + '</p>';
      };
      view.querySelector('#psearch').addEventListener('click', doSearch);
      doSearch();
      /* newcomer checklist via generic logs */
      const sec = view.querySelector('#logsec');
      sec.innerHTML = '<div class="card"><h3>' + esc(LANG === 'bn' ? 'আমার চেকলিস্ট' : 'My checklist') + '</h3><form id="f">' +
        fieldRow(lt('title'), inp('f-title', 'text', '')) +
        fieldRow(lt('status'), statusSelect('f-status')) +
        '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="list"></div></div>';
      const loadList = async () => {
        const d = await api('/api/v2/people/logs?kind=newcomer&limit=50');
        sec.querySelector('#list').innerHTML = listHtml(d.items || [], (it) =>
          '<strong>' + esc(it.title) + '</strong> <span class="muted">' + esc(stLabel(it.status)) + '</span>');
        bindDeletes('/api/v2/people/logs', () => renderNewcomer(tr));
      };
      sec.querySelector('#f').addEventListener('submit', async (e) => {
        e.preventDefault();
        await api('/api/v2/people/logs', {method: 'POST', body: JSON.stringify({
          kind: 'newcomer', title: sec.querySelector('#f-title').value,
          log_date: today(), status: sec.querySelector('#f-status').value,
          notes: '', detail1: '', detail2: ''})});
        toast(lt('saved')); loadList();
      });
      loadList();
    }

    function renderTracker(key) {
      const tr = byKey(key);
      if (!tr) return init();
      const fn = {crops: renderCrops, prices: renderPrices, checkins: renderCheckins,
        settings: renderSettings, voice: renderVoice, pregnancy: renderPregnancy,
        newcomer: renderNewcomer}[tr.special] || renderGeneric;
      view.innerHTML = '<p class="empty">' + esc('…') + '</p>';
      fn(tr).catch((e) => { view.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; });
    }

    async function init() {
      view.innerHTML = '<p class="empty">…</p>';
      try {
        const s = await api('/api/v2/people/summary');
        renderHub(s);
      } catch (e) {
        view.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>';
      }
    }
    init();
  }
};
