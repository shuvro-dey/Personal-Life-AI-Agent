'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["learn"] = {
  group_bn: "শিক্ষা", group_en: "Education",
  title_bn: "পড়াশোনা", title_en: "Learning", icon: "📚",
  render: async function () {
    const view = document.getElementById('view');
    const L = {
      bn: { title: "পড়াশোনা", sub: "ফ্ল্যাশকার্ড, নোট, মক টেস্ট, সিলেবাস ও পড়ার টাইমার — সব আপনার নিজের তথ্য থেকে।",
        decks: "ফ্ল্যাশকার্ড ডেক", newDeck: "নতুন ডেক", deckTitle: "ডেকের নাম", subject: "বিষয়",
        add: "যোগ করুন", cards: "কার্ড", due: "আজ পড়ার মতো", study: "পড়ুন", del: "মুছুন",
        front: "সামনে (প্রশ্ন)", back: "পেছনে (উত্তর)", addCard: "কার্ড যোগ করুন",
        notes: "নোট", newNote: "নতুন নোট", noteTitle: "শিরোনাম", body: "নোটের লেখা",
        search: "খুঁজুন…", save: "সংরক্ষণ", edit: "সম্পাদনা", cancel: "বাতিল",
        mock: "মক টেস্ট (আপনার নোট থেকে)", genMock: "মক টেস্ট বানান", take: "পরীক্ষা দিন",
        draftNote: "তৈরি খসড়া — উত্তর নিজে যাচাই করুন।", score: "ফলাফল", submit: "জমা দিন",
        syllabus: "সিলেবাস অগ্রগতি", chapter: "অধ্যায়", done: "শেষ", of: "এর মধ্যে",
        examDate: "পরীক্ষার তারিখ", plan: "পাঠ পরিকল্পনা", makePlan: "পরিকল্পনা দেখুন",
        timer: "পড়ার টাইমার", start: "শুরু", stopStop: "থামান ও সংরক্ষণ", minutes: "মিনিট",
        sessions: "পড়ার সেশন", totalMin: "মোট মিনিট", min7d: "গত ৭ দিনে (মিনিট)",
        again: "আবার", hard: "কঠিন", good: "ভালো", easy: "সহজ", showAns: "উত্তর দেখুন",
        empty: "এখনো কিছু নেই।", noDue: "আজ পড়ার মতো কার্ড নেই। 🎉", nextDue: "পরের পড়া",
        confirmDel: "মুছে ফেলবেন?", saved: "সংরক্ষিত হয়েছে", planNote: "পরিকল্পনাটি শুধু আপনার দেওয়া তারিখ ও অধ্যায় থেকে তৈরি।",
        daysLeft: "দিন বাকি", remaining: "বাকি অধ্যায়", close: "বন্ধ করুন",
        studyTime: "পড়ার সময়", totalTime: "মোট পড়ার সময়", sessionsCount: "সেশন", streak: "স্ট্রিক", dayStreak: "দিনের স্ট্রিক",
        subjectBreakdown: "বিষয়ভিত্তিক সময়", segDay: "আজ", segWeek: "সপ্তাহ", segMonth: "মাস",
        noSessions: "এখনো কোনো পড়ার সেশন নেই। টাইমার দিয়ে প্রথম সেশনটি শুরু করুন।", startTimer: "টাইমার শুরু করুন",
        chaptersDone: "অধ্যায় শেষ", nextExam: "পরের পরীক্ষা", focus: "আজকের ফোকাস", periodMin: "মিনিট", recentSessions: "সাম্প্রতিক সেশন থেকে",
        totalWord: "মোট", otherSubj: "অন্যান্য" },
      en: { title: "Learning", sub: "Flashcards, notes, mock tests, syllabus and study timer — all from your own data.",
        decks: "Flashcard Decks", newDeck: "New deck", deckTitle: "Deck title", subject: "Subject",
        add: "Add", cards: "cards", due: "due today", study: "Study", del: "Delete",
        front: "Front (question)", back: "Back (answer)", addCard: "Add card",
        notes: "Notes", newNote: "New note", noteTitle: "Title", body: "Note text",
        search: "Search…", save: "Save", edit: "Edit", cancel: "Cancel",
        mock: "Mock Tests (from your notes)", genMock: "Generate mock test", take: "Take test",
        draftNote: "Generated draft — check the answers yourself.", score: "Score", submit: "Submit",
        syllabus: "Syllabus Progress", chapter: "Chapter", done: "done", of: "of",
        examDate: "Exam date", plan: "Study Plan", makePlan: "Show plan",
        timer: "Study Timer", start: "Start", stopStop: "Stop & save", minutes: "minutes",
        sessions: "Study Sessions", totalMin: "Total minutes", min7d: "Last 7 days (min)",
        again: "Again", hard: "Hard", good: "Good", easy: "Easy", showAns: "Show answer",
        empty: "Nothing yet.", noDue: "No cards due today. 🎉", nextDue: "Next review",
        confirmDel: "Delete this?", saved: "Saved", planNote: "This plan is built only from the date and chapters you entered.",
        daysLeft: "days left", remaining: "chapters left", close: "Close",
        studyTime: "Study Time", totalTime: "Total study time", sessionsCount: "Sessions", streak: "Streak", dayStreak: "day streak",
        subjectBreakdown: "Time by Subject", segDay: "Today", segWeek: "Week", segMonth: "Month",
        noSessions: "No study sessions yet. Start your first session with the timer.", startTimer: "Start the timer",
        chaptersDone: "chapters done", nextExam: "Next exam", focus: "Today's focus", periodMin: "minutes", recentSessions: "From your recent sessions",
        totalWord: "Total", otherSubj: "Other" }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    const K = window.__CARDKIT__ || null;
    const ckTile = (ic, tint, letter) => K ? K.tile(ic, tint, letter) : '<span class="gl-tile">' + esc(letter || '?') + '</span>';
    const ckChip = (t, kind) => K ? K.chip(t, kind) : '<span class="gl-chip">' + esc(t) + '</span>';
    const ckBar = (p, kind) => K ? K.bar(p, kind) : '<div class="gl-bar"><i style="width:' + Math.max(0, Math.min(100, Number(p) || 0)) + '%"></i></div>';
    const ckEmpty = (ic, text, cta, tint) => K ? K.empty(ic, text, cta, tint) : '<div class="gl-empty"><span>' + esc(text) + '</span>' + (cta || '') + '</div>';
    const ckHead = (ic, title, sub, count, tint) => K ? K.cardHead(ic, title, sub, count, tint) : '<h2 class="gl-h"><span>' + esc(title) + '</span>' + (count === undefined || count === null ? '' : '<span class="gl-count">' + esc(count) + '</span>') + '</h2>';
    const GLSTYLE = '<style>.gl-sec{margin:26px 0 4px}.gl-sec-head{display:flex;align-items:baseline;gap:10px;border-bottom:1px solid var(--border);padding-bottom:9px;margin-bottom:14px}.gl-sec-label{font-size:12px;font-weight:800;letter-spacing:.09em;text-transform:uppercase;color:var(--muted)}.gl-count{margin-left:auto;flex-shrink:0;background:var(--accent-soft);color:var(--accent-text);border-radius:999px;padding:2px 10px;font-size:12px;font-weight:800;font-variant-numeric:tabular-nums}.gl-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin-bottom:16px}.gl-grid>.card{margin-bottom:0}@media(min-width:701px){.gl-grid>.card:last-child:nth-child(odd){grid-column:span 2}}.gl-span2{grid-column:1/-1}@media(max-width:700px){.gl-grid{grid-template-columns:1fr}}h2.gl-h,h3.gl-h{display:flex;align-items:baseline;gap:10px;border-bottom:1px solid var(--border);padding-bottom:10px;margin-bottom:14px;font-size:17px}h2.gl-h>span:first-child,h3.gl-h>span:first-child{flex:1;min-width:0}h2.gl-h .gl-count,h3.gl-h .gl-count{margin-left:0}.gl-chip{display:inline-block;border-radius:999px;padding:2px 9px;font-size:12px;font-weight:800;background:var(--surface-muted);color:var(--text);white-space:nowrap;font-variant-numeric:tabular-nums}.gl-chip-hot{background:var(--danger-soft);color:var(--danger)}.gl-chip-acc{background:var(--accent-soft);color:var(--accent-text)}.gl-tile{width:38px;height:38px;border-radius:11px;background:var(--accent-soft);color:var(--accent-text);display:grid;place-items:center;font-weight:800;font-size:16px;flex-shrink:0}.gl-bar{height:8px;border-radius:99px;background:var(--surface-muted);overflow:hidden;margin-top:8px}.gl-bar>i{display:block;height:100%;background:var(--accent);border-radius:99px}.gl-empty{display:flex;align-items:center;gap:10px;justify-content:space-between;padding:10px 14px;border:1.5px dashed var(--border-strong);border-radius:12px;background:var(--surface-2);color:var(--muted);font-size:13.5px}.card .field-row{flex-wrap:wrap}.card .field-row>.field,.card .field-row>input,.card .field-row>select,.card .field-row>textarea,.card .field-row>button{flex:1 1 170px;min-width:0}.card .field-row>button:not(.btn-primary){flex:0 1 auto}details.gl-col{margin-bottom:16px}details.gl-col>summary{list-style:none;cursor:pointer}details.gl-col>summary::-webkit-details-marker{display:none}details.gl-col>summary .gl-sec-label::before{content:"\u25be  "}details.gl-col:not([open])>summary .gl-sec-label::before{content:"\u25b8  "}.st5{grid-template-columns:repeat(5,minmax(0,1fr))}@media(max-width:700px){.st5{grid-template-columns:repeat(2,minmax(0,1fr))}.st5>.stat-hero{grid-column:span 2}}</style>';
    const ch = (t, c) => '<h2 class="gl-h"><span>' + esc(t) + '</span>' + (c === undefined || c === null ? '' : '<span class="gl-count">' + esc(c) + '</span>') + '</h2>';
    const band = (label, n) => '<div class="crd-band"><h2>' + esc(label) + '</h2><span class="badge">' + esc(n) + '</span></div>';
    const csrf = async () => { try { await ensureCsrf(); } catch (e) {} };
    let timerStart = null, timerInt = null;

    /* ---- Premium analytics helpers (all values from REAL session records) ---- */
    const RING_C = 226.2;
    function ringHtml(pct, label) {
      const p = Math.max(0, Math.min(100, Math.round(Number(pct) || 0)));
      const off = (RING_C * (1 - p / 100)).toFixed(1);
      return '<div class="ring-wrap"><div class="ring"><svg viewBox="0 0 84 84" aria-hidden="true"><circle class="ring-bg" cx="42" cy="42" r="36"></circle><circle class="ring-fg" cx="42" cy="42" r="36" stroke-dasharray="226.2" stroke-dashoffset="' + off + '" data-sweep></circle></svg><span class="ring-val">' + p + '%</span></div><span class="ring-label">' + esc(label) + '</span></div>';
    }
    function fmtHM(mins) {
      mins = Math.round(Number(mins) || 0);
      if (mins < 60) return mins + 'm';
      const h = Math.floor(mins / 60), m = mins % 60;
      return m ? h + 'h ' + m + 'm' : h + 'h';
    }
    const DONUT_COLORS = ['#2563EB', '#22C55E', '#F59E0B', '#8B5CF6', '#64748B'];
    function donutHtml(parts) {
      const total = parts.reduce((a, p) => a + p.mins, 0);
      if (!total) return '';
      const top = parts.slice(0, 4);
      const rest = parts.slice(4).reduce((a, p) => a + p.mins, 0);
      if (rest > 0) top.push({ name: lt('otherSubj'), mins: rest });
      let acc = 0;
      const stops = top.map((p, i) => {
        const from = (acc / total) * 100; acc += p.mins; const to = (acc / total) * 100;
        return DONUT_COLORS[i % DONUT_COLORS.length] + ' ' + from.toFixed(1) + '% ' + to.toFixed(1) + '%';
      });
      const rows = top.map((p, i) => '<div class="legend-row"><span class="dot" style="background:' + DONUT_COLORS[i % DONUT_COLORS.length] + '"></span><span>' + esc(p.name) + '</span><b>' + esc(fmtHM(p.mins)) + ' · ' + Math.round((p.mins / total) * 100) + '%</b></div>').join('');
      return '<div class="donut-flex"><div class="donut" style="background:conic-gradient(' + stops.join(', ') + ')"><span style="position:absolute;inset:0;display:grid;place-content:center;z-index:1;text-align:center"><b style="font-size:19px;font-variant-numeric:tabular-nums">' + esc(fmtHM(total)) + '</b><span style="font-size:12px;color:var(--muted);font-weight:700">' + esc(lt('totalWord')) + '</span></span></div><div class="legend">' + rows + '</div></div>';
    }
    function areaChartHtml(labels, values) {
      const max = Math.max.apply(null, values.concat([1]));
      const W = 560, H = 190, PL = 52, PB = 24, PT = 12, PR = 8;
      const iw = W - PL - PR, ih = H - PT - PB, n = values.length;
      const x = (i) => PL + (n <= 1 ? iw / 2 : (i * iw) / (n - 1));
      const y = (v) => PT + ih - (v / max) * ih;
      const pts = values.map((v, i) => x(i).toFixed(1) + ',' + y(v).toFixed(1)).join(' ');
      const ticks = [0, max / 2, max];
      const grid = ticks.map((t) => '<line x1="' + PL + '" y1="' + y(t).toFixed(1) + '" x2="' + (W - PR) + '" y2="' + y(t).toFixed(1) + '" style="stroke:var(--border)" stroke-width="1"/><text x="' + (PL - 6) + '" y="' + (y(t) + 4).toFixed(1) + '" text-anchor="end" style="fill:var(--muted);font-size:11px">' + esc(fmtHM(t)) + '</text>').join('');
      const step = n > 10 ? Math.ceil(n / 6) : 1;
      const xl = labels.map((lb, i) => (i % step === 0 || i === n - 1) ? '<text x="' + x(i).toFixed(1) + '" y="' + (H - 6) + '" text-anchor="middle" style="fill:var(--muted);font-size:11px">' + esc(lb) + '</text>' : '').join('');
      const dots = values.map((v, i) => '<circle cx="' + x(i).toFixed(1) + '" cy="' + y(v).toFixed(1) + '" r="3.5" style="fill:var(--surface);stroke:var(--accent)" stroke-width="2.5"/>').join('');
      return '<svg class="area-svg" viewBox="0 0 560 190" role="img" aria-label="' + esc(lt('studyTime')) + '"><polygon points="' + PL + ',' + (PT + ih) + ' ' + pts + ' ' + (PL + iw) + ',' + (PT + ih) + '" style="fill:rgba(37,99,235,.10)"/>' + grid + '<polyline points="' + pts + '" fill="none" style="stroke:var(--accent)" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>' + dots + xl + '</svg>';
    }
    function sparkHtml(values) {
      if (!values.length || !values.some((v) => v > 0)) return '';
      const max = Math.max.apply(null, values);
      const W = 200, H = 38;
      const pts = values.map((v, i) => (i * W / (values.length - 1 || 1)).toFixed(1) + ',' + (H - 4 - (v / max) * (H - 8)).toFixed(1)).join(' ');
      return '<span class="stat-spark"><svg viewBox="0 0 200 38" preserveAspectRatio="none" aria-hidden="true"><polygon points="0,38 ' + pts + ' 200,38" fill="rgba(255,255,255,.18)"></polygon><polyline points="' + pts + '" fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></polyline></svg></span>';
    }
    const DAY_NAMES = LANG === 'bn'
      ? ['রবি', 'সোম', 'মঙ্গল', 'বুধ', 'বৃহ', 'শুক্র', 'শনি']
      : ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    /* Analytics context: set by load(), re-rendered in place by the seg control
       (never a full reload, so a running timer is not disturbed). */
    let anCtx = null;
    function renderAnalytics() {
      if (!anCtx) return;
      const chartEl = document.getElementById('an-chart');
      const subEl = document.getElementById('an-sub');
      const segEl = document.getElementById('an-seg');
      if (!chartEl || !subEl) return;
      if (segEl) Array.from(segEl.querySelectorAll('.seg-btn')).forEach((b) => b.classList.toggle('active', b.getAttribute('data-seg') === anCtx.period));
      const items = (anCtx.sess.items || []).slice();
      const dayKey = (c) => String(c.created_at || '').slice(0, 10);
      const now = new Date();
      const utcToday = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()));
      const iso = (d) => d.toISOString().slice(0, 10);
      const byDay = {};
      items.forEach((x) => { const k = dayKey(x); byDay[k] = (byDay[k] || 0) + (Number(x.minutes) || 0); });
      let labels = [], values = [];
      if (anCtx.period === 'day') {
        const todays = items.filter((x) => dayKey(x) === iso(utcToday)).sort((a, b) => String(a.created_at).localeCompare(String(b.created_at)));
        if (todays.length > 12) {
          const byHour = {};
          todays.forEach((x) => { const h = String(x.created_at || '').slice(11, 13) + ':00'; byHour[h] = (byHour[h] || 0) + (Number(x.minutes) || 0); });
          labels = Object.keys(byHour).sort(); values = labels.map((h) => byHour[h]);
        } else {
          labels = todays.map((x) => String(x.created_at || '').slice(11, 16));
          values = todays.map((x) => Number(x.minutes) || 0);
        }
      } else {
        const days = anCtx.period === 'month' ? 30 : 7;
        for (let i = days - 1; i >= 0; i--) {
          const d = new Date(utcToday.getTime() - i * 86400000);
          labels.push(anCtx.period === 'month' ? String(d.getUTCDate()) : DAY_NAMES[new Date(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()).getDay()]);
          values.push(byDay[iso(d)] || 0);
        }
      }
      const total = values.reduce((a, v) => a + v, 0);
      if (!items.length || !total) {
        chartEl.innerHTML = ckEmpty('clock', lt('noSessions'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'tm-subject\').focus()">' + esc(lt('startTimer')) + '</button>', 'teal');
        subEl.textContent = '';
      } else {
        chartEl.innerHTML = areaChartHtml(labels, values);
        subEl.textContent = lt('totalTime') + ': ' + fmtHM(total) + ' (' + total + ' ' + lt('periodMin') + ')';
      }
    }

    async function load() {
      const [s, decks, notes, mocks, syl, sess] = await Promise.all([
        api('/api/v2/learn/summary'), api('/api/v2/learn/decks'),
        api('/api/v2/learn/notes'), api('/api/v2/learn/mock-tests'),
        api('/api/v2/learn/syllabus'), api('/api/v2/learn/sessions')
      ]);
      /* Real analytics, computed here from the fetched records only:
         streak = consecutive UTC days with >=1 session (today, else yesterday);
         weekVals = minutes per day, last 7 days; subjParts = minutes by subject. */
      const sessItems = sess.items || [];
      const nowD = new Date();
      const utcToday = new Date(Date.UTC(nowD.getUTCFullYear(), nowD.getUTCMonth(), nowD.getUTCDate()));
      const isoD = (d) => d.toISOString().slice(0, 10);
      const daySet = new Set(sessItems.map((x) => String(x.created_at || '').slice(0, 10)));
      let streak = 0;
      let cur = new Date(utcToday.getTime());
      if (!daySet.has(isoD(cur))) cur = new Date(cur.getTime() - 86400000);
      while (daySet.has(isoD(cur))) { streak++; cur = new Date(cur.getTime() - 86400000); }
      const byDay7 = {};
      sessItems.forEach((x) => { const k = String(x.created_at || '').slice(0, 10); byDay7[k] = (byDay7[k] || 0) + (Number(x.minutes) || 0); });
      const weekVals = [];
      for (let i = 6; i >= 0; i--) weekVals.push(byDay7[isoD(new Date(utcToday.getTime() - i * 86400000))] || 0);
      const sessCount = sessItems.length >= 50 ? '50+' : String(sessItems.length);
      const bySubj = {};
      sessItems.forEach((x) => { const k = (x.subject || '—').trim() || '—'; bySubj[k] = (bySubj[k] || 0) + (Number(x.minutes) || 0); });
      const subjParts = Object.keys(bySubj).map((k) => ({ name: k, mins: bySubj[k] })).sort((a, b) => b.mins - a.mins);
      const todayStr = isoD(utcToday);
      const nextExam = (syl.items || []).filter((x) => x.exam_date && x.exam_date >= todayStr).sort((a, b) => (a.exam_date < b.exam_date ? -1 : 1))[0];
      const todayMin = sessItems.filter((x) => String(x.created_at || '').slice(0, 10) === todayStr).reduce((a, x) => a + (Number(x.minutes) || 0), 0);
      const todayCount = sessItems.filter((x) => String(x.created_at || '').slice(0, 10) === todayStr).length;
      anCtx = { sess: sess, period: 'week' };
      view.innerHTML = GLSTYLE +
        '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>'
        + '<div style="position:relative;border-radius:18px;overflow:hidden;margin-bottom:16px;box-shadow:var(--shadow-sm)">'
        + '<img src="/static/img/study-hero.jpg" alt="" style="display:block;width:100%;height:190px;object-fit:cover;object-position:center 62%">'
        + '<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(29,78,216,.45) 0%,rgba(29,78,216,.12) 45%,rgba(29,78,216,0) 75%)"></div>'
        + '</div>'
        + '<div class="stat-grid">'
        + '<div class="stat stat-hero"><b>' + esc(fmtHM(sess.total_minutes)) + '</b><span>' + esc(lt('totalTime')) + '</span>' + sparkHtml(weekVals) + '</div>'
        + '<div class="stat"><b>' + esc(sessCount) + '</b><span>' + esc(lt('sessionsCount')) + '</span></div>'
        + '<div class="stat"><b>' + esc(s.cards_due) + '</b><span>' + esc(lt('due')) + '</span></div>'
        + '<div class="stat"><b>' + esc(s.decks) + '</b><span>' + esc(lt('decks')) + '</span></div>'
        + '<div class="stat"><b>' + esc(s.notes) + '</b><span>' + esc(lt('notes')) + '</span></div>'
        + (streak >= 1 ? '<div class="stat"><b>🔥 ' + esc(streak) + '</b><span>' + esc(lt('dayStreak')) + '</span></div>' : '')
        + '</div>'
        + '<div style="display:flex;flex-wrap:wrap;gap:6px 22px;align-items:center;background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:12px 16px;margin-bottom:16px;box-shadow:var(--shadow-sm)"><span style="font-size:12px;font-weight:800;letter-spacing:.09em;text-transform:uppercase;color:var(--muted)">' + esc(lt('focus')) + '</span><span><b>' + esc(s.cards_due) + '</b> ' + esc(lt('due')) + '</span><span><b>' + esc(todayMin) + '</b> ' + esc(lt('minutes')) + ' \u00b7 ' + esc(todayCount) + ' ' + esc(lt('sessionsCount')) + '</span>' + (nextExam ? '<span>' + esc(lt('nextExam')) + ': <b>' + esc(nextExam.exam_date) + '</b> \u00b7 ' + esc(nextExam.subject) + '</span>' : '<span>' + esc(lt('totalMin')) + ': <b>' + esc(sess.total_minutes) + '</b></span>') + '</div>'

        /* NOTE: .chart-row's mobile 1-column rule in styles.css is overridden by
           its later desktop definition, so at 390px it stays 2-up and squashes
           the chart. This flex-wrap row collapses cleanly on its own instead. */
        + '<div style="display:flex;gap:16px;flex-wrap:wrap;margin-bottom:16px">'
        + '<div class="card crd" style="flex:1.6 1 0;min-width:300px">' + ckHead('trend', lt('studyTime'), null, null, 'slate')
        + (sessItems.length
          ? '<div class="seg" id="an-seg" role="group"><button type="button" class="seg-btn" data-seg="day">' + esc(lt('segDay')) + '</button><button type="button" class="seg-btn active" data-seg="week">' + esc(lt('segWeek')) + '</button><button type="button" class="seg-btn" data-seg="month">' + esc(lt('segMonth')) + '</button></div>'
            + '<div id="an-chart" style="margin-top:14px"></div><p class="muted" id="an-sub"></p>'
          : '<div id="an-chart">' + ckEmpty('clock', lt('noSessions'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'tm-subject\').focus()">' + esc(lt('startTimer')) + '</button>', 'teal') + '</div><p class="muted" id="an-sub"></p>')
        + '</div>'
        + '<div class="card crd" style="flex:1 1 0;min-width:260px">' + ckHead('chart', lt('subjectBreakdown'), lt('recentSessions'), null, 'amber')
        + (subjParts.length
          ? '<div id="an-donut">' + donutHtml(subjParts) + '</div>'
          : ckEmpty('chart', lt('noSessions'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'tm-subject\').focus()">' + esc(lt('startTimer')) + '</button>', 'amber'))
        + '</div></div>'

        + band(lt('sessions'), (decks.items || []).length + (notes.items || []).length + (mocks.items || []).length)
        + '<div class="gl-grid">'
        + '<div class="card crd crd-enter">' + ckHead('clock', lt('timer'), null, sess.items.length, 'teal')
        + '<div class="field-row"><div class="field"><label>' + esc(lt('subject')) + '</label>'
        + '<input id="tm-subject" placeholder="Physics"></div>'
        + '<div class="field"><label>' + esc(lt('minutes')) + '</label>'
        + '<input id="tm-min" type="number" min="1" max="1440" placeholder="25"></div></div>'
        + '<p><button class="btn btn-primary" id="tm-start">' + esc(lt('start')) + '</button> '
        + '<button class="btn btn-outline" id="tm-stop" disabled>' + esc(lt('stopStop')) + '</button> '
        + '<span id="tm-clock" class="muted"></span></p>'
        + '<button class="btn btn-sm btn-outline" id="tm-log">' + esc(lt('add')) + ' (' + esc(lt('minutes')) + ')</button>'
        + '<div id="sess-list">' + sessListHtml(sess) + '</div></div>'

        + '<div class="card crd crd-enter">' + ckHead('book', lt('decks'), null, decks.items.length, 'amber')
        + '<div class="field-row"><div class="field"><input id="dk-title" placeholder="' + esc(lt('deckTitle')) + '"></div>'
        + '<div class="field"><input id="dk-subj" placeholder="' + esc(lt('subject')) + '"></div>'
        + '<button class="btn btn-primary" id="dk-add">' + esc(lt('add')) + '</button></div>'
        + '<div id="deck-list">' + decksHtml(decks.items) + '</div></div>'

        + '<div class="card crd crd-enter">' + ckHead('doc', lt('notes'), null, notes.items.length, 'slate')
        + '<div class="field"><input id="nt-q" placeholder="' + esc(lt('search')) + '"></div>'
        + '<div class="field-row"><div class="field"><input id="nt-subj" placeholder="' + esc(lt('subject')) + '"></div>'
        + '<div class="field"><input id="nt-title" placeholder="' + esc(lt('noteTitle')) + '"></div></div>'
        + '<div class="field"><textarea id="nt-body" placeholder="' + esc(lt('body')) + '"></textarea></div>'
        + '<button class="btn btn-primary" id="nt-add">' + esc(lt('add')) + '</button>'
        + '<div id="note-list">' + notesHtml(notes.items) + '</div></div>'

        + '<div class="card crd crd-enter">' + ckHead('chart', lt('mock'), lt('draftNote'), mocks.items.length, 'sky')
        + '<div class="field-row"><div class="field"><input id="mk-title" placeholder="Mock Test"></div>'
        + '<button class="btn btn-primary" id="mk-gen">' + esc(lt('genMock')) + '</button></div>'
        + '<div id="mock-list">' + mocksHtml(mocks.items) + '</div></div>'

        + '</div>'
        + band(lt('syllabus'), s.syllabus_total)
        + '<div class="card crd crd-enter">' + ckHead('grad', lt('syllabus'), null, syl.items.length, 'green')
        + '<div style="margin-bottom:14px">' + ringHtml(s.syllabus_pct, lt('syllabus') + ' · ' + s.syllabus_done + ' / ' + s.syllabus_total + ' ' + lt('chaptersDone')) + (nextExam ? '<p class="muted" style="margin:10px 0 0">' + esc(lt('nextExam')) + ': ' + esc(nextExam.exam_date) + ' · ' + esc(nextExam.subject) + '</p>' : '') + '</div>'
        + '<div class="field-row"><div class="field"><input id="sy-subj" placeholder="' + esc(lt('subject')) + '"></div>'
        + '<div class="field"><input id="sy-ch" placeholder="' + esc(lt('chapter')) + '"></div>'
        + '<div class="field"><input id="sy-total" type="number" min="1" value="1" title="' + esc(lt('of')) + '"></div>'
        + '<div class="field"><input id="sy-exam" type="date"></div>'
        + '<button class="btn btn-primary" id="sy-add">' + esc(lt('add')) + '</button></div>'
        + '<div id="sy-list">' + sylHtml(syl.items) + '</div>'
        + '<div class="field-row"><div class="field"><input id="pl-exam" type="date"></div>'
        + '<div class="field"><input id="pl-subj" placeholder="' + esc(lt('subject')) + '"></div>'
        + '<button class="btn btn-outline" id="pl-go">' + esc(lt('makePlan')) + '</button></div>'
        + '<div id="plan-out"></div></div>';
      bind();
      renderAnalytics();
    }

    function sessListHtml(sess) {
      if (!sess.items.length) return ckEmpty('clock', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'tm-subject\').focus()">' + esc(lt('add')) + '</button>', 'teal');
      return '<p class="muted">' + esc(lt('totalMin')) + ': ' + esc(sess.total_minutes) + '</p>'
        + sess.items.slice(0, 10).map((x) => '<div class="crd-row">' + ckTile('clock', 'teal') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.subject || '—') + ' · ' + esc(x.minutes) + ' ' + esc(lt('minutes')) + '</div><div class="crd-row-s">' + esc(fmtDate(x.created_at)) + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-danger" data-sess-del="' + x.id + '">' + esc(lt('del')) + '</button></div></div>').join('');
    }
    function decksHtml(items) {
      if (!items.length) return ckEmpty('book', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'dk-title\').focus()">' + esc(lt('add')) + '</button>', 'amber');
      return items.map((d) => '<div class="crd-row">' + ckTile('book', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(d.title) + '</div><div class="crd-row-s">' + esc(d.subject || '') + ' · ' + esc(d.card_count) + ' ' + esc(lt('cards')) + '</div><div class="crd-chips">' + ckChip(d.due_count + ' ' + lt('due'), Number(d.due_count) > 0 ? 'ok' : 'neutral') + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-primary" data-study="' + d.id + '">' + esc(lt('study')) + '</button>'
        + '<button class="btn btn-sm btn-outline" data-addcard="' + d.id + '">' + esc(lt('addCard')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-deck-del="' + d.id + '">' + esc(lt('del')) + '</button></div></div>').join('');
    }
    function notesHtml(items) {
      if (!items.length) return ckEmpty('doc', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'nt-title\').focus()">' + esc(lt('add')) + '</button>', 'slate');
      return items.map((n) => '<div class="crd-row">' + ckTile('doc', 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(n.title) + '</div><div class="crd-row-s">' + esc(n.subject || '') + ' · ' + esc((n.body || '').slice(0, 120)) + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-outline" data-note-edit="' + n.id + '">' + esc(lt('edit')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-note-del="' + n.id + '">' + esc(lt('del')) + '</button></div></div>').join('');
    }
    function mocksHtml(items) {
      if (!items.length) return ckEmpty('chart', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'mk-title\').focus()">' + esc(lt('add')) + '</button>', 'sky');
      return items.map((m) => '<div class="crd-row">' + ckTile('chart', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(m.title) + '</div><div class="crd-row-s">' + esc(m.q_count) + ' Q · ' + esc(fmtDate(m.created_at)) + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-primary" data-mock-take="' + m.id + '">' + esc(lt('take')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-mock-del="' + m.id + '">' + esc(lt('del')) + '</button></div></div>').join('');
    }
    function sylHtml(items) {
      if (!items.length) return ckEmpty('grad', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'sy-subj\').focus()">' + esc(lt('add')) + '</button>', 'green');
      return items.map((s) => '<div class="crd-row">' + ckTile('grad', 'green') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(s.subject) + ' — ' + esc(s.chapter) + '</div><div class="crd-row-s">' + esc(s.done_parts) + ' / ' + esc(s.total_parts) + ' · ' + esc(s.pct) + '%</div>' + (s.exam_date ? '<div class="crd-chips">' + ckChip(s.exam_date, 'neutral') + '</div>' : '') + ckBar(s.pct, Number(s.pct) >= 60 ? 'ok' : Number(s.pct) >= 40 ? 'warn' : 'danger') + '</div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-outline" data-sy-plus="' + s.id + '" data-done="' + s.done_parts + '" data-total="' + s.total_parts + '">+1</button>'
        + '<button class="btn btn-sm btn-danger" data-sy-del="' + s.id + '">' + esc(lt('del')) + '</button></div></div>').join('');
    }

    function bind() {
      const $ = (s) => view.querySelector(s);
      const $$ = (s) => Array.from(view.querySelectorAll(s));
      // analytics period control (re-renders the chart in place only)
      $$('[data-seg]').forEach((b) => b.onclick = () => { if (anCtx) anCtx.period = b.getAttribute('data-seg'); renderAnalytics(); });
      // timer
      $('#tm-start').onclick = () => {
        timerStart = Date.now();
        $('#tm-start').disabled = true; $('#tm-stop').disabled = false;
        timerInt = setInterval(() => {
          const sec = Math.floor((Date.now() - timerStart) / 1000);
          $('#tm-clock').textContent = Math.floor(sec / 60) + ':' + String(sec % 60).padStart(2, '0');
        }, 1000);
      };
      $('#tm-stop').onclick = async () => {
        if (!timerStart) return;
        clearInterval(timerInt);
        const mins = Math.max(1, Math.round((Date.now() - timerStart) / 60000));
        timerStart = null; $('#tm-start').disabled = false; $('#tm-stop').disabled = true; $('#tm-clock').textContent = '';
        try { await csrf(); await api('/api/v2/learn/sessions', { method: 'POST', body: JSON.stringify({ subject: $('#tm-subject').value.trim(), minutes: mins }) }); toast(lt('saved')); load(); }
        catch (e) { toast(e.message); }
      };
      $('#tm-log').onclick = async () => {
        const mins = Number($('#tm-min').value);
        if (!mins || mins < 1) { toast(lt('minutes')); return; }
        try { await csrf(); await api('/api/v2/learn/sessions', { method: 'POST', body: JSON.stringify({ subject: $('#tm-subject').value.trim(), minutes: mins }) }); toast(lt('saved')); load(); }
        catch (e) { toast(e.message); }
      };
      // decks
      $('#dk-add').onclick = async () => {
        try { await csrf(); await api('/api/v2/learn/decks', { method: 'POST', body: JSON.stringify({ title: $('#dk-title').value.trim(), subject: $('#dk-subj').value.trim() }) }); toast(lt('saved')); load(); }
        catch (e) { toast(e.message); }
      };
      // notes
      $('#nt-add').onclick = async () => {
        try { await csrf(); await api('/api/v2/learn/notes', { method: 'POST', body: JSON.stringify({ title: $('#nt-title').value.trim(), subject: $('#nt-subj').value.trim(), body: $('#nt-body').value.trim() }) }); toast(lt('saved')); load(); }
        catch (e) { toast(e.message); }
      };
      let searchT = null;
      $('#nt-q').oninput = (e) => {
        clearTimeout(searchT);
        searchT = setTimeout(async () => {
          try { const d = await api('/api/v2/learn/notes?q=' + encodeURIComponent(e.target.value.trim())); $('#note-list').innerHTML = notesHtml(d.items); }
          catch (err) { toast(err.message); }
        }, 300);
      };
      // mock
      $('#mk-gen').onclick = async () => {
        try { await csrf(); await api('/api/v2/learn/mock-tests', { method: 'POST', body: JSON.stringify({ title: $('#mk-title').value.trim() || 'Mock Test' }) }); toast(lt('saved')); load(); }
        catch (e) { toast(e.message); }
      };
      // syllabus
      $('#sy-add').onclick = async () => {
        try { await csrf(); await api('/api/v2/learn/syllabus', { method: 'POST', body: JSON.stringify({ subject: $('#sy-subj').value.trim(), chapter: $('#sy-ch').value.trim(), total_parts: Number($('#sy-total').value) || 1, exam_date: $('#sy-exam').value || undefined }) }); toast(lt('saved')); load(); }
        catch (e) { toast(e.message); }
      };
      $('#pl-go').onclick = async () => {
        const ex = $('#pl-exam').value;
        if (!ex) { toast(lt('examDate')); return; }
        try {
          const d = await api('/api/v2/learn/plan?exam_date=' + ex + '&subject=' + encodeURIComponent($('#pl-subj').value.trim()));
          $('#plan-out').innerHTML = '<p class="muted">' + esc(d.days_left) + ' ' + esc(lt('daysLeft')) + ' · ' + esc(d.remaining_chapters) + ' ' + esc(lt('remaining')) + '</p>'
            + (d.plan.length ? d.plan.map((p) => '<div class="crd-row">' + ckTile('calendar', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(p.date) + '</div><div class="crd-row-s">' + p.chapters.map(esc).join('<br>') + '</div></div></div>').join('') : ckEmpty('calendar', lt('empty'), '', 'sky'))
            + '<p class="muted">' + esc(lt('planNote')) + '</p>';
        } catch (e) { toast(e.message); }
      };
      // delegated clicks
      view.onclick = async (e) => {
        const b = e.target.closest('button'); if (!b) return;
        const get = (a) => b.getAttribute(a);
        try {
          if (get('data-sess-del')) { if (confirm(lt('confirmDel'))) { await csrf(); await api('/api/v2/learn/sessions/' + get('data-sess-del'), { method: 'DELETE' }); load(); } }
          else if (get('data-deck-del')) { if (confirm(lt('confirmDel'))) { await csrf(); await api('/api/v2/learn/decks/' + get('data-deck-del'), { method: 'DELETE' }); load(); } }
          else if (get('data-note-del')) { if (confirm(lt('confirmDel'))) { await csrf(); await api('/api/v2/learn/notes/' + get('data-note-del'), { method: 'DELETE' }); load(); } }
          else if (get('data-mock-del')) { if (confirm(lt('confirmDel'))) { await csrf(); await api('/api/v2/learn/mock-tests/' + get('data-mock-del'), { method: 'DELETE' }); load(); } }
          else if (get('data-sy-del')) { if (confirm(lt('confirmDel'))) { await csrf(); await api('/api/v2/learn/syllabus/' + get('data-sy-del'), { method: 'DELETE' }); load(); } }
          else if (get('data-sy-plus')) {
            const done = Number(get('data-done')) + 1, total = Number(get('data-total'));
            await csrf(); await api('/api/v2/learn/syllabus/' + get('data-sy-plus'), { method: 'PUT', body: JSON.stringify({ done_parts: Math.min(done, total) }) }); load();
          }
          else if (get('data-addcard')) {
            const id = get('data-addcard');
            openModal('<h2>' + esc(lt('addCard')) + '</h2><div class="field"><label>' + esc(lt('front')) + '</label><textarea id="m-front"></textarea></div><div class="field"><label>' + esc(lt('back')) + '</label><textarea id="m-back"></textarea></div><button class="btn btn-primary" id="m-save">' + esc(lt('save')) + '</button> <button class="btn btn-sm btn-ghost" onclick="closeModal()">' + esc(lt('cancel')) + '</button>');
            document.getElementById('m-save').onclick = async () => {
              try { await csrf(); await api('/api/v2/learn/decks/' + id + '/cards', { method: 'POST', body: JSON.stringify({ front: document.getElementById('m-front').value.trim(), back: document.getElementById('m-back').value.trim() }) }); closeModal(); toast(lt('saved')); load(); }
              catch (err) { toast(err.message); }
            };
          }
          else if (get('data-note-edit')) {
            const id = get('data-note-edit');
            const d = await api('/api/v2/learn/notes/' + id);
            openModal('<h2>' + esc(lt('edit')) + '</h2><div class="field"><input id="m-title" value="' + esc(d.note.title) + '"></div><div class="field"><input id="m-subj" value="' + esc(d.note.subject || '') + '"></div><div class="field"><textarea id="m-body">' + esc(d.note.body || '') + '</textarea></div><button class="btn btn-primary" id="m-save">' + esc(lt('save')) + '</button> <button class="btn btn-sm btn-ghost" onclick="closeModal()">' + esc(lt('cancel')) + '</button>');
            document.getElementById('m-save').onclick = async () => {
              try { await csrf(); await api('/api/v2/learn/notes/' + id, { method: 'PUT', body: JSON.stringify({ title: document.getElementById('m-title').value.trim(), subject: document.getElementById('m-subj').value.trim(), body: document.getElementById('m-body').value.trim() }) }); closeModal(); toast(lt('saved')); load(); }
              catch (err) { toast(err.message); }
            };
          }
          else if (get('data-study')) { studyMode(get('data-study')); }
          else if (get('data-mock-take')) { takeMock(get('data-mock-take')); }
        } catch (err) { toast(err.message); }
      };
    }

    async function studyMode(deckId) {
      try {
        const d = await api('/api/v2/learn/decks/' + deckId + '/due');
        if (!d.items.length) { toast(lt('noDue')); return; }
        let i = 0, flipped = false;
        const show = () => {
          const c = d.items[i];
          openModal('<h2>' + esc(d.deck.title) + ' (' + (i + 1) + '/' + d.items.length + ')</h2>'
            + '<div class="card"><p style="font-size:1.2rem">' + esc(flipped ? c.back : c.front) + '</p>'
            + '<p class="muted">' + esc(flipped ? lt('back') : lt('front')) + ' · ' + esc(lt('nextDue')) + ': ' + esc(c.next_due || '—') + '</p></div>'
            + (flipped
              ? '<button class="btn btn-sm btn-outline" data-rate="0">' + esc(lt('again')) + '</button> <button class="btn btn-sm btn-outline" data-rate="1">' + esc(lt('hard')) + '</button> <button class="btn btn-sm btn-primary" data-rate="2">' + esc(lt('good')) + '</button> <button class="btn btn-sm btn-outline" data-rate="3">' + esc(lt('easy')) + '</button>'
              : '<button class="btn btn-primary" id="m-flip">' + esc(lt('showAns')) + '</button>')
            + ' <button class="btn btn-sm btn-ghost" onclick="closeModal()">' + esc(lt('close')) + '</button>');
          const f = document.getElementById('m-flip');
          if (f) f.onclick = () => { flipped = true; show(); };
          Array.from(document.querySelectorAll('[data-rate]')).forEach((btn) => {
            btn.onclick = async () => {
              try { await ensureCsrf(); await api('/api/v2/learn/cards/' + c.id + '/review', { method: 'POST', body: JSON.stringify({ rating: Number(btn.getAttribute('data-rate')) }) }); }
              catch (err) { toast(err.message); }
              i++; flipped = false;
              if (i >= d.items.length) { closeModal(); toast(lt('saved')); load(); } else show();
            };
          });
        };
        show();
      } catch (e) { toast(e.message); }
    }

    async function takeMock(testId) {
      try {
        const d = await api('/api/v2/learn/mock-tests/' + testId);
        const answers = new Array(d.questions.length).fill(null);
        openModal('<h2>Mock Test</h2><p class="muted">' + esc(lt('draftNote')) + '</p><div id="mq"></div><button class="btn btn-primary" id="mq-submit">' + esc(lt('submit')) + '</button> <button class="btn btn-sm btn-ghost" onclick="closeModal()">' + esc(lt('cancel')) + '</button>');
        const box = document.getElementById('mq');
        box.innerHTML = d.questions.map((q, qi) => '<div class="field"><label>' + (qi + 1) + '. ' + esc(q.question) + '</label>'
          + q.options.map((o, oi) => '<label class="check-row"><input type="radio" name="mq' + qi + '" value="' + oi + '"> ' + esc(o) + '</label>').join('') + '</div>').join('');
        box.onchange = (e) => {
          const name = e.target.name;
          if (name && name.startsWith('mq')) answers[Number(name.slice(2))] = Number(e.target.value);
        };
        document.getElementById('mq-submit').onclick = async () => {
          try {
            await ensureCsrf();
            const r = await api('/api/v2/learn/mock-tests/' + testId + '/submit', { method: 'POST', body: JSON.stringify({ answers }) });
            closeModal();
            openModal('<h2>' + esc(lt('score')) + ': ' + r.score + ' / ' + r.total + '</h2><p class="muted">' + esc(lt('draftNote')) + '</p><button class="btn btn-primary" onclick="closeModal()">' + esc(lt('close')) + '</button>');
          } catch (err) { toast(err.message); }
        };
      } catch (e) { toast(e.message); }
    }

    try { await load(); if (window.V2_learn_v3) await window.V2_learn_v3(view); }
    catch (e) { view.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
  }
};

/* v3 additions — features 252, 255-261, 263-270, 272-275. */
window.V2_learn_v3 = async function (view) {
  const L = {
    bn: { t: "নতুন: অ্যাসাইনমেন্ট, ভাষা, বই, কোর্স, পরীক্ষা ও আরও অনেক কিছু",
      liveNote: "লাইভ কোর্স/ভিডিও খোঁজা, অডিও থেকে নোট ও ছবি থেকে অঙ্ক এখানে হয় না। নিচের কোর্স ও লেকচার ডিরেক্টরি একটি বাছাই করা তালিকা — দাম/লিংক যাচাই করে নিন। বাকি সব আপনার নিজের লেখা তথ্য দিয়ে চলে।",
      asg: "হোমওয়ার্ক ও অ্যাসাইনমেন্ট", title: "শিরোনাম", subject: "বিষয়", due: "জমার তারিখ",
      steps: "ধাপ (প্রতি লাইনে একটি)", add: "যোগ করুন", del: "মুছুন", remind: "রিমাইন্ডার", save: "সংরক্ষণ",
      lang: "ভাষা শেখা (দৈনিক ১০ শব্দ)", daily: "আজকের ১০ শব্দ", knew: "জানতাম ✓", didnt: "জানতাম না ✗",
      weekly: "সাপ্তাহিক অগ্রগতি", word: "শব্দ", meaning: "অর্থ", example: "উদাহরণ",
      books: "বইয়ের সারাংশ", author: "লেখক", chapter: "অধ্যায়", summary5: "৫ মিনিটের সারাংশ",
      summaryDetail: "বিস্তারিত সারাংশ", keyPoints: "মূল পয়েন্ট (প্রতি লাইনে একটি)", application: "বাস্তবে প্রয়োগ",
      rating: "রেটিং (০–৫)", pasteText: "লেখা পেস্ট করুন", summarise: "সারাংশ বানান",
      courses: "অনলাইন কোর্স (আপনার সংরক্ষণ)", platform: "প্ল্যাটফর্ম", price: "দাম (৳, আপনার লেখা)",
      courseDir: "কোর্স ডিরেক্টরি (বাছাই করা তালিকা)", lectureDir: "লেকচার ডিরেক্টরি (বাছাই করা তালিকা)",
      top3: "সেরা ৩ দেখুন", level: "স্তর", budget: "বাজেট (৳)", cost: "খরচ", saveBtn: "সংরক্ষণ করুন",
      dirNote: "বাছাই করা তালিকা — লাইভ সার্চ নয়। দাম ও লিংক অফিসিয়াল সাইটে যাচাই করুন।",
      duration: "সময় (ঘণ্টা)", cert: "সার্টিফিকেট আছে?", level: "স্তর", compare: "তুলনা করুন",
      papers: "গবেষণা পেপার", authors: "লেখকগণ", year: "বছর", question: "মূল প্রশ্ন",
      method: "পদ্ধতি", findings: "ফলাফল", limitations: "সীমাবদ্ধতা", explain: "ব্যাখ্যা করুন",
      children: "শিশুর পড়াশোনা", childName: "শিশুর নাম", grade: "শ্রেণি", subjects: "বিষয় (প্রতি লাইনে একটি)",
      minutes: "মিনিট", homeworkDone: "হোমওয়ার্ক শেষ?", screenMin: "স্ক্রিন সময় (মিনিট)", report: "রিপোর্ট",
      roadmaps: "দক্ষতা শেখার রোডম্যাপ", skill: "দক্ষতা", target: "লক্ষ্যের স্তর", deadline: "সময়সীমা",
      resource: "শেখার উৎস", isProject: "ছোট প্রজেক্ট?", lectures: "লেকচার নোট",
      transcript: "লেকচারের লেখা পেস্ট করুন", extract: "মূল পয়েন্ট বের করুন", quiz: "কুইজ",
      checkText: "বানান ও ব্যাকরণ যাচাই (খসড়া)", text: "লেখা", check: "যাচাই করুন",
      math: "গণিত সমাধান (ধাপে ধাপে)", problem: "অঙ্ক (যেমন: 2x+3=11 বা 20% of 150)", solve: "সমাধান করুন",
      practice: "অনুশীলনের অঙ্ক", exams: "পরীক্ষা প্রস্তুতি (চাকরি/ভর্তি)", examName: "পরীক্ষার নাম",
      examType: "ধরন", syllabus: "সিলেবাস (প্রতি লাইনে একটি)", examDate: "পরীক্ষার তারিখ",
      appDeadline: "আবেদনের শেষ তারিখ", fee: "ফি (৳, আপনার লেখা)", plan: "পরিকল্পনা দেখুন",
      slides: "প্রেজেন্টেশন স্লাইড", topic: "বিষয়", audience: "শ্রোতা", export: "রপ্তানি করুন",
      thesis: "থিসিস ও গবেষণা", field: "ক্ষেত্র", outline: "কাঠামো দেখুন", refAuthor: "লেখক",
      refTitle: "রেফারেন্সের শিরোনাম", refSource: "উৎস",
      kids: "শিশুদের গল্প", hero: "নায়কের নাম", place: "জায়গা", companion: "বন্ধু", lesson: "শিক্ষা",
      age: "বয়স", generate: "গল্প বানান",
      classes: "অনলাইন ক্লাস", weekday: "সপ্তাহের দিন", time: "সময়", teacher: "শিক্ষক",
      link: "ক্লাসের লিংক", upcoming: "আগামী ৭ দিনের ক্লাস",
      certs: "সার্টিফিকেট ভল্ট", issuer: "প্রদানকারী", category: "ধরন", expiry: "মেয়াদ",
      expiring: "মেয়াদ শেষ হচ্ছে", videos: "ভিডিও লেকচার (আপনার সংরক্ষণ)", teacher2: "শিক্ষক",
      difficulty: "কঠিনতা", watched: "দেখা হয়েছে", comps: "কুইজ ও প্রতিযোগিতা",
      compName: "প্রতিযোগিতার নাম", compDate: "তারিখ", topics: "বিষয় (প্রতি লাইনে একটি)",
      dailyQuiz: "আজকের কুইজ", tech: "নতুন প্রযুক্তি", summary: "সারাংশ", source: "উৎস",
      schol: "বৃত্তি ও শিক্ষা খরচ", schName: "বৃত্তির নাম", provider: "প্রদানকারী",
      eligibility: "যোগ্যতা", amount: "পরিমাণ (৳, আপনার লেখা)", costItem: "খরচের খাত",
      costCat: "খরচের ধরন", term: "মেয়াদ/সেমিস্টার", costSummary: "খরচের হিসাব",
      noData: "এখনো কোনো তথ্য নেই।", saved: "সংরক্ষিত হয়েছে।", done: "শেষ", draftNote: "তৈরি খসড়া — উত্তর নিজে যাচাই করুন।" },
    en: { t: "New: Assignments, Language, Books, Courses, Exams & more",
      liveNote: "Live course/video search, audio-to-notes and photo-to-math are not available here. The course & lecture directory below is a curated list — verify prices/links on the official site. Everything else runs on your own entered data.",
      asg: "Homework & Assignments", title: "Title", subject: "Subject", due: "Due date",
      steps: "Steps (one per line)", add: "Add", del: "Delete", remind: "Reminder", save: "Save",
      lang: "Language Learning (10 words a day)", daily: "Today's 10 words", knew: "Knew it ✓", didnt: "Didn't know ✗",
      weekly: "Weekly progress", word: "Word", meaning: "Meaning", example: "Example",
      books: "Book Summaries", author: "Author", chapter: "Chapter", summary5: "5-minute summary",
      summaryDetail: "Detailed summary", keyPoints: "Key points (one per line)", application: "Real-life application",
      rating: "Rating (0–5)", pasteText: "Paste text", summarise: "Summarise",
      courses: "Online Courses (your saved list)", platform: "Platform", price: "Price (৳, your entry)",
      courseDir: "Course directory (curated list)", lectureDir: "Lecture directory (curated list)",
      top3: "Show top 3", level: "Level", budget: "Budget (৳)", cost: "Cost", saveBtn: "Save",
      dirNote: "Curated list — not a live search. Verify prices and links on the official site.",
      duration: "Duration (hours)", cert: "Has certificate?", level: "Level", compare: "Compare",
      papers: "Research Papers", authors: "Authors", year: "Year", question: "Main question",
      method: "Method", findings: "Findings", limitations: "Limitations", explain: "Explain",
      children: "Child Study Monitoring", childName: "Child's name", grade: "Grade", subjects: "Subjects (one per line)",
      minutes: "Minutes", homeworkDone: "Homework done?", screenMin: "Screen time (min)", report: "Report",
      roadmaps: "Skill Learning Roadmap", skill: "Skill", target: "Target level", deadline: "Deadline",
      resource: "Learning resource", isProject: "Small project?", lectures: "Lecture Notes",
      transcript: "Paste the lecture text", extract: "Extract key points", quiz: "Quiz",
      checkText: "Spelling & Grammar Check (draft)", text: "Text", check: "Check",
      math: "Math Solver (step by step)", problem: "Problem (e.g. 2x+3=11 or 20% of 150)", solve: "Solve",
      practice: "Practice problems", exams: "Exam Preparation (job/admission)", examName: "Exam name",
      examType: "Type", syllabus: "Syllabus (one per line)", examDate: "Exam date",
      appDeadline: "Application deadline", fee: "Fee (৳, your entry)", plan: "Show plan",
      slides: "Presentation Slides", topic: "Topic", audience: "Audience", export: "Export",
      thesis: "Thesis & Research", field: "Field", outline: "Show outline", refAuthor: "Author",
      refTitle: "Reference title", refSource: "Source",
      kids: "Stories for Kids", hero: "Hero's name", place: "Place", companion: "Friend", lesson: "Lesson",
      age: "Age", generate: "Generate story",
      classes: "Online Classes", weekday: "Weekday", time: "Time", teacher: "Teacher",
      link: "Class link", upcoming: "Next 7 days of classes",
      certs: "Certificates Vault", issuer: "Issuer", category: "Category", expiry: "Expiry",
      expiring: "Expiring soon", videos: "Video Lectures (your saved list)", teacher2: "Teacher",
      difficulty: "Difficulty", watched: "Watched", comps: "Quiz & Competitions",
      compName: "Competition name", compDate: "Date", topics: "Topics (one per line)",
      dailyQuiz: "Today's quiz", tech: "New Technology", summary: "Summary", source: "Source",
      schol: "Scholarships & Education Costs", schName: "Scholarship name", provider: "Provider",
      eligibility: "Eligibility", amount: "Amount (৳, your entry)", costItem: "Cost item",
      costCat: "Cost category", term: "Term/semester", costSummary: "Cost summary",
      noData: "No data yet.", saved: "Saved.", done: "Done", draftNote: "Generated draft — check the answers yourself." }
  };
  const lt = (k) => (L[LANG] || L.en)[k] || k;
  const K = window.__CARDKIT__ || null;
  const ckTile = (ic, tint, letter) => K ? K.tile(ic, tint, letter) : '<span class="gl-tile">' + esc(letter || '?') + '</span>';
  const ckChip = (t, kind) => K ? K.chip(t, kind) : '<span class="gl-chip">' + esc(t) + '</span>';
  const ckBar = (p, kind) => K ? K.bar(p, kind) : '<div class="gl-bar"><i style="width:' + Math.max(0, Math.min(100, Number(p) || 0)) + '%"></i></div>';
  const ckEmpty = (ic, text, cta, tint) => K ? K.empty(ic, text, cta, tint) : '<div class="gl-empty"><span>' + esc(text) + '</span>' + (cta || '') + '</div>';
  const ckHead = (ic, title, sub, count, tint) => K ? K.cardHead(ic, title, sub, count, tint) : '<h2 class="gl-h"><span>' + esc(title) + '</span>' + (count === undefined || count === null ? '' : '<span class="gl-count">' + esc(count) + '</span>') + '</h2>';
  const v3Empty = (ic, tint) => ckEmpty(ic, lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.card\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">' + esc(lt('add')) + '</button>', tint);
  const csrf = async () => { try { if (typeof ensureCsrf === 'function') await ensureCsrf(); } catch (e) {} };
  const post = async (p, b, m) => { await csrf(); return api(p, { method: m || 'POST', body: JSON.stringify(b || {}) }); };
  const put = async (p, b) => { await csrf(); return api(p, { method: 'PUT', body: JSON.stringify(b || {}) }); };
  const del = async (p) => { await csrf(); return api(p, { method: 'DELETE' }); };
  const get = async (p) => api(p);
  const box = document.createElement('div');
  box.id = 'v3-learn';
  view.appendChild(box);
  const card = (icon, tint, t, sub, inner) => '<section class="card crd crd-enter">' + ckHead(icon, t, sub, null, tint) + inner + '</section>';
  const gOpen = (label, n) => '<details class="gl-col" open><summary class="gl-sec-head"><span class="gl-sec-label">' + esc(label) + '</span><span class="gl-count">' + esc(n) + '</span></summary><div class="gl-grid">';
  const gClose = () => '</div></details>';
  const inp = (id, label, type, extra) => '<div class="field"><label>' + esc(label) + '</label><input id="' + id + '" type="' + (type || 'text') + '" ' + (extra || '') + '></div>';
  const sel = (id, label, opts) => '<div class="field"><label>' + esc(label) + '</label><select id="' + id + '">' + opts.map((o) => '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>').join('') + '</select></div>';
  const ta = (id, label, rows) => '<div class="field"><label>' + esc(label) + '</label><textarea id="' + id + '" rows="' + (rows || 2) + '"></textarea></div>';
  const val = (id) => { const el = box.querySelector('#' + id); return el ? el.value.trim() : ''; };
  const wk = [['0', 'Mon / সোম'], ['1', 'Tue / মঙ্গল'], ['2', 'Wed / বুধ'], ['3', 'Thu / বৃহ'], ['4', 'Fri / শুক্র'], ['5', 'Sat / শনি'], ['6', 'Sun / রবি']];
  async function renderAll() {
    let html = '<h2>' + esc(lt('t')) + '</h2>' + '<div style="background:var(--surface-muted);color:var(--text);border:1px solid var(--border);border-radius:18px;padding:16px 18px;margin:4px 0 18px;display:flex;gap:12px;align-items:flex-start"><span aria-hidden="true" style="font-size:20px;line-height:1.35">ℹ️</span><span style="line-height:1.55">' + esc(lt('liveNote')) + '</span></div>';
    html += gOpen(lt('asg'), 5);
    // assignments
    let asg = [];
    try { asg = (await get('/api/v2/learn/assignments')).items || []; } catch (e) {}
    html += card('list', 'sky', lt('asg'), '',
      '<div class="form-grid form-grid-3">' + inp('a-title', lt('title')) + inp('a-subj', lt('subject')) + inp('a-due', lt('due'), 'date') + '</div>'
      + ta('a-steps', lt('steps'))
      + '<button class="btn btn-primary btn-sm" id="a-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (asg.length ? asg.map((a) => '<div class="crd-row">' + ckTile('list', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(a.title) + '</div><div class="crd-row-s">' + esc(a.subject) + '</div><div class="crd-chips">' + ckChip(a.due_date || '—', 'neutral') + ckChip(a.status, a.status === 'done' ? 'ok' : 'neutral') + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-outline" data-a-remind="' + a.id + '">' + esc(lt('remind')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-a-del="' + a.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : v3Empty('list', 'sky')) + '</div>');
    // language
    let words = [];
    try { words = (await get('/api/v2/learn/lang/words')).items || []; } catch (e) {}
    html += card('message', 'teal', lt('lang'), '',
      '<button class="btn btn-sm btn-outline" id="lg-daily">' + esc(lt('daily')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="lg-weekly">' + esc(lt('weekly')) + '</button><div id="lg-out"></div>'
      + '<div class="form-grid form-grid-3">' + inp('lg-word', lt('word')) + inp('lg-mean', lt('meaning')) + inp('lg-ex', lt('example')) + '</div>'
      + '<button class="btn btn-primary btn-sm" id="lg-add">' + esc(lt('add')) + '</button>'
      + '<p class="muted">' + esc(String(words.length)) + ' words</p>');
    // books
    let books = [];
    try { books = (await get('/api/v2/learn/books')).items || []; } catch (e) {}
    html += card('book', 'amber', lt('books'), '',
      '<div class="form-grid form-grid-3">' + inp('b-title', lt('title')) + inp('b-author', lt('author')) + inp('b-rating', lt('rating'), 'number', 'min="0" max="5" value="0"') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="b-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (books.length ? books.map((b) => '<div class="crd-row">' + ckTile('book', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(b.title) + '</div><div class="crd-row-s">' + esc(b.author) + '</div><div class="crd-chips">' + ckChip('★ ' + b.rating, 'warn') + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-outline" data-b-ch="' + b.id + '">' + esc(lt('chapter')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-b-del="' + b.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : v3Empty('book', 'amber')) + '</div>'
      + '<div id="b-ch-box"></div>');
    // courses
    let courses = [];
    try { courses = (await get('/api/v2/learn/courses')).items || []; } catch (e) {}
    html += card('video', 'rose', lt('courses'), '',
      '<div class="form-grid form-grid-4">' + inp('c-title', lt('title')) + inp('c-plat', lt('platform')) + inp('c-price', lt('price'), 'number', 'step="0.01"') + inp('c-dur', lt('duration'), 'number', 'step="0.5"') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="c-add">' + esc(lt('add')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="c-cmp">' + esc(lt('compare')) + '</button><div id="c-out"></div>'
      + '<div>' + (courses.length ? courses.map((c) => '<div class="crd-row">' + ckTile('video', 'rose') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(c.title) + '</div><div class="crd-row-s">' + esc(c.platform) + '</div><div class="crd-chips">' + ckChip(fmtMoney(c.price || 0), 'neutral') + ckChip(String(c.duration_hours || '—') + 'h', 'neutral') + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-danger" data-c-del="' + c.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : v3Empty('video', 'rose')) + '</div>');
    // papers
    let papers = [];
    try { papers = (await get('/api/v2/learn/papers')).items || []; } catch (e) {}
    html += card('doc', 'slate', lt('papers'), '',
      '<div class="form-grid form-grid-3">' + inp('p-title', lt('title')) + inp('p-auth', lt('authors')) + inp('p-year', lt('year'), 'number') + '</div>'
      + ta('p-q', lt('question')) + ta('p-f', lt('findings'))
      + '<button class="btn btn-primary btn-sm" id="p-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (papers.length ? papers.map((p) => '<div class="crd-row">' + ckTile('doc', 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(p.title) + '</div><div class="crd-row-s">' + esc(p.authors) + '</div><div class="crd-chips">' + ckChip(String(p.year || ''), 'neutral') + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-danger" data-p-del="' + p.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : v3Empty('doc', 'slate')) + '</div>'
      + ta('p-text', lt('pasteText'), 3) + '<button class="btn btn-sm btn-outline" id="p-explain">' + esc(lt('explain')) + '</button><div id="p-out"></div>');
    html += gClose() + gOpen(lt('children'), 5);
    // children
    let kids = [];
    try { kids = (await get('/api/v2/learn/children')).items || []; } catch (e) {}
    html += card('users', 'green', lt('children'), '',
      '<div class="field-row">' + inp('k-name', lt('childName')) + inp('k-grade', lt('grade')) + '</div>'
      + ta('k-subj', lt('subjects'))
      + '<button class="btn btn-primary btn-sm" id="k-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (kids.length ? kids.map((k) => '<div class="crd-row">' + ckTile('users', 'green') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(k.name) + '</div><div class="crd-row-s">' + esc(k.grade) + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-outline" data-k-rep="' + k.id + '">' + esc(lt('report')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-k-del="' + k.id + '">' + esc(lt('del')) + '</button></div></div>'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('subject')) + '</label><input data-k-log-subj="' + k.id + '"></div>'
        + '<div class="field"><label>' + esc(lt('minutes')) + '</label><input type="number" data-k-log-min="' + k.id + '" value="30"></div>'
        + '<div class="field"><label>' + esc(lt('screenMin')) + '</label><input type="number" data-k-log-scr="' + k.id + '" value="0"></div>'
        + '<button class="btn btn-sm btn-outline" data-k-log="' + k.id + '">' + esc(lt('save')) + '</button></div>').join('') : v3Empty('users', 'green')) + '</div><div id="k-rep"></div>');
    // roadmaps
    let rms = [];
    try { rms = (await get('/api/v2/learn/roadmaps')).items || []; } catch (e) {}
    html += card('target', 'sky', lt('roadmaps'), '',
      '<div class="form-grid form-grid-3">' + inp('r-skill', lt('skill')) + inp('r-target', lt('target')) + inp('r-dead', lt('deadline'), 'date') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="r-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (rms.length ? rms.map((r) => '<div class="crd-row">' + ckTile('target', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(r.skill) + '</div><div class="crd-row-s">' + esc(String(r.done_steps)) + '/' + esc(String(r.total_steps)) + ' ' + esc(lt('done')) + '</div>' + ckBar(Number(r.total_steps) ? Math.round((Number(r.done_steps) / Number(r.total_steps)) * 100) : 0, 'ok') + '</div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-danger" data-r-del="' + r.id + '">' + esc(lt('del')) + '</button></div></div>'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('skill')) + '</label><input data-r-step="' + r.id + '"></div>'
        + '<div class="field"><label>' + esc(lt('resource')) + '</label><input data-r-res="' + r.id + '"></div>'
        + '<button class="btn btn-sm btn-outline" data-r-step-add="' + r.id + '">' + esc(lt('add')) + '</button></div>').join('') : v3Empty('target', 'sky')) + '</div>');
    // lectures + check-text + math
    let lecs = [];
    try { lecs = (await get('/api/v2/learn/lectures')).items || []; } catch (e) {}
    html += card('play', 'amber', lt('lectures'), '',
      '<div class="field-row">' + inp('l-title', lt('title')) + inp('l-subj', lt('subject')) + '</div>'
      + '<button class="btn btn-primary btn-sm" id="l-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (lecs.length ? lecs.map((l) => '<div class="crd-row">' + ckTile('play', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(l.title) + '</div><div class="crd-row-s">' + esc(l.subject) + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-outline" data-l-quiz="' + l.id + '">' + esc(lt('quiz')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-l-del="' + l.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : v3Empty('play', 'amber')) + '</div>'
      + ta('l-tr', lt('transcript'), 3) + '<div id="l-out"></div>');
    html += card('edit', 'teal', lt('checkText'), '', ta('ct-text', lt('text'), 3) + '<button class="btn btn-sm btn-outline" id="ct-go">' + esc(lt('check')) + '</button><div id="ct-out"></div>');
    html += card('zap', 'gold', lt('math'), '', inp('m-prob', lt('problem')) + '<button class="btn btn-sm btn-outline" id="m-solve">' + esc(lt('solve')) + '</button> <button class="btn btn-sm btn-outline" id="m-prac">' + esc(lt('practice')) + '</button><div id="m-out"></div>');
    html += gClose() + gOpen(lt('exams'), 5);
    // exams
    let exams = [];
    try { exams = (await get('/api/v2/learn/exams')).items || []; } catch (e) {}
    html += card('grad', 'sky', lt('exams'), '',
      '<div class="form-grid form-grid-3">' + inp('e-name', lt('examName')) + sel('e-type', lt('examType'), [['job', 'Job / চাকরি'], ['admission', 'Admission / ভর্তি'], ['other', 'Other / অন্যান্য']]) + inp('e-date', lt('examDate'), 'date') + '</div>'
      + ta('e-syl', lt('syllabus')) + '<div class="field-row">' + inp('e-app', lt('appDeadline'), 'date') + inp('e-fee', lt('fee'), 'number', 'step="0.01"') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="e-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (exams.length ? exams.map((x) => '<div class="crd-row">' + ckTile('grad', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.exam_name) + '</div><div class="crd-chips">' + ckChip(x.exam_date || '—', 'neutral') + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-outline" data-e-plan="' + x.id + '">' + esc(lt('plan')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-e-del="' + x.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : v3Empty('grad', 'sky')) + '</div><div id="e-out"></div>');
    // slides + thesis
    let slides = [];
    try { slides = (await get('/api/v2/learn/slides')).items || []; } catch (e) {}
    html += card('grid', 'stone', lt('slides'), '',
      '<div class="form-grid form-grid-3">' + inp('s-topic', lt('topic')) + inp('s-aud', lt('audience')) + inp('s-min', lt('minutes'), 'number', 'value="10"') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="s-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (slides.length ? slides.map((s) => '<div class="crd-row">' + ckTile('grid', 'stone') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(s.topic) + '</div><div class="crd-row-s">' + esc(String(s.slide_count)) + ' slides</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-outline" data-s-exp="' + s.id + '">' + esc(lt('export')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-s-del="' + s.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : v3Empty('grid', 'stone')) + '</div>');
    let ths = [];
    try { ths = (await get('/api/v2/learn/thesis')).items || []; } catch (e) {}
    html += card('book', 'amber', lt('thesis'), '',
      '<div class="field-row">' + inp('t-title', lt('title')) + inp('t-field', lt('field')) + '</div>'
      + '<button class="btn btn-primary btn-sm" id="t-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (ths.length ? ths.map((t) => '<div class="crd-row">' + ckTile('book', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(t.title) + '</div><div class="crd-row-s">' + esc(t.field) + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-outline" data-t-out="' + t.id + '">' + esc(lt('outline')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-t-del="' + t.id + '">' + esc(lt('del')) + '</button></div></div>'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('refAuthor')) + '</label><input data-t-auth="' + t.id + '"></div>'
        + '<div class="field"><label>' + esc(lt('refTitle')) + '</label><input data-t-rt="' + t.id + '"></div>'
        + '<button class="btn btn-sm btn-outline" data-t-ref="' + t.id + '">' + esc(lt('add')) + '</button></div>').join('') : v3Empty('book', 'amber')) + '</div><div id="t-out"></div>');
    // kids stories + classes + certificates
    html += card('star', 'gold', lt('kids'), '',
      '<div class="form-grid form-grid-4">' + inp('ks-hero', lt('hero')) + inp('ks-place', lt('place')) + inp('ks-comp', lt('companion')) + inp('ks-age', lt('age'), 'number', 'value="6"') + '</div>'
      + inp('ks-lesson', lt('lesson'))
      + '<button class="btn btn-primary btn-sm" id="ks-gen">' + esc(lt('generate')) + '</button><div id="ks-out"></div>');
    let cls = [];
    try { cls = (await get('/api/v2/learn/classes')).items || []; } catch (e) {}
    html += card('calendar', 'teal', lt('classes'), '',
      '<div class="form-grid form-grid-3">' + inp('cl-subj', lt('subject')) + sel('cl-wd', lt('weekday'), wk) + inp('cl-time', lt('time'), 'time') + '</div>'
      + '<div class="field-row">' + inp('cl-teach', lt('teacher')) + inp('cl-link', lt('link')) + '</div>'
      + '<button class="btn btn-primary btn-sm" id="cl-add">' + esc(lt('add')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="cl-up">' + esc(lt('upcoming')) + '</button><div id="cl-out"></div>'
      + '<div>' + (cls.length ? cls.map((c) => '<div class="crd-row">' + ckTile('calendar', 'teal') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(c.subject) + '</div><div class="crd-chips">' + ckChip(c.weekday_name + ' ' + c.class_time, 'neutral') + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-outline" data-cl-rem="' + c.id + '">' + esc(lt('remind')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-cl-del="' + c.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : v3Empty('calendar', 'teal')) + '</div>');
    html += gClose() + gOpen(lt('certs'), 5);
    let certs = [];
    try { certs = (await get('/api/v2/learn/certificates')).items || []; } catch (e) {}
    html += card('award', 'gold', lt('certs'), '',
      '<div class="form-grid form-grid-4">' + inp('ce-title', lt('title')) + inp('ce-iss', lt('issuer')) + inp('ce-year', lt('year'), 'number') + inp('ce-exp', lt('expiry'), 'date') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="ce-add">' + esc(lt('add')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="ce-exp">' + esc(lt('expiring')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="ce-rem">' + esc(lt('remind')) + '</button><div id="ce-out"></div>'
      + '<div>' + (certs.length ? certs.map((c) => '<div class="crd-row">' + ckTile('award', 'gold') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(c.title) + '</div><div class="crd-row-s">' + esc(c.issuer) + ' (' + esc(String(c.year || '')) + ')</div><div class="crd-chips">' + ckChip(c.expiry_date || '—', c.expiry_date && (Date.parse(c.expiry_date) - Date.now()) < 90 * 86400000 ? 'warn' : 'neutral') + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-danger" data-ce-del="' + c.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : v3Empty('award', 'gold')) + '</div>');
    // videos + competitions + tech + scholarships
    let vids = [];
    try { vids = (await get('/api/v2/learn/videos')).items || []; } catch (e) {}
    html += card('play', 'rose', lt('videos'), '',
      '<div class="form-grid form-grid-4">' + inp('v-title', lt('title')) + inp('v-subj', lt('subject')) + inp('v-teach', lt('teacher2')) + sel('v-diff', lt('difficulty'), [['easy', 'Easy / সহজ'], ['medium', 'Medium / মাঝারি'], ['hard', 'Hard / কঠিন']]) + '</div>'
      + inp('v-url', lt('link'))
      + '<button class="btn btn-primary btn-sm" id="v-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (vids.length ? vids.map((v) => '<div class="crd-row">' + ckTile('play', 'rose') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(v.title) + '</div><div class="crd-row-s">' + esc(v.subject) + '</div><div class="crd-chips">' + ckChip(v.difficulty, 'neutral') + (v.watched ? ckChip(lt('watched'), 'ok') : '') + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-outline" data-v-watch="' + v.id + '">' + esc(lt('watched')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-v-del="' + v.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : v3Empty('play', 'rose')) + '</div>');
    let comps = [];
    try { comps = (await get('/api/v2/learn/competitions')).items || []; } catch (e) {}
    html += card('flag', 'amber', lt('comps'), '',
      '<div class="field-row">' + inp('cp-name', lt('compName')) + inp('cp-date', lt('compDate'), 'date') + '</div>'
      + ta('cp-topics', lt('topics'))
      + '<button class="btn btn-primary btn-sm" id="cp-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (comps.length ? comps.map((c) => '<div class="crd-row">' + ckTile('flag', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(c.name) + '</div><div class="crd-chips">' + ckChip(c.comp_date || '—', 'neutral') + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-outline" data-cp-quiz="' + c.id + '">' + esc(lt('dailyQuiz')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-cp-del="' + c.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : v3Empty('flag', 'amber')) + '</div><div id="cp-out"></div>');
    html += card('zap', 'slate', lt('tech'), '',
      inp('tn-topic', lt('topic')) + ta('tn-sum', lt('summary')) + inp('tn-src', lt('source'))
      + '<button class="btn btn-primary btn-sm" id="tn-add">' + esc(lt('add')) + '</button><div id="tn-list"></div>');
    let schs = [];
    try { schs = (await get('/api/v2/learn/scholarships')).items || []; } catch (e) {}
    html += card('money', 'green', lt('schol'), '',
      '<div class="form-grid form-grid-4">' + inp('sc-name', lt('schName')) + inp('sc-prov', lt('provider')) + inp('sc-amt', lt('amount'), 'number', 'step="0.01"') + inp('sc-dead', lt('due'), 'date') + '</div>'
      + ta('sc-elig', lt('eligibility'))
      + '<button class="btn btn-primary btn-sm" id="sc-add">' + esc(lt('add')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="sc-sum">' + esc(lt('costSummary')) + '</button><div id="sc-out"></div>'
      + '<div>' + (schs.length ? schs.map((s) => '<div class="crd-row">' + ckTile('money', 'green') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(s.name) + '</div><div class="crd-row-s">' + esc(s.provider) + '</div><div class="crd-chips">' + ckChip(fmtMoney(s.amount || 0), 'neutral') + ckChip(s.deadline || '—', 'neutral') + '</div></div><div class="crd-row-side">'
        + '<button class="btn btn-sm btn-danger" data-sc-del="' + s.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : v3Empty('money', 'green')) + '</div>'
      + '<div class="form-grid form-grid-3">' + inp('ec-item', lt('costItem')) + inp('ec-amt', lt('amount'), 'number', 'step="0.01"') + sel('ec-cat', lt('costCat'), [['tuition', 'Tuition / টিউশন'], ['books', 'Books / বই'], ['transport', 'Transport / যাতায়াত'], ['hostel', 'Hostel / হোস্টেল'], ['exam_fee', 'Exam fee / পরীক্ষার ফি'], ['other', 'Other / অন্যান্য']]) + '</div>'
      + '<button class="btn btn-sm btn-outline" id="ec-add">' + esc(lt('add')) + '</button>');
    html += gClose() + gOpen(lt('courseDir'), 2);
    // --- course & lecture directories (curated lists, not live search) ---
    html += card('search', 'sky', lt('courseDir'), lt('dirNote'),
      '<div class="field-row">' + inp('cd-subj', lt('subject')) + sel('cd-cost', lt('cost'), [['', 'any'], ['free', 'free'], ['paid', 'paid']]) + '</div>'
      + '<button class="btn btn-sm btn-outline" id="cd-go">' + esc(lt('courseDir')) + '</button> '
      + '<div class="field-row" style="margin-top:10px">' + sel('cd-level', lt('level'), [['beginner', 'beginner'], ['intermediate', 'intermediate'], ['advanced', 'advanced']]) + inp('cd-budget', lt('budget'), 'number') + '</div>'
      + '<button class="btn btn-sm btn-outline" id="cd-top3">' + esc(lt('top3')) + '</button><div id="cd-out"></div>');
    html += card('search', 'teal', lt('lectureDir'), lt('dirNote'),
      '<div class="field-row">' + inp('ld-subj', lt('subject')) + sel('ld-level', lt('level'), [['', 'any'], ['beginner', 'beginner'], ['intermediate', 'intermediate'], ['advanced', 'advanced']]) + '</div>'
      + '<button class="btn btn-sm btn-outline" id="ld-go">' + esc(lt('lectureDir')) + '</button><div id="ld-out"></div>');
    html += gClose();
    box.innerHTML = html;
    const bind = (id, fn) => { const el = box.querySelector('#' + id); if (el) el.onclick = fn; };
    const toastErr = (e) => toast(e.message);
    bind('a-add', async () => { try { await post('/api/v2/learn/assignments', { title: val('a-title'), subject: val('a-subj'), due_date: val('a-due') || null, steps: val('a-steps') ? val('a-steps').split('\n') : [] }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('lg-daily', async () => { try { const r = await get('/api/v2/learn/lang/daily'); box.querySelector('#lg-out').innerHTML = r.words.map((w) => '<div class="crd-row">' + ckTile('message', 'teal') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(w.word) + '</div><div class="crd-row-s">' + esc(w.meaning) + '</div></div><div class="crd-row-side"><button class="btn btn-sm btn-outline" data-lg-ok="' + w.id + '">' + esc(lt('knew')) + '</button><button class="btn btn-sm btn-outline" data-lg-no="' + w.id + '">' + esc(lt('didnt')) + '</button></div></div>').join(''); box.querySelectorAll('[data-lg-ok]').forEach((b) => b.onclick = async () => { try { await post('/api/v2/learn/lang/attempt', { word_id: Number(b.dataset.lgOk), correct: true }); } catch (e) { toastErr(e); } }); box.querySelectorAll('[data-lg-no]').forEach((b) => b.onclick = async () => { try { await post('/api/v2/learn/lang/attempt', { word_id: Number(b.dataset.lgNo), correct: false }); } catch (e) { toastErr(e); } }); } catch (e) { toastErr(e); } });
    bind('lg-weekly', async () => { try { const r = await get('/api/v2/learn/lang/weekly'); box.querySelector('#lg-out').innerHTML = '<p>' + esc(lt('weekly')) + ': ' + esc(String(r.mastered)) + '/' + esc(String(r.total_words)) + ' mastered · ' + esc(JSON.stringify(r.days)) + '</p>'; } catch (e) { toastErr(e); } });
    bind('lg-add', async () => { try { await post('/api/v2/learn/lang/words', { word: val('lg-word'), meaning: val('lg-mean'), example: val('lg-ex') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('b-add', async () => { try { await post('/api/v2/learn/books', { title: val('b-title'), author: val('b-author'), rating: Number(val('b-rating')) || 0 }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('c-add', async () => { try { await post('/api/v2/learn/courses', { title: val('c-title'), platform: val('c-plat'), price: val('c-price') ? Number(val('c-price')) : null, duration_hours: val('c-dur') ? Number(val('c-dur')) : null }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('c-cmp', async () => { try { const r = await get('/api/v2/learn/courses/compare'); box.querySelector('#c-out').innerHTML = '<ol>' + r.items.map((c) => '<li>' + esc(c.title) + ' — ' + esc(fmtMoney(c.price || 0)) + (c.price_per_hour ? ' (' + esc(fmtMoney(c.price_per_hour)) + '/h)' : '') + '</li>').join('') + '</ol>'; } catch (e) { toastErr(e); } });
    bind('p-add', async () => { try { await post('/api/v2/learn/papers', { title: val('p-title'), authors: val('p-auth'), year: val('p-year') ? Number(val('p-year')) : null, question: val('p-q'), findings: val('p-f') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('p-explain', async () => { try { const id = papers.length ? papers[0].id : null; if (!id) { toast(lt('noData')); return; } const r = await post('/api/v2/learn/papers/' + id + '/explain', { text: val('p-text') }); box.querySelector('#p-out').innerHTML = '<p>' + esc(r.key_sentences.join(' ')) + '</p><p class="muted">' + esc(r.long_words.join(', ')) + '</p>'; } catch (e) { toastErr(e); } });
    bind('k-add', async () => { try { await post('/api/v2/learn/children', { name: val('k-name'), grade: val('k-grade'), subjects: val('k-subj') ? val('k-subj').split('\n') : [] }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('r-add', async () => { try { await post('/api/v2/learn/roadmaps', { skill: val('r-skill'), target_level: val('r-target'), deadline: val('r-dead') || null }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('l-add', async () => { try { await post('/api/v2/learn/lectures', { title: val('l-title'), subject: val('l-subj') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('ct-go', async () => { try { const r = await post('/api/v2/learn/check-text', { text: val('ct-text') }); box.querySelector('#ct-out').innerHTML = r.issues.length ? r.issues.map((i) => '<p><strong>' + esc(i.type) + '</strong>: ' + esc(i.found) + ' — ' + esc(i.suggestion_en || '') + '</p>').join('') : '<p>✓ OK</p>'; } catch (e) { toastErr(e); } });
    bind('m-solve', async () => { try { const r = await post('/api/v2/learn/math/solve', { problem: val('m-prob') }); box.querySelector('#m-out').innerHTML = '<p><strong>' + esc(String(r.answer)) + '</strong></p><ol>' + r.steps.map((s) => '<li>' + esc(s) + '</li>').join('') + '</ol>'; } catch (e) { toastErr(e); } });
    bind('m-prac', async () => { try { const r = await get('/api/v2/learn/math/practice'); box.querySelector('#m-out').innerHTML = r.problems.map((p) => '<p>' + esc(p.question) + ' = ' + esc(String(p.answer)) + '</p>').join(''); } catch (e) { toastErr(e); } });
    bind('e-add', async () => { try { await post('/api/v2/learn/exams', { exam_name: val('e-name'), exam_type: box.querySelector('#e-type').value, exam_date: val('e-date') || null, syllabus: val('e-syl') ? val('e-syl').split('\n') : [], application_deadline: val('e-app') || null, fee: val('e-fee') ? Number(val('e-fee')) : null }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('s-add', async () => { try { await post('/api/v2/learn/slides', { topic: val('s-topic'), audience: val('s-aud'), minutes: Number(val('s-min')) || 10 }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('t-add', async () => { try { await post('/api/v2/learn/thesis', { title: val('t-title'), field: val('t-field') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('ks-gen', async () => { try { const r = await post('/api/v2/learn/kids-stories/generate', { hero: val('ks-hero'), place: val('ks-place'), companion: val('ks-comp'), lesson: val('ks-lesson'), age: Number(val('ks-age')) || 6 }); box.querySelector('#ks-out').innerHTML = '<p>' + esc(r.item.story) + '</p>'; } catch (e) { toastErr(e); } });
    bind('cl-add', async () => { try { await post('/api/v2/learn/classes', { subject: val('cl-subj'), weekday: Number(box.querySelector('#cl-wd').value), class_time: val('cl-time') || '10:00', teacher: val('cl-teach'), link: val('cl-link') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('cl-up', async () => { try { const r = await get('/api/v2/learn/classes/upcoming'); box.querySelector('#cl-out').innerHTML = r.upcoming.map((c) => '<div class="crd-row">' + ckTile('calendar', 'teal') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(c.date) + ' ' + esc(c.class_time) + '</div><div class="crd-row-s">' + esc(c.subject) + '</div></div></div>').join('') || v3Empty('calendar', 'teal'); } catch (e) { toastErr(e); } });
    bind('ce-add', async () => { try { await post('/api/v2/learn/certificates', { title: val('ce-title'), issuer: val('ce-iss'), year: val('ce-year') ? Number(val('ce-year')) : null, expiry_date: val('ce-exp') || null }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('ce-exp', async () => { try { const r = await get('/api/v2/learn/certificates/expiring'); box.querySelector('#ce-out').innerHTML = r.items.map((c) => '<div class="crd-row">' + ckTile('award', 'gold') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(c.title) + '</div><div class="crd-chips">' + ckChip(c.expiry_date || '—', 'warn') + '</div></div></div>').join('') || v3Empty('award', 'gold'); } catch (e) { toastErr(e); } });
    bind('ce-rem', async () => { try { const r = await post('/api/v2/learn/certificates/remind-all', {}); toast(lt('saved') + ' — ' + r.run_at); } catch (e) { toastErr(e); } });
    bind('v-add', async () => { try { await post('/api/v2/learn/videos', { title: val('v-title'), subject: val('v-subj'), teacher: val('v-teach'), difficulty: box.querySelector('#v-diff').value, url: val('v-url') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('cp-add', async () => { try { await post('/api/v2/learn/competitions', { name: val('cp-name'), comp_date: val('cp-date') || null, topics: val('cp-topics') ? val('cp-topics').split('\n') : [] }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('tn-add', async () => { try { await post('/api/v2/learn/tech-notes', { topic: val('tn-topic'), summary: val('tn-sum'), source: val('tn-src') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('sc-add', async () => { try { await post('/api/v2/learn/scholarships', { name: val('sc-name'), provider: val('sc-prov'), amount: val('sc-amt') ? Number(val('sc-amt')) : null, deadline: val('sc-dead') || null, eligibility: val('sc-elig') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('sc-sum', async () => { try { const r = await get('/api/v2/learn/scholarships/summary'); box.querySelector('#sc-out').innerHTML = '<p>' + esc(lt('costSummary')) + ': ' + esc(fmtMoney(r.total_education_cost_user_entered)) + '</p><p class="muted">' + esc(JSON.stringify(r.cost_by_category)) + '</p>'; } catch (e) { toastErr(e); } });
    const renderCourseList = (list) => (list || []).map((c) => '<div class="crd-row">' + ckTile('search', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(c.title || c.name || '') + '</div><div class="crd-row-s">' + esc(c.platform || c.provider || '') + '</div><div class="crd-chips">' + ckChip(fmtMoney(c.price || 0), 'neutral') + (c.level ? ckChip(c.level, 'neutral') : '') + (c.duration_hours ? ckChip(String(c.duration_hours) + 'h', 'neutral') : '') + '</div></div><div class="crd-row-side">' + (c.url ? '<a class="btn btn-sm btn-outline" href="' + esc(c.url) + '" target="_blank" rel="noopener">link</a>' : '') + '</div></div>').join('') || v3Empty('search', 'sky');
    bind('cd-go', async () => {
      try {
        const q = new URLSearchParams();
        if (val('cd-subj')) q.set('subject', val('cd-subj'));
        if (box.querySelector('#cd-cost').value) q.set('cost', box.querySelector('#cd-cost').value);
        const r = await get('/api/v2/learn/courses/directory?' + q.toString());
        box.querySelector('#cd-out').innerHTML = renderCourseList(r.courses || r.items || []);
      } catch (e) { toastErr(e); }
    });
    bind('cd-top3', async () => {
      try {
        const q = new URLSearchParams();
        if (val('cd-subj')) q.set('subject', val('cd-subj'));
        q.set('level', box.querySelector('#cd-level').value);
        if (val('cd-budget')) q.set('budget', val('cd-budget'));
        const r = await get('/api/v2/learn/courses/top-3?' + q.toString());
        box.querySelector('#cd-out').innerHTML = renderCourseList(r.top3 || r.courses || r.items || []);
      } catch (e) { toastErr(e); }
    });
    bind('ld-go', async () => {
      try {
        const q = new URLSearchParams();
        if (val('ld-subj')) q.set('subject', val('ld-subj'));
        if (box.querySelector('#ld-level').value) q.set('level', box.querySelector('#ld-level').value);
        const r = await get('/api/v2/learn/lectures/directory?' + q.toString());
        const list = r.lectures || r.items || [];
        window._LD = list;
        box.querySelector('#ld-out').innerHTML = list.length ? list.map((l, i) => '<div class="crd-row">' + ckTile('search', 'teal') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(l.title || '') + '</div><div class="crd-row-s">' + esc(l.subject || '') + ' · ' + esc(l.teacher || l.channel || '') + '</div></div><div class="crd-row-side"><button class="btn btn-sm btn-outline" data-ld-save="' + i + '">' + esc(lt('saveBtn')) + '</button></div></div>').join('') : v3Empty('search', 'teal');
        box.querySelectorAll('[data-ld-save]').forEach((b) => b.onclick = async () => {
          try { await post('/api/v2/learn/lectures/directory/' + b.dataset.ldSave + '/save', {}); toast(lt('saved')); } catch (e) { toastErr(e); }
        });
      } catch (e) { toastErr(e); }
    });
    bind('ec-add', async () => { try { await post('/api/v2/learn/edu-costs', { item: val('ec-item'), amount: Number(val('ec-amt')) || 0, category: box.querySelector('#ec-cat').value }); toast(lt('saved')); } catch (e) { toastErr(e); } });
    const delBind = (attr, path) => box.querySelectorAll('[' + attr + ']').forEach((b) => b.onclick = async () => { if (!confirm(lt('del') + '?')) return; try { await del(path + b.getAttribute(attr)); renderAll(); } catch (e) { toastErr(e); } });
    delBind('data-a-del', '/api/v2/learn/assignments/');
    delBind('data-b-del', '/api/v2/learn/books/');
    delBind('data-c-del', '/api/v2/learn/courses/');
    delBind('data-p-del', '/api/v2/learn/papers/');
    delBind('data-k-del', '/api/v2/learn/children/');
    delBind('data-r-del', '/api/v2/learn/roadmaps/');
    delBind('data-l-del', '/api/v2/learn/lectures/');
    delBind('data-e-del', '/api/v2/learn/exams/');
    delBind('data-s-del', '/api/v2/learn/slides/');
    delBind('data-t-del', '/api/v2/learn/thesis/');
    delBind('data-cl-del', '/api/v2/learn/classes/');
    delBind('data-ce-del', '/api/v2/learn/certificates/');
    delBind('data-v-del', '/api/v2/learn/videos/');
    delBind('data-cp-del', '/api/v2/learn/competitions/');
    delBind('data-sc-del', '/api/v2/learn/scholarships/');
    box.querySelectorAll('[data-a-remind]').forEach((b) => b.onclick = async () => { try { const r = await post('/api/v2/learn/assignments/' + b.dataset.aRemind + '/remind', {}); toast(lt('saved') + ' — ' + r.run_at); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-b-ch]').forEach((b) => b.onclick = () => {
      box.querySelector('#b-ch-box').innerHTML = '<div class="field-row">' + inp('bch-name', lt('chapter')) + '</div>' + ta('bch-5', lt('summary5')) + ta('bch-d', lt('summaryDetail')) + '<button class="btn btn-sm btn-outline" id="bch-save">' + esc(lt('save')) + '</button>';
      box.querySelector('#bch-save').onclick = async () => { try { await post('/api/v2/learn/books/' + b.dataset.bCh + '/chapters', { chapter: val('bch-name'), summary_5min: val('bch-5'), summary_detail: val('bch-d') }); toast(lt('saved')); } catch (e) { toastErr(e); } };
    });
    box.querySelectorAll('[data-k-rep]').forEach((b) => b.onclick = async () => { try { const r = await get('/api/v2/learn/children/' + b.dataset.kRep + '/report'); box.querySelector('#k-rep').innerHTML = '<p>' + esc(lt('report')) + ': ' + esc(String(r.study_minutes_7d)) + ' min · ' + esc(lt('homeworkDone')) + ' ' + esc(String(r.homework_days)) + ' days · screen ' + esc(String(r.screen_minutes_7d)) + ' min</p>'; } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-k-log]').forEach((b) => b.onclick = async () => { const id = b.dataset.kLog; try { await post('/api/v2/learn/children/' + id + '/logs', { subject: box.querySelector('[data-k-log-subj="' + id + '"]').value, minutes: Number(box.querySelector('[data-k-log-min="' + id + '"]').value) || 0, screen_minutes: Number(box.querySelector('[data-k-log-scr="' + id + '"]').value) || 0, homework_done: true }); toast(lt('saved')); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-r-step-add]').forEach((b) => b.onclick = async () => { const id = b.dataset.rStepAdd; try { await post('/api/v2/learn/roadmaps/' + id + '/steps', { title: box.querySelector('[data-r-step="' + id + '"]').value, resource: box.querySelector('[data-r-res="' + id + '"]').value }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-l-quiz]').forEach((b) => b.onclick = async () => { try { const r = await get('/api/v2/learn/lectures/' + b.dataset.lQuiz + '/quiz'); openModal('<h2>' + esc(lt('quiz')) + '</h2><p class="muted">' + esc(lt('draftNote')) + '</p>' + r.questions.map((q, i) => '<p>' + (i + 1) + '. ' + esc(q.question) + '<br>' + q.options.map((o) => esc(o)).join(' · ') + '</p>').join('') + '<button class="btn btn-primary" onclick="closeModal()">OK</button>'); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-e-plan]').forEach((b) => b.onclick = async () => { try { const r = await get('/api/v2/learn/exams/' + b.dataset.ePlan + '/plan'); box.querySelector('#e-out').innerHTML = '<p>' + esc(String(r.days_left)) + ' days left</p><ol>' + r.plan.map((p) => '<li>' + esc(p.date) + ': ' + esc(p.topics.join(', ')) + '</li>').join('') + '</ol>'; } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-s-exp]').forEach((b) => b.onclick = async () => { try { const r = await get('/api/v2/learn/slides/' + b.dataset.sExp + '/export'); const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([r.content], { type: 'text/plain' })); a.download = r.filename; a.click(); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-t-out]').forEach((b) => b.onclick = async () => { try { const r = await get('/api/v2/learn/thesis/' + b.dataset.tOut + '/outline'); box.querySelector('#t-out').innerHTML = '<ol>' + r.item.chapters.map((c) => '<li>' + esc(c.name) + ' — ' + esc(c.status) + '</li>').join('') + '</ol><p class="muted">' + esc(r.item.references_formatted.join('\n')) + '</p>'; } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-t-ref]').forEach((b) => b.onclick = async () => { const id = b.dataset.tRef; try { await post('/api/v2/learn/thesis/' + id + '/references', { author: box.querySelector('[data-t-auth="' + id + '"]').value, title: box.querySelector('[data-t-rt="' + id + '"]').value }); toast(lt('saved')); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-cl-rem]').forEach((b) => b.onclick = async () => { try { const r = await post('/api/v2/learn/classes/' + b.dataset.clRem + '/remind', {}); toast(lt('saved') + ' — ' + r.run_at); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-v-watch]').forEach((b) => b.onclick = async () => { try { await put('/api/v2/learn/videos/' + b.dataset.vWatch, { watched: true }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-cp-quiz]').forEach((b) => b.onclick = async () => { try { const r = await get('/api/v2/learn/competitions/' + b.dataset.cpQuiz + '/daily-quiz'); box.querySelector('#cp-out').innerHTML = '<p class="muted">' + esc(lt('draftNote')) + '</p>' + r.questions.map((q, i) => '<p>' + (i + 1) + '. ' + esc(q.question) + '<br>' + q.options.map((o) => esc(o)).join(' · ') + '</p>').join(''); } catch (e) { toastErr(e); } });
  }
  await renderAll();
};
