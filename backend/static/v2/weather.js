'use strict';
/* Premium Weather — live animated conditions from real Open-Meteo data.
   Layout follows the user's reference image: a full-width sky stage with
   a giant condition headline + huge temperature, city temps row, stats,
   and a 24-hour temperature curve drawn from REAL hourly data.
   The scene animates (canvas + CSS, no video files, no external assets)
   from the real current WMO weather code: rain falls when it rains,
   clouds drift when cloudy, sun shines when sunny, and so on.
   All styles live in this file's injected <style> block (scoped .wx-)
   — static/styles.css is never touched. No data is ever invented: when
   Open-Meteo does not answer, an honest "service not responding" state
   is shown instead of a fake sunny scene. */
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["weather"] = {
  group_bn: "ভ্রমণ", group_en: "Travel",
  title_bn: "আবহাওয়া", title_en: "Weather", icon: "🌦",
  render: async function (parts) {
    const view = document.getElementById('view');
    const L = {
      bn: {
        sub: "আকাশের আসল অবস্থা — বৃষ্টি হলে বৃষ্টি পড়বে, মেঘলা হলে মেঘ উড়বে।",
        searchPh: "শহর বা জেলার নাম লিখুন…", search: "দেখুন", refresh: "আবার আনুন",
        feels: "অনুভূত", high: "সর্বোচ্চ", low: "সর্বনিম্ন",
        humidity: "আর্দ্রতা", wind: "বাতাস", uv: "UV সূচক", precip: "বৃষ্টিপাত",
        cities: "বাংলাদেশের শহর", next24: "পরের ২৪ ঘণ্টার তাপমাত্রা",
        src: "উৎস: Open-Meteo (বিনামূল্যে) · OpenStreetMap — লাইভ তথ্য, আন্দাজ নয়।",
        loading: "আবহাওয়া আনা হচ্ছে…", retry: "আবার চেষ্টা করুন",
        offlineTitle: "আবহাওয়ার সেবা সাড়া দিচ্ছে না",
        offlineBody: "জায়গাটা পেলাম, কিন্তু Open-Meteo এখন উত্তর দিচ্ছে না। একটু পরে আবার চেষ্টা করুন — আমি আন্দাজে আবহাওয়া বলি না।",
        notFound: "জায়গাটা মানচিত্রে পেলাম না। শহর বা জেলার নাম লিখে দেখুন।",
        unavailable: "তথ্য নেই", now: "এখন", live: "লাইভ",
        windDir: ["উত্তর", "উত্তর-পূর্ব", "পূর্ব", "দক্ষিণ-পূর্ব", "দক্ষিণ", "দক্ষিণ-পশ্চিম", "পশ্চিম", "উত্তর-পশ্চিম"]
      },
      en: {
        sub: "The sky as it really is — rain falls when it rains, clouds drift when it is cloudy.",
        searchPh: "Type a city or district name…", search: "Show", refresh: "Refresh",
        feels: "Feels like", high: "High", low: "Low",
        humidity: "Humidity", wind: "Wind", uv: "UV index", precip: "Precipitation",
        cities: "Cities in Bangladesh", next24: "Temperature — next 24 hours",
        src: "Source: Open-Meteo (free) · OpenStreetMap — live data, never guessed.",
        loading: "Loading weather…", retry: "Try again",
        offlineTitle: "Weather service is not responding",
        offlineBody: "The place was found, but Open-Meteo is not answering right now. Please try again in a bit — I never guess the weather.",
        notFound: "That place was not found on the map. Try a city or district name.",
        unavailable: "No data", now: "Now", live: "Live",
        windDir: ["North", "North-East", "East", "South-East", "South", "South-West", "West", "North-West"]
      }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    const num = (v, dflt) => (v === null || v === undefined || v === "") ? dflt : v;

    /* ---------- scoped styles (weather module only) ---------- */
    if (!document.getElementById('wx-style')) {
      const st = document.createElement('style');
      st.id = 'wx-style';
      st.textContent = `
.wx-wrap{max-width:1060px;margin:0 auto}
.wx-stage{position:relative;border-radius:26px;overflow:hidden;min-height:560px;color:#fff;box-shadow:0 24px 60px -18px rgba(15,42,80,.45);margin-bottom:18px}
.wx-stage[data-fx="clear"]{background:linear-gradient(180deg,#3f9be9 0%,#7cc3f5 52%,#cfeeff 100%)}
.wx-stage[data-fx="clear-night"]{background:linear-gradient(180deg,#0b1e3a 0%,#16324f 58%,#234a6b 100%)}
.wx-stage[data-fx="partly"]{background:linear-gradient(180deg,#5fb0ec 0%,#9ccdf6 55%,#d8efff 100%)}
.wx-stage[data-fx="partly-night"]{background:linear-gradient(180deg,#0e2547 0%,#1d3d60 58%,#2c5478 100%)}
.wx-stage[data-fx="cloudy"]{background:linear-gradient(180deg,#7e9cbb 0%,#a7bfd4 55%,#c9d9e8 100%)}
.wx-stage[data-fx="fog"]{background:linear-gradient(180deg,#93a9bd 0%,#b9c9d8 60%,#d9e3ec 100%)}
.wx-stage[data-fx="drizzle"]{background:linear-gradient(180deg,#5f7fa3 0%,#88a6c2 55%,#aec6da 100%)}
.wx-stage[data-fx="rain"]{background:linear-gradient(180deg,#4d6a8c 0%,#7291b2 55%,#9db8cf 100%)}
.wx-stage[data-fx="snow"]{background:linear-gradient(180deg,#9dbfdc 0%,#c4dcee 55%,#e6f2fa 100%)}
.wx-stage[data-fx="thunder"]{background:linear-gradient(180deg,#33445e 0%,#4d6079 55%,#6d839e 100%)}
.wx-stage[data-fx="offline"]{background:linear-gradient(180deg,#8a9aae 0%,#b0becd 100%)}
.wx-canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
/* global styles.css sets small{color:var(--muted)} — inside the sky
   stage that dark grey is unreadable at night; force near-white here */
.wx-stage small{color:rgba(255,255,255,.92)}
.wx-flash{position:absolute;inset:0;background:#eaf3ff;opacity:0;pointer-events:none;transition:opacity .35s ease}
.wx-inner{position:relative;z-index:2;display:flex;flex-direction:column;min-height:560px;padding:26px 30px 22px;text-shadow:0 1px 10px rgba(10,30,60,.25)}
.wx-top{display:flex;gap:14px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.wx-search{display:flex;gap:8px;flex:1;min-width:240px;max-width:460px}
.wx-search input{flex:1;height:44px;border-radius:999px;border:1px solid rgba(255,255,255,.55);background:rgba(255,255,255,.22);color:#fff;padding:0 18px;outline:none;font-size:15px}
.wx-search input::placeholder{color:rgba(255,255,255,.75)}
.wx-search input:focus{border-color:#fff;background:rgba(255,255,255,.32)}
.wx-search button,.wx-refresh{height:44px;border-radius:999px;border:1px solid rgba(255,255,255,.55);background:rgba(255,255,255,.25);color:#fff;font-weight:700;padding:0 18px;cursor:pointer}
.wx-search button:hover,.wx-refresh:hover{background:rgba(255,255,255,.4)}
.wx-clock{text-align:right;font-weight:600;line-height:1.35}
.wx-clock .wx-time{font-size:22px}
.wx-clock .wx-date{font-size:13px;opacity:.85}
.wx-hero{display:flex;justify-content:space-between;align-items:flex-end;gap:20px;flex-wrap:wrap;margin-top:auto;padding-top:34px}
.wx-cond{font-size:clamp(40px,6.4vw,68px);line-height:1.04;font-weight:300;margin:0;letter-spacing:-.01em}
.wx-cond b{font-weight:700}
.wx-place{font-size:16px;font-weight:700;margin-top:10px}
.wx-place small{display:block;font-weight:400;opacity:.85;font-size:13px;margin-top:2px}
.wx-temp{text-align:right}
.wx-big{font-size:clamp(96px,15vw,150px);line-height:.9;font-weight:200;letter-spacing:-.03em}
.wx-temp-sub{font-size:14px;font-weight:600;margin-top:8px}
.wx-temp-sub span{opacity:.85;font-weight:400}
.wx-live{display:inline-block;font-size:11px;font-weight:800;letter-spacing:.08em;background:rgba(255,255,255,.28);border:1px solid rgba(255,255,255,.5);border-radius:999px;padding:3px 10px;margin-bottom:10px}
.wx-live i{display:inline-block;width:7px;height:7px;border-radius:50%;background:#4ade80;margin-right:6px;vertical-align:1px}
.wx-stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:26px}
.wx-stat{background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.35);border-radius:16px;padding:12px 16px;backdrop-filter:blur(6px)}
.wx-stat .k{font-size:12px;font-weight:700;letter-spacing:.05em;opacity:.85}
.wx-stat .v{font-size:21px;font-weight:700;margin-top:2px}
.wx-stat .v small{font-size:13px;font-weight:400;opacity:.85}
.wx-err{margin-top:14px;background:rgba(127,29,29,.55);border:1px solid rgba(255,255,255,.5);border-radius:12px;padding:10px 14px;font-weight:600}
.wx-card{background:var(--surface);border:1px solid var(--border);border-radius:20px;padding:18px 20px;margin-bottom:18px;box-shadow:var(--shadow,0 8px 24px -12px rgba(15,42,80,.18))}
.wx-card h3{margin:0 0 4px;font-size:17px}
.wx-card .muted{font-size:13px}
.wx-cities{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:14px}
.wx-city{border:1px solid var(--border);border-radius:16px;padding:14px;cursor:pointer;background:var(--surface-2);transition:transform .15s ease,box-shadow .15s ease}
.wx-city:hover{transform:translateY(-2px);box-shadow:0 10px 22px -10px rgba(15,42,80,.35)}
.wx-city.active{border-color:var(--accent);box-shadow:0 0 0 2px var(--accent-soft)}
.wx-city .nm{font-weight:700}
.wx-city .tp{font-size:30px;font-weight:300;line-height:1.1;margin:4px 0}
.wx-city .cd{font-size:12px;color:var(--muted)}
.wx-dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;vertical-align:0}
.wx-curve-scroll{overflow-x:auto;margin-top:10px}
.wx-curve-scroll svg{display:block;min-width:640px;width:100%;height:auto}
.wx-hilo{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
.wx-chip{display:inline-block;background:var(--accent-soft);color:var(--accent-text);border-radius:999px;padding:4px 12px;font-size:13px;font-weight:700}
.wx-src{color:var(--muted);font-size:12.5px;text-align:center;margin:4px 0 18px}
.wx-off{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;min-height:560px;padding:30px;color:#fff}
.wx-off h2{font-size:30px;margin:12px 0 6px;font-weight:700}
.wx-off p{max-width:520px;opacity:.92}
.wx-off .wx-ico{font-size:52px}
.wx-off button{margin-top:18px;height:46px;border-radius:999px;border:1px solid rgba(255,255,255,.6);background:rgba(255,255,255,.25);color:#fff;font-weight:700;padding:0 22px;cursor:pointer}
@media (max-width:640px){
  .wx-stage,.wx-inner{min-height:500px}
  .wx-inner{padding:20px 18px 16px}
  .wx-stats{grid-template-columns:repeat(2,1fr)}
  .wx-cities{grid-template-columns:repeat(2,1fr)}
  .wx-clock{display:none}
  .wx-temp{text-align:left}
}`;
      document.head.appendChild(st);
    }

    /* ---------- live effects engine (canvas, no assets) ---------- */
    const Fx = (function () {
      let raf = 0, cv = null, ctx = null, W = 0, H = 0, dpr = 1;
      let group = 'clear', night = false, reduced = false, running = false;
      let drops = [], flakes = [], clouds = [], stars = [], bands = [], splashes = [];
      let bolt = null, nextFlash = 0, last = 0, flashEl = null, ro = null;
      const rnd = (a, b) => a + Math.random() * (b - a);
      function resize() {
        if (!cv) return;
        const r = cv.parentElement.getBoundingClientRect();
        dpr = Math.min(window.devicePixelRatio || 1, 1.5);
        W = Math.max(320, r.width); H = Math.max(320, r.height);
        cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      }
      function seed() {
        drops = []; flakes = []; clouds = []; stars = []; bands = []; splashes = [];
        const nCloud = group === 'cloudy' ? 7 : group === 'partly' ? 3
          : (group === 'rain' || group === 'thunder' || group === 'snow' || group === 'drizzle') ? 5 : 0;
        for (let i = 0; i < nCloud; i++)
          clouds.push({ x: rnd(-0.2, 1.1) * W, y: rnd(0.06, 0.42) * H, s: rnd(90, 190), v: rnd(5, 13), a: group === 'cloudy' ? rnd(0.75, 0.95) : rnd(0.55, 0.8) });
        if (group === 'rain' || group === 'thunder') {
          for (let i = 0; i < 130; i++)
            drops.push({ x: rnd(0, W), y: rnd(0, H), l: rnd(13, 26), v: rnd(520, 780) });
        } else if (group === 'drizzle') {
          for (let i = 0; i < 60; i++)
            drops.push({ x: rnd(0, W), y: rnd(0, H), l: rnd(8, 14), v: rnd(300, 460) });
        }
        if (group === 'snow')
          for (let i = 0; i < 85; i++)
            flakes.push({ x: rnd(0, W), y: rnd(0, H), r: rnd(1.6, 3.6), v: rnd(38, 88), ph: rnd(0, 6.28) });
        if (night)
          for (let i = 0; i < 90; i++)
            stars.push({ x: rnd(0, W), y: rnd(0, 0.55) * H, r: rnd(0.6, 1.8), ph: rnd(0, 6.28) });
        if (group === 'fog')
          for (let i = 0; i < 4; i++)
            bands.push({ y: (0.3 + i * 0.17) * H, h: rnd(42, 72), v: rnd(6, 14) * (i % 2 ? 1 : -1), x: rnd(-W, 0), a: rnd(0.09, 0.15) });
        nextFlash = performance.now() + rnd(2500, 6000);
      }
      function drawCloud(c, t) {
        const g = ctx.createRadialGradient(0, 0, 0, 0, 0, c.s);
        g.addColorStop(0, 'rgba(255,255,255,' + c.a + ')');
        g.addColorStop(0.7, 'rgba(255,255,255,' + (c.a * 0.55) + ')');
        g.addColorStop(1, 'rgba(255,255,255,0)');
        ctx.fillStyle = g;
        ctx.beginPath();
        [[0, 0, 0.52], [-0.45, 0.12, 0.34], [0.45, 0.12, 0.38], [-0.2, -0.18, 0.32], [0.24, -0.14, 0.36]].forEach((p) => {
          ctx.moveTo(p[0] * c.s + p[2] * c.s, p[1] * c.s);
          ctx.arc(p[0] * c.s, p[1] * c.s, p[2] * c.s, 0, 6.2832);
        });
        ctx.fill();
      }
      function drawSun(t) {
        const x = W * 0.76, y = H * 0.24;
        const g = ctx.createRadialGradient(x, y, 0, x, y, 150);
        g.addColorStop(0, 'rgba(255,240,180,0.85)'); g.addColorStop(1, 'rgba(255,240,180,0)');
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, 150, 0, 6.2832); ctx.fill();
        ctx.save(); ctx.translate(x, y); ctx.rotate(t * 0.00004);
        ctx.strokeStyle = 'rgba(255,246,210,0.85)'; ctx.lineWidth = 3; ctx.lineCap = 'round';
        for (let i = 0; i < 12; i++) {
          const a = (i / 12) * 6.2832;
          ctx.beginPath();
          ctx.moveTo(Math.cos(a) * 46, Math.sin(a) * 46);
          ctx.lineTo(Math.cos(a) * 60, Math.sin(a) * 60);
          ctx.stroke();
        }
        ctx.restore();
        ctx.fillStyle = '#FFF7D6'; ctx.beginPath(); ctx.arc(x, y, 34, 0, 6.2832); ctx.fill();
      }
      function drawMoon(t) {
        const x = W * 0.76, y = H * 0.22;
        const g = ctx.createRadialGradient(x, y, 0, x, y, 90);
        g.addColorStop(0, 'rgba(220,230,255,0.5)'); g.addColorStop(1, 'rgba(220,230,255,0)');
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, 90, 0, 6.2832); ctx.fill();
        ctx.fillStyle = '#F4F1DE'; ctx.beginPath(); ctx.arc(x, y, 26, 0, 6.2832); ctx.fill();
        ctx.fillStyle = 'rgba(180,175,150,0.25)';
        ctx.beginPath(); ctx.arc(x - 8, y - 5, 6, 0, 6.2832); ctx.fill();
        ctx.beginPath(); ctx.arc(x + 9, y + 8, 4, 0, 6.2832); ctx.fill();
      }
      function drawBolt() {
        if (!bolt) return;
        ctx.save();
        ctx.strokeStyle = 'rgba(255,255,255,0.95)'; ctx.lineWidth = 2.5;
        ctx.shadowColor = '#cfe4ff'; ctx.shadowBlur = 18; ctx.lineJoin = 'round';
        ctx.beginPath(); ctx.moveTo(bolt.pts[0][0], bolt.pts[0][1]);
        bolt.pts.forEach((p) => ctx.lineTo(p[0], p[1]));
        ctx.stroke(); ctx.restore();
      }
      function frame(ts) {
        if (!running || !cv || !document.contains(cv)) { running = false; return; }
        // Schedule the next frame FIRST: a transient draw error must
        // never kill the animation loop permanently.
        if (!reduced) raf = requestAnimationFrame(frame);
        else running = false;
        // rAF timestamps can precede performance.now() sampled in start()
        // by a few ms (vsync time) — clamp, or dt goes negative and the
        // splash ellipse gets a negative radius and throws.
        const dt = Math.max(0, Math.min(0.05, (ts - last) / 1000 || 0.016)); last = ts;
        ctx.clearRect(0, 0, W, H);
        if (night) {
          stars.forEach((s) => {
            ctx.globalAlpha = 0.3 + 0.65 * Math.abs(Math.sin(ts * 0.001 + s.ph));
            ctx.fillStyle = '#fff';
            ctx.beginPath(); ctx.arc(s.x, s.y, s.r, 0, 6.2832); ctx.fill();
          });
          ctx.globalAlpha = 1;
          drawMoon(ts);
        } else if (group === 'clear' || group === 'partly') drawSun(ts);
        clouds.forEach((c) => {
          c.x += c.v * dt;
          if (c.x - c.s > W) { c.x = -c.s; c.y = rnd(0.06, 0.42) * H; }
          ctx.save(); ctx.translate(c.x, c.y); drawCloud(c, ts); ctx.restore();
        });
        if (group === 'fog') {
          bands.forEach((b) => {
            b.x += b.v * dt;
            if (b.x > W * 0.4) b.x = -W * 0.7;
            if (b.x < -W * 0.75) b.x = W * 0.35;
            const g = ctx.createLinearGradient(0, b.y - b.h / 2, 0, b.y + b.h / 2);
            g.addColorStop(0, 'rgba(255,255,255,0)');
            g.addColorStop(0.5, 'rgba(255,255,255,' + b.a + ')');
            g.addColorStop(1, 'rgba(255,255,255,0)');
            ctx.fillStyle = g;
            ctx.fillRect(b.x, b.y - b.h / 2, W * 0.75, b.h);
          });
        }
        if (drops.length) {
          ctx.strokeStyle = 'rgba(255,255,255,0.55)'; ctx.lineWidth = 1.4; ctx.lineCap = 'round';
          ctx.beginPath();
          drops.forEach((d) => {
            ctx.moveTo(d.x, d.y); ctx.lineTo(d.x - d.l * 0.16, d.y + d.l);
          });
          ctx.stroke();
          drops.forEach((d) => {
            d.y += d.v * dt; d.x -= d.v * 0.16 * dt;
            if (d.y > H - 8) {
              splashes.push({ x: d.x, y: H - 8, life: 0 });
              d.y = rnd(-40, -4); d.x = rnd(0, W);
            }
          });
          splashes = splashes.filter((s) => s.life < 1);
          splashes.forEach((s) => {
            s.life += dt * 6;
            ctx.strokeStyle = 'rgba(255,255,255,' + (0.5 * (1 - s.life)) + ')';
            ctx.lineWidth = 1.2;
            ctx.beginPath(); ctx.ellipse(s.x, s.y, Math.max(0.1, s.life * 22), Math.max(0.1, s.life * 6), 0, 0, 6.2832); ctx.stroke();
          });
        }
        if (flakes.length) {
          ctx.fillStyle = 'rgba(255,255,255,0.92)';
          flakes.forEach((f) => {
            f.y += f.v * dt; f.x += (Math.sin(ts * 0.001 + f.ph) * 16 + 6) * dt;
            if (f.y > H + 4) { f.y = rnd(-20, -4); f.x = rnd(0, W); }
            ctx.beginPath(); ctx.arc(f.x, f.y, f.r, 0, 6.2832); ctx.fill();
          });
        }
        if (group === 'thunder') {
          if (ts > nextFlash) {
            nextFlash = ts + rnd(3500, 8500);
            const bx = rnd(W * 0.3, W * 0.7);
            const pts = [[bx, H * 0.16]]; let y = H * 0.16, x = bx;
            while (y < H * 0.62) { x += rnd(-26, 26); y += rnd(26, 52); pts.push([x, y]); }
            bolt = { pts, life: 0.14 };
            if (flashEl) { flashEl.style.opacity = '0.55'; setTimeout(() => { if (flashEl) flashEl.style.opacity = '0'; }, 90); }
          }
          if (bolt) {
            bolt.life -= dt;
            if (bolt.life > 0) drawBolt(); else bolt = null;
          }
        }
      }
      function start(canvas, grp, isNight, flashOverlay) {
        stop();
        cv = canvas; ctx = canvas.getContext('2d'); flashEl = flashOverlay || null;
        group = grp; night = !!isNight;
        reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
        resize(); seed();
        if (ro) ro.disconnect();
        ro = new ResizeObserver(() => { resize(); seed(); if (reduced) frame(performance.now()); });
        if (cv.parentElement) ro.observe(cv.parentElement);
        document.removeEventListener('visibilitychange', onVis);
        document.addEventListener('visibilitychange', onVis);
        last = performance.now(); running = true;
        if (reduced) frame(last);
        else raf = requestAnimationFrame(frame);
      }
      function onVis() {
        if (!cv) return;
        if (document.hidden) { if (raf) cancelAnimationFrame(raf); raf = 0; running = false; }
        else if (!running && !reduced) { last = performance.now(); running = true; raf = requestAnimationFrame(frame); }
      }
      function stop() {
        running = false;
        if (raf) cancelAnimationFrame(raf);
        raf = 0;
        if (ro) { ro.disconnect(); ro = null; }
        document.removeEventListener('visibilitychange', onVis);
        cv = null; ctx = null; flashEl = null;
      }
      return { start, stop };
    })();

    /* ---------- helpers ---------- */
    let fxTimer = 0, clockTimer = 0;
    function compass(deg) {
      if (deg === null || deg === undefined) return '';
      const dirs = lt('windDir');
      return dirs[Math.round(((deg % 360) + 360) % 360 / 45) % 8] || '';
    }
    function clockHtml() {
      const now = new Date();
      const time = now.toLocaleTimeString(LANG === 'bn' ? 'bn-BD' : 'en-GB', { hour: '2-digit', minute: '2-digit' });
      const date = now.toLocaleDateString(LANG === 'bn' ? 'bn-BD' : 'en-GB', { weekday: 'long', day: 'numeric', month: 'long' });
      return '<div class="wx-time">' + esc(time) + '</div><div class="wx-date">' + esc(date) + '</div>';
    }
    function condLabel(c) { return LANG === 'bn' ? c.label_bn : c.label_en; }
    function dotColor(g) {
      return { clear: '#fbbf24', partly: '#fbbf24', cloudy: '#94a3b8', fog: '#cbd5e1', drizzle: '#60a5fa', rain: '#3b82f6', snow: '#e0f2fe', thunder: '#8b5cf6' }[g] || '#60a5fa';
    }
    function curveSvg(hours) {
      const pts = hours.filter((h) => h.temperature_c !== null && h.temperature_c !== undefined);
      if (pts.length < 2) return '<p class="muted">—</p>';
      const Wd = 720, Ht = 180, padX = 8, padT = 30, padB = 26;
      const temps = pts.map((p) => p.temperature_c);
      let mn = Math.min.apply(null, temps), mx = Math.max.apply(null, temps);
      if (mx - mn < 2) { mx += 1; mn -= 1; }
      const X = (i) => padX + (i * (Wd - padX * 2)) / (pts.length - 1);
      const Y = (t) => padT + (1 - (t - mn) / (mx - mn)) * (Ht - padT - padB);
      const P = pts.map((p, i) => [X(i), Y(p.temperature_c)]);
      let d = 'M ' + P[0][0].toFixed(1) + ' ' + P[0][1].toFixed(1);
      for (let i = 0; i < P.length - 1; i++) {
        const p0 = P[Math.max(0, i - 1)], p1 = P[i], p2 = P[i + 1], p3 = P[Math.min(P.length - 1, i + 2)];
        const c1x = p1[0] + (p2[0] - p0[0]) / 6, c1y = p1[1] + (p2[1] - p0[1]) / 6;
        const c2x = p2[0] - (p3[0] - p1[0]) / 6, c2y = p2[1] - (p3[1] - p1[1]) / 6;
        d += ' C ' + c1x.toFixed(1) + ' ' + c1y.toFixed(1) + ' ' + c2x.toFixed(1) + ' ' + c2y.toFixed(1) + ' ' + p2[0].toFixed(1) + ' ' + p2[1].toFixed(1);
      }
      const area = d + ' L ' + P[P.length - 1][0].toFixed(1) + ' ' + (Ht - padB) + ' L ' + P[0][0].toFixed(1) + ' ' + (Ht - padB) + ' Z';
      const hi = pts.reduce((a, b) => (b.temperature_c > a.temperature_c ? b : a), pts[0]);
      const lo = pts.reduce((a, b) => (b.temperature_c < a.temperature_c ? b : a), pts[0]);
      const dots = pts.map((p, i) =>
        '<circle cx="' + X(i).toFixed(1) + '" cy="' + Y(p.temperature_c).toFixed(1) + '" r="3.2" fill="#2563EB" data-temp="' + p.temperature_c + '" data-time="' + esc(p.time || '') + '"><title>' + esc(p.hour || '') + ' — ' + p.temperature_c + '°C</title></circle>').join('');
      const labels = pts.map((p, i) =>
        (i % 4 === 0) ? '<text x="' + X(i).toFixed(1) + '" y="' + (Ht - 6) + '" font-size="11" fill="#5D6A65" text-anchor="middle">' + esc(p.hour || '') + '</text>' : '').join('');
      return '<svg viewBox="0 0 ' + Wd + ' ' + Ht + '" role="img" aria-label="' + esc(lt('next24')) + '">'
        + '<defs><linearGradient id="wxg" x1="0" y1="0" x2="0" y2="1">'
        + '<stop offset="0" stop-color="#2563EB" stop-opacity="0.25"/><stop offset="1" stop-color="#2563EB" stop-opacity="0.02"/>'
        + '</linearGradient></defs>'
        + '<path d="' + area + '" fill="url(#wxg)"/>'
        + '<path d="' + d + '" fill="none" stroke="#2563EB" stroke-width="2.5" stroke-linecap="round"/>'
        + dots + labels
        + '<text x="' + X(pts.indexOf(hi)).toFixed(1) + '" y="' + (Y(hi.temperature_c) - 10).toFixed(1) + '" font-size="11" font-weight="700" fill="#17201D" text-anchor="middle">' + esc(lt('high')) + ' ' + hi.temperature_c + '°C</text>'
        + '<text x="' + X(pts.indexOf(lo)).toFixed(1) + '" y="' + (Y(lo.temperature_c) + 20).toFixed(1) + '" font-size="11" font-weight="700" fill="#17201D" text-anchor="middle">' + esc(lt('low')) + ' ' + lo.temperature_c + '°C</text>'
        + '</svg>';
    }

    /* ---------- data + render ---------- */
    let currentPlace = (parts && parts[0]) ? decodeURIComponent(parts[0]) : 'Dhaka';
    let lastData = null;

    function stageFx(d) {
      const g = d.current.condition.group;
      const night = d.current.is_day === 0;
      if (g === 'clear' && night) return 'clear-night';
      if (g === 'partly' && night) return 'partly-night';
      return g;
    }

    async function load(place) {
      currentPlace = place;
      const stage = document.getElementById('wx-stage');
      const errBox = document.getElementById('wx-err');
      if (errBox) errBox.remove();
      try {
        const d = await api('/api/v2/weather/current?place=' + encodeURIComponent(place));
        lastData = d;
        renderStage(d);
        document.querySelectorAll('.wx-city').forEach((el) => el.classList.toggle('active', (el.getAttribute('data-place') || '').toLowerCase() === (place || '').toLowerCase()));
      } catch (e) {
        const msg = String((e && e.message) || '');
        if (stage && /not found|পেলাম না/i.test(msg)) {
          if (!document.getElementById('wx-err')) {
            const div = document.createElement('div');
            div.id = 'wx-err'; div.className = 'wx-err'; div.textContent = lt('notFound');
            const top = stage.querySelector('.wx-top');
            if (top) top.after(div);
          }
        } else {
          renderOffline(msg);
        }
      }
    }

    function renderStage(d) {
      const stage = document.getElementById('wx-stage');
      if (!stage) return;
      const c = d.current, cond = c.condition;
      const fx = stageFx(d);
      stage.setAttribute('data-fx', fx);
      const group = cond.group, night = c.is_day === 0;
      const label = condLabel(cond);
      const main = label;
      stage.querySelector('.wx-inner').innerHTML =
        '<div class="wx-top">'
        + '<form class="wx-search" id="wx-form"><input id="wx-q" type="text" placeholder="' + esc(lt('searchPh')) + '" value="' + esc(d.place) + '" aria-label="' + esc(lt('searchPh')) + '">'
        + '<button type="submit">' + esc(lt('search')) + '</button></form>'
        + '<button type="button" class="wx-refresh" id="wx-refresh" title="' + esc(lt('refresh')) + '">↻</button>'
        + '<div class="wx-clock" id="wx-clock">' + clockHtml() + '</div>'
        + '</div>'
        + '<div class="wx-hero"><div>'
        + '<span class="wx-live"><i></i>' + esc(lt('live')) + '</span>'
        + '<h1 class="wx-cond">' + esc(main) + '</h1>'
        + '<div class="wx-place">' + esc(d.resolved_as.split('/')[0].trim()) + '<small>' + esc(d.resolved_as.split('/')[1] ? d.resolved_as.split('/')[1].trim() : '') + '</small></div>'
        + '</div><div class="wx-temp"><div class="wx-big">' + esc(String(num(c.temperature_c, '—'))) + '°</div>'
        + '<div class="wx-temp-sub">' + esc(lt('feels')) + ' ' + esc(String(num(c.feels_like_c, '—'))) + '° · <span>' + esc(lt('high')) + ' ' + esc(String(num(d.today.max_c, '—'))) + '° / ' + esc(lt('low')) + ' ' + esc(String(num(d.today.min_c, '—'))) + '°</span></div>'
        + '</div></div>'
        + '<div class="wx-stats">'
        + '<div class="wx-stat"><div class="k">' + esc(lt('humidity')) + '</div><div class="v">' + esc(String(num(c.humidity_pct, '—'))) + ' <small>%</small></div></div>'
        + '<div class="wx-stat"><div class="k">' + esc(lt('wind')) + '</div><div class="v">' + esc(String(num(c.wind_speed_kmh, '—'))) + ' <small>km/h ' + esc(compass(c.wind_direction_deg)) + '</small></div></div>'
        + '<div class="wx-stat"><div class="k">' + esc(lt('uv')) + '</div><div class="v">' + esc(String(num(c.uv_index, '—'))) + ' <small>/ 10</small></div></div>'
        + '<div class="wx-stat"><div class="k">' + esc(lt('precip')) + '</div><div class="v">' + esc(String(num(c.precipitation_mm, '—'))) + ' <small>mm</small></div></div>'
        + '<div class="wx-stat"><div class="k">' + esc(lt('feels')) + '</div><div class="v">' + esc(String(num(c.feels_like_c, '—'))) + '°</div></div>'
        + '<div class="wx-stat"><div class="k">' + esc(lt('high')) + ' / ' + esc(lt('low')) + '</div><div class="v">' + esc(String(num(d.today.max_c, '—'))) + '° / ' + esc(String(num(d.today.min_c, '—'))) + '°</div></div>'
        + '</div>';
      const form = document.getElementById('wx-form');
      if (form) form.addEventListener('submit', (ev) => {
        ev.preventDefault();
        const q = (document.getElementById('wx-q').value || '').trim();
        if (q) load(q);
      });
      const rf = document.getElementById('wx-refresh');
      if (rf) rf.addEventListener('click', () => load(currentPlace));
      if (clockTimer) clearInterval(clockTimer);
      clockTimer = setInterval(() => {
        const cl = document.getElementById('wx-clock');
        if (cl) cl.innerHTML = clockHtml();
      }, 30000);
      const cv = stage.querySelector('.wx-canvas');
      const fl = stage.querySelector('.wx-flash');
      Fx.start(cv, group, night, fl);
      const curve = document.getElementById('wx-curve');
      if (curve) {
        curve.innerHTML = curveSvg(d.next_24h || []);
        const hilo = document.getElementById('wx-hilo');
        if (hilo) {
          const temps = (d.next_24h || []).map((h) => h.temperature_c).filter((t) => t !== null && t !== undefined);
          hilo.innerHTML = temps.length
            ? '<span class="wx-chip">' + esc(lt('high')) + ' ' + Math.max.apply(null, temps) + '°C</span>'
            + '<span class="wx-chip">' + esc(lt('low')) + ' ' + Math.min.apply(null, temps) + '°C</span>'
            + '<span class="wx-chip">' + esc(lt('next24')) + '</span>'
            : '';
        }
      }
    }

    function renderOffline(msg) {
      Fx.stop();
      const stage = document.getElementById('wx-stage');
      if (!stage) return;
      stage.setAttribute('data-fx', 'offline');
      stage.querySelector('.wx-inner').innerHTML =
        '<div class="wx-off"><div class="wx-ico">🌥</div>'
        + '<h2>' + esc(lt('offlineTitle')) + '</h2>'
        + '<p>' + esc(lt('offlineBody')) + '</p>'
        + (msg ? '<p style="opacity:.75;font-size:13px">' + esc(msg) + '</p>' : '')
        + '<button type="button" id="wx-retry">' + esc(lt('retry')) + '</button></div>';
      const b = document.getElementById('wx-retry');
      if (b) b.addEventListener('click', () => load(currentPlace));
    }

    async function renderCities() {
      const box = document.getElementById('wx-cities');
      if (!box) return;
      try {
        const d = await api('/api/v2/weather/cities');
        box.innerHTML = (d.cities || []).map((c) =>
          '<div class="wx-city" data-place="' + esc(c.name_en) + '" role="button" tabindex="0">'
          + '<div class="nm">' + esc(LANG === 'bn' ? c.name_bn : c.name_en) + '</div>'
          + '<div class="tp">' + (c.available ? esc(String(c.temperature_c)) + '°' : '—') + '</div>'
          + '<div class="cd">' + (c.available && c.condition
            ? '<span class="wx-dot" style="background:' + dotColor(c.condition.group) + '"></span>' + esc(condLabel(c.condition))
            : esc(lt('unavailable'))) + '</div>'
          + '</div>').join('');
        box.querySelectorAll('.wx-city').forEach((el) => {
          const go = () => load(el.getAttribute('data-place'));
          el.addEventListener('click', go);
          el.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); go(); } });
        });
      } catch (e) {
        box.innerHTML = '<p class="muted">' + esc(lt('unavailable')) + '</p>';
      }
    }

    /* ---------- page skeleton + first load ---------- */
    Fx.stop();
    if (fxTimer) clearInterval(fxTimer);
    if (clockTimer) { clearInterval(clockTimer); clockTimer = 0; }
    view.innerHTML =
      '<div class="wx-wrap">'
      + '<div class="wx-stage" id="wx-stage" data-fx="offline"><canvas class="wx-canvas"></canvas><div class="wx-flash"></div>'
      + '<div class="wx-inner"><p class="wx-live" style="margin-top:40px">' + esc(lt('loading')) + '</p></div></div>'
      + '<div class="wx-card"><h3>' + esc(lt('cities')) + '</h3><div class="wx-cities" id="wx-cities"><p class="muted">' + esc(lt('loading')) + '</p></div></div>'
      + '<div class="wx-card"><h3>' + esc(lt('next24')) + '</h3><p class="muted">' + esc(lt('sub')) + '</p>'
      + '<div class="wx-curve-scroll" id="wx-curve"></div><div class="wx-hilo" id="wx-hilo"></div></div>'
      + '<p class="wx-src">' + esc(lt('src')) + '</p>'
      + '</div>';
    renderCities();
    await load(currentPlace);
  }
};
