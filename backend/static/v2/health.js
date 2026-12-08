'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["health"] = {
  group_bn: "স্বাস্থ্য ও সুস্থতা", group_en: "Health & Wellness",
  title_bn: "স্বাস্থ্য", title_en: "Health", icon: "♥",
  render: async function (parts) {
    const L = {
      bn: { title: "স্বাস্থ্য", sub: "ওজন, প্রেসার, সুগার, ঘুম, পানি, হাঁটা — নিজের লেখা হিসাব। সাধারণ তথ্য, চিকিৎসা পরামর্শ নয়।",
        summary: "সারাংশ", logs: "লগ", medicines: "ওষুধ", workouts: "ব্যায়াম", period: "পিরিয়ড", goals: "লক্ষ্য", more: "আরও", v3note: "এই বিভাগের সব তথ্য আপনার নিজের লেখা — সাধারণ তথ্য মাত্র, চিকিৎসা পরামর্শ নয়।",
        section: "বিভাগ", add: "যোগ করুন", weekly: "সপ্তাহের সারাংশ", breathing: "গভীর শ্বাসের ব্যায়াম", streak: "স্ট্রিক",
        streakDays: "টানা দিন", walks: "হাঁটা", labCompare: "রিপোর্ট তুলনা", testName: "পরীক্ষার নাম", change: "পরিবর্তন",
        fever: "জ্বরের রিডিং", temp: "তাপমাত্রা (°F)", measuredAt: "মাপার সময়", growth: "বৃদ্ধির হিসাব",
        checkup: "চেকআপ", type: "ধরন", reading: "প্রেসার/সুগার রিডিং", kind: "ধরন", toGrocery: "বাজারের তালিকায় নিন",
        weekStart: "সপ্তাহের শুরু", addedCount: "যোগ হয়েছে", genDraft: "জরুরি খসড়া বার্তা", situation: "পরিস্থিতি", hospital: "হাসপাতাল", total: "মোট", 
        addLog: "লগ যোগ করুন", kind: "ধরন", value: "মান", value2: "দ্বিতীয় মান (প্রেসারের নিচেরটি)", date: "তারিখ", note: "নোট",
        weight: "ওজন (কেজি)", bp: "প্রেসার", sugar: "সুগার (mg/dL)", sleep: "ঘুম (ঘণ্টা)", water: "পানি (গ্লাস)", steps: "হাঁটা (ধাপ)",
        save: "সেভ করুন", cancel: "বাতিল", del: "মুছুন", empty: "এখনো কিছু লেখা হয়নি।", confirmDel: "মুছে ফেলতে চান?",
        stepsDash: "হাঁটার ড্যাশবোর্ড", goalDraft: "লক্ষ্যের খসড়া", goalDraftNote: "খসড়া মাত্র — সংরক্ষণ হয় না। দেখে ঠিক মনে হলে 'লক্ষ্য ঠিক করুন' দিয়ে সংরক্ষণ করুন।",
        setGoal: "লক্ষ্য ঠিক করুন", importSteps: "ধাপ আমদানি", importNote: "ফোনের স্টেপ অ্যাপের এক্সপোর্ট পেস্ট করুন (তারিখ, ধাপ) — একই দিনের ডুপ্লিকেট বাদ যাবে।",
        goal: "দৈনিক লক্ষ্য (ধাপ)", breakPlan: "বিরতির পরিকল্পনা", showPlan: "পরিকল্পনা দেখুন",
        times: "সময় (কমা দিয়ে, HH:MM)", remindersActive: "চালু রিমাইন্ডার",
        height: "উচ্চতা (সেমি)", bmi: "BMI", bmiBtn: "BMI দেখুন", formula: "BMI = ওজন (কেজি) ÷ উচ্চতা (মিটার)²",
        medName: "ওষুধের নাম", dose: "ডোজ (যেমন ৫০০mg)", timesDay: "দিনে কতবার", times: "সময় (HH:MM, কমা দিয়ে)", addMed: "ওষুধ যোগ করুন",
        activity: "ব্যায়াম", minutes: "মিনিট", addWorkout: "ব্যায়াম যোগ করুন",
        startDate: "শুরুর তারিখ", cycle: "চক্র (দিন)", nextEst: "পরের আনুমানিক তারিখ", addPeriod: "শুরুর তারিখ যোগ করুন",
        allergy: "অ্যালার্জি", severity: "মাত্রা", addAllergy: "অ্যালার্জি যোগ করুন",
        emergency: "জরুরি স্বাস্থ্য-কার্ড", blood: "রক্তের গ্রুপ", doctor: "ডাক্তারের নাম", doctorPhone: "ডাক্তারের ফোন", contact: "জরুরি যোগাযোগ", contactPhone: "যোগাযোগের ফোন",
        goalTitle: "লক্ষ্য", targetDate: "লক্ষ্যের তারিখ", milestones: "মাইলফলক (কমা দিয়ে)", addGoal: "লক্ষ্য যোগ করুন",
        latest: "সর্বশেষ", avg7: "গত ৭ দিনের গড়", workout7: "ব্যায়াম (৭ দিন)", activeMeds: "চালু ওষুধ",
        disclaimer: "এটি সাধারণ তথ্য, চিকিৎসা পরামর্শ নয়। অসুস্থ বোধ করলে ডাক্তার দেখান।",
        estimate: "আনুমানিক — চিকিৎসা পরামর্শ নয়", private: "এই তথ্য শুধু আপনার; অন্য কাউকে দেখানো হয় না।",
        stepsToday: "আজকের হাঁটা", stepsGoalEmpty: "এখনো দৈনিক হাঁটার লক্ষ্য ঠিক করা হয়নি।", setStepsGoal: "হাঁটার লক্ষ্য ঠিক করুন",
        noStepsToday: "আজ এখনো হাঁটার হিসাব লেখা হয়নি।", logSteps: "হাঁটা লিখুন", stepsLeft: "বাকি", msDone: "মাইলফলক সম্পন্ন" },
      en: { title: "Health", sub: "Weight, BP, sugar, sleep, water, steps — your own entries. General information, not medical advice.",
        summary: "Summary", logs: "Logs", medicines: "Medicines", workouts: "Workouts", period: "Period", goals: "Goals", more: "More", v3note: "Everything here is your own entry — general information only, not medical advice.",
        section: "Section", add: "Add", weekly: "Weekly summary", breathing: "Deep breathing exercise", streak: "Streak",
        streakDays: "Days in a row", walks: "Walks", labCompare: "Compare reports", testName: "Test name", change: "Change",
        fever: "Fever reading", temp: "Temperature (°F)", measuredAt: "Measured at", growth: "Growth record",
        checkup: "Checkup", type: "Type", reading: "BP/sugar reading", kind: "Type", toGrocery: "Send to grocery list",
        weekStart: "Week start", addedCount: "Added", genDraft: "Emergency draft message", situation: "Situation", hospital: "Hospital", total: "Total", 
        addLog: "Add log", kind: "Type", value: "Value", value2: "Second value (lower BP number)", date: "Date", note: "Note",
        weight: "Weight (kg)", bp: "Blood pressure", sugar: "Sugar (mg/dL)", sleep: "Sleep (hours)", water: "Water (glasses)", steps: "Steps",
        save: "Save", cancel: "Cancel", del: "Delete", empty: "Nothing logged yet.", confirmDel: "Delete this?",
        stepsDash: "Steps dashboard", goalDraft: "Goal draft", goalDraftNote: "Preview only — not saved. If it looks right, save it with 'Set goal'.",
        setGoal: "Set goal", importSteps: "Import steps", importNote: "Paste your phone step app's export (date, steps) — duplicates for the same day are skipped.",
        goal: "Daily goal (steps)", breakPlan: "Break plan", showPlan: "Show plan",
        times: "Times (comma separated, HH:MM)", remindersActive: "Active reminders",
        height: "Height (cm)", bmi: "BMI", bmiBtn: "Show BMI", formula: "BMI = weight (kg) / height (m)^2",
        medName: "Medicine name", dose: "Dose (e.g. 500mg)", timesDay: "Times per day", times: "Times (HH:MM, comma separated)", addMed: "Add medicine",
        activity: "Activity", minutes: "Minutes", addWorkout: "Add workout",
        startDate: "Start date", cycle: "Cycle (days)", nextEst: "Next estimated date", addPeriod: "Add start date",
        allergy: "Allergy", severity: "Severity", addAllergy: "Add allergy",
        emergency: "Emergency health card", blood: "Blood group", doctor: "Doctor name", doctorPhone: "Doctor phone", contact: "Emergency contact", contactPhone: "Contact phone",
        goalTitle: "Goal", targetDate: "Target date", milestones: "Milestones (comma separated)", addGoal: "Add goal",
        latest: "Latest", avg7: "7-day average", workout7: "Workouts (7 days)", activeMeds: "Active medicines",
        disclaimer: "General information only, not medical advice. See a doctor if you feel unwell.",
        estimate: "Estimate only — not medical advice", private: "This is yours only; never shown to anyone else.",
        stepsToday: "Steps today", stepsGoalEmpty: "No daily steps goal set yet.", setStepsGoal: "Set a steps goal",
        noStepsToday: "No steps logged today yet.", logSteps: "Log steps", stepsLeft: "left", msDone: "milestones done" }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;

    /* ---- Card-system helpers (Batch E1) ---- */
    const K = window.__CARDKIT__ || null;
    const ckTile = (ic, tint, letter) => K ? K.tile(ic, tint, letter) : '<span class="crd-tile tint-' + (tint || 'slate') + '">' + esc(letter || '?') + '</span>';
    const ckChip = (t, kind) => K ? K.chip(t, kind) : '<span class="chip chip-' + (kind || 'neutral') + '">' + esc(t) + '</span>';
    const ckEmpty = (ic, text, cta, tint) => K ? K.empty(ic, text, cta, tint) : '<div class="crd-empty"><p>' + esc(text) + '</p>' + (cta || '') + '</div>';
    const ckHead = (ic, title, sub, count, tint) => K ? K.cardHead(ic, title, sub, count, tint) : '<div class="crd-head"><div class="crd-head-text"><h3 class="crd-title">' + esc(title) + '</h3>' + (sub ? '<div class="crd-sub">' + esc(sub) + '</div>' : '') + '</div>' + (count !== undefined && count !== null && count !== '' ? '<div class="crd-head-side"><span class="badge">' + esc(count) + '</span></div>' : '') + '</div>';
    const ckStat = (n, label, fmt, pre, suf) => K ? K.stat(n, label, fmt, pre, suf) : '<div class="crd-stat"><b>' + esc(String(n)) + '</b><span>' + esc(label) + '</span></div>';
    const ckBar = (pct, kind) => K ? K.bar(pct, kind) : '<div class="crd-bar"><i style="width:' + Math.max(0, Math.min(100, Number(pct) || 0)) + '%" class="' + (kind || '') + '"></i></div>';
    const ckRow = (inner, btns, ic, tint) => '<div class="crd-row">' + (ic ? ckTile(ic, tint || 'slate') : '') + '<div class="crd-row-main">' + inner + '</div>' + (btns ? '<div class="crd-row-side">' + btns + '</div>' : '') + '</div>';
    const crdOpen = (ic, title, sub, count, tint) => '<div class="crd">' + ckHead(ic, title, sub, count, tint) + '<div class="crd-body">';
    const crdClose = '</div></div>';
    const view = document.querySelector('#view');
    const KIND_LABEL = { weight: lt('weight'), bp: lt('bp'), sugar: lt('sugar'), sleep: lt('sleep'), water: lt('water'), steps: lt('steps') };
    const KIND_ICON = { weight: 'activity', bp: 'heart', sugar: 'zap', sleep: 'moon', water: 'coffee', steps: 'target' };
    let tab = 'summary';
    const today = new Date().toISOString().slice(0, 10);

    async function load(p) { return api(p); }
    function tabsHtml() {
      return '<div class="tabs">' + ['summary', 'logs', 'medicines', 'workouts', 'period', 'goals', 'more'].map((t) =>
        '<button class="tab' + (tab === t ? ' active' : '') + '" data-tab="' + t + '">' + esc(lt(t)) + '</button>').join('') + '</div>';
    }
    function head(extra) {
      return '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>' + tabsHtml() + (extra || '');
    }
    function bindTabs() {
      view.querySelectorAll('[data-tab]').forEach((b) => b.onclick = () => { tab = b.dataset.tab; render(); });
    }
    function field(label, inner, hint) {
      return '<div class="field"><label>' + esc(label) + '</label>' + inner + (hint ? '<div class="hint">' + esc(hint) + '</div>' : '') + '</div>';
    }
    /* Progress ring: r=36, C=226.2 (see .ring in styles.css). */
    function ringHtml(pct, center) {
      const p = Math.max(0, Math.min(100, pct));
      const off = (226.2 * (1 - p / 100)).toFixed(1);
      return '<div class="ring"><svg viewBox="0 0 84 84" aria-hidden="true"><circle class="ring-bg" cx="42" cy="42" r="36"/><circle class="ring-fg" cx="42" cy="42" r="36" stroke-dasharray="226.2" stroke-dashoffset="' + off + '"/></svg><span class="ring-val">' + esc(center) + '</span></div>';
    }
    function modalForm(title, fieldsHtml, onSave) {
      openModal('<h2>' + esc(title) + '</h2><div class="modal-error"></div><form id="hf">' + fieldsHtml +
        '<div style="display:flex;gap:8px"><button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button>' +
        '<button class="btn btn-outline" type="button" id="h-cancel">' + esc(lt('cancel')) + '</button></div></form>');
      document.querySelector('#h-cancel').onclick = closeModal;
      document.querySelector('#hf').onsubmit = async (e) => {
        e.preventDefault();
        try { await onSave(new FormData(e.target)); closeModal(); toast(lt('save')); render(); }
        catch (err2) { const b = document.querySelector('.modal-error'); if (b) b.innerHTML = '<div class="error-box">' + esc(err2.message) + '</div>'; }
      };
    }

    async function renderSummary() {
      const [s, em, al] = await Promise.all([load('/api/v2/health/summary'), load('/api/v2/health/emergency'), load('/api/v2/health/allergies')]);
      let st = null;
      try { st = await load('/api/v2/health/steps'); } catch (e) { st = null; }
      /* Previous reading per kind (API sorts log_date DESC, id DESC,
         so the 2nd entry is the previous one) — only for honest trend
         chips in the Latest rows; no trend is shown without one. */
      let logs = [];
      try { const lg = await load('/api/v2/health/logs?limit=100'); logs = lg.items || []; } catch (e) { logs = []; }
      const prevByKind = {};
      Object.keys(KIND_LABEL).forEach((k) => {
        const ks = logs.filter((x) => x.kind === k);
        if (ks.length > 1) prevByKind[k] = ks[1];
      });
      /* Hero stat strip: today's real steps + the latest real water /
         sleep / weight. A slot with no data shows '—', never a zero
         dressed up as data. */
      function heroStrip() {
        const latNow = s.latest || {};
        const tile = (label, val, sub) => '<div style="background:var(--surface-muted);border-radius:12px;padding:11px 13px;min-width:0">'
          + '<div style="font-size:21px;font-weight:800;font-variant-numeric:tabular-nums;line-height:1.2">' + (val == null ? '<span class="muted">—</span>' : esc(String(val))) + '</div>'
          + '<div style="font-size:11px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:var(--muted);margin-top:2px">' + esc(label) + '</div>'
          + (sub ? '<div style="font-size:12px;color:var(--muted);margin-top:1px">' + esc(sub) + '</div>' : '') + '</div>';
        const latTile = (k) => {
          const r = latNow[k];
          return tile(KIND_LABEL[k], r ? r.value : null, r ? r.log_date : '');
        };
        return '<div style="flex:1;min-width:240px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;align-content:center">'
          + tile(lt('stepsToday'), st && st.today_steps ? st.today_steps : null, '')
          + latTile('water') + latTile('sleep') + latTile('weight') + '</div>';
      }
      /* Steps hero: ring = today's real steps vs the real daily goal
         (only when a goal is set AND steps were logged today). No goal
         -> "set a goal" empty state; goal but no steps yet -> "log
         steps" empty state; never a fake 0% ring. */
      let stepsHero = '';
      if (st) {
        if (st.goal == null) {
          stepsHero = crdOpen('activity', lt('stepsToday'), null, null, 'green') + '<div style="display:flex;gap:18px;flex-wrap:wrap;align-items:stretch"><div style="flex:1;min-width:230px">' + ckEmpty('target', lt('stepsGoalEmpty'), '<button class="btn btn-primary" id="h-steps-goal">' + esc(lt('setStepsGoal')) + '</button>', 'green') + '</div>' + heroStrip() + '</div>' + crdClose;
        } else if (!st.today_steps) {
          stepsHero = crdOpen('activity', lt('stepsToday'), null, null, 'green') + '<div style="display:flex;gap:18px;flex-wrap:wrap;align-items:stretch"><div style="flex:1;min-width:230px">' + ckEmpty('activity', lt('noStepsToday'), '<button class="btn btn-primary" id="h-steps-log">' + esc(lt('logSteps')) + '</button>', 'green') + '</div>' + heroStrip() + '</div>' + crdClose;
        } else {
          const spct = Math.min(100, Math.round((st.today_steps / st.goal) * 100));
          const left = st.remaining == null ? Math.max(0, st.goal - st.today_steps) : Math.max(0, st.remaining);
          stepsHero = crdOpen('activity', lt('stepsToday'), null, null, 'green') + '<div style="display:flex;gap:18px;flex-wrap:wrap;align-items:center"><div class="ring-wrap">' + ringHtml(spct, spct + '%')
            + '<div><div style="font-weight:800;font-size:17px;font-variant-numeric:tabular-nums">' + esc(String(st.today_steps)) + ' / ' + esc(String(st.goal)) + '</div>'
            + '<div class="ring-label">' + esc(lt('stepsLeft')) + ': ' + esc(String(left)) + '</div>'
            + '<p class="muted" style="margin:6px 0 0">' + esc(lt('streak')) + ': ' + esc(String(st.streak_days || 0)) + ' · ' + esc(lt('avg7')) + ': ' + esc(String(st.avg_7d == null ? '—' : st.avg_7d)) + '</p>'
            + '</div></div>' + heroStrip() + '</div>' + crdClose;
        }
      }
      const lat = s.latest || {};
      /* Trend chip vs the previous real reading of the same kind —
         shown only when a previous reading exists and the value
         actually changed. BP has two numbers, so no chip there. */
      const trendChip = (k, r) => {
        if (k === 'bp' || !r || r.value == null) return '';
        const p = prevByKind[k];
        if (!p || p.value == null) return '';
        const delta = Math.round((Number(r.value) - Number(p.value)) * 10) / 10;
        if (!delta) return '';
        return '<span class="trend-chip' + (delta < 0 ? ' down' : '') + '">' + (delta > 0 ? '↑ ' : '↓ ') + esc(String(Math.abs(delta))) + '</span>';
      };
      /* Severity chip: severe = red (danger), mild = green (ok),
         moderate / other = neutral. */
      const sevChip = (sev) => {
        if (!sev) return '';
        const sv = String(sev).toLowerCase();
        return ckChip(sev, sv === 'severe' ? 'danger' : sv === 'mild' ? 'ok' : 'neutral');
      };
      const rows = Object.keys(KIND_LABEL).map((k) => {
        const r = lat[k];
        const v = r ? (k === 'bp' ? r.value + '/' + (r.value2 == null ? '?' : r.value2) : r.value) : null;
        const d = r ? r.log_date : '';
        return '<div class="crd-row">' + ckTile(KIND_ICON[k] || 'activity', 'green') + '<div class="crd-row-main"><strong>' + esc(KIND_LABEL[k]) + '</strong><br><small class="muted">' + esc(lt('latest')) + (d ? ' · ' + esc(d) : '') + '</small></div>'
          + trendChip(k, r)
          + (v == null ? '<span class="muted">—</span>' : '<b style="font-size:17px;font-variant-numeric:tabular-nums">' + esc(String(v)) + '</b>') + '</div>';
      }).join('');
      const avg = s.averages_7d || {};
      const avgVal = (k) => (avg[k] && avg[k].avg_7d != null ? String(avg[k].avg_7d) : null);
      const statCard = (label, val) => '<div class="crd-stat"><b>' + (val == null ? '<span class="muted">—</span>' : esc(val)) + '</b><span>' + esc(label) + '</span></div>';
      const card = em.card || {};
      /* BMI band: the standard ranges (reference facts, not data) on a
         14–40 scale; the marker sits at the REAL bmi, and is absent
         when height or weight is missing. */
      let bmiCard = '';
      const heightField = '<div class="field-row"><div class="field"><label>' + esc(lt('height')) + '</label><input id="h-height" type="number" step="0.1" min="50" max="250" value="' + esc(String(s.height_cm == null ? '' : s.height_cm)) + '"></div></div>'
        + '<button class="btn btn-primary btn-sm" id="h-bmi-save">' + esc(lt('bmiBtn')) + '</button>';
      if (s.bmi == null) {
        bmiCard = crdOpen('activity', lt('bmi'), lt('formula'), null, 'green')
          + '<p><strong>' + esc(lt('bmi')) + ':</strong> <span class="muted">—</span></p>' + heightField + crdClose;
      } else {
        const bmiPos = Math.max(0, Math.min(100, ((s.bmi - 14) / 26) * 100)).toFixed(1);
        const seg = (w, bg, last) => '<div style="flex:0 0 ' + w + '%;height:12px;background:' + bg + ';box-sizing:border-box' + (last ? '' : ';border-right:2px solid var(--surface)') + '"></div>';
        bmiCard = crdOpen('activity', lt('bmi'), lt('formula'), null, 'green')
          + '<div style="display:flex;align-items:baseline;gap:12px;flex-wrap:wrap"><span style="font-size:36px;font-weight:800;letter-spacing:-.02em;font-variant-numeric:tabular-nums;line-height:1.1">' + esc(String(s.bmi)) + '</span>'
          + (s.bmi_category ? '<span style="font-weight:700;color:var(--muted)">' + esc(s.bmi_category) + '</span>' : '') + '</div>'
          + '<div style="position:relative;margin:20px 0 6px"><div style="display:flex;overflow:hidden;border-radius:6px">'
          + seg(17.3, 'var(--surface-muted)') + seg(25, 'var(--accent-soft)') + seg(19.2, 'var(--surface-muted)') + seg(38.5, 'var(--surface-muted)', true)
          + '</div><div style="position:absolute;left:' + bmiPos + '%;top:-7px;bottom:-7px;width:3px;margin-left:-1.5px;background:var(--accent);border-radius:2px"></div></div>'
          + '<div style="display:flex;font-size:11.5px;color:var(--muted);font-weight:700;font-variant-numeric:tabular-nums"><span style="flex:0 0 17.3%">&lt;18.5</span><span style="flex:0 0 25%">18.5–24.9</span><span style="flex:0 0 19.2%">25–29.9</span><span style="flex:0 0 38.5%">30+</span></div>'
          + heightField + crdClose;
      }
      view.innerHTML = head(stepsHero + bmiCard +
        crdOpen('activity', lt('latest'), null, null, 'green') + rows +
        '<div class="crd-stats" style="margin-top:12px">'
        + statCard(lt('avg7') + ' · ' + KIND_LABEL.sleep, avgVal('sleep'))
        + statCard(lt('avg7') + ' · ' + KIND_LABEL.water, avgVal('water'))
        + statCard(lt('avg7') + ' · ' + KIND_LABEL.steps, avgVal('steps'))
        + statCard(lt('workout7'), String(s.workout_minutes_7d || 0) + ' min')
        + statCard(lt('activeMeds'), String(s.active_medicines || 0))
        + '</div>' +
        (s.next_period_estimate ? '<p><strong>' + esc(lt('nextEst')) + ':</strong> ' + esc(s.next_period_estimate.date) + ' <span class="muted">(' + esc(lt('estimate')) + ')</span></p>' : '') +
        '<p class="muted">' + esc(lt('disclaimer')) + '</p>' + crdClose +
        crdOpen('shield', lt('emergency'), lt('private'), null, 'rose') +
        '<div style="display:flex;gap:18px;flex-wrap:wrap;align-items:flex-start">'
        + '<div style="flex:0 0 auto;text-align:center"><div style="display:inline-block;background:var(--danger-soft);color:var(--danger);font-weight:800;font-size:22px;line-height:1;padding:12px 16px;border-radius:14px;font-variant-numeric:tabular-nums">' + esc(card.blood_group || '—') + '</div><div style="font-size:11px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:var(--muted);margin-top:6px">' + esc(lt('blood')) + '</div></div>'
        + '<div style="flex:1;min-width:200px">'
        + '<div style="padding:2px 0 10px;border-bottom:1px solid var(--border)"><div style="font-size:11px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:var(--muted)">' + esc(lt('doctor')) + '</div><div style="font-weight:700">' + esc(card.doctor_name || '—') + (card.doctor_phone ? ' <span class="muted" style="font-weight:600">· ' + esc(card.doctor_phone) + '</span>' : '') + '</div></div>'
        + '<div style="padding:10px 0 2px"><div style="font-size:11px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:var(--muted)">' + esc(lt('contact')) + '</div><div style="font-weight:700">' + esc(card.contact_name || '—') + (card.contact_phone ? ' <span class="muted" style="font-weight:600">· ' + esc(card.contact_phone) + '</span>' : '') + '</div></div>'
        + '</div></div>'
        + '<button class="btn btn-sm btn-primary" id="h-em-edit" style="margin-top:14px">' + esc(lt('save')) + '</button>' + crdClose +
        crdOpen('alert', lt('allergy'), null, (al.items || []).length, 'rose') +
        ((al.items || []).length ? (al.items || []).map((a) => '<div class="crd-row">' + ckTile('alert', 'rose') + '<div class="crd-row-main"><strong>' + esc(a.name) + '</strong>' + sevChip(a.severity) + (a.note ? '<br><small class="muted">' + esc(a.note) + '</small>' : '') + '</div><button class="btn btn-danger btn-sm" data-del-allergy="' + a.id + '">' + esc(lt('del')) + '</button></div>').join('') : ckEmpty('alert', lt('empty'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'h-al-add\').click()">' + esc(lt('addAllergy')) + '</button>', 'rose')) +
        '<button class="btn btn-sm btn-primary" id="h-al-add">' + esc(lt('addAllergy')) + '</button>' + crdClose);
      bindTabs();
      const sgBtn = document.querySelector('#h-steps-goal');
      if (sgBtn) sgBtn.onclick = () => { tab = 'more'; v3sec = 'steps'; render(); };
      const slBtn = document.querySelector('#h-steps-log');
      if (slBtn) slBtn.onclick = () => { tab = 'logs'; render(); };
      document.querySelector('#h-bmi-save').onclick = async () => {
        const hv = document.querySelector('#h-height').value;
        if (hv) await api('/api/v2/health/profile', { method: 'PUT', body: JSON.stringify({ height_cm: Number(hv) }) });
        render();
      };
      document.querySelector('#h-em-edit').onclick = () => {
        modalForm(lt('emergency'),
          field(lt('blood'), '<input name="blood_group" value="' + esc(card.blood_group || '') + '">') +
          field(lt('doctor'), '<input name="doctor_name" value="' + esc(card.doctor_name || '') + '">') +
          field(lt('doctorPhone'), '<input name="doctor_phone" value="' + esc(card.doctor_phone || '') + '">') +
          field(lt('contact'), '<input name="contact_name" value="' + esc(card.contact_name || '') + '">') +
          field(lt('contactPhone'), '<input name="contact_phone" value="' + esc(card.contact_phone || '') + '">'),
          async (fd) => { await api('/api/v2/health/emergency', { method: 'PUT', body: JSON.stringify(Object.fromEntries(fd.entries())) }); });
      };
      document.querySelector('#h-al-add').onclick = () => {
        modalForm(lt('addAllergy'),
          field(lt('allergy'), '<input name="name" required>') +
          field(lt('severity'), '<select name="severity"><option value="">—</option><option value="mild">mild</option><option value="moderate">moderate</option><option value="severe">severe</option></select>') +
          field(lt('note'), '<input name="note">'),
          async (fd) => { await api('/api/v2/health/allergies', { method: 'POST', body: JSON.stringify(Object.fromEntries(fd.entries())) }); });
      };
      view.querySelectorAll('[data-del-allergy]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/health/allergies/' + b.dataset.delAllergy, { method: 'DELETE' }); render();
      });
    }

    async function renderLogs() {
      const d = await load('/api/v2/health/logs?limit=100');
      const items = d.items || [];
      view.innerHTML = head('<button class="btn btn-primary" id="h-add-log">' + esc(lt('addLog')) + '</button>' + crdOpen('activity', lt('logs'), null, items.length, 'green') +
        (items.length ? items.map((x) => '<div class="crd-row">' + ckTile(KIND_ICON[x.kind] || 'activity', 'green') + '<div class="crd-row-main"><strong>' + esc(KIND_LABEL[x.kind] || x.kind) + '</strong>: ' + esc(String(x.kind === 'bp' ? x.value + '/' + (x.value2 == null ? '?' : x.value2) : x.value)) + '<br><small>' + esc(x.log_date) + (x.note ? ' · ' + esc(x.note) : '') + '</small></div><button class="btn btn-danger btn-sm" data-del="' + x.id + '">' + esc(lt('del')) + '</button></div>').join('') : ckEmpty('activity', lt('empty'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'h-add-log\').click()">' + esc(lt('addLog')) + '</button>', 'green')) + crdClose);
      bindTabs();
      document.querySelector('#h-add-log').onclick = () => {
        modalForm(lt('addLog'),
          field(lt('kind'), '<select name="kind">' + Object.keys(KIND_LABEL).map((k) => '<option value="' + k + '">' + esc(KIND_LABEL[k]) + '</option>').join('') + '</select>') +
          field(lt('value'), '<input name="value" type="number" step="any" required>') +
          field(lt('value2'), '<input name="value2" type="number" step="any">') +
          field(lt('date'), '<input name="log_date" type="date" value="' + today + '">') +
          field(lt('note'), '<input name="note">'),
          async (fd) => {
            const o = Object.fromEntries(fd.entries());
            if (!o.value2) delete o.value2;
            o.value = Number(o.value); if (o.value2) o.value2 = Number(o.value2);
            await api('/api/v2/health/logs', { method: 'POST', body: JSON.stringify(o) });
          });
      };
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/health/logs/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }

    async function renderMedicines() {
      const d = await load('/api/v2/health/medicines');
      const items = d.items || [];
      view.innerHTML = head('<button class="btn btn-primary" id="h-add-med">' + esc(lt('addMed')) + '</button>' + crdOpen('heart', lt('medicines'), null, items.length, 'rose') +
        (items.length ? items.map((x) => '<div class="crd-row">' + ckTile('heart', 'rose') + '<div class="crd-row-main"><strong>' + esc(x.name) + '</strong> ' + esc(x.dose || '') + '<br><small>' + esc(String(x.times_per_day)) + '×/day' + (x.times ? ' · ' + esc(x.times) : '') + '</small></div><button class="btn btn-danger btn-sm" data-del="' + x.id + '">' + esc(lt('del')) + '</button></div>').join('') : ckEmpty('heart', lt('empty'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'h-add-med\').click()">' + esc(lt('addMed')) + '</button>', 'rose')) + crdClose);
      bindTabs();
      document.querySelector('#h-add-med').onclick = () => {
        modalForm(lt('addMed'),
          field(lt('medName'), '<input name="name" required>') +
          field(lt('dose'), '<input name="dose">') +
          field(lt('timesDay'), '<input name="times_per_day" type="number" min="1" max="6" value="1">') +
          field(lt('times'), '<input name="times" placeholder="08:00,20:00">'),
          async (fd) => {
            const o = Object.fromEntries(fd.entries());
            o.times_per_day = Number(o.times_per_day || 1);
            await api('/api/v2/health/medicines', { method: 'POST', body: JSON.stringify(o) });
          });
      };
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/health/medicines/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }

    async function renderWorkouts() {
      const d = await load('/api/v2/health/workouts?limit=100');
      const items = d.items || [];
      view.innerHTML = head('<button class="btn btn-primary" id="h-add-w">' + esc(lt('addWorkout')) + '</button>' + crdOpen('activity', lt('workouts'), null, items.length, 'green') +
        (items.length ? items.map((x) => '<div class="crd-row">' + ckTile('activity', 'green') + '<div class="crd-row-main"><strong>' + esc(x.activity) + '</strong> · ' + esc(String(x.minutes)) + ' min<br><small>' + esc(x.log_date) + (x.note ? ' · ' + esc(x.note) : '') + '</small></div><button class="btn btn-danger btn-sm" data-del="' + x.id + '">' + esc(lt('del')) + '</button></div>').join('') : ckEmpty('activity', lt('empty'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'h-add-w\').click()">' + esc(lt('addWorkout')) + '</button>', 'green')) + crdClose);
      bindTabs();
      document.querySelector('#h-add-w').onclick = () => {
        modalForm(lt('addWorkout'),
          field(lt('activity'), '<input name="activity" required>') +
          field(lt('minutes'), '<input name="minutes" type="number" min="1" max="1440" required>') +
          field(lt('date'), '<input name="log_date" type="date" value="' + today + '">'),
          async (fd) => {
            const o = Object.fromEntries(fd.entries()); o.minutes = Number(o.minutes);
            await api('/api/v2/health/workouts', { method: 'POST', body: JSON.stringify(o) });
          });
      };
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/health/workouts/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }

    async function renderPeriod() {
      const [d, nx] = await Promise.all([load('/api/v2/health/periods?limit=50'), load('/api/v2/health/period/next')]);
      const items = d.items || [];
      view.innerHTML = head(
        (nx.next ? '<div class="crd"><strong>' + esc(lt('nextEst')) + ':</strong> ' + esc(nx.next.date) + ' <span class="muted">(' + esc(lt('estimate')) + ')</span></div>' : '') +
        '<button class="btn btn-primary" id="h-add-p">' + esc(lt('addPeriod')) + '</button>' + crdOpen('calendar', lt('period'), null, items.length, 'rose') +
        (items.length ? items.map((x) => '<div class="crd-row">' + ckTile('calendar', 'rose') + '<div class="crd-row-main"><strong>' + esc(x.start_date) + '</strong><br><small>cycle ' + esc(String(x.cycle_length)) + ' days' + (x.note ? ' · ' + esc(x.note) : '') + '</small></div><button class="btn btn-danger btn-sm" data-del="' + x.id + '">' + esc(lt('del')) + '</button></div>').join('') : ckEmpty('calendar', lt('empty'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'h-add-p\').click()">' + esc(lt('addPeriod')) + '</button>', 'rose')) + crdClose +
        '<p class="muted">' + esc(lt('private')) + ' ' + esc(lt('disclaimer')) + '</p>');
      bindTabs();
      document.querySelector('#h-add-p').onclick = () => {
        modalForm(lt('addPeriod'),
          field(lt('startDate'), '<input name="start_date" type="date" value="' + today + '" required>') +
          field(lt('cycle'), '<input name="cycle_length" type="number" min="15" max="45" value="28">'),
          async (fd) => {
            const o = Object.fromEntries(fd.entries()); o.cycle_length = Number(o.cycle_length || 28);
            await api('/api/v2/health/periods', { method: 'POST', body: JSON.stringify(o) });
          });
      };
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/health/periods/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }

    async function renderGoals() {
      const d = await load('/api/v2/health/goals');
      const items = d.items || [];
      view.innerHTML = head('<button class="btn btn-primary" id="h-add-g">' + esc(lt('addGoal')) + '</button>' +
        (items.length ? items.map((g) => {
          /* Ring = the server's real pct (milestones done / total). */
          const gpct = g.pct || 0;
          const ms = g.milestones || [];
          const msDone = ms.filter((m) => m.done).length;
          return crdOpen('target', g.title, g.target_date || null, ms.length, 'green') + '<div class="ring-wrap">' + ringHtml(gpct, gpct + '%')
            + '<div><div class="ring-label">' + esc(String(msDone)) + ' / ' + esc(String(ms.length)) + ' ' + esc(lt('msDone')) + '</div></div></div>'
            + (ms.map((m) => '<div class="check-row"><input type="checkbox" ' + (m.done ? 'checked' : '') + ' data-ms="' + m.id + '"><span>' + esc(m.title) + '</span></div>').join(''))
            + '<button class="btn btn-danger btn-sm" data-del="' + g.id + '">' + esc(lt('del')) + '</button>' + crdClose;
        }).join('') : ckEmpty('target', lt('empty'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'h-add-g\').click()">' + esc(lt('addGoal')) + '</button>', 'green')));
      bindTabs();
      document.querySelector('#h-add-g').onclick = () => {
        modalForm(lt('addGoal'),
          field(lt('goalTitle'), '<input name="title" required>') +
          field(lt('targetDate'), '<input name="target_date" type="date">') +
          field(lt('milestones'), '<input name="milestones">'),
          async (fd) => {
            const o = Object.fromEntries(fd.entries());
            o.milestones = o.milestones ? o.milestones.split(',').map((s) => s.trim()).filter(Boolean) : [];
            await api('/api/v2/health/goals', { method: 'POST', body: JSON.stringify(o) });
          });
      };
      view.querySelectorAll('[data-ms]').forEach((c) => c.onchange = async () => {
        await api('/api/v2/health/milestones/' + c.dataset.ms + '/toggle', { method: 'POST', body: JSON.stringify({}) }); render();
      });
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/health/goals/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }


    // ---- v3 sections (generic renderer) ----
    const V3H = [
      { key: 'lab-reports', bn: 'ল্যাব রিপোর্ট', en: 'Lab reports', ep: '/api/v2/health/lab-reports', fields: [
        { n: 'test_name', t: 'text', req: 1 }, { n: 'result_value', t: 'number', req: 1 }, { n: 'unit', t: 'text' },
        { n: 'ref_low', t: 'number' }, { n: 'ref_high', t: 'number' }, { n: 'report_date', t: 'date', req: 1 }, { n: 'note', t: 'text' }],
        specials: [{ k: 'compare', bn: 'আগের রিপোর্টের সাথে তুলনা', en: 'Compare with previous', run: async () => {
          modalForm(lt('labCompare'), field(lt('testName'), '<input name="test" required>'), async (fd) => {
            const d = await api('/api/v2/health/lab-reports/compare?test=' + encodeURIComponent(fd.get('test')));
            const html = '<h2>' + esc(d.test || '') + '</h2><p>' + esc(lt('change')) + ': ' + esc(String(d.change == null ? '—' : d.change)) + ' · ' + esc(d.flag || '') + '</p><p class="muted">' + esc(d.note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>';
            setTimeout(() => { openModal(html); document.querySelector('#v3-cancel').onclick = closeModal; }, 50);
          });
        } }] },
      { key: 'food-diary', bn: 'খাবারের ডায়েরি', en: 'Food diary', ep: '/api/v2/health/food-diary', fields: [
        { n: 'meal', t: 'select', opts: ['breakfast', 'lunch', 'dinner', 'snack'], req: 1 }, { n: 'dish', t: 'text', req: 1 },
        { n: 'log_date', t: 'date', req: 1 }, { n: 'note', t: 'text' }],
        specials: [{ k: 'weekly', bn: 'সপ্তাহের সারাংশ', en: 'Weekly summary', run: async () => {
          const d = await api('/api/v2/health/food-diary/weekly');
          openModal('<h2>' + esc(lt('weekly')) + '</h2>' + (d.by_meal || []).map((x) => '<p>' + esc(x.meal) + ': ' + esc(String(x.count)) + '</p>').join('') + '<p class="muted">' + esc(d.note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
          document.querySelector('#v3-cancel').onclick = closeModal;
        } }] },
      { key: 'vaccinations', bn: 'টিকা', en: 'Vaccinations', ep: '/api/v2/health/vaccinations', fields: [
        { n: 'person', t: 'text', req: 1 }, { n: 'vaccine', t: 'text', req: 1 }, { n: 'due_date', t: 'date' }, { n: 'given_date', t: 'date' }, { n: 'note', t: 'text' }] },
      { key: 'mood', bn: 'মনের অবস্থা', en: 'Mood', ep: '/api/v2/health/mood', fields: [
        { n: 'mood', t: 'select', opts: ['good', 'ok', 'bad'], req: 1 }, { n: 'log_date', t: 'date', req: 1 },
        { n: 'activity', t: 'text' }, { n: 'note', t: 'text' }],
        specials: [{ k: 'weekly', bn: 'সপ্তাহের মন ও শ্বাসের ব্যায়াম', en: 'Weekly mood + breathing', run: async () => {
          const d = await api('/api/v2/health/mood/weekly');
          openModal('<h2>' + esc(lt('weekly')) + '</h2>' + (d.by_mood || []).map((x) => '<p>' + esc(x.mood) + ': ' + esc(String(x.count)) + '</p>').join('') + '<h3>' + esc(lt('breathing')) + '</h3>' + (d.breathing_en || []).map((x) => '<p>• ' + esc(x) + '</p>').join('') + '<p class="muted">' + esc(d.note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
          document.querySelector('#v3-cancel').onclick = closeModal;
        } }] },
      { key: 'meditation', bn: 'ধ্যান', en: 'Meditation', ep: '/api/v2/health/meditation', fields: [
        { n: 'type', t: 'select', opts: ['breathing', 'meditation'] }, { n: 'minutes', t: 'number', req: 1 },
        { n: 'log_date', t: 'date', req: 1 }, { n: 'note', t: 'text' }],
        specials: [{ k: 'streak', bn: 'স্ট্রিক দেখুন', en: 'Show streak', run: async () => {
          const d = await api('/api/v2/health/meditation/streak');
          openModal('<h2>' + esc(lt('streak')) + '</h2><p>' + esc(lt('streakDays')) + ': ' + esc(String(d.streak_days)) + ' · ' + esc(lt('minutes')) + ' (7d): ' + esc(String(d.minutes_7d)) + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
          document.querySelector('#v3-cancel').onclick = closeModal;
        } }] },
      { key: 'sick-plans', bn: 'অসুস্থতার যত্ন', en: 'Sick-day care', ep: '/api/v2/health/sick-plans', fields: [
        { n: 'symptoms', t: 'text', req: 1 }, { n: 'start_date', t: 'date', req: 1 },
        { n: 'status', t: 'select', opts: ['active', 'recovered'] }, { n: 'note', t: 'text' }],
        itemSpecials: [{ k: 'fever', bn: 'জ্বর মাপা যোগ করুন', en: 'Add fever reading', run: async (it) => {
          modalForm(lt('fever'), field(lt('temp'), '<input name="temp" type="number" step="0.1" required>') + field(lt('measuredAt'), '<input name="measured_at" required placeholder="08:00">'), async (fd) => {
            await api('/api/v2/health/sick-plans/' + it.id + '/fever', { method: 'POST', body: JSON.stringify({ temp: Number(fd.get('temp')), measured_at: fd.get('measured_at') }) });
          });
        } }] },
      { key: 'eye', bn: 'চোখের যত্ন', en: 'Eye care', ep: '/api/v2/health/eye', fields: [
        { n: 'checkup_date', t: 'date', req: 1 }, { n: 'glasses_power', t: 'text' }, { n: 'next_checkup', t: 'date' }, { n: 'note', t: 'text' }] },
      { key: 'dental', bn: 'দাঁতের যত্ন', en: 'Dental care', ep: '/api/v2/health/dental', fields: [
        { n: 'visit_date', t: 'date', req: 1 }, { n: 'treatment', t: 'text' }, { n: 'dentist', t: 'text' },
        { n: 'fee', t: 'number' }, { n: 'next_checkup', t: 'date' }, { n: 'note', t: 'text' }] },
      { key: 'screen', bn: 'স্ক্রিন-সময়', en: 'Screen time', ep: '/api/v2/health/screen', fields: [
        { n: 'log_date', t: 'date', req: 1 }, { n: 'minutes', t: 'number', req: 1 }, { n: 'app_name', t: 'text' }, { n: 'note', t: 'text' }],
        specials: [{ k: 'weekly', bn: 'সপ্তাহের রিপোর্ট', en: 'Weekly report', run: async () => {
          const d = await api('/api/v2/health/screen/weekly');
          openModal('<h2>' + esc(lt('weekly')) + '</h2><p>' + esc(lt('total')) + ': ' + esc(String(d.total_minutes)) + ' ' + esc(lt('minutes')) + '</p>' + (d.by_app || []).map((x) => '<p>' + esc(x.app || '—') + ': ' + esc(String(x.minutes)) + '</p>').join('') + '<p class="muted">' + esc(d.note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
          document.querySelector('#v3-cancel').onclick = closeModal;
        } },
        { k: 'plan', bn: 'পরিকল্পনা দেখুন', en: 'Show plan', run: async () => {
          const d = await api('/api/v2/health/screen/plan');
          const bp = d.break_plan_draft || {};
          openModal('<h2>' + esc(lt('showPlan')) + '</h2><p>' + esc(lt('total')) + ': ' + esc(String(d.total_minutes)) + ' ' + esc(lt('minutes')) + '</p><p>' + (LANG === 'bn' ? 'বিরতির খসড়া' : 'Break-plan draft') + ': ' + esc((bp.times || []).join(', ')) + '</p><p class="muted">' + esc(lt('remindersActive')) + ': ' + esc(String(d.reminders_active)) + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
          document.querySelector('#v3-cancel').onclick = closeModal;
        } },
        { k: 'breakplan', bn: 'বিরতির পরিকল্পনা', en: 'Break plan', run: async () => {
          openModal('<h2>' + esc(lt('breakPlan')) + '</h2><div class="field"><label>' + esc(lt('times')) + '</label><input id="v3-times" value="11:00, 18:00"></div><button class="btn btn-primary" id="v3-go">' + esc(lt('save')) + '</button> <button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button><div id="v3-out"></div>');
          document.querySelector('#v3-cancel').onclick = closeModal;
          document.querySelector('#v3-go').onclick = async () => {
            const times = document.querySelector('#v3-times').value.split(',').map((s) => s.trim()).filter(Boolean);
            try { const d = await api('/api/v2/health/screen/break-plan', { method: 'POST', body: JSON.stringify({ times: times }) }); document.querySelector('#v3-out').innerHTML = '<p>' + (LANG === 'bn' ? 'রিমাইন্ডার কাজ তৈরি হয়েছে' : 'Reminder jobs created') + ': ' + esc(String((d.job_ids || []).length)) + '</p>'; } catch (e) { toast(e.message); }
          };
        } }] },
      { key: 'steps', bn: 'হাঁটা (ধাপ)', en: 'Steps (walking)', ep: '', readonly: true, toolsOnly: true, fields: [],
        specials: [
          { k: 'dash', bn: 'ড্যাশবোর্ড', en: 'Dashboard', run: async () => {
            const d = await api('/api/v2/health/steps');
            openModal('<h2>' + esc(lt('stepsDash')) + '</h2><p>' + (LANG === 'bn' ? 'আজ' : 'Today') + ': <b>' + esc(String(d.today_steps)) + '</b> / ' + esc(String(d.goal)) + ' ' + (LANG === 'bn' ? 'ধাপ' : 'steps') + '</p><p>' + (LANG === 'bn' ? 'বাকি' : 'Remaining') + ': ' + esc(String(d.remaining)) + ' · ' + (LANG === 'bn' ? 'ধারাবাহিক দিন' : 'Streak') + ': ' + esc(String(d.streak_days)) + ' · ' + (LANG === 'bn' ? '৭ দিনের গড়' : '7-day avg') + ': ' + esc(String(d.avg_7d)) + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
          } },
          { k: 'goaldraft', bn: 'লক্ষ্যের খসড়া', en: 'Goal draft', run: async () => {
            openModal('<h2>' + esc(lt('goalDraft')) + '</h2><p class="muted">' + esc(lt('goalDraftNote')) + '</p><div class="field"><label>' + esc(lt('goal')) + '</label><input id="v3-goal" type="number" value="10000"></div><button class="btn btn-primary" id="v3-go">' + esc(lt('goalDraft')) + '</button> <button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button><div id="v3-out"></div>');
            document.querySelector('#v3-cancel').onclick = closeModal;
            document.querySelector('#v3-go').onclick = async () => { try { const d = await api('/api/v2/health/steps/goal-draft', { method: 'POST', body: JSON.stringify({ goal: Number(document.querySelector('#v3-goal').value) }) }); document.querySelector('#v3-out').innerHTML = '<p>' + (LANG === 'bn' ? 'আজ বাকি' : 'Remaining today') + ': ' + esc(String(d.remaining_today)) + ' ' + (LANG === 'bn' ? 'ধাপ' : 'steps') + ' · ' + (LANG === 'bn' ? 'খসড়া মাত্র — সংরক্ষণ হয়নি' : 'preview only — not saved') + '</p>'; } catch (e) { toast(e.message); } };
          } },
          { k: 'setgoal', bn: 'লক্ষ্য ঠিক করুন', en: 'Set goal', run: async () => {
            openModal('<h2>' + esc(lt('setGoal')) + '</h2><div class="field"><label>' + esc(lt('goal')) + '</label><input id="v3-goal" type="number" value="10000"></div><button class="btn btn-primary" id="v3-go">' + esc(lt('save')) + '</button> <button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
            document.querySelector('#v3-go').onclick = async () => { try { await api('/api/v2/health/steps/goal', { method: 'POST', body: JSON.stringify({ goal: Number(document.querySelector('#v3-goal').value) }) }); closeModal(); toast(lt('saved')); render(); } catch (e) { toast(e.message); } };
          } },
          { k: 'import', bn: 'আমদানি (ফোনের এক্সপোর্ট)', en: 'Import (phone export)', run: async () => {
            openModal('<h2>' + esc(lt('importSteps')) + '</h2><p class="muted">' + esc(lt('importNote')) + '</p><div class="field"><label>' + esc(lt('importSteps')) + '</label><textarea id="v3-text" rows="4" placeholder="2026-11-30, 12000 steps"></textarea></div><button class="btn btn-primary" id="v3-go">' + esc(lt('importSteps')) + '</button> <button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button><div id="v3-out"></div>');
            document.querySelector('#v3-cancel').onclick = closeModal;
            document.querySelector('#v3-go').onclick = async () => { try { const d = await api('/api/v2/health/steps/import', { method: 'POST', body: JSON.stringify({ text: document.querySelector('#v3-text').value }) }); document.querySelector('#v3-out').innerHTML = '<p>' + (LANG === 'bn' ? 'আমদানি হয়েছে' : 'Imported') + ': ' + esc(String(d.imported)) + ' · ' + (LANG === 'bn' ? 'বাদ' : 'skipped') + ': ' + esc(String((d.skipped_invalid || 0) + (d.skipped_existing || 0))) + '</p>'; } catch (e) { toast(e.message); } };
          } }] },
      { key: 'mothers', bn: 'মা ও শিশুর যত্ন', en: 'Mother care', ep: '/api/v2/health/mothers', fields: [
        { n: 'name', t: 'text', req: 1 }, { n: 'due_date', t: 'date' }, { n: 'checkup_date', t: 'date' },
        { n: 'rest_food', t: 'text' }, { n: 'doctor_advice', t: 'text' }, { n: 'note', t: 'text' }] },
      { key: 'children', bn: 'শিশু', en: 'Children', ep: '/api/v2/health/children', fields: [
        { n: 'name', t: 'text', req: 1 }, { n: 'birth_date', t: 'date', req: 1 }, { n: 'note', t: 'text' }],
        itemSpecials: [
          { k: 'growth', bn: 'ওজন/উচ্চতা যোগ করুন', en: 'Add growth', run: async (it) => {
            modalForm(lt('growth'), field(lt('weight'), '<input name="weight" type="number" step="0.1">') + field(lt('height'), '<input name="height" type="number" step="0.1">') + field(lt('date'), '<input name="measured_date" type="date" required value="' + today + '">'), async (fd) => {
              const o = {}; ['weight', 'height'].forEach((k) => { if (fd.get(k)) o[k] = Number(fd.get(k)); }); o.measured_date = fd.get('measured_date');
              await api('/api/v2/health/children/' + it.id + '/growth', { method: 'POST', body: JSON.stringify(o) });
            });
          } },
          { k: 'checkup', bn: 'চেকআপ যোগ করুন', en: 'Add checkup', run: async (it) => {
            modalForm(lt('checkup'), field(lt('type'), '<input name="type" required>') + field(lt('date'), '<input name="checkup_date" type="date" required value="' + today + '">'), async (fd) => {
              await api('/api/v2/health/children/' + it.id + '/checkups', { method: 'POST', body: JSON.stringify({ type: fd.get('type'), checkup_date: fd.get('checkup_date') }) });
            });
          } }] },
      { key: 'elderly', bn: 'বয়স্কদের যত্ন', en: 'Elderly care', ep: '/api/v2/health/elderly', fields: [
        { n: 'name', t: 'text', req: 1 }, { n: 'relation', t: 'text' }, { n: 'medicines', t: 'text' },
        { n: 'checkup_date', t: 'date' }, { n: 'note', t: 'text' }],
        itemSpecials: [{ k: 'reading', bn: 'প্রেসার/সুগার যোগ করুন', en: 'Add BP/sugar', run: async (it) => {
          modalForm(lt('reading'), field(lt('kind'), '<select name="kind"><option value="bp">BP</option><option value="sugar">Sugar</option></select>') + field(lt('value'), '<input name="value" type="number" step="0.1" required>') + field(lt('value2'), '<input name="value2" type="number" step="0.1">') + field(lt('date'), '<input name="log_date" type="date" required value="' + today + '">'), async (fd) => {
            const o = { kind: fd.get('kind'), value: Number(fd.get('value')), log_date: fd.get('log_date') };
            if (fd.get('value2')) o.value2 = Number(fd.get('value2'));
            await api('/api/v2/health/elderly/' + it.id + '/readings', { method: 'POST', body: JSON.stringify(o) });
          });
        } }] },
      { key: 'meal-plans', bn: 'স্বাস্থ্যকর মেনু', en: 'Healthy meal plan', ep: '/api/v2/health/meal-plans', fields: [
        { n: 'week_start', t: 'date', req: 1 }, { n: 'day', t: 'select', opts: ['sat', 'sun', 'mon', 'tue', 'wed', 'thu', 'fri'], req: 1 },
        { n: 'meal', t: 'select', opts: ['breakfast', 'lunch', 'snack', 'dinner'], req: 1 }, { n: 'dish', t: 'text', req: 1 },
        { n: 'goal', t: 'select', opts: ['weight_loss', 'sugar_control', 'general'] }],
        specials: [{ k: 'grocery', bn: 'বাজারের তালিকায় নিন', en: 'Send to grocery list', run: async () => {
          modalForm(lt('toGrocery'), field(lt('weekStart'), '<input name="week_start" type="date" required value="' + today + '">'), async (fd) => {
            const d = await api('/api/v2/health/meal-plans/to-grocery', { method: 'POST', body: JSON.stringify({ week_start: fd.get('week_start') }) });
            toast(lt('addedCount') + ': ' + d.count);
          });
        } }] },
      { key: 'walks', bn: 'সকালের হাঁটা', en: 'Morning walks', ep: '/api/v2/health/walks', fields: [
        { n: 'walk_date', t: 'date', req: 1 }, { n: 'minutes', t: 'number', req: 1 }, { n: 'route', t: 'text' },
        { n: 'companions', t: 'text' }, { n: 'steps_goal', t: 'number' }, { n: 'note', t: 'text' }],
        specials: [{ k: 'weekly', bn: 'সপ্তাহের হিসাব', en: 'Weekly total', run: async () => {
          const d = await api('/api/v2/health/walks/weekly');
          openModal('<h2>' + esc(lt('weekly')) + '</h2><p>' + esc(lt('minutes')) + ' (7d): ' + esc(String(d.minutes_7d)) + ' · ' + esc(lt('walks')) + ': ' + esc(String(d.walks_7d)) + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
          document.querySelector('#v3-cancel').onclick = closeModal;
        } }] },
      { key: 'emergency-drafts', bn: 'জরুরি খসড়া', en: 'Emergency drafts', ep: '/api/v2/health/emergency-drafts', fields: [
        { n: 'situation', t: 'text', req: 1 }, { n: 'hospital', t: 'text' }, { n: 'note', t: 'text' }],
        specials: [{ k: 'generate', bn: 'খসড়া বার্তা বানান', en: 'Generate draft message', run: async () => {
          modalForm(lt('genDraft'), field(lt('situation'), '<input name="situation" required>') + field(lt('hospital'), '<input name="hospital">'), async (fd) => {
            const d = await api('/api/v2/health/emergency-drafts/generate', { method: 'POST', body: JSON.stringify({ situation: fd.get('situation'), hospital: fd.get('hospital') || '' }) });
            const html = '<h2>' + esc(lt('genDraft')) + '</h2><p>' + esc(d.draft_en || '') + '</p><p>' + esc(d.draft_bn || '') + '</p><p class="muted">' + esc(d.note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>';
            setTimeout(() => { openModal(html); document.querySelector('#v3-cancel').onclick = closeModal; }, 50);
          });
        } }] },
      { key: 'scheduled', bn: 'রিমাইন্ডার', en: 'Reminders', ep: '/api/v2/health/scheduled', readonly: true, fields: [] },
    ];
    let v3sec = 'lab-reports';
    const v3label = (s) => (LANG === 'bn' ? s.bn : s.en);
    function v3input(f) {
      if (f.t === 'select') return '<select name="' + f.n + '">' + (f.opts || []).map((o) => '<option value="' + esc(String(o)) + '">' + esc(String(o)) + '</option>').join('') + '</select>';
      if (f.t === 'date') return '<input name="' + f.n + '" type="date"' + (f.req ? ' required' : '') + '>';
      if (f.t === 'number') return '<input name="' + f.n + '" type="number" min="0" step="any"' + (f.req ? ' required' : '') + '>';
      return '<input name="' + f.n + '"' + (f.req ? ' required' : '') + '>';
    }
    function v3parse(fd, sec) {
      const o = {};
      sec.fields.forEach((f) => {
        const v = (fd.get(f.n) || '').toString().trim();
        if (v === '') return;
        o[f.n] = f.t === 'number' ? Number(v) : v;
      });
      return o;
    }
    async function renderV3() {
      const sec = V3H.find((s) => s.key === v3sec) || V3H[0];
      let items = [];
      try { if (!sec.toolsOnly) items = (await load(sec.ep)).items || []; } catch (e) { items = []; }
      view.innerHTML = head('<p class="muted">' + esc(lt('v3note')) + '</p>'
        + '<div class="field"><label>' + esc(lt('section')) + '</label><select id="v3-sec">' + V3H.map((s) => '<option value="' + s.key + '"' + (s.key === sec.key ? ' selected' : '') + '>' + esc(v3label(s)) + '</option>').join('') + '</select></div>'
        + ((sec.specials || []).map((sp, i) => '<button class="btn btn-outline" data-v3sp="' + i + '">' + esc(v3label(sp)) + '</button> ').join('')))
        + (!sec.readonly ? '<p><button class="btn btn-primary" id="v3-add-btn">' + esc(lt('add')) + ' — ' + esc(v3label(sec)) + '</button></p>' : '')
        + (sec.toolsOnly ? '' : crdOpen('list', v3label(sec), null, items.length, 'green')
        + (items.length ? items.map((it) => ckRow('<div class="crd-row-t"><strong>' + esc(it.test_name || it.dish || it.name || it.person || it.vaccine || it.symptoms || it.situation || it.route || ('#' + it.id)) + '</strong></div>'
          + sec.fields.filter((f) => !['test_name', 'dish', 'name', 'person', 'vaccine', 'symptoms', 'situation', 'route'].includes(f.n)).map((f) => { const v = it[f.n]; if (v === null || v === undefined || v === '') return ''; return '<div class="crd-row-s">' + esc(f.n) + ': ' + esc(Array.isArray(v) ? v.join(', ') : String(v)) + '</div>'; }).join(''),
          ((sec.itemSpecials || []).map((sp, i) => '<button class="btn btn-sm btn-outline" data-v3is="' + it.id + ':' + i + '">' + esc(v3label(sp)) + '</button> ').join(''))
          + (!sec.readonly ? '<button class="btn btn-sm btn-danger" data-v3del="' + it.id + '">' + esc(lt('del')) + '</button>' : ''), 'activity', 'green')).join('') : ckEmpty('activity', lt('empty'), '', 'green')) + crdClose);
      bindTabs();
      document.querySelector('#v3-sec').addEventListener('change', (e) => { v3sec = e.target.value; renderV3(); });
      const addBtn = document.querySelector('#v3-add-btn');
      if (addBtn) addBtn.onclick = () => modalForm(v3label(sec), sec.fields.map((f) => field(f.n + (f.req ? ' *' : ''), v3input(f))).join(''), async (fd) => {
        await api(sec.ep, { method: 'POST', body: JSON.stringify(v3parse(fd, sec)) });
      });
      view.querySelectorAll('[data-v3del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        try { await api(sec.ep + '/' + b.dataset.v3del, { method: 'DELETE' }); render(); } catch (e) { toast(e.message); }
      });
      view.querySelectorAll('[data-v3sp]').forEach((b) => b.onclick = async () => {
        try { await (sec.specials[Number(b.dataset.v3sp)].run)(); } catch (e) { toast(e.message); }
      });
      view.querySelectorAll('[data-v3is]').forEach((b) => b.onclick = async () => {
        const p = b.dataset.v3is.split(':');
        const it = items.find((x) => String(x.id) === p[0]);
        if (!it) return;
        try { await (sec.itemSpecials[Number(p[1])].run)(it); } catch (e) { toast(e.message); }
      });
    }

    async function render() {
      view.innerHTML = '<p class="empty">' + esc(lt('title')) + '…</p>';
      try {
        if (tab === 'summary') await renderSummary();
        else if (tab === 'logs') await renderLogs();
        else if (tab === 'medicines') await renderMedicines();
        else if (tab === 'workouts') await renderWorkouts();
        else if (tab === 'period') await renderPeriod();
        else if (tab === 'more') await renderV3();
        else await renderGoals();
      } catch (e) { view.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    }
    await render();
  }
};
