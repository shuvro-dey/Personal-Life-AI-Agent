'use strict';
/* Map of Bangladesh — feature 633. Pixel-accurate rebuild (master prompt,
   Shuvro 2026-12-04 01:23): the page is visually identical to ASSET 3
   (workspace/user/files/1000097338_3_muor.jpg). ASSET 3 overrides everything.
   Real data only: GADM 4.1 level-2 boundaries (data/bd-districts.geojson),
   the app's own 192-place list, Open-Meteo weather via the app's own
   /api/v2/weather/current endpoint, AI answers via /api/ai/chat.
   3D map: real Three.js ExtrudeGeometry per district (vendored in
   app/static/vendor/three.min.js — never a CDN), perspective camera tilted
   ~42° and rotated ~15°, glossy clearcoat tops, darker side walls, white
   (Tilt is 42°, not the prompt's 50-55°: ASSET 3's map has a visibly
   taller projected aspect (~1.6) than a 52° tilt gives (~1.9), and
   ASSET 3 overrides the prompt.)
   DEFAULT is FLAT (Shuvro 2026-12-04 14:24: "the map is at an angle,
   straighten it"): the map opens straight, north-up, top-down — tilt 0 /
   rotZ 0 / zero extrusion. The 3D button restores the tilted view
   (42° / 15°); drag and reset keep working in both modes.
   boundaries. SVG fallback (same data, same colours) if WebGL/THREE is
   unavailable — never a static image. Live tree only; no backend changes. */
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["map"] = {
  group_bn: "ভ্রমণ", group_en: "Travel",
  title_bn: "মানচিত্র", title_en: "Map", icon: "🗺",
  render: async function (parts) {
    const view = document.getElementById('view');
    view.classList.add('view-wide');
    /* Map-page chrome: the hashchange hook removes it on any other route. */
    document.body.classList.add('mp-on');
    if (window.__mpDispose) { try { window.__mpDispose(); } catch (e) {} window.__mpDispose = null; }
    if (!window.__mpHashHook) {
      window.__mpHashHook = true;
      window.addEventListener('hashchange', () => {
        if (!location.hash.startsWith('#/v2/map')) {
          document.body.classList.remove('mp-on');
          if (window.__mpDispose) { try { window.__mpDispose(); } catch (e) {} window.__mpDispose = null; }
          restoreChrome();
        }
      });
    }
    /* ---- ASSET 3 chrome tweaks, restored on leave (see restoreChrome) ---- */
    const langBtn = document.getElementById('lang-toggle');
    const themeBtn = document.getElementById('theme-toggle');
    const _origLang = langBtn ? langBtn.textContent : '';
    const _origTheme = themeBtn ? themeBtn.innerHTML : '';
    function restoreChrome() {
      if (langBtn) langBtn.textContent = _origLang;
      if (themeBtn) { themeBtn.innerHTML = _origTheme; themeBtn.classList.remove('mp-moon'); }
      if (window.__mpLangObs) { window.__mpLangObs.disconnect(); window.__mpLangObs = null; }
    }
    window.__mpRestoreChrome = restoreChrome;
    if (langBtn) langBtn.textContent = (LANG === 'bn' ? 'English' : 'বাংলা') + ' ⌄';
    /* The app's own top-bar sync rewrites the lang toggle after render;
       keep ASSET 3's label while on the map page. */
    if (langBtn && window.MutationObserver) {
      if (window.__mpLangObs) window.__mpLangObs.disconnect();
      const want = (LANG === 'bn' ? 'English' : 'বাংলা') + ' ⌄';
      window.__mpLangObs = new MutationObserver(() => {
        if (document.body.classList.contains('mp-on') && langBtn.textContent !== want)
          langBtn.textContent = want;
      });
      window.__mpLangObs.observe(langBtn, { childList: true, characterData: true, subtree: true });
    }
    if (themeBtn) {
      themeBtn.classList.add('mp-moon');
      themeBtn.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11z" fill="#fff"/></svg>';
    }

    const L = {
      bn: {
        pageTitle: "বাংলাদেশের মানচিত্র",
        sub: "বাংলাদেশের ৬৪ জেলা — একদম আসল সীমানা। জেলায় ট্যাপ করলে তার বিখ্যাত জায়গা, আবহাওয়া আর AI-উত্তর পাবেন।",
        searchPh: "জেলার নাম লিখুন — বাংলা বা English…", search: "খুঁজুন",
        flat: "সমতল", threeD: "3D", zoomIn: "বড় করুন", zoomOut: "ছোট করুন", reset: "আবার সাজান",
        all: "সব বিভাগ", districts: "জেলা", divisions: "বিভাগ", places: "বিখ্যাত জায়গা",
        selHint: "মানচিত্রে যেকোনো জেলায় ট্যাপ করুন — তার বিস্তারিত এখানে দেখাবে।",
        noPlaces: "এই জেলার কোনো বিখ্যাত জায়গা এখনো তালিকায় নেই।",
        weather: "আবহাওয়া", askAi: "AI-কে জিজ্ঞেস করুন", askAiQ: "জেলা সম্পর্কে বিস্তারিত বলো",
        notFound: "এই নামে কোনো জেলা পেলাম না। বানান দেখে আবার লিখুন।",
        centroid: "কেন্দ্র", listTitle: "সব জেলা — বিভাগ অনুযায়ী",
        loading: "মানচিত্র আনা হচ্ছে…", loadFail: "মানচিত্রের তথ্য এখন আনা যাচ্ছে না। একটু পরে আবার চেষ্টা করুন।",
        district: "জেলা", division: "বিভাগ",
        showAll: "সব জায়গা দেখুন", showFewer: "কম দেখুন",
        wxNow: "এখনকার আবহাওয়া", wxFail: "আবহাওয়ার তথ্য এখন পাওয়া যাচ্ছে না।",
        aiTitle: "AI উত্তর", aiAsking: "AI উত্তর লিখছে…", aiFail: "AI উত্তর এখন আনা যাচ্ছে না।",
        heroPhoto: "ছবি"
      },
      en: {
        pageTitle: "Map of Bangladesh",
        sub: "All 64 districts of Bangladesh — real boundaries. Tap any district for its famous places, weather and an AI answer.",
        searchPh: "Type a district name — Bangla or English…", search: "Search",
        flat: "Flat", threeD: "3D", zoomIn: "Zoom in", zoomOut: "Zoom out", reset: "Reset view",
        all: "All divisions", districts: "Districts", divisions: "Divisions", places: "Famous places",
        selHint: "Tap any district on the map — its details will show here.",
        noPlaces: "No famous place from this district is listed yet.",
        weather: "Weather", askAi: "Ask the AI", askAiQ: "Tell me in detail about this district",
        notFound: "No district by that name. Check the spelling and try again.",
        centroid: "Centre", listTitle: "All districts — by division",
        loading: "Loading the map…", loadFail: "The map data could not be loaded right now. Please try again in a bit.",
        district: "District", division: "Division",
        showAll: "Show all places", showFewer: "Show fewer",
        wxNow: "Weather now", wxFail: "Weather is unavailable right now.",
        aiTitle: "AI answer", aiAsking: "The AI is writing the answer…", aiFail: "The AI answer could not be loaded right now.",
        heroPhoto: "Photo"
      }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    const fmtN = (n) => LANG === 'bn' ? Number(n).toLocaleString('bn-BD') : String(n);

    /* ---- ASSET 3 division MAP colours (exact) ---- */
    const DIVC = {
      "Dhaka": "#2F80FF", "Chattogram": "#1CC8D8", "Khulna": "#2BE02B",
      "Rajshahi": "#FF9A1F", "Barishal": "#FF2E8A", "Sylhet": "#1FD36B",
      "Rangpur": "#8B3FE8", "Mymensingh": "#FF6A13"
    };
    /* ---- ASSET 3 chip DOT colours (differ slightly from map colours) ---- */
    const CHIPC = {
      "Dhaka": "#2F80FF", "Chattogram": "#2F80FF", "Khulna": "#22C55E",
      "Rajshahi": "#F59E0B", "Barishal": "#EC4899", "Sylhet": "#16A34A",
      "Rangpur": "#7C3AED", "Mymensingh": "#F97316"
    };
    const DIVBN = {
      "Dhaka": "ঢাকা", "Chattogram": "চট্টগ্রাম", "Khulna": "খুলনা",
      "Rajshahi": "রাজশাহী", "Barishal": "বরিশাল", "Sylhet": "সিলেট",
      "Rangpur": "রংপুর", "Mymensingh": "ময়মনসিংহ"
    };
    const CAT = {
      famous_place: ['বিখ্যাত জায়গা', 'Famous place'],
      public_university: ['সরকারি বিশ্ববিদ্যালয়', 'Public university'],
      public_medical_college: ['সরকারি মেডিকেল কলেজ', 'Public medical college'],
      public_hospital: ['সরকারি হাসপাতাল', 'Public hospital'],
      govt_establishment: ['সরকারি প্রতিষ্ঠান', 'Govt establishment'],
      private_institution: ['বেসরকারি প্রতিষ্ঠান', 'Private institution'],
      transport_hub: ['পরিবহন কেন্দ্র', 'Transport hub'],
      cultural_religious: ['সাংস্কৃতিক / ধর্মীয় স্থান', 'Cultural / religious place'],
    };
    const catLabel = (c) => (CAT[c] ? CAT[c][LANG === 'bn' ? 0 : 1] : c);
    /* Hill districts use ASSET 5 as the hero photo (master prompt). */
    const HILL = { bandarban: 1, rangamati: 1, khagrachhari: 1 };
    /* District hero photos (place-photos.json, generated from Wikimedia
       Commons; ASSET 4 for Dhaka, ASSET 5 for hill districts). Loaded
       lazily on first district selection; missing = gradient header.
       NOTE: place-photos.json entries are OBJECTS ({file, title, license,
       source}); the URL is built from .file — returning the raw entry
       would render src="[object Object]". */
    let photoMap = null, photoMapTried = false;
    const loadPhotoMap = async () => {
      if (photoMapTried) return photoMap;
      photoMapTried = true;
      try {
        const r = await fetch('/static/img/map/place-photos.json');
        if (r.ok) photoMap = await r.json();
      } catch (e) { photoMap = null; }
      return photoMap;
    };
    const heroPhotoFor = (id) => {
      if (id === 'dhaka') return '/static/img/map/map-dhaka-lalbagh.jpg';
      if (HILL[id]) return '/static/img/map/map-hills.jpg';
      const e = photoMap && photoMap[id];
      if (e && typeof e === 'object') return e.file ? '/static/img/map/' + e.file : null;
      if (typeof e === 'string') return e;
      return null;
    };

    if (!document.getElementById('mp-style')) {
      const st = document.createElement('style');
      st.id = 'mp-style';
      st.textContent = `
.mp-wrap{max-width:1120px;margin:0 auto}
.mp-hero{position:relative;border-radius:28px;overflow:hidden;margin-bottom:0;background:linear-gradient(110deg,#CFE6FF 0%,#E3F1FF 45%,#D6EBFF 100%)}
.mp-hero-art{position:absolute;right:0;bottom:0;width:30%;height:60%;pointer-events:none;overflow:hidden}
.mp-hero-art img{width:100%;height:100%;object-fit:cover;object-position:right bottom;-webkit-mask-image:linear-gradient(90deg,transparent 0%,rgba(0,0,0,.35) 12%,rgba(0,0,0,.85) 30%,#000 45%),linear-gradient(180deg,transparent 0%,#000 12%);-webkit-mask-composite:source-in;mask-image:linear-gradient(90deg,transparent 0%,rgba(0,0,0,.35) 12%,rgba(0,0,0,0.85) 30%,#000 45%),linear-gradient(180deg,transparent 0%,#000 12%);mask-composite:intersect}
.mp-hero-art::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(200,225,255,.30),rgba(200,225,255,0) 40%),linear-gradient(180deg,transparent 78%,rgba(120,200,90,.28) 100%);pointer-events:none}
.mp-bird{position:absolute;opacity:.7;pointer-events:none;z-index:2}
.mp-bird svg{display:block;width:26px;height:9px}
.mp-bird1{top:52px;right:44%}
.mp-bird2{top:82px;right:49%}
.mp-bird3{top:60px;right:54%}
.mp-hero-body{position:relative;z-index:2;padding:30px 32px 58px}
.mp-hero-top{display:flex;gap:20px;align-items:flex-start}
.mp-hero-ico{flex-shrink:0;width:104px;height:104px;border-radius:24px;background:linear-gradient(135deg,#22C55E 0%,#0E9F4F 100%);border:2px solid rgba(255,255,255,.9);box-shadow:0 14px 30px -8px rgba(21,128,61,.55),inset 0 2px 0 rgba(255,255,255,.45);display:flex;align-items:center;justify-content:center;overflow:hidden}
.mp-hero-ico #mp-hero-sil{display:block;width:78px;height:78px}
.mp-hero-ico #mp-hero-sil svg{width:100%;height:100%}
.mp-hero-txt h1{margin:4px 0 8px;font-size:46px;line-height:1.05;color:#0B1F5C;font-weight:800;letter-spacing:-.01em}
.mp-hero-txt p{margin:0;max-width:640px;font-size:17px;line-height:1.55;color:#33415E}
.mp-hero-rule{display:block;width:70px;height:3px;border-radius:99px;background:#22C55E;margin-top:14px}
.mp-stats{display:flex;gap:14px;margin:-34px 32px 0;max-width:880px;position:relative;z-index:3}
.mp-stat{flex:1;min-width:0;display:flex;align-items:center;gap:12px;padding:14px 16px;border-radius:24px;background:rgba(255,255,255,.72);-webkit-backdrop-filter:blur(18px) saturate(140%);backdrop-filter:blur(18px) saturate(140%);border:1px solid rgba(255,255,255,.9);box-shadow:0 10px 30px rgba(40,100,220,.14),0 2px 6px rgba(40,100,220,.08);position:relative;overflow:hidden;min-height:85px}
.mp-stat-ico{flex-shrink:0;width:40px;height:40px;border-radius:50%;display:flex;align-items:center;justify-content:center;position:relative;z-index:2}
.mp-stat-ico::after{content:"";position:absolute;inset:0;border-radius:50%;background:radial-gradient(circle at 30% 25%,rgba(255,255,255,.55),transparent 55%)}
.mp-stat-tx{display:flex;flex-direction:column;gap:2px;position:relative;z-index:2}
.mp-stat-tx b{font-size:34px;line-height:1;color:#0B1F5C;font-weight:800}
.mp-stat-tx span{font-size:15px;color:#6B7A99;font-weight:500}
.mp-stat-art{position:absolute;top:0;right:0;bottom:0;width:46%;opacity:.9;pointer-events:none;-webkit-mask-image:linear-gradient(90deg,transparent 0%,rgba(0,0,0,.5) 30%,#000 65%),linear-gradient(180deg,#000 55%,transparent 100%);-webkit-mask-composite:source-in;mask-image:linear-gradient(90deg,transparent 0%,rgba(0,0,0,.5) 30%,#000 65%),linear-gradient(180deg,#000 55%,transparent 100%);mask-composite:intersect}
.mp-stat-art svg{display:block;width:100%;height:100%}
.mp-toolbar{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin:26px 0 16px}
.mp-search{flex:1;min-width:280px;position:relative;display:flex}
.mp-search input{flex:1;min-width:0;height:56px;border:1px solid #C7DCF5;border-radius:999px;padding:0 160px 0 48px;font:inherit;font-size:16px;background:#fff;color:#0B1F5C;box-shadow:0 4px 14px rgba(40,100,220,.08)}
.mp-search input::placeholder{color:#6B7A99}
.mp-search input:focus{outline:2px solid #3B8BFF;outline-offset:1px}
.mp-search .mp-search-ico{position:absolute;left:18px;top:50%;transform:translateY(-50%);pointer-events:none;color:#6B7A99}
.mp-search .btn{position:absolute;right:-6px;top:0;height:56px;border-radius:999px;padding:0 26px;background:linear-gradient(135deg,#3B8BFF 0%,#1B5BF0 100%);box-shadow:0 8px 20px rgba(30,100,240,.4);display:inline-flex;align-items:center;gap:8px;font-weight:600}
.mp-seg{display:inline-flex;border:0;border-radius:999px;overflow:hidden;background:#fff;box-shadow:0 4px 14px rgba(40,100,220,.12);padding:4px;gap:2px}
.mp-seg button{border:0;background:transparent;padding:11px 18px;font:inherit;font-size:15px;font-weight:600;color:#0B1F5C;cursor:pointer;border-radius:999px;display:inline-flex;align-items:center;gap:6px}
.mp-seg button.on{background:linear-gradient(135deg,#3B8BFF 0%,#1B5BF0 100%);color:#fff;box-shadow:0 6px 16px rgba(30,100,240,.45)}
.mp-zoom{display:inline-flex;gap:10px}
.mp-zoom button{width:52px;height:52px;border-radius:50%;border:1px solid #fff;background:#fff;color:#0B1F5C;font-size:22px;cursor:pointer;box-shadow:0 6px 16px rgba(40,100,220,.16);display:inline-flex;align-items:center;justify-content:center}
.mp-zoom button:hover{border-color:#3B8BFF;color:#1B5BF0}
.mp-chips{display:flex;flex-wrap:wrap;gap:14px;margin-bottom:18px}
.mp-chip{border:0;background:rgba(255,255,255,.85);color:#0B1F5C;border-radius:22px;padding:0 18px;height:44px;font:inherit;font-size:16px;font-weight:500;cursor:pointer;display:inline-flex;align-items:center;gap:9px;box-shadow:0 4px 12px rgba(40,100,220,.10)}
.mp-chip .dot{width:10px;height:10px;border-radius:50%;display:inline-block;box-shadow:0 0 0 2px rgba(255,255,255,.9),0 1px 3px rgba(0,0,0,.25)}
.mp-chip.on{background:#E6F1FF;border:2px solid #2F7BFF;color:#1B5BF0;font-weight:700;padding:0 16px}
.mp-chip-break{display:none}
@media(min-width:900px){.mp-chip-break{display:block;flex-basis:100%;height:0}}
.mp-grid{display:grid;grid-template-columns:minmax(0,1.62fr) minmax(0,1fr);gap:20px;align-items:start}
@media(max-width:860px){.mp-grid{grid-template-columns:1fr}}
.mp-stage{position:relative;border-radius:30px;overflow:hidden;height:470px;background:#8ec5ee;border:2px solid #8EC5FF;box-shadow:0 0 0 4px rgba(142,197,255,.35),0 0 28px rgba(80,160,255,.45),0 24px 60px -18px rgba(15,42,80,.35)}
.mp-stage-bg{position:absolute;inset:0;background:url(/static/img/map/map-bg-hills.jpg) center 60%/cover no-repeat;filter:brightness(1.15) saturate(1.2) contrast(.95);pointer-events:none;z-index:0}
.mp-wrap .mp-stage::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(190,225,255,.32) 0%,rgba(215,240,255,.18) 45%,rgba(160,215,255,.22) 100%),radial-gradient(340px 190px at 8% 6%,rgba(255,255,255,.65),transparent 70%),radial-gradient(320px 180px at 92% 10%,rgba(255,255,255,.6),transparent 70%);pointer-events:none;z-index:1}
.mp-wrap .mp-stage::after{content:"";position:absolute;left:0;right:0;bottom:0;top:auto;height:55%;background:linear-gradient(180deg,transparent 0%,rgba(120,200,245,.12) 45%,rgba(40,140,230,.35) 100%);pointer-events:none;z-index:1}
.mp-stage .mp-stage-haze{display:none}
.mp-gl{position:absolute;inset:0;z-index:2}
.mp-gl canvas{display:block;width:100%!important;height:100%!important;touch-action:none;cursor:grab}
.mp-gl canvas.dragging{cursor:grabbing}
.mp-tilt{position:absolute;inset:0;z-index:2;transform-origin:50% 100%;transition:transform .6s cubic-bezier(.22,1,.36,1);will-change:transform}
.mp-stage.mode3d .mp-tilt{transform:rotateX(38deg) scale(.94)}
.mp-stage svg.mp-svg{display:block;width:100%;height:100%;touch-action:none;cursor:grab}
.mp-stage svg.mp-svg.dragging{cursor:grabbing}
.mp-ex1{transform:translateY(7px);transition:transform .6s ease}
.mp-ex2{transform:translateY(14px);transition:transform .6s ease}
.mp-stage.mode3d .mp-ex1{transform:translateY(13px)}
.mp-stage.mode3d .mp-ex2{transform:translateY(26px)}
.mp-dist{stroke:#fff;stroke-width:1.4;cursor:pointer;transform-box:fill-box;transform-origin:center;transition:transform .18s ease,filter .18s ease,opacity .25s ease}
.mp-dist:hover{transform:translateY(-4px);filter:drop-shadow(0 7px 9px rgba(15,23,42,.35)) brightness(1.07)}
.mp-dist.sel{stroke:#1D4ED8;stroke-width:2.6;filter:drop-shadow(0 9px 13px rgba(37,99,235,.5))}
.mp-dist.dim{opacity:.16}
.mp-dist.hit{animation:mpPulse 1s ease 2}
@keyframes mpPulse{0%,100%{filter:brightness(1)}50%{filter:brightness(1.35) drop-shadow(0 0 14px rgba(37,99,235,.8))}}
.mp-tip{position:absolute;pointer-events:none;background:rgba(15,23,42,.92);color:#fff;border-radius:10px;padding:7px 11px;font-size:13px;line-height:1.35;box-shadow:0 10px 24px rgba(0,0,0,.3);opacity:0;transition:opacity .12s;z-index:7;max-width:230px}
.mp-tip b{display:block;font-size:14px}
.mp-tip span{opacity:.75;font-size:12px}
.mp-compass{position:absolute;top:16px;right:16px;width:44px;height:44px;border:0;border-radius:50%;padding:0;cursor:pointer;z-index:6;box-shadow:0 8px 20px rgba(15,23,42,.35);background:transparent}
.mp-compass svg{display:block;width:100%;height:100%}
.mp-country{position:absolute;left:16px;bottom:16px;z-index:6;display:inline-flex;align-items:center;gap:8px;border:1px solid var(--border);background:rgba(255,255,255,.94);border-radius:999px;padding:8px 14px;font:inherit;font-size:14px;font-weight:700;color:#0f172a;cursor:pointer;box-shadow:0 8px 20px rgba(15,23,42,.22)}
.mp-country .mp-chev{opacity:.6;font-size:15px;line-height:1}
.mp-full{position:absolute;right:16px;bottom:16px;z-index:6;width:38px;height:38px;border-radius:12px;border:1px solid var(--border);background:rgba(255,255,255,.94);color:#0f172a;cursor:pointer;box-shadow:0 8px 20px rgba(15,23,42,.22);display:flex;align-items:center;justify-content:center}
/* EQUAL HEIGHT (Shuvro 2026-12-04 02:39): the details card is EXACTLY the
   stage height (470px) in every state — default AND district-selected. The
   old min-height let the selected card (photo + 78 places + AI + weather)
   grow to ~2x the map card. Selected-state content now scrolls INSIDE
   .mp-card-body (overflow-y:auto) instead of growing the card. */
.mp-card{background:rgba(255,255,255,.9);border:1px solid var(--border);border-radius:30px;box-shadow:0 10px 30px rgba(40,100,220,.14);padding:0;position:sticky;top:12px;overflow:hidden;height:470px;display:flex;flex-direction:column}
.mp-card h2{margin:0 0 2px;font-size:24px;color:#0B1F5C}
.mp-card .en{color:var(--muted);margin:0 0 10px}
.mp-divchip{display:inline-block;background:var(--accent-soft);color:var(--accent-text);border-radius:999px;padding:4px 12px;font-size:13px;font-weight:700;margin-bottom:12px}
.mp-kv{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.mp-kv div{background:var(--surface-muted);border-radius:12px;padding:8px 12px;font-size:13px}
.mp-kv b{display:block;font-size:16px}
.mp-kv span{color:var(--muted);font-size:12px}
.mp-places{list-style:none;margin:0 0 14px;padding:0;display:flex;flex-direction:column;gap:8px}
.mp-showall{margin:0 0 14px;font-size:13px;padding:8px 14px}
.mp-places li{border:1px solid var(--border);border-radius:12px;padding:9px 12px}
.mp-places b{display:block}
.mp-places span{font-size:12px;color:var(--muted)}
.mp-actions{display:flex;gap:8px;flex-wrap:wrap}
.mp-list details{border:1px solid var(--border);border-radius:16px;background:var(--surface);margin-bottom:10px;overflow:hidden}
.mp-list summary{cursor:pointer;padding:13px 16px;font-weight:700;display:flex;gap:8px;align-items:center;list-style:none}
.mp-list summary::-webkit-details-marker{display:none}
.mp-list summary .cnt{margin-left:auto;background:var(--surface-muted);border-radius:999px;padding:2px 10px;font-size:12px;color:var(--muted)}
.mp-list .chips{display:flex;flex-wrap:wrap;gap:8px;padding:0 16px 14px}
.mp-dchip{border:1px solid var(--border);background:var(--surface-muted);color:var(--text);border-radius:999px;padding:6px 12px;font:inherit;font-size:13px;cursor:pointer}
.mp-dchip:hover{border-color:var(--accent);color:var(--accent-text)}
.mp-dchip.on{background:var(--accent);color:#fff;border-color:var(--accent);font-weight:700}
.mp-notfound{color:#b91c1c;font-size:13px;margin-top:6px}
.mp-empty{border:1px dashed var(--border);border-radius:16px;padding:22px;text-align:center;color:var(--muted)}
.mp-empty2{flex:1;display:flex;flex-direction:column;padding:22px}
.mp-empty2-box{border:2px dashed #BFDBFE;border-radius:24px;padding:30px 20px 22px;text-align:center;background:radial-gradient(300px 120px at 50% 0%,var(--accent-pale),transparent 75%),#fff;flex:0 0 auto}
.mp-empty2-hand{display:block;margin:0 auto 12px}
.mp-empty2-box p{margin:0;font-size:15px;font-weight:600;line-height:1.6;color:#0B1F5C}
.mp-empty2-div{display:flex;align-items:center;gap:10px;margin-top:18px}
.mp-ed-line{flex:1;height:1px;background:linear-gradient(90deg,transparent,#16A34A);opacity:.55}
.mp-ed-line:last-child{background:linear-gradient(90deg,#16A34A,transparent)}
.mp-ed-sil{display:block;width:34px;height:30px;flex-shrink:0}
.mp-ed-sil svg{width:100%;height:100%}
.mp-empty2-land{margin-top:auto;margin-left:-22px;margin-right:-22px;margin-bottom:-22px;height:38%;min-height:150px;position:relative;overflow:hidden;-webkit-mask-image:linear-gradient(180deg,transparent 0%,#000 12%);mask-image:linear-gradient(180deg,transparent 0%,#000 12%)}
.mp-empty2-land svg{display:block;width:100%;height:100%}
.mp-card-body{padding:20px;overflow-y:auto;flex:1 1 auto;min-height:0}
.mp-hero-photo{position:relative;height:190px;overflow:hidden;flex:0 0 auto}
.mp-hero-photo img{width:100%;height:100%;object-fit:cover;display:block}
.mp-hero-photo::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 45%,rgba(11,31,92,.55) 100%)}
.mp-hero-photo .mp-hero-cap{position:absolute;left:16px;right:16px;bottom:12px;z-index:2;color:#fff;font-weight:800;font-size:18px;text-shadow:0 2px 8px rgba(0,0,0,.35)}
.mp-hero-grad{position:relative;height:150px;overflow:hidden;flex:0 0 auto;background:linear-gradient(135deg,#3B8BFF,#1B5BF0 55%,#7C3AED);display:flex;align-items:flex-end}
.mp-hero-grad .mp-hero-cap{position:relative;z-index:2;color:#fff;font-weight:800;font-size:18px;padding:0 16px 12px;text-shadow:0 2px 8px rgba(0,0,0,.3)}
.mp-hero-grad .mp-hero-sil{position:absolute;right:8px;top:8px;width:110px;height:110px;opacity:.28}
.mp-hero-grad .mp-hero-sil svg{width:100%;height:100%}
.mp-wx{display:flex;align-items:center;gap:12px;background:var(--surface-muted);border-radius:14px;padding:10px 14px;margin-bottom:14px}
.mp-wx b{font-size:22px;color:#0B1F5C}
.mp-wx span{font-size:13px;color:var(--muted);display:block}
.mp-ai{border:1px solid var(--border);border-radius:14px;padding:12px 14px;margin-bottom:14px;background:#fff}
.mp-ai h4{margin:0 0 6px;font-size:14px;color:#0B1F5C}
.mp-ai p{margin:0;font-size:14px;line-height:1.6;color:var(--text);white-space:pre-wrap}
.mp-ai .mp-ai-ask{margin-top:10px}
@media(max-width:860px){.mp-grid{grid-template-columns:1fr}.mp-card{position:static;min-height:0;height:auto}.mp-stats{margin:-24px 16px 0}.mp-hero-txt h1{font-size:32px}.mp-stage{height:420px}}
@media(max-width:560px){.mp-stat{min-width:0;padding:10px 12px}.mp-stat-tx b{font-size:24px}.mp-search input{padding-right:130px}.mp-search .btn{padding:0 16px}.mp-hero-ico{width:72px;height:72px}.mp-hero-ico #mp-hero-sil{width:52px;height:52px}}
@media(prefers-reduced-motion:reduce){.mp-tilt,.mp-dist,.mp-ex1,.mp-ex2{transition:none!important}.mp-dist.hit{animation:none!important}}
`;
      document.head.appendChild(st);
    }

    const grad = (hex, pct) => {
      const n = parseInt(hex.slice(1), 16);
      const r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
      const m = (v) => Math.round(v + (255 - v) * pct);
      return `rgb(${m(r)},${m(g)},${m(b)})`;
    };
    const shade = (hex, f) => {
      const n = parseInt(hex.slice(1), 16);
      const r = Math.round(((n >> 16) & 255) * f), g = Math.round(((n >> 8) & 255) * f), b = Math.round((n & 255) * f);
      return `rgb(${r},${g},${b})`;
    };

    /* ---- self-created SVG art (master prompt §D, §G3) ---- */
    const ART = {
      mountains: `<svg viewBox="0 0 120 90" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><defs><linearGradient id="mp-art-b1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#A8D0FF"/><stop offset="1" stop-color="#2F7BFF"/></linearGradient><linearGradient id="mp-art-b2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7FB8FF"/><stop offset="1" stop-color="#1B5BF0"/></linearGradient></defs><path d="M0 90 L0 62 L22 38 L38 58 L52 30 L66 56 L84 40 L104 62 L120 50 L120 90 Z" fill="url(#mp-art-b1)" opacity=".55"/><path d="M0 90 L14 66 L30 78 L48 44 L62 68 L78 16 L92 66 L108 54 L120 70 L120 90 Z" fill="url(#mp-art-b2)"/><path d="M78 16 L88 42 L82 42 L78 30 L74 42 L68 42 Z" fill="#fff" opacity=".35"/></svg>`,
      spire: `<svg viewBox="0 0 120 90" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><defs><linearGradient id="mp-art-g1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#A7F0C5"/><stop offset="1" stop-color="#22C55E"/></linearGradient><linearGradient id="mp-art-g2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6EE7A0"/><stop offset="1" stop-color="#15803D"/></linearGradient></defs><path d="M0 90 L0 70 L28 52 L48 70 L60 18 L72 70 L92 52 L120 70 L120 90 Z" fill="url(#mp-art-g1)" opacity=".6"/><path d="M60 12 L74 90 L60 90 L60 12 Z" fill="url(#mp-art-g2)" opacity=".9"/><path d="M60 12 L68 44 L60 44 Z" fill="#fff" opacity=".3"/><path d="M0 90 L24 72 L44 84 L66 66 L88 82 L104 72 L120 82 L120 90 Z" fill="url(#mp-art-g2)"/></svg>`,
      palace: `<svg viewBox="0 0 120 90" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><defs><linearGradient id="mp-art-p1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#C9B0FA"/><stop offset="1" stop-color="#7C3AED"/></linearGradient></defs><g fill="url(#mp-art-p1)"><rect x="14" y="52" width="92" height="38"/><path d="M60 22 C 46 22 38 34 38 46 L38 52 L82 52 L82 46 C 82 34 74 22 60 22 Z"/><rect x="57" y="8" width="6" height="16"/><circle cx="60" cy="8" r="3"/><path d="M30 40 C 24 40 20 45 20 50 L20 52 L40 52 L40 50 C 40 45 36 40 30 40 Z"/><path d="M90 40 C 84 40 80 45 80 50 L80 52 L100 52 L100 50 C 100 45 96 40 90 40 Z"/><rect x="8" y="30" width="5" height="60"/><circle cx="10.5" cy="28" r="3.4"/><rect x="107" y="30" width="5" height="60"/><circle cx="109.5" cy="28" r="3.4"/><rect x="52" y="66" width="16" height="24" rx="8"/></g><rect x="52" y="66" width="16" height="24" rx="8" fill="#fff" opacity=".28"/></svg>`,
      landscape: `<svg viewBox="0 0 550 200" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><defs><linearGradient id="mp-land-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#DCEBFA"/><stop offset="1" stop-color="#F4F9FF"/></linearGradient><linearGradient id="mp-land-hill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8FE08F"/><stop offset="1" stop-color="#0E9F3E"/></linearGradient><linearGradient id="mp-land-hill2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#A9E8A9"/><stop offset="1" stop-color="#19B34A"/></linearGradient><linearGradient id="mp-land-lake" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#C4E6F8"/><stop offset="1" stop-color="#7FBFE8"/></linearGradient></defs><rect width="550" height="200" fill="url(#mp-land-sky)"/><path d="M0 92 Q110 56 220 84 T550 80 V200 H0 Z" fill="#C9DFF5" opacity=".7"/><g fill="#86A6CE" opacity=".9"><path d="M30 140 L30 96 Q30 78 46 78 L46 96 L64 96 L64 78 Q64 66 74 66 L74 96 L82 96 L82 140 Z"/><path d="M24 140 L24 114 L88 114 L88 140 Z"/></g><g fill="#7494BC" opacity=".95"><path d="M256 140 L275 26 L294 140 Z"/><path d="M268 140 L275 58 L282 140 Z" fill="#A8BDD8"/><path d="M242 140 L275 66 L308 140 Z" fill="#93AECD"/></g><g fill="#86A6CE" opacity=".95"><path d="M462 140 C 446 140 434 126 434 112 L434 106 L490 106 L490 112 C 490 126 478 140 462 140 Z"/><rect x="456" y="82" width="11" height="26"/><circle cx="461" cy="79" r="6"/><rect x="428" y="106" width="8" height="34"/><circle cx="432" cy="103" r="4.5"/><rect x="488" y="106" width="8" height="34"/><circle cx="492" cy="103" r="4.5"/><rect x="452" y="116" width="20" height="22" rx="9"/></g><g fill="#7CB87C"><circle cx="150" cy="128" r="19"/><circle cx="188" cy="134" r="14"/><circle cx="340" cy="130" r="16"/><circle cx="520" cy="126" r="20"/><circle cx="120" cy="134" r="12"/></g><path d="M0 136 Q275 118 550 136 V172 H0 Z" fill="url(#mp-land-lake)"/><path d="M40 150 Q160 140 280 150 T510 150" stroke="#fff" stroke-width="2.5" fill="none" opacity=".55"/><path d="M90 162 Q220 154 380 162" stroke="#fff" stroke-width="2" fill="none" opacity=".4"/><path d="M0 164 Q140 140 290 156 T550 154 V200 H0 Z" fill="url(#mp-land-hill2)"/><path d="M0 182 Q180 158 360 176 T550 174 V200 H0 Z" fill="url(#mp-land-hill)"/></svg>`
    };

    view.innerHTML = `
<div class="mp-wrap">
  <section class="mp-hero" aria-label="${esc(lt('pageTitle'))}">
    <div class="mp-hero-art" aria-hidden="true"><img src="/static/img/map/map-cover.png" alt=""></div>
    <span class="mp-bird mp-bird1" aria-hidden="true"><svg viewBox="0 0 24 8"><path d="M1 6 Q6 1 12 6 Q18 1 23 6" fill="none" stroke="#0f172a" stroke-width="1.6" stroke-linecap="round"/></svg></span>
    <span class="mp-bird mp-bird2" aria-hidden="true"><svg viewBox="0 0 24 8"><path d="M1 6 Q6 1 12 6 Q18 1 23 6" fill="none" stroke="#0f172a" stroke-width="1.6" stroke-linecap="round"/></svg></span>
    <span class="mp-bird mp-bird3" aria-hidden="true"><svg viewBox="0 0 24 8"><path d="M1 6 Q6 1 12 6 Q18 1 23 6" fill="none" stroke="#0f172a" stroke-width="1.6" stroke-linecap="round"/></svg></span>
    <div class="mp-hero-body">
      <div class="mp-hero-top">
        <span class="mp-hero-ico" aria-hidden="true"><span id="mp-hero-sil">🗺</span></span>
        <div class="mp-hero-txt">
          <h1>${esc(lt('pageTitle'))}</h1>
          <p>${esc(lt('sub'))}</p>
          <span class="mp-hero-rule" aria-hidden="true"></span>
        </div>
      </div>
    </div>
  </section>
  <div class="mp-stats">
    <div class="mp-stat"><span class="mp-stat-ico" style="background:#2F7BFF;box-shadow:0 6px 14px -4px rgba(47,123,255,.55)"><svg viewBox="0 0 24 24" width="20" height="20"><path d="M12 2a7 7 0 0 0-7 7c0 5.2 7 13 7 13s7-7.8 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z" fill="#fff"/></svg></span><span class="mp-stat-tx"><b data-count="64" data-count-fmt="${LANG === 'bn' ? 'bn' : 'en'}">0</b><span>${esc(lt('districts'))}</span></span><span class="mp-stat-art">${ART.mountains}</span></div>
    <div class="mp-stat"><span class="mp-stat-ico" style="background:#22C55E;box-shadow:0 6px 14px -4px rgba(34,197,94,.55)"><svg viewBox="0 0 24 24" width="20" height="20"><rect x="3" y="3" width="8" height="8" rx="2" fill="#fff"/><rect x="13" y="3" width="8" height="8" rx="2" fill="#fff" opacity=".85"/><rect x="3" y="13" width="8" height="8" rx="2" fill="#fff" opacity=".85"/><rect x="13" y="13" width="8" height="8" rx="2" fill="#fff" opacity=".7"/></svg></span><span class="mp-stat-tx"><b data-count="8" data-count-fmt="${LANG === 'bn' ? 'bn' : 'en'}">0</b><span>${esc(lt('divisions'))}</span></span><span class="mp-stat-art">${ART.spire}</span></div>
    <div class="mp-stat"><span class="mp-stat-ico" style="background:#7C3AED;box-shadow:0 6px 14px -4px rgba(124,58,237,.55)"><svg viewBox="0 0 24 24" width="20" height="20"><path d="M12 2l2.9 6.3 6.9.8-5.1 4.7 1.4 6.8L12 17.2 5.9 20.6l1.4-6.8L2.2 9.1l6.9-.8z" fill="#fff"/></svg></span><span class="mp-stat-tx"><b data-count="192" data-count-fmt="${LANG === 'bn' ? 'bn' : 'en'}">0</b><span>${esc(lt('places'))}</span></span><span class="mp-stat-art">${ART.palace}</span></div>
  </div>
  <div class="mp-toolbar">
    <div class="mp-search">
      <span class="mp-search-ico" aria-hidden="true"><svg viewBox="0 0 24 24" width="19" height="19"><circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" stroke-width="2.2"/><line x1="16.2" y1="16.2" x2="21" y2="21" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg></span>
      <input id="mp-q" type="search" placeholder="${esc(lt('searchPh'))}" aria-label="${esc(lt('searchPh'))}">
      <button class="btn btn-primary" id="mp-go"><svg viewBox="0 0 24 24" width="17" height="17" style="vertical-align:-3px;margin-right:6px"><circle cx="11" cy="11" r="7" fill="none" stroke="#fff" stroke-width="2.4"/><line x1="16.2" y1="16.2" x2="21" y2="21" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/></svg>${esc(lt('search'))}</button>
    </div>
    <div class="mp-seg" role="group">
      <button id="mp-flat">${esc(lt('flat'))}</button>
      <button id="mp-3d"><svg viewBox="0 0 24 24" width="15" height="15" style="vertical-align:-3px;margin-right:5px"><path d="M12 2.5l8.5 4.8v9.4L12 21.5l-8.5-4.8V7.3L12 2.5zM12 12.2L4.6 8 12 3.8 19.4 8 12 12.2zM12 12.2v8M4.6 8l7.4 4.2M19.4 8L12 12.2" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>${esc(lt('threeD'))}</button>
    </div>
    <div class="mp-zoom">
      <button id="mp-zin" title="${esc(lt('zoomIn'))}" aria-label="${esc(lt('zoomIn'))}">+</button>
      <button id="mp-zout" title="${esc(lt('zoomOut'))}" aria-label="${esc(lt('zoomOut'))}">−</button>
      <button id="mp-zreset" title="${esc(lt('reset'))}" aria-label="${esc(lt('reset'))}"><svg viewBox="0 0 24 24" width="20" height="20" style="vertical-align:-4px"><circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="3" fill="currentColor"/><path d="M12 1.5v3M12 19.5v3M1.5 12h3M19.5 12h3" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button>
    </div>
  </div>
  <div id="mp-nf" class="mp-notfound" hidden></div>
  <div class="mp-chips" id="mp-chips"></div>
  <div class="mp-grid">
    <div class="mp-stage" id="mp-stage" title="${LANG === 'bn' ? 'টান দিয়ে সরান · স্ক্রল করে জুম করুন' : 'Drag to pan · Scroll to zoom'}">
      <div class="mp-stage-bg" aria-hidden="true"></div>
      <div class="mp-gl" id="mp-gl"></div>
      <div class="mp-tilt" id="mp-tilt" hidden><div id="mp-svgbox"><p class="mp-empty" style="margin:40px">${esc(lt('loading'))}</p></div></div>
      <div class="mp-tip" id="mp-tip"></div>
      <button class="mp-compass" id="mp-compass" title="${esc(lt('reset'))}" aria-label="${esc(lt('reset'))}"><svg viewBox="0 0 44 44"><circle cx="22" cy="22" r="21" fill="#10213F" stroke="rgba(255,255,255,.5)"/><text x="22" y="12.5" text-anchor="middle" font-size="10" font-weight="800" fill="#fff">N</text><path d="M22 15 L27 31 L22 27 L17 31 Z" fill="#fff"/></svg></button>
      <button class="mp-country" id="mp-country" title="${esc(lt('reset'))}"><svg viewBox="0 0 30 21" width="22" height="15" aria-hidden="true"><rect width="30" height="21" rx="3" fill="#006A4E"/><circle cx="13.5" cy="10.5" r="6" fill="#F42A41"/></svg><span>Bangladesh</span><span class="mp-chev">⌄</span></button>
      <button class="mp-full" id="mp-full" title="Fullscreen" aria-label="Fullscreen"><svg viewBox="0 0 24 24" width="17" height="17"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
    </div>
    <aside class="mp-card" id="mp-card"><div class="mp-empty2">
      <div class="mp-empty2-box">
        <span class="mp-empty2-hand" aria-hidden="true"><svg viewBox="0 0 64 64" width="52" height="52"><g fill="none" stroke="#1B5BF0" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M32 4v8M17 10l5 6M47 10l-5 6"/><path d="M32 16v14"/><path d="M22 34v-6a4 4 0 0 1 8 0v6"/><path d="M30 34v-8a4 4 0 0 1 8 0v8"/><path d="M38 34v-5a4 4 0 0 1 8 0v9a14 14 0 0 1-14 14h-2a14 14 0 0 1-14-14v-4a4 4 0 0 1 8 0"/></g></svg></span>
        <p>${esc(lt('selHint'))}</p>
        <div class="mp-empty2-div"><span class="mp-ed-line"></span><span id="mp-div-sil" class="mp-ed-sil" aria-hidden="true"></span><span class="mp-ed-line"></span></div>
      </div>
      <div class="mp-empty2-land" aria-hidden="true">${ART.landscape}</div>
    </div></aside>
  </div>
  <h2 style="margin:22px 0 12px">${esc(lt('listTitle'))}</h2>
  <div class="mp-list" id="mp-list"></div>
</div>`;

    /* ---------- data ---------- */
    let districts = [], geo = null;
    try {
      const [d1, d2] = await Promise.all([
        api('/api/v2/map/districts'),
        api('/api/v2/map/geojson')
      ]);
      districts = d1.districts || [];
      geo = d2.geojson;
    } catch (e) {
      document.getElementById('mp-svgbox').innerHTML = '<p class="mp-empty" style="margin:40px">' + esc(lt('loadFail')) + '</p>';
      return;
    }
    if (!districts.length || !geo || !geo.features) {
      document.getElementById('mp-svgbox').innerHTML = '<p class="mp-empty" style="margin:40px">' + esc(lt('loadFail')) + '</p>';
      return;
    }
    const byId = {};
    districts.forEach((d) => { byId[d.id] = d; });

    /* ---------- projection (equirectangular, latitude-corrected) ---------- */
    let minLon = 180, maxLon = -180, minLat = 90, maxLat = -90;
    geo.features.forEach((f) => {
      f.geometry.coordinates.forEach((poly) => poly.forEach((ring) => ring.forEach((pt) => {
        if (pt[0] < minLon) minLon = pt[0];
        if (pt[0] > maxLon) maxLon = pt[0];
        if (pt[1] < minLat) minLat = pt[1];
        if (pt[1] > maxLat) maxLat = pt[1];
      })));
    });
    const W = 1000, KX = W / (maxLon - minLon), KY = KX * 0.915;
    const H = Math.round((maxLat - minLat) * KY);
    const px = (lon) => (lon - minLon) * KX;
    const py = (lat) => (maxLat - lat) * KY;
    const pathOf = (f) => {
      let d = '';
      f.geometry.coordinates.forEach((poly) => {
        poly.forEach((ring) => {
          ring.forEach((pt, i) => {
            d += (i === 0 ? 'M' : 'L') + px(pt[0]).toFixed(1) + ' ' + py(pt[1]).toFixed(1);
          });
          d += 'Z';
        });
      });
      return d;
    };
    const pip = (lon, lat, ring) => {
      let inside = false;
      for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
        const xi = ring[i][0], yi = ring[i][1], xj = ring[j][0], yj = ring[j][1];
        if (((yi > lat) !== (yj > lat)) && (lon < (xj - xi) * (lat - yi) / (yj - yi) + xi)) inside = !inside;
      }
      return inside;
    };
    const districtAt = (lon, lat) => {
      for (const f of geo.features) {
        for (const poly of f.geometry.coordinates) {
          if (pip(lon, lat, poly[0])) return f.properties.id;
        }
      }
      return null;
    };

    /* Same-to-same silhouettes from the REAL boundary data. */
    const silSVG = (fill) => '<svg viewBox="0 0 ' + W + ' ' + H + '" width="100%" height="100%" preserveAspectRatio="xMidYMid meet">' +
      geo.features.map((f) => '<path d="' + pathOf(f) + '" fill="' + fill + '"/>').join('') + '</svg>';
    const heroSil = document.getElementById('mp-hero-sil');
    if (heroSil) heroSil.innerHTML = silSVG('#ffffff');
    const divSil = document.getElementById('mp-div-sil');
    if (divSil) divSil.innerHTML = silSVG('#16A34A');

    const stage = document.getElementById('mp-stage');
    const tip = document.getElementById('mp-tip');
    const card = document.getElementById('mp-card');
    const glBox = document.getElementById('mp-gl');
    const tiltBox = document.getElementById('mp-tilt');
    let selectedId = null;
    let activeDiv = null;

    /* ---------- Three.js loader (vendored, never a CDN) ---------- */
    const loadThree = () => {
      if (window.THREE) return Promise.resolve(window.THREE);
      if (window.__threeP) return window.__threeP;
      window.__threeP = new Promise((resolve, reject) => {
        const s = document.createElement('script');
        s.src = '/static/vendor/three.min.js';
        s.onload = () => resolve(window.THREE || null);
        s.onerror = () => reject(new Error('three load failed'));
        document.head.appendChild(s);
        setTimeout(() => reject(new Error('three load timeout')), 8000);
      });
      return window.__threeP;
    };

    /* ---------- WebGL 3D map (Three.js ExtrudeGeometry) ---------- */
    function buildWebGL(THREE) {
      let renderer;
      try {
        renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
      } catch (e) { return null; }
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      glBox.appendChild(renderer.domElement);
      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(30, 1, 10, 30000);
      scene.add(new THREE.HemisphereLight(0xffffff, 0x88aaff, 0.55));
      const key = new THREE.DirectionalLight(0xffffff, 1.05);
      key.position.set(-600, 500, 900);
      key.castShadow = true;
      key.shadow.mapSize.set(2048, 2048);
      key.shadow.camera.left = -900; key.shadow.camera.right = 900;
      key.shadow.camera.top = 900; key.shadow.camera.bottom = -900;
      key.shadow.camera.near = 100; key.shadow.camera.far = 4500;
      key.shadow.bias = -0.0004;
      scene.add(key);
      scene.add(new THREE.AmbientLight(0xffffff, 0.18));
      const catcher = new THREE.Mesh(
        new THREE.PlaneGeometry(5000, 5000),
        new THREE.ShadowMaterial({ opacity: 0.22 }));
      catcher.position.z = -1;
      catcher.receiveShadow = true;
      scene.add(catcher);

      const DEPTH = 70;
      const mapGroup = new THREE.Group();
      scene.add(mapGroup);
      const toLocal = (lon, lat) => [px(lon) - W / 2, H / 2 - py(lat)];
      const dGroups = {};
      /* GLOW TEXTURE (Shuvro 2026-12-04 02:37 — the clicked district must
         SHINE / জলজল করে উঠবে): one shared radial-gradient canvas, tinted
         per district by the halo sprite's material colour. */
      const glowTex = (() => {
        const c = document.createElement('canvas'); c.width = c.height = 128;
        const x = c.getContext('2d');
        const g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
        g.addColorStop(0, 'rgba(255,255,255,1)');
        g.addColorStop(0.35, 'rgba(255,255,255,0.55)');
        g.addColorStop(1, 'rgba(255,255,255,0)');
        x.fillStyle = g; x.fillRect(0, 0, 128, 128);
        return new THREE.CanvasTexture(c);
      })();
      geo.features.forEach((f) => {
        const pr = f.properties;
        const base = new THREE.Color(DIVC[pr.division_en]);
        const topMat = new THREE.MeshPhysicalMaterial({
          color: base.clone(), roughness: 0.32, metalness: 0.05,
          clearcoat: 0.7, clearcoatRoughness: 0.25 });
        const sideMat = new THREE.MeshStandardMaterial({
          color: base.clone().multiplyScalar(0.68), roughness: 0.55, metalness: 0.02 });
        const lineMat = new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.95 });
        const g = new THREE.Group();
        g.userData.districtId = pr.id;
        f.geometry.coordinates.forEach((poly) => {
          const shape = new THREE.Shape();
          poly[0].forEach((pt, i) => {
            const [x, y] = toLocal(pt[0], pt[1]);
            if (i === 0) shape.moveTo(x, y); else shape.lineTo(x, y);
          });
          shape.closePath();
          for (let h = 1; h < poly.length; h++) {
            const hole = new THREE.Path();
            poly[h].forEach((pt, i) => {
              const [x, y] = toLocal(pt[0], pt[1]);
              if (i === 0) hole.moveTo(x, y); else hole.lineTo(x, y);
            });
            hole.closePath();
            shape.holes.push(hole);
          }
          const eg = new THREE.ExtrudeGeometry(shape, { depth: DEPTH, bevelEnabled: false, curveSegments: 4 });
          const mesh = new THREE.Mesh(eg, [topMat, sideMat]);
          mesh.castShadow = true;
          mesh.userData.districtId = pr.id;
          g.add(mesh);
          const pts = poly[0].map((pt) => {
            const [x, y] = toLocal(pt[0], pt[1]);
            return new THREE.Vector3(x, y, DEPTH + 0.6);
          });
          g.add(new THREE.LineLoop(
            new THREE.BufferGeometry().setFromPoints(pts), lineMat));
        });
        mapGroup.add(g);
        /* Halo sprite for the selected-district GLOW (জলজল): centred on
           the district's bounding box, ~1.9x its largest extent, floating
           just above the raised selected top (DEPTH 70 + raise 16 = 86). */
        let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
        f.geometry.coordinates.forEach((poly) => {
          poly[0].forEach((pt) => {
            const [bx, by] = toLocal(pt[0], pt[1]);
            if (bx < minX) minX = bx; if (bx > maxX) maxX = bx;
            if (by < minY) minY = by; if (by > maxY) maxY = by;
          });
        });
        const halo = new THREE.Sprite(new THREE.SpriteMaterial({
          map: glowTex, color: base.clone(), transparent: true, opacity: 0,
          depthWrite: false, blending: THREE.AdditiveBlending }));
        const hSize = Math.max(maxX - minX, maxY - minY) * 1.9;
        halo.position.set((minX + maxX) / 2, (minY + maxY) / 2, DEPTH + 24);
        halo.scale.set(hSize, hSize, 1);
        mapGroup.add(halo);
        dGroups[pr.id] = { group: g, topMat, sideMat, lineMat, base, halo };
      });
      /* One invisible hit plane; the district is found by point-in-polygon. */
      const hitPlane = new THREE.Mesh(
        new THREE.PlaneGeometry(W + 160, H + 160),
        new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false }));
      hitPlane.position.z = DEPTH + 2;
      mapGroup.add(hitPlane);

      /* ---- camera rig ---- */
      /* STRAIGHT DEFAULT (Shuvro 2026-12-04 14:24): the map opens flat —
         north-up, tilt 0, rotZ 0, zero extrusion — so Bangladesh reads
         straight like a normal map. The 3D button restores tilt 42 /
         rotZ 15 via setMode(true). First frame is already straight:
         state == tgt here, so the lerp has nothing to settle. */
      const state = { tilt: 0, rotZ: 0, zoom: 1, panX: 0, panY: 0, flat: 1 };
      const tgt = { tilt: 0, rotZ: 0, zoom: 1, panX: 0, panY: 0, flat: 1 };
      let cur3d = false; /* reset() restores this mode's default camera */
      let D0 = 2600;
      const camTarget = new THREE.Vector3();
      function applyCam() {
        const t = THREE.MathUtils.degToRad(state.tilt);
        const D = D0 / state.zoom;
        camTarget.set(state.panX, state.panY, 0);
        camera.position.set(state.panX, state.panY - D * Math.sin(t), D * Math.cos(t));
        camera.lookAt(camTarget);
        mapGroup.rotation.z = THREE.MathUtils.degToRad(state.rotZ);
        mapGroup.scale.z = 1 - state.flat * 0.98;
      }
      /* Fit on the map's REAL outline (not its bounding box): the
         bounding box overestimates the extent, so a box fit leaves the
         map visibly small. Project every outline point (top face) and
         size the camera so the largest |NDC| hits the target fill. */
      const outlinePts = [];
      geo.features.forEach((f) => {
        f.geometry.coordinates.forEach((poly) => {
          poly[0].forEach((pt, i) => {
            if (i % 2 === 0) outlinePts.push(toLocal(pt[0], pt[1]));
          });
        });
      });
      function fitDistance(tiltDeg, rotDeg, flat) {
        const tc = new THREE.PerspectiveCamera(30, camera.aspect, 10, 30000);
        let D = 2200;
        for (let i = 0; i < 5; i++) {
          const t = THREE.MathUtils.degToRad(tiltDeg);
          tc.position.set(0, -D * Math.sin(t), D * Math.cos(t));
          tc.lookAt(0, 0, 0);
          tc.updateProjectionMatrix();
          tc.updateMatrixWorld();
          const rz = THREE.MathUtils.degToRad(rotDeg);
          const cos = Math.cos(rz), sin = Math.sin(rz);
          const fs = 1 - flat * 0.98;
          let m = 0;
          for (const p of outlinePts) {
            const v = new THREE.Vector3(
              p[0] * cos - p[1] * sin,
              p[0] * sin + p[1] * cos,
              DEPTH * fs).project(tc);
            m = Math.max(m, Math.abs(v.x) / 0.80, Math.abs(v.y) / 0.86);
          }
          D *= m;
        }
        return D;
      }
      function resize() {
        const w = stage.clientWidth, h = stage.clientHeight;
        if (!w || !h) return;
        renderer.setSize(w, h, false);
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        D0 = fitDistance(tgt.tilt, tgt.rotZ, tgt.flat);
      }
      resize();
      const ro = new ResizeObserver(() => resize());
      ro.observe(stage);

      let raf = null, disposed = false;
      function tick() {
        if (disposed) return;
        const k = 0.14;
        for (const key2 of ['tilt', 'rotZ', 'zoom', 'panX', 'panY', 'flat'])
          state[key2] += (tgt[key2] - state[key2]) * k;
        applyCam();
        /* Selected-district GLOW pulse (জলজল): the halo never drops below
           0.33 opacity, so the glow reads in ANY still screenshot, not
           only while animating. */
        if (selectedId && dGroups[selectedId]) {
          dGroups[selectedId].halo.material.opacity = 0.55 + 0.22 * Math.sin(performance.now() * 0.004);
        }
        renderer.render(scene, camera);
        raf = requestAnimationFrame(tick);
      }
      tick();

      /* ---- highlight / selection ---- */
      let hoverId = null;
      function paintStates() {
        Object.keys(dGroups).forEach((id) => {
          const dg = dGroups[id];
          const isSel = id === selectedId;
          const isHov = id === hoverId;
          const dim = !!activeDiv && byId[id].division_en !== activeDiv;
          const f = isSel ? 1.0 : isHov ? 1.14 : dim ? 0.45 : 1.0;
          dg.topMat.color.copy(dg.base).multiplyScalar(f);
          dg.sideMat.color.copy(dg.base).multiplyScalar(0.68 * f);
          /* GLOW (জলজল): the selected district shines from within — its
             own colour as emissive light on top and sides — plus the
             pulsing additive halo sprite (tick). A hover gets a faint
             emissive only. Everything else stays at emissive black. */
          dg.topMat.emissive.copy(dg.base).multiplyScalar(isSel ? 0.55 : isHov ? 0.12 : 0);
          dg.sideMat.emissive.copy(dg.base).multiplyScalar(isSel ? 0.4 : 0);
          dg.halo.material.opacity = isSel ? 0.55 : 0;
          dg.topMat.opacity = dim && !isSel ? 0.55 : 1.0;
          dg.topMat.transparent = dim && !isSel;
          dg.lineMat.opacity = dim && !isSel ? 0.5 : 0.95;
          dg.group.position.z = isSel ? 16 : isHov ? 6 : 0;
        });
      }
      const ray = new THREE.Raycaster();
      const ptr = new THREE.Vector2();
      function pickAt(clientX, clientY) {
        const r = renderer.domElement.getBoundingClientRect();
        ptr.x = ((clientX - r.left) / r.width) * 2 - 1;
        ptr.y = -((clientY - r.top) / r.height) * 2 + 1;
        ray.setFromCamera(ptr, camera);
        const hits = ray.intersectObject(hitPlane);
        if (!hits.length) return null;
        const local = mapGroup.worldToLocal(hits[0].point.clone());
        const lon = minLon + (local.x + W / 2) / KX;
        const lat = maxLat - (H / 2 - local.y) / KY;
        return { id: districtAt(lon, lat), x: clientX - r.left, y: clientY - r.top };
      }
      let hoverQueued = null;
      let drag = null;
      const cv = renderer.domElement;
      cv.addEventListener('pointermove', (e) => {
        if (drag) {
          const r = cv.getBoundingClientRect();
          const D = D0 / state.zoom;
          const wpp = (2 * D * Math.tan(THREE.MathUtils.degToRad(15))) / r.height;
          const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
          if (Math.abs(dx) + Math.abs(dy) > 4) drag.moved = true;
          tgt.panX = drag.panX - dx * wpp;
          tgt.panY = drag.panY + dy * wpp;
          /* DRAG MOVES THE 3D MAP (Shuvro 2026-12-04 02:37): a horizontal
             drag also rotates the map lightly (±20° around the 15° base,
             so the whole-country fit can never clip an edge). Vertical
             drag stays pure pan. */
          tgt.rotZ = Math.max(-5, Math.min(35, drag.rotZ + dx * 0.05));
          return;
        }
        hoverQueued = e;
      });
      cv.addEventListener('pointerdown', (e) => {
        drag = { x: e.clientX, y: e.clientY, panX: tgt.panX, panY: tgt.panY, rotZ: tgt.rotZ, moved: false };
        cv.setPointerCapture(e.pointerId);
        cv.classList.add('dragging');
      });
      cv.addEventListener('pointerup', (e) => {
        cv.classList.remove('dragging');
        const wasDrag = drag && drag.moved;
        drag = null;
        if (wasDrag) return;
        const p = pickAt(e.clientX, e.clientY);
        if (p && p.id) onSelect(p.id, true);
      });
      cv.addEventListener('pointerleave', () => { hoverId = null; paintStates(); tip.style.opacity = '0'; });
      cv.addEventListener('wheel', (e) => {
        e.preventDefault();
        tgt.zoom = Math.min(4, Math.max(0.6, tgt.zoom * (e.deltaY > 0 ? 1 / 1.18 : 1.18)));
      }, { passive: false });
      const hoverIv = setInterval(() => {
        if (!hoverQueued || drag) return;
        const e = hoverQueued; hoverQueued = null;
        const p = pickAt(e.clientX, e.clientY);
        const id = p ? p.id : null;
        if (id !== hoverId) { hoverId = id; paintStates(); }
        if (id && p) {
          const d = byId[id];
          tip.innerHTML = '<b>' + esc(d.name_bn) + ' · ' + esc(d.name_en) + '</b><span>' + esc(d.division_bn) + ' ' + esc(lt('division')) + '</span>';
          tip.style.opacity = '1';
          const sr = stage.getBoundingClientRect();
          tip.style.left = Math.min(p.x + 14, sr.width - 150) + 'px';
          tip.style.top = Math.max(p.y - 10, 8) + 'px';
        } else {
          tip.style.opacity = '0';
        }
      }, 60);

      return {
        kind: 'webgl',
        setMode(m3d) {
          cur3d = m3d;
          tgt.tilt = m3d ? 42 : 0;
          tgt.rotZ = m3d ? 15 : 0;
          tgt.flat = m3d ? 0 : 1;
          D0 = fitDistance(tgt.tilt, tgt.rotZ, tgt.flat);
        },
        zoom(f) {
          /* f < 1 zooms IN, f > 1 zooms OUT — the same convention as the
             SVG fallback (zoomAt multiplies the viewBox width by f) and as
             the + / − buttons expect. The old code multiplied tgt.zoom by
             f, which INVERTED the buttons in WebGL mode: "+" shrank the
             map (zoom 1 → 0.7) and "−" grew it. Measured 2026-12-04. */
          tgt.zoom = Math.min(4, Math.max(0.6, tgt.zoom / f));
        },
        reset() {
          /* Compass / reset / country pill: restore the whole-country fit
             AND the default camera angle (a drag may have rotated it). */
          tgt.panX = 0; tgt.panY = 0; tgt.zoom = 1;
          tgt.rotZ = cur3d ? 15 : 0; tgt.tilt = cur3d ? 42 : 0;
        },
        select(id, zoomTo) {
          /* FULL COUNTRY ALWAYS VISIBLE (Shuvro 2026-12-04 02:30): selecting
             a district must NEVER pan or zoom the camera — the old code set
             tgt.zoom = 2.2 and panned to the centroid, which pushed Rangpur
             off the top, the south off the bottom and Chattogram off the
             right edge. The selection reads via the raised district + white
             outline + glow + dimmed others (paintStates); the camera returns
             to the whole-country fit. zoomTo is accepted for compatibility
             and ignored. */
          tgt.panX = 0; tgt.panY = 0; tgt.zoom = 1;
          paintStates();
        },
        view() { return { zoom: tgt.zoom, panX: tgt.panX, panY: tgt.panY, rotZ: tgt.rotZ, tilt: tgt.tilt }; },
        glow() {
          const dg = selectedId && dGroups[selectedId];
          return dg ? { id: selectedId,
            haloOpacity: +dg.halo.material.opacity.toFixed(3),
            emissive: '#' + dg.topMat.emissive.getHexString() } : null;
        },
        paintStates,
        dispose() {
          disposed = true;
          clearInterval(hoverIv);
          if (raf) cancelAnimationFrame(raf);
          ro.disconnect();
          renderer.dispose();
          if (renderer.domElement.parentNode) renderer.domElement.parentNode.removeChild(renderer.domElement);
        }
      };
    }

    /* ---------- SVG fallback (same data, same colours) ---------- */
    function buildSVG() {
      tiltBox.hidden = false;
      const NS = 'http://www.w3.org/2000/svg';
      const svg = document.createElementNS(NS, 'svg');
      svg.setAttribute('class', 'mp-svg');
      svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
      svg.setAttribute('role', 'img');
      svg.setAttribute('aria-label', LANG === 'bn' ? 'বাংলাদেশের মানচিত্র — ৬৪ জেলা' : 'Map of Bangladesh — 64 districts');
      const defs = document.createElementNS(NS, 'defs');
      Object.keys(DIVC).forEach((div) => {
        const g = document.createElementNS(NS, 'linearGradient');
        g.setAttribute('id', 'mpg-' + div.replace(/[^a-z]/gi, ''));
        g.setAttribute('x1', '0'); g.setAttribute('y1', '0');
        g.setAttribute('x2', '0'); g.setAttribute('y2', '1');
        const s1 = document.createElementNS(NS, 'stop');
        s1.setAttribute('offset', '0%'); s1.setAttribute('stop-color', grad(DIVC[div], 0.20));
        const s2 = document.createElementNS(NS, 'stop');
        s2.setAttribute('offset', '100%'); s2.setAttribute('stop-color', DIVC[div]);
        g.appendChild(s1); g.appendChild(s2); defs.appendChild(g);
      });
      svg.appendChild(defs);
      const ex1 = document.createElementNS(NS, 'g');
      ex1.setAttribute('class', 'mp-ex1'); ex1.setAttribute('fill', '#0f172a'); ex1.setAttribute('opacity', '0.14');
      const ex2 = document.createElementNS(NS, 'g');
      ex2.setAttribute('class', 'mp-ex2'); ex2.setAttribute('fill', '#0f172a'); ex2.setAttribute('opacity', '0.20');
      const base = document.createElementNS(NS, 'g');
      geo.features.forEach((f) => {
        const pr = f.properties;
        const d = pathOf(f);
        const gid = 'mpg-' + pr.division_en.replace(/[^a-z]/gi, '');
        [ex1, ex2].forEach((g) => {
          const p = document.createElementNS(NS, 'path');
          p.setAttribute('d', d);
          g.appendChild(p);
        });
        const p = document.createElementNS(NS, 'path');
        p.setAttribute('d', d);
        p.setAttribute('class', 'mp-dist');
        p.setAttribute('fill', `url(#${gid})`);
        p.setAttribute('data-id', pr.id);
        p.setAttribute('data-div', pr.division_en);
        base.appendChild(p);
      });
      svg.appendChild(ex2); svg.appendChild(ex1); svg.appendChild(base);
      document.getElementById('mp-svgbox').innerHTML = '';
      document.getElementById('mp-svgbox').appendChild(svg);
      const full = { x: -30, y: -30, w: W + 60, h: H + 60 };
      let vb = { ...full };
      const applyVb = () => svg.setAttribute('viewBox', `${vb.x} ${vb.y} ${vb.w} ${vb.h}`);
      applyVb();
      const clampVb = () => {
        const minW = 150;
        if (vb.w < minW) { const c = vb.x + vb.w / 2; vb.w = minW; vb.x = c - minW / 2; }
        if (vb.w > full.w) { vb = { ...full }; return; }
        vb.h = vb.w * (full.h / full.w);
        if (vb.x < full.x) vb.x = full.x;
        if (vb.y < full.y) vb.y = full.y;
        if (vb.x + vb.w > full.x + full.w) vb.x = full.x + full.w - vb.w;
        if (vb.y + vb.h > full.y + full.h) vb.y = full.y + full.h - vb.h;
      };
      const zoomAt = (fx, fy, factor) => {
        const nw = vb.w * factor;
        vb.x = fx - (fx - vb.x) * (nw / vb.w);
        vb.y = fy - (fy - vb.y) * (nw / vb.w);
        vb.w = nw; clampVb(); applyVb();
      };
      const svgPoint = (e) => {
        const r = svg.getBoundingClientRect();
        return { x: vb.x + ((e.clientX - r.left) / r.width) * vb.w,
                 y: vb.y + ((e.clientY - r.top) / r.height) * vb.h };
      };
      let drag = null;
      svg.addEventListener('wheel', (e) => {
        e.preventDefault();
        const p = svgPoint(e);
        zoomAt(p.x, p.y, e.deltaY > 0 ? 1.18 : 0.85);
      }, { passive: false });
      svg.addEventListener('pointerdown', (e) => {
        drag = { x: e.clientX, y: e.clientY, vb: { ...vb }, moved: false,
                 target: e.target.closest ? e.target.closest('.mp-dist') : null };
        svg.setPointerCapture(e.pointerId);
        svg.classList.add('dragging');
      });
      svg.addEventListener('pointermove', (e) => {
        if (drag) {
          const r = svg.getBoundingClientRect();
          const dx = (e.clientX - drag.x) * (drag.vb.w / r.width);
          const dy = (e.clientY - drag.y) * (drag.vb.h / r.height);
          if (Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y) > 4) drag.moved = true;
          vb.x = drag.vb.x - dx; vb.y = drag.vb.y - dy; clampVb(); applyVb();
        }
        const t = e.target.closest ? e.target.closest('.mp-dist') : null;
        if (t) {
          const d = byId[t.getAttribute('data-id')];
          tip.innerHTML = '<b>' + esc(d.name_bn) + ' · ' + esc(d.name_en) + '</b><span>' + esc(d.division_bn) + ' ' + esc(lt('division')) + '</span>';
          tip.style.opacity = '1';
          const sr = stage.getBoundingClientRect();
          tip.style.left = Math.min(e.clientX - sr.left + 14, sr.width - 150) + 'px';
          tip.style.top = Math.max(e.clientY - sr.top - 10, 8) + 'px';
        } else {
          tip.style.opacity = '0';
        }
      });
      svg.addEventListener('pointerup', (e) => {
        svg.classList.remove('dragging');
        const wasDrag = drag && drag.moved;
        const t = drag ? drag.target : null;
        drag = null;
        if (wasDrag) return;
        if (t) onSelect(t.getAttribute('data-id'), true);
      });
      svg.addEventListener('pointerleave', () => { tip.style.opacity = '0'; });
      return {
        kind: 'svg',
        setMode(m3d) { stage.classList.toggle('mode3d', m3d); },
        zoom(f) { zoomAt(vb.x + vb.w / 2, vb.y + vb.h / 2, f); },
        reset() { vb = { ...full }; applyVb(); },
        select(id, zoomTo) {
          svg.querySelectorAll('.mp-dist.sel').forEach((p) => p.classList.remove('sel'));
          const path = svg.querySelector('.mp-dist[data-id="' + id + '"]');
          if (path) path.classList.add('sel');
          /* FULL COUNTRY ALWAYS VISIBLE (Shuvro 2026-12-04 02:30): never zoom
             into the district — the old code set vb.w = 340 centred on the
             centroid, cutting the rest of the country off. Reset the viewBox
             to the whole-country fit; the selection reads via the .sel
             outline. zoomTo is accepted for compatibility and ignored. */
          vb = { ...full }; applyVb();
          svg.querySelectorAll('.mp-dist').forEach((p) => {
            p.classList.toggle('dim', !!activeDiv && p.getAttribute('data-div') !== activeDiv);
          });
        },
        view() { return { vb: { x: vb.x, y: vb.y, w: vb.w, h: vb.h }, full: { x: full.x, y: full.y, w: full.w, h: full.h } }; },
        paintStates() {
          svg.querySelectorAll('.mp-dist').forEach((p) => {
            p.classList.toggle('dim', !!activeDiv && p.getAttribute('data-div') !== activeDiv);
          });
        },
        dispose() {}
      };
    }

    /* ---------- choose renderer ---------- */
    let renderer = null;
    try {
      const THREE = await loadThree();
      if (THREE) renderer = buildWebGL(THREE);
    } catch (e) { renderer = null; }
    if (!renderer) {
      renderer = buildSVG();
      window.__mpRenderer = 'svg-fallback';
    } else {
      window.__mpRenderer = 'webgl';
      tiltBox.hidden = true;
    }
    window.__mpDispose = () => { if (renderer) renderer.dispose(); };
    /* Test hook: current camera/view state (used by the verification
       scripts to prove the whole country stays in view after a select). */
    window.__mpView = () => (renderer && renderer.view ? renderer.view() : null);
    /* Test hook: selected-district glow state (halo opacity + emissive). */
    window.__mpGlow = () => (renderer && renderer.glow ? renderer.glow() : null);

    /* ---------- 3D / flat toggle + zoom / reset / fullscreen ---------- */
    const bFlat = document.getElementById('mp-flat');
    const b3d = document.getElementById('mp-3d');
    /* v2 key: the old 'mp-mode' value was auto-saved '3d' on EVERY load by
       the old tilted default — never an explicit user choice — so it is
       ignored once and the new straight default applies to everyone
       (including browsers that already visited the tilted map). Explicit
       toggles save under the new key and are respected afterwards. */
    const MP_MODE_KEY = 'mp-mode2';
    const setMode = (m3d) => {
      stage.classList.toggle('mode3d', m3d);
      bFlat.classList.toggle('on', !m3d);
      b3d.classList.toggle('on', m3d);
      renderer.setMode(m3d);
      try { localStorage.setItem(MP_MODE_KEY, m3d ? '3d' : 'flat'); } catch (e) {}
    };
    bFlat.addEventListener('click', () => setMode(false));
    b3d.addEventListener('click', () => setMode(true));
    try { const m = localStorage.getItem(MP_MODE_KEY); setMode(m ? m === '3d' : false); } catch (e) { setMode(false); }
    document.getElementById('mp-zin').addEventListener('click', () => renderer.zoom(0.7));
    document.getElementById('mp-zout').addEventListener('click', () => renderer.zoom(1.4));
    document.getElementById('mp-zreset').addEventListener('click', () => renderer.reset());
    document.getElementById('mp-compass').addEventListener('click', () => renderer.reset());
    document.getElementById('mp-country').addEventListener('click', () => renderer.reset());
    document.getElementById('mp-full').addEventListener('click', () => {
      if (document.fullscreenElement) { document.exitFullscreen(); }
      else if (stage.requestFullscreen) { stage.requestFullscreen(); }
    });

    /* ---------- division filter chips (6+3 wrap, ASSET 3 dot colours) ---------- */
    const divs = [...new Set(districts.map((d) => d.division_en))].sort();
    const chipsBox = document.getElementById('mp-chips');
    const chipAll = document.createElement('button');
    chipAll.className = 'mp-chip on';
    chipAll.innerHTML = '<svg viewBox="0 0 24 24" width="14" height="14" style="vertical-align:-2px;margin-right:2px"><rect x="3" y="3" width="8" height="8" rx="2" fill="currentColor"/><rect x="13" y="3" width="8" height="8" rx="2" fill="currentColor" opacity=".8"/><rect x="3" y="13" width="8" height="8" rx="2" fill="currentColor" opacity=".8"/><rect x="13" y="13" width="8" height="8" rx="2" fill="currentColor" opacity=".65"/></svg>' + esc(lt('all'));
    chipAll.addEventListener('click', () => { activeDiv = null; paintFilter(); });
    chipsBox.appendChild(chipAll);
    divs.forEach((div, i) => {
      const c = document.createElement('button');
      c.className = 'mp-chip';
      c.innerHTML = '<span class="dot" style="background:' + CHIPC[div] + '"></span>' + esc(LANG === 'bn' ? DIVBN[div] : div);
      c.addEventListener('click', () => { activeDiv = activeDiv === div ? null : div; paintFilter(); });
      chipsBox.appendChild(c);
      if (i === 4) {
        const br = document.createElement('span');
        br.className = 'mp-chip-break';
        chipsBox.appendChild(br);
      }
    });
    function paintFilter() {
      const chips = [...chipsBox.querySelectorAll('.mp-chip')];
      chips.forEach((ch, i) => ch.classList.toggle('on', (i === 0 && !activeDiv) || (i > 0 && divs[i - 1] === activeDiv)));
      renderer.paintStates();
      renderList();
    }

    /* ---------- district list (grouped by division) ---------- */
    const listBox = document.getElementById('mp-list');
    function renderList() {
      listBox.innerHTML = '';
      divs.forEach((div) => {
        if (activeDiv && activeDiv !== div) return;
        const ds = districts.filter((d) => d.division_en === div);
        const det = document.createElement('details');
        det.innerHTML = '<summary><span class="dot" style="width:11px;height:11px;border-radius:50%;display:inline-block;background:' + CHIPC[div] + '"></span>' +
          esc(LANG === 'bn' ? DIVBN[div] : div) + '<span class="cnt">' + fmtN(ds.length) + '</span></summary>';
        const wrap = document.createElement('div');
        wrap.className = 'chips';
        ds.forEach((d) => {
          const b = document.createElement('button');
          b.className = 'mp-dchip' + (selectedId === d.id ? ' on' : '');
          b.textContent = LANG === 'bn' ? d.name_bn : d.name_en;
          b.addEventListener('click', () => onSelect(d.id, true));
          wrap.appendChild(b);
        });
        det.appendChild(wrap);
        listBox.appendChild(det);
      });
    }

    /* ---------- district card (photo + weather + AI answer) ---------- */
    async function onSelect(id, zoomTo) {
      const d = byId[id];
      if (!d) return;
      selectedId = id;
      renderer.select(id, zoomTo);
      renderList();
      card.innerHTML = '<div class="mp-card-body"><p class="mp-empty">' + esc(lt('loading')) + '</p></div>';
      let det = null;
      try { det = await api('/api/v2/map/district/' + encodeURIComponent(id)); } catch (e) { det = null; }
      const places = (det && det.places) || [];
      const q = LANG === 'bn'
        ? d.name_bn + ' ' + lt('askAiQ')
        : lt('askAiQ') + ' ' + d.name_en + ' district, Bangladesh';
      await loadPhotoMap(); /* lazy-load place-photos.json before the hero is built */
      const photo = heroPhotoFor(id);
      const heroHtml = photo
        ? '<div class="mp-hero-photo"><img src="' + esc(photo) + '" alt="' + esc(d.name_en) + '"><span class="mp-hero-cap">' + esc(d.name_bn) + ' · ' + esc(d.name_en) + '</span></div>'
        : '<div class="mp-hero-grad"><span class="mp-hero-sil" aria-hidden="true">' + silSVG('#ffffff') + '</span><span class="mp-hero-cap">' + esc(d.name_bn) + ' · ' + esc(d.name_en) + '</span></div>';
      card.innerHTML = heroHtml + '<div class="mp-card-body">'
        + '<div class="mp-divchip" style="background:' + DIVC[d.division_en] + '22;color:' + DIVC[d.division_en] + '">' + esc(d.division_bn) + ' ' + esc(lt('division')) + '</div>'
        + '<h2>' + esc(d.name_bn) + '</h2>'
        + '<p class="en">' + esc(d.name_en) + ' · ' + esc(d.division_en) + ' Division</p>'
        + '<div class="mp-kv">'
        + '<div><b>' + fmtN(d.places_count) + '</b><span>' + esc(lt('places')) + '</span></div>'
        + '<div><b>' + d.centroid.lat.toFixed(2) + '°, ' + d.centroid.lon.toFixed(2) + '°</b><span>' + esc(lt('centroid')) + '</span></div>'
        + '</div>'
        + '<div class="mp-wx" id="mp-wx"><span style="font-size:22px">🌦</span><div><b>…</b><span>' + esc(lt('wxNow')) + '</span></div></div>'
        + '<h3 style="margin:0 0 8px;font-size:15px">' + esc(lt('places')) + '</h3>'
        + (places.length ? '<ul class="mp-places">' + places.map((p, i) =>
          '<li' + (i >= 6 ? ' class="mp-extra" hidden' : '') + '><b>' + esc(p.name_bn || '') + '</b><span>' + esc(p.name_en || '') + (p.category ? ' · ' + esc(catLabel(p.category)) : '') + '</span></li>').join('') + '</ul>'
          + (places.length > 6 ? '<button class="btn mp-showall" id="mp-showall" aria-expanded="false">' + esc(lt('showAll')) + ' (' + fmtN(places.length) + ')</button>' : '')
          : '<p class="mp-empty" style="margin:0 0 14px">' + esc(lt('noPlaces')) + '</p>')
        + '<div class="mp-ai"><h4>' + esc(lt('aiTitle')) + '</h4><p id="mp-ai-text">' + esc(lt('aiAsking')) + '</p><button class="btn mp-ai-ask" id="mp-askai">✦ ' + esc(lt('askAi')) + '</button></div>'
        + '<div class="mp-actions"><a class="btn btn-primary" href="#/v2/weather/' + encodeURIComponent(d.name_en) + '">🌦 ' + esc(lt('weather')) + '</a></div>'
        + '</div>';
      /* If the hero photo file is missing (e.g. a JSON entry whose file
         was deleted), degrade to the gradient header — never show a
         broken-image icon. */
      const heroImg = card.querySelector('.mp-hero-photo img');
      if (heroImg) heroImg.addEventListener('error', () => {
        const grad = document.createElement('div');
        grad.className = 'mp-hero-grad';
        grad.innerHTML = '<span class="mp-hero-sil" aria-hidden="true">' + silSVG('#ffffff') + '</span><span class="mp-hero-cap">' + esc(d.name_bn) + ' · ' + esc(d.name_en) + '</span>';
        heroImg.closest('.mp-hero-photo').replaceWith(grad);
      });
      const showAllBtn = document.getElementById('mp-showall');
      if (showAllBtn) showAllBtn.addEventListener('click', () => {
        const expanded = showAllBtn.getAttribute('aria-expanded') === 'true';
        card.querySelectorAll('.mp-extra').forEach((li) => { li.hidden = expanded; });
        showAllBtn.setAttribute('aria-expanded', String(!expanded));
        showAllBtn.textContent = !expanded ? lt('showFewer') : lt('showAll') + ' (' + fmtN(places.length) + ')';
      });
      /* live weather (app's own endpoint → Open-Meteo) */
      (async () => {
        const wx = document.getElementById('mp-wx');
        if (!wx) return;
        try {
          const w = await api('/api/v2/weather/current?place=' + encodeURIComponent(d.name_en));
          const cur = w && w.current;
          if (cur && cur.temperature_c != null) {
            const cond = cur.condition || {};
            const label = cond.label_en || cond.label_bn || cond.group || '';
            wx.innerHTML = '<span style="font-size:22px">🌦</span><div><b>' + esc(String(cur.temperature_c)) + '°C' + (label ? ' · ' + esc(label) : '') + '</b><span>' + esc(lt('wxNow')) + (cur.feels_like_c != null ? ' · ' + esc(LANG === 'bn' ? 'অনুভূত ' : 'Feels ') + esc(String(cur.feels_like_c)) + '°C' : '') + '</span></div>';
          } else {
            wx.innerHTML = '<span style="font-size:22px">🌦</span><div><b>—</b><span>' + esc(lt('wxFail')) + '</span></div>';
          }
        } catch (e) {
          wx.innerHTML = '<span style="font-size:22px">🌦</span><div><b>—</b><span>' + esc(lt('wxFail')) + '</span></div>';
        }
      })();
      /* AI answer, inline in the card */
      const aiText = document.getElementById('mp-ai-text');
      const askBtn = document.getElementById('mp-askai');
      const fetchAi = async () => {
        if (!aiText) return;
        aiText.textContent = lt('aiAsking');
        try {
          if (typeof ensureCsrf === 'function') await ensureCsrf();
          const r = await api('/api/ai/chat', { method: 'POST', body: JSON.stringify({ message: q }) });
          aiText.textContent = (r && r.reply) ? r.reply : lt('aiFail');
        } catch (e) {
          aiText.textContent = lt('aiFail');
        }
      };
      fetchAi();
      if (askBtn) askBtn.addEventListener('click', () => {
        try { sessionStorage.setItem('mpAiQ', q); } catch (e) {}
        location.hash = '#/ai';
        let tries = 0;
        const iv = setInterval(() => {
          tries++;
          const inp = document.getElementById('ai-input');
          if (inp) {
            clearInterval(iv);
            inp.value = q; inp.focus();
            try { sessionStorage.removeItem('mpAiQ'); } catch (e) {}
          } else if (tries > 20) { clearInterval(iv); }
        }, 200);
      });
    }

    /* ---------- search ---------- */
    const qInput = document.getElementById('mp-q');
    const nf = document.getElementById('mp-nf');
    const findDistrict = (q) => {
      q = (q || '').trim().toLowerCase();
      if (!q) return null;
      return districts.find((d) =>
        d.name_en.toLowerCase().includes(q) ||
        d.name_bn.includes(q) ||
        (d.aliases || []).some((a) => a.toLowerCase().includes(q))) || null;
    };
    const doSearch = () => {
      const d = findDistrict(qInput.value);
      if (!d) {
        nf.hidden = false;
        nf.textContent = lt('notFound');
        return;
      }
      nf.hidden = true;
      onSelect(d.id, true);
    };
    document.getElementById('mp-go').addEventListener('click', doSearch);
    qInput.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); doSearch(); } });
    qInput.addEventListener('input', () => { if (!qInput.value.trim()) nf.hidden = true; });

    renderList();
    window.__mpSelectDistrict = (id) => onSelect(id, true);
    /* Deep link: #/v2/map/<district-id-or-name> */
    if (parts && parts[0]) {
      const name = decodeURIComponent(parts[0]);
      const d = districts.find((x) => x.id === name.toLowerCase()) || findDistrict(name);
      if (d) onSelect(d.id, true);
    }
  }
};
