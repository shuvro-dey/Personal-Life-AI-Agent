'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["mind"] = {
  group_bn: "মানসিক স্বাস্থ্য", group_en: "Mental Health",
  title_bn: "মন ও মাইন্ডফুলনেস", title_en: "Mind & Mindfulness", icon: "☀",
  render: async function (parts) {
    const L = {
      bn: { title: "মন ও মাইন্ডফুলনেস", sub: "মুড, কৃতজ্ঞতা, জার্নাল, শ্বাস ও ধ্যান — সবকিছু ব্যক্তিগত, শুধু আপনার। কোনো রোগ নির্ণয় বা চিকিৎসা নয়।",
        summary: "সারাংশ", mood: "মুড", gratitude: "কৃতজ্ঞতা", journal: "জার্নাল", timers: "টাইমার", goals: "লক্ষ্য", routines: "রুটিন", more: "আরও",
        add: "যোগ করুন", save: "সেভ করুন", cancel: "বাতিল", del: "মুছুন", empty: "এখনো কিছু নেই।", confirmDel: "মুছে ফেলতে চান?",
        moodToday: "আজকের মুড কেমন?", moodNote: "নোট (ঐচ্ছিক)", moodAvg: "গত ৭ দিনের মুডের গড়",
        gratToday: "আজকের কৃতজ্ঞতা (সর্বোচ্চ ৩টি)", gratPh: "কোন বিষয়ে কৃতজ্ঞ?",
        journalTitle: "শিরোনাম", journalBody: "আজকের কথা লিখুন…", edit: "এডিট",
        breathing: "শ্বাসের ব্যায়াম (৪-৭-৮)", meditation: "ধ্যান", focus: "ফোকাস সেশন",
        breatheIn: "শ্বাস নিন…", hold: "ধরে রাখুন…", breatheOut: "ছাড়ুন…", start: "শুরু করুন", stop: "থামান",
        chooseMin: "কত মিনিট?", logSession: "সেশন শেষ — লগ করা হয়েছে",
        goalTitle: "লক্ষ্য", targetDate: "লক্ষ্যের তারিখ", milestones: "মাইলফলক (কমা দিয়ে)", addGoal: "লক্ষ্য যোগ করুন",
        morning: "সকালের রুটিন", evening: "সন্ধ্যার রুটিন", routineItem: "রুটিনের কাজ", addRoutine: "রুটিন যোগ করুন",
        practice7: "গত ৭ দিনের অভ্যাস (মিনিট)", journal7: "জার্নাল (৭ দিন)", reflection: "প্রতিফলন",
        week: "সপ্তাহ", month: "মাস", crisis: "খুব খারাপ লাগছে? এখনই সাহায্য নিন — জাতীয় জরুরি নম্বর ৯৯৯, শিশু হেল্পলাইন ১০৯৮। কাছের বিশ্বস্ত কাউকে জানান।",
        private: "ব্যক্তিগত — অন্য কেউ দেখতে পায় না।" },
      en: { title: "Mind & Mindfulness", sub: "Mood, gratitude, journal, breathing and meditation — all private, yours only. Not a diagnosis or treatment.",
        summary: "Summary", mood: "Mood", gratitude: "Gratitude", journal: "Journal", timers: "Timers", goals: "Goals", routines: "Routines", more: "More",
        add: "Add", save: "Save", cancel: "Cancel", del: "Delete", empty: "Nothing here yet.", confirmDel: "Delete this?",
        moodToday: "How is your mood today?", moodNote: "Note (optional)", moodAvg: "7-day mood average",
        gratToday: "Today's gratitude (up to 3)", gratPh: "What are you grateful for?",
        journalTitle: "Title", journalBody: "Write about today…", edit: "Edit",
        breathing: "Breathing (4-7-8)", meditation: "Meditation", focus: "Focus session",
        breatheIn: "Breathe in…", hold: "Hold…", breatheOut: "Breathe out…", start: "Start", stop: "Stop",
        chooseMin: "How many minutes?", logSession: "Session finished — logged",
        goalTitle: "Goal", targetDate: "Target date", milestones: "Milestones (comma separated)", addGoal: "Add goal",
        morning: "Morning routine", evening: "Evening routine", routineItem: "Routine item", addRoutine: "Add routine",
        practice7: "Practice in last 7 days (min)", journal7: "Journal (7 days)", reflection: "Reflection",
        week: "Week", month: "Month", crisis: "Feeling very low? Get help now — national emergency 999, child helpline 1098. Tell someone you trust nearby.",
        private: "Private — nobody else can see this." }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    /* ---- Card-system helpers (Batch E2; Summary tab already rebuilt
       in the god-level gap pass — these serve the tabs below only) ---- */
    const K = window.__CARDKIT__ || null;
    const ckTile = (ic, tint, letter) => K ? K.tile(ic, tint, letter) : '<span class="crd-tile tint-' + (tint || 'slate') + '">' + esc(letter || '?') + '</span>';
    const ckChip = (tx, kind) => K ? K.chip(tx, kind) : '<span class="chip chip-' + (kind || 'neutral') + '">' + esc(tx) + '</span>';
    const ckEmpty = (ic, text, cta, tint) => K ? K.empty(ic, text, cta, tint) : '<div class="crd-empty"><p>' + esc(text) + '</p>' + (cta || '') + '</div>';
    const ckHead = (ic, title, sub, count, tint) => K ? K.cardHead(ic, title, sub, count, tint) : '<div class="crd-head"><div class="crd-head-text"><h3 class="crd-title">' + esc(title) + '</h3>' + (sub ? '<div class="crd-sub">' + esc(sub) + '</div>' : '') + '</div>' + (count !== undefined && count !== null && count !== '' ? '<div class="crd-head-side"><span class="badge">' + esc(count) + '</span></div>' : '') + '</div>';
    const ckStat = (n, label, fmt, pre, suf) => K ? K.stat(n, label, fmt, pre, suf) : '<div class="crd-stat"><b>' + esc(String(n)) + '</b><span>' + esc(label) + '</span></div>';
    const ckBar = (pct, kind) => K ? K.bar(pct, kind) : '<div class="crd-bar"><i style="width:' + Math.max(0, Math.min(100, Number(pct) || 0)) + '%" class="' + (kind || '') + '"></i></div>';
    const ckRow = (inner, btns, ic, tint) => '<div class="crd-row">' + (ic ? ckTile(ic, tint || 'slate') : '') + '<div class="crd-row-main">' + inner + '</div>' + (btns ? '<div class="crd-row-side">' + btns + '</div>' : '') + '</div>';
    const crdOpen = (ic, title, sub, count, tint) => '<div class="crd">' + ckHead(ic, title, sub, count, tint) + '<div class="crd-body">';
    const crdClose = '</div></div>';
    const ckEmojiTile = (emoji, tint) => '<span class="crd-tile tint-' + (tint || 'slate') + '" style="font-size:19px">' + esc(emoji || '?') + '</span>';
    const view = document.querySelector('#view');
    const MOODS = ['😞', '🙁', '😐', '🙂', '😄'];
    let tab = 'summary';
    let timerId = null;
    const today = new Date().toISOString().slice(0, 10);

    function tabsHtml() {
      return '<div class="tabs">' + ['summary', 'mood', 'gratitude', 'journal', 'timers', 'goals', 'routines', 'more'].map((t) =>
        '<button class="tab' + (tab === t ? ' active' : '') + '" data-tab="' + t + '">' + esc(lt(t)) + '</button>').join('') + '</div>';
    }
    function head(extra) {
      return '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>' + tabsHtml() + (extra || '');
    }
    function bindTabs() {
      view.querySelectorAll('[data-tab]').forEach((b) => b.onclick = () => { if (timerId) { clearInterval(timerId); timerId = null; } tab = b.dataset.tab; render(); });
    }
    function field(label, inner, hint) {
      return '<div class="field"><label>' + esc(label) + '</label>' + inner + (hint ? '<div class="hint">' + esc(hint) + '</div>' : '') + '</div>';
    }
    function modalForm(title, fieldsHtml, onSave) {
      openModal('<h2>' + esc(title) + '</h2><div class="modal-error"></div><form id="mf">' + fieldsHtml +
        '<div style="display:flex;gap:8px"><button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button>' +
        '<button class="btn" type="button" id="m-cancel">' + esc(lt('cancel')) + '</button></div></form>');
      document.querySelector('#m-cancel').onclick = closeModal;
      document.querySelector('#mf').onsubmit = async (e) => {
        e.preventDefault();
        try { await onSave(new FormData(e.target)); closeModal(); toast(lt('save')); render(); }
        catch (err2) { const b = document.querySelector('.modal-error'); if (b) b.innerHTML = '<div class="error-box">' + esc(err2.message) + '</div>'; }
      };
    }

    async function renderSummary() {
      const [s, ref] = await Promise.all([api('/api/v2/mind/summary'), api('/api/v2/mind/reflection?period=week')]);
      view.innerHTML = head(
        '<div class="error-box" style="background:var(--ok-soft);color:var(--ok);border-color:var(--ok)">' + esc(lt('crisis')) + '</div>' +
        '<div class="stat-grid">' +
        '<div class="card"><strong>' + esc(s.mood_today ? MOODS[s.mood_today.mood - 1] + ' ' + s.mood_today.mood + '/5' : '—') + '</strong><br><small>' + esc(lt('moodToday')) + '</small></div>' +
        '<div class="card"><strong>' + esc(String(s.mood_avg_7d == null ? '—' : s.mood_avg_7d)) + '</strong><br><small>' + esc(lt('moodAvg')) + '</small></div>' +
        '<div class="card"><strong>' + esc(String(s.gratitude_today || 0)) + '/3</strong><br><small>' + esc(lt('gratitude')) + '</small></div>' +
        '<div class="card"><strong>' + esc(String(s.practice_minutes_7d || 0)) + '</strong><br><small>' + esc(lt('practice7')) + '</small></div></div>' +
        '<div class="card"><h3>' + esc(lt('reflection')) + ' — ' + esc(lt('week')) + '</h3>' +
        '<p>' + esc(lt('mood')) + ': ' + esc(String(ref.mood_avg == null ? '—' : ref.mood_avg)) + ' (' + esc(String(ref.mood_count || 0)) + ' days) · ' +
        esc(lt('gratitude')) + ': ' + esc(String(ref.gratitude_count || 0)) + ' · ' + esc(lt('journal')) + ': ' + esc(String(ref.journal_count || 0)) + '</p>' +
        '<p class="muted">' + esc(lt('private')) + '</p></div>');
      bindTabs();
    }

    async function renderMood() {
      const d = await api('/api/v2/mind/moods?limit=30');
      const items = d.items || [];
      view.innerHTML = head(
        crdOpen('heart', lt('moodToday'), null, null, 'rose') + '<div style="font-size:2rem;display:flex;gap:8px">' +
        MOODS.map((m, i) => '<button class="btn" data-mood="' + (i + 1) + '" style="font-size:2rem;padding:4px 10px">' + m + '</button>').join('') + '</div>' +
        '<div class="field" style="margin-top:12px"><label>' + esc(lt('moodNote')) + '</label><input id="m-note"></div>' + crdClose +
        crdOpen('heart', lt('mood'), null, items.length, 'rose') + (items.length ? items.map((x) => '<div class="crd-row">' + ckEmojiTile(MOODS[x.mood - 1], 'rose') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(String(x.mood)) + '/5</div><div class="crd-row-s">' + esc(x.log_date) + (x.note ? ' · ' + esc(x.note) : '') + '</div></div><div class="crd-row-side"><button class="btn btn-danger btn-sm" data-del="' + x.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : ckEmpty('heart', lt('empty'), '<button type="button" class="btn btn-primary btn-sm" onclick="document.querySelector(\'#m-note\').focus()"> ' + esc(lt('moodToday')) + '</button>', 'rose')) + crdClose);
      bindTabs();
      view.querySelectorAll('[data-mood]').forEach((b) => b.onclick = async () => {
        await api('/api/v2/mind/moods', { method: 'POST', body: JSON.stringify({ mood: Number(b.dataset.mood), note: document.querySelector('#m-note').value || '', log_date: today }) });
        toast(lt('save')); render();
      });
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/mind/moods/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }

    async function renderGratitude() {
      const d = await api('/api/v2/mind/gratitude?date=' + today);
      const items = d.items || [];
      view.innerHTML = head(crdOpen('star', lt('gratToday'), null, items.length + '/3', 'amber') +
        (items.length ? items.map((x) => '<div class="crd-row">' + ckTile('star', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.text) + '</div></div><div class="crd-row-side"><button class="btn btn-danger btn-sm" data-del="' + x.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : ckEmpty('star', lt('empty'), '', 'amber')) +
        (items.length < 3 ? '<div class="field" style="margin-top:12px"><input id="m-grat" placeholder="' + esc(lt('gratPh')) + '"></div><button class="btn btn-primary" id="m-grat-add">' + esc(lt('add')) + '</button>' : '') + crdClose);
      bindTabs();
      const addBtn = document.querySelector('#m-grat-add');
      if (addBtn) addBtn.onclick = async () => {
        const v = document.querySelector('#m-grat').value.trim();
        if (!v) return;
        await api('/api/v2/mind/gratitude', { method: 'POST', body: JSON.stringify({ text: v, log_date: today }) });
        render();
      };
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/mind/gratitude/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }

    async function renderJournal() {
      const d = await api('/api/v2/mind/journal?limit=30');
      const items = d.items || [];
      /* NOTE (pre-existing bug fixed here): the old code ended with
         `... + items.map(...).join('') || '<p class="empty">'` — the ||
         never fired because head() is always truthy, so an empty
         journal showed no empty state at all. */
      const entries = items.length
        ? items.map((x) => '<div class="crd">' + ckHead('edit', x.title || x.log_date, x.title ? x.log_date : null, null, 'slate') + '<div class="crd-body"><p style="margin:0">' + esc(x.body.slice(0, 300)) + (x.body.length > 300 ? '…' : '') + '</p></div><div class="crd-foot"><button class="btn btn-sm btn-outline" data-edit="' + x.id + '">' + esc(lt('edit')) + '</button><button class="btn btn-danger btn-sm" data-del="' + x.id + '">' + esc(lt('del')) + '</button></div></div>').join('')
        : ckEmpty('edit', lt('empty'), '<button type="button" class="btn btn-primary btn-sm" onclick="document.getElementById(\'m-add-j\').click()">' + esc(lt('add')) + '</button>', 'slate');
      view.innerHTML = head('<button class="btn btn-primary" id="m-add-j">' + esc(lt('add')) + '</button><p class="muted">' + esc(lt('private')) + '</p>' + entries);
      bindTabs();
      document.querySelector('#m-add-j').onclick = () => {
        modalForm(lt('add'),
          field(lt('journalTitle'), '<input name="title">') +
          field(lt('journalBody'), '<textarea name="body" required></textarea>'),
          async (fd) => { await api('/api/v2/mind/journal', { method: 'POST', body: JSON.stringify(Object.fromEntries(fd.entries())) }); });
      };
      view.querySelectorAll('[data-edit]').forEach((b) => b.onclick = async () => {
        const r = await api('/api/v2/mind/journal/' + b.dataset.edit);
        const it = r.item;
        modalForm(lt('edit'),
          field(lt('journalTitle'), '<input name="title" value="' + esc(it.title || '') + '">') +
          field(lt('journalBody'), '<textarea name="body" required>' + esc(it.body) + '</textarea>'),
          async (fd) => { await api('/api/v2/mind/journal/' + it.id, { method: 'PUT', body: JSON.stringify(Object.fromEntries(fd.entries())) }); });
      });
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/mind/journal/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }

    function renderTimers() {
      view.innerHTML = head(
        crdOpen('activity', lt('breathing'), '4s in · 7s hold · 8s out', null, 'teal') +
        '<div id="m-breath-circle" style="width:120px;height:120px;border-radius:50%;background:var(--accent-soft);border:3px solid var(--accent);margin:12px auto;display:grid;place-items:center;font-weight:700">○</div>' +
        '<p style="text-align:center" id="m-breath-phase">—</p>' +
        '<div style="text-align:center"><button class="btn btn-primary" id="m-breath-start">' + esc(lt('start')) + '</button> <button class="btn btn-outline" id="m-breath-stop">' + esc(lt('stop')) + '</button></div>' + crdClose +
        crdOpen('clock', lt('meditation') + ' / ' + lt('focus'), null, null, 'blue') +
        field(lt('chooseMin'), '<select id="m-mins"><option value="2">2</option><option value="5" selected>5</option><option value="10">10</option><option value="25">25</option><option value="45">45</option><option value="90">90</option></select>') +
        '<div class="field"><label>' + esc(lt('timers')) + '</label><select id="m-kind"><option value="meditation">' + esc(lt('meditation')) + '</option><option value="breathing">' + esc(lt('breathing')) + '</option><option value="focus">' + esc(lt('focus')) + '</option></select></div>' +
        '<p style="font-size:1.6rem;text-align:center" id="m-count">—</p>' +
        '<div style="text-align:center"><button class="btn btn-primary" id="m-timer-start">' + esc(lt('start')) + '</button> <button class="btn btn-outline" id="m-timer-stop">' + esc(lt('stop')) + '</button></div>' + crdClose);
      bindTabs();
      // 4-7-8 breathing: phases with a growing/shrinking circle.
      const circle = document.querySelector('#m-breath-circle');
      const phaseEl = document.querySelector('#m-breath-phase');
      let breathTimer = null, cycles = 0;
      function stopBreath(log) {
        if (breathTimer) { clearInterval(breathTimer); breathTimer = null; }
        if (log && cycles > 0) api('/api/v2/mind/sessions', { method: 'POST', body: JSON.stringify({ kind: 'breathing', minutes: Math.max(1, Math.round(cycles * 19 / 60)), session_date: today }) }).then(() => toast(lt('logSession')));
        cycles = 0;
      }
      document.querySelector('#m-breath-start').onclick = () => {
        stopBreath(false);
        const phases = [[lt('breatheIn'), 4, 1.4], [lt('hold'), 7, 1.4], [lt('breatheOut'), 8, 0.7]];
        let pi = 0, left = phases[0][1];
        phaseEl.textContent = phases[0][0];
        breathTimer = setInterval(() => {
          left -= 1;
          if (left <= 0) {
            pi += 1;
            if (pi >= phases.length) { pi = 0; cycles += 1; if (cycles >= 4) { stopBreath(true); phaseEl.textContent = '✓'; return; } }
            left = phases[pi][1];
            phaseEl.textContent = phases[pi][0] + ' (' + cycles + '/4)';
          }
          circle.style.transform = 'scale(' + phases[pi][2] + ')';
          circle.style.transition = 'transform ' + Math.max(1, left) + 's ease';
        }, 1000);
      };
      document.querySelector('#m-breath-stop').onclick = () => { stopBreath(false); phaseEl.textContent = '—'; circle.style.transform = 'scale(1)'; };
      // countdown timer for meditation / focus
      let cdTimer = null;
      document.querySelector('#m-timer-start').onclick = () => {
        if (cdTimer) clearInterval(cdTimer);
        let secs = Number(document.querySelector('#m-mins').value) * 60;
        const kind = document.querySelector('#m-kind').value;
        const mins = Number(document.querySelector('#m-mins').value);
        const el = document.querySelector('#m-count');
        const tick = () => {
          const m = Math.floor(secs / 60), s = secs % 60;
          el.textContent = m + ':' + String(s).padStart(2, '0');
          if (secs <= 0) {
            clearInterval(cdTimer); cdTimer = null;
            api('/api/v2/mind/sessions', { method: 'POST', body: JSON.stringify({ kind, minutes: mins, session_date: today }) }).then(() => toast(lt('logSession')));
            return;
          }
          secs -= 1;
        };
        tick();
        cdTimer = setInterval(tick, 1000);
        timerId = cdTimer;
      };
      document.querySelector('#m-timer-stop').onclick = () => { if (cdTimer) { clearInterval(cdTimer); cdTimer = null; } document.querySelector('#m-count').textContent = '—'; };
    }

    async function renderGoals() {
      const d = await api('/api/v2/mind/goals');
      const items = d.items || [];
      view.innerHTML = head('<button class="btn btn-primary" id="m-add-g">' + esc(lt('addGoal')) + '</button>' +
        (items.length ? items.map((g) => '<div class="crd">' + ckHead('target', g.title, g.target_date || null, String(g.pct) + '%', 'green') + '<div class="crd-body">' +
          ckBar(g.pct, g.pct >= 100 ? 'ok' : '') +
          ((g.milestones || []).map((m) => '<div class="check-row"><input type="checkbox" ' + (m.done ? 'checked' : '') + ' data-ms="' + m.id + '"><span>' + esc(m.title) + '</span></div>').join('')) +
          '</div><div class="crd-foot"><button class="btn btn-danger btn-sm" data-del="' + g.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : ckEmpty('target', lt('empty'), '<button type="button" class="btn btn-primary btn-sm" onclick="document.getElementById(\'m-add-g\').click()">' + esc(lt('addGoal')) + '</button>', 'green')));
      bindTabs();
      document.querySelector('#m-add-g').onclick = () => {
        modalForm(lt('addGoal'),
          field(lt('goalTitle'), '<input name="title" required>') +
          field(lt('targetDate'), '<input name="target_date" type="date">') +
          field(lt('milestones'), '<input name="milestones">'),
          async (fd) => {
            const o = Object.fromEntries(fd.entries());
            o.milestones = o.milestones ? o.milestones.split(',').map((s) => s.trim()).filter(Boolean) : [];
            await api('/api/v2/mind/goals', { method: 'POST', body: JSON.stringify(o) });
          });
      };
      view.querySelectorAll('[data-ms]').forEach((c) => c.onchange = async () => {
        await api('/api/v2/mind/milestones/' + c.dataset.ms + '/toggle', { method: 'POST', body: JSON.stringify({}) }); render();
      });
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/mind/goals/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }

    async function renderRoutines() {
      const d = await api('/api/v2/mind/routines');
      const items = d.items || [];
      const sec = (kind, tint) => {
        const mine = items.filter((x) => x.kind === kind);
        const done = mine.filter((x) => x.done_today).length;
        return crdOpen('checkCircle', lt(kind), null, done + '/' + mine.length, tint) +
        ((mine.map((x) => '<div class="check-row"><input type="checkbox" ' + (x.done_today ? 'checked' : '') + ' data-rt="' + x.id + '"><span>' + esc(x.item) + '</span><button class="btn btn-danger btn-sm" data-del="' + x.id + '" style="margin-left:auto">' + esc(lt('del')) + '</button></div>').join('')) || ckEmpty('checkCircle', lt('empty'), '<button type="button" class="btn btn-primary btn-sm" onclick="document.getElementById(\'m-add-r\').click()">' + esc(lt('addRoutine')) + '</button>', tint)) + crdClose;
      };
      view.innerHTML = head('<button class="btn btn-primary" id="m-add-r">' + esc(lt('addRoutine')) + '</button>' + sec('morning', 'amber') + sec('evening', 'slate'));
      bindTabs();
      document.querySelector('#m-add-r').onclick = () => {
        modalForm(lt('addRoutine'),
          field(lt('routines'), '<select name="kind"><option value="morning">' + esc(lt('morning')) + '</option><option value="evening">' + esc(lt('evening')) + '</option></select>') +
          field(lt('routineItem'), '<input name="item" required>'),
          async (fd) => { await api('/api/v2/mind/routines', { method: 'POST', body: JSON.stringify(Object.fromEntries(fd.entries())) }); });
      };
      view.querySelectorAll('[data-rt]').forEach((c) => c.onchange = async () => {
        await api('/api/v2/mind/routines/' + c.dataset.rt + '/toggle', { method: 'POST', body: JSON.stringify({}) }); render();
      });
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/mind/routines/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }

    async function renderMore() {
      const L3 = {
        bn: { habits: "ভালো অভ্যাস (সর্বোচ্চ ৩টি)", habitName: "অভ্যাসের নাম", stress: "চাপ ও উদ্বেগ (নিজের লগ থেকে — নির্ণয় নয়)", level: "মাত্রা ১–৫", cause: "কারণ", sleep: "ঘুমের প্রশিক্ষণ", bedtime: "ঘুমের সময় HH:MM", quality: "ঘুমের মান ১–৫", detox: "ডিজিটাল ডিটক্স", duration: "সময়কাল", screen: "স্ক্রিন টাইম (নিজে লেখা)", app: "অ্যাপ", minutes: "মিনিট", limits: "স্ক্রিন লিমিট (আপনার ব্যবহার থেকে প্রস্তাবিত)", applyLimits: "লিমিট প্রয়োগ করুন", breakRemind: "বিরতির রিমাইন্ডার", brkTime: "বিরতির সময় HH:MM", therapy: "থেরাপি সেশনের প্রস্তুতি ও নোট", sessionDate: "সেশনের তারিখ", safetyPlan: "সংকটে নিরাপত্তা পরিকল্পনা (৯৯৯ / ১০৯৮)", trusted: "বিশ্বস্ত ব্যক্তি", compassion: "নিজের প্রতি দয়া", harsh: "নিজের প্রতি কঠোর কথা লিখুন", confidence: "আত্মবিশ্বাস", challenge: "সাহসের চ্যালেঞ্জ", win: "ছোট সফলতা", learning: "শেখার লক্ষ্য", topic: "বিষয়", books: "পড়ার পরিকল্পনা", bookTitle: "বইয়ের নাম", pages: "পাতা", skills: "দক্ষতা অনুশীলন", skill: "দক্ষতা", reflections: "প্রতিফলন (দৈনিক/সাপ্তাহিক/মাসিক)", burnout: "বার্নআউট যাচাই", relationships: "সম্পর্কের সুস্থতা", person: "কার সঙ্গে", anger: "রাগ ও আবেগ নিয়ন্ত্রণ", trigger: "রাগের কারণ", intensity: "তীব্রতা ১–১০", morning: "সকালের মাইন্ডফুল রুটিন", evening: "সন্ধ্যার প্রশান্তি", save: "সংরক্ষণ করুন", del: "মুছুন", empty: "এখনো কিছু নেই।", saved: "সংরক্ষণ হয়েছে", gen: "বানান", check: "যাচাই করুন", done: "সম্পন্ন",
          note: "⚠️ এখানকার সবকিছু সাধারণ সুস্থতার তথ্য — চিকিৎসা পরামর্শ বা রোগ নির্ণয় নয়। চাপ/ঘুমের তথ্য আপনি নিজে লেখেন; ফোনের সেন্সর থেকে কিছু আসে না। খুব খারাপ লাগলে এখনই ৯৯৯-এ কল করুন।" },
        en: { habits: "Good habits (max 3)", habitName: "Habit name", stress: "Stress & anxiety (from your logs — not a diagnosis)", level: "Level 1–5", cause: "Cause", sleep: "Sleep coaching", bedtime: "Bedtime HH:MM", quality: "Sleep quality 1–5", detox: "Digital detox", duration: "Duration", screen: "Screen time (logged by you)", app: "App", minutes: "Minutes", limits: "Screen limits (suggested from your usage)", applyLimits: "Apply limits", breakRemind: "Break reminder", brkTime: "Break time HH:MM", therapy: "Therapy session prep & notes", sessionDate: "Session date", safetyPlan: "Crisis safety plan (999 / 1098)", trusted: "Trusted person", compassion: "Self-compassion", harsh: "Write the harsh self-talk", confidence: "Confidence", challenge: "Courage challenge", win: "Small win", learning: "Learning goals", topic: "Topic", books: "Reading plans", bookTitle: "Book title", pages: "Pages", skills: "Skill practice", skill: "Skill", reflections: "Reflections (daily/weekly/monthly)", burnout: "Burnout check", relationships: "Relationship wellbeing", person: "Person", anger: "Anger & emotion regulation", trigger: "Anger trigger", intensity: "Intensity 1–10", morning: "Mindful morning routine", evening: "Evening wind-down", save: "Save", del: "Delete", empty: "Nothing here yet.", saved: "Saved", gen: "Generate", check: "Check", done: "Done",
          note: "⚠️ Everything here is general wellbeing information — not medical advice or a diagnosis. Stress/sleep data is entered by you; nothing comes from phone sensors. Feeling very low? Call 999 now." }
      };
      const t3 = (k) => (L3[LANG] || L3.en)[k] || k;
      const sec = (ic, tint, title, inner) => crdOpen(ic, title, null, null, tint) + inner + crdClose;
      const fld = (label, inner) => '<div class="field"><label>' + esc(label) + '</label>' + inner + '</div>';
      const inp = (id, ph) => '<input id="' + id + '" placeholder="' + esc(ph || '') + '">';
      const btn = (id, label) => '<button class="btn btn-primary btn-sm" id="' + id + '">' + esc(label) + '</button>';
      let html = head('<div class="crd"><div class="crd-body"><p style="margin:0">' + esc(t3('note')) + '</p></div></div>');
      html += sec('flame', 'amber', t3('habits'), fld(t3('habitName'), inp('m3-hb-name')) + btn('m3-hb-add', t3('save')) + '<div id="m3-hb-list" style="margin-top:12px"></div>');
      html += sec('activity', 'rose', t3('stress'), '<div class="field-row">' + fld(t3('level'), inp('m3-st-level', '3')) + fld(t3('cause'), inp('m3-st-cause', 'work')) + '</div>' + btn('m3-st-add', t3('save')) + ' ' + btn('m3-st-sum', t3('check')) + '<div id="m3-st-out" style="margin-top:12px"></div><div id="m3-st-list"></div>');
      html += sec('moon', 'slate', t3('sleep'), '<div class="field-row">' + fld(t3('bedtime'), inp('m3-sl-bed', '22:30')) + fld(t3('quality'), inp('m3-sl-q', '3')) + '</div>' + btn('m3-sl-add', t3('save')) + ' ' + btn('m3-sl-rep', t3('check')) + '<div id="m3-sl-out" style="margin-top:12px"></div>');
      html += sec('zap', 'teal', t3('detox'), '<div class="field-row">' + fld(t3('duration'), '<select id="m3-dx-dur"><option value="1 hour">1 hour</option><option value="half day">Half day</option><option value="1 day">1 day</option><option value="weekend">Weekend</option></select>') + fld('Start date', inp('m3-dx-date', new Date().toISOString().slice(0, 10))) + '</div>' + btn('m3-dx-add', t3('save')) + '<div id="m3-dx-list" style="margin-top:12px"></div>');
      html += sec('eye', 'blue', t3('screen'), '<div class="field-row">' + fld(t3('app'), inp('m3-sc-app', 'Facebook')) + fld(t3('minutes'), inp('m3-sc-min', '45')) + '</div>' + btn('m3-sc-add', t3('save')) + ' ' + btn('m3-sc-rep', t3('check')) + '<div id="m3-sc-out" style="margin-top:12px"></div>');
      html += sec('sliders', 'slate', t3('limits'), btn('m3-lim-show', t3('check')) + '<div id="m3-lim-out" style="margin-top:12px"></div><div class="field-row">' + fld(t3('app'), inp('m3-lim-app', 'YouTube')) + fld(t3('minutes'), inp('m3-lim-min', '40')) + '</div>' + btn('m3-lim-apply', t3('applyLimits')) + '<div class="field-row">' + fld(t3('brkTime'), inp('m3-brk-time', '21:00')) + fld(t3('app'), inp('m3-brk-app', 'YouTube')) + '</div>' + btn('m3-brk-add', t3('breakRemind')) + '<div id="m3-brk-out" style="margin-top:12px"></div>');
      html += sec('heart', 'rose', t3('therapy'), fld(t3('sessionDate'), inp('m3-th-date', new Date().toISOString().slice(0, 10))) + btn('m3-th-add', t3('save')) + ' ' + btn('m3-th-prep', t3('gen')) + '<div id="m3-th-out" style="margin-top:12px"></div><div id="m3-th-list"></div>');
      html += sec('shield', 'rose', t3('safetyPlan'), fld(t3('trusted'), inp('m3-sp-person')) + btn('m3-sp-add', t3('save')) + ' ' + btn('m3-sp-fup', 'Next-day check-in') + '<div id="m3-sp-list" style="margin-top:12px"></div>');
      html += sec('heart', 'amber', t3('compassion'), fld(t3('harsh'), inp('m3-cp-harsh')) + btn('m3-cp-add', t3('gen')) + '<div id="m3-cp-out" style="margin-top:12px"></div>');
      html += sec('award', 'gold', t3('confidence'), fld(t3('challenge'), inp('m3-cf-ch')) + btn('m3-cf-add', t3('save')) + ' ' + fld(t3('win'), inp('m3-wn-title')) + btn('m3-wn-add', t3('save')) + '<div id="m3-cf-list" style="margin-top:12px"></div>');
      html += sec('book', 'blue', t3('learning'), fld(t3('topic'), inp('m3-ln-topic')) + btn('m3-ln-add', t3('save')) + '<div id="m3-ln-list" style="margin-top:12px"></div>');
      html += sec('book', 'green', t3('books'), '<div class="field-row">' + fld(t3('bookTitle'), inp('m3-bk-title')) + fld(t3('pages'), inp('m3-bk-pages', '200')) + '</div>' + btn('m3-bk-add', t3('save')) + '<div id="m3-bk-list" style="margin-top:12px"></div>');
      html += sec('target', 'green', t3('skills'), fld(t3('skill'), inp('m3-sk-name')) + btn('m3-sk-add', t3('save')) + '<div id="m3-sk-list" style="margin-top:12px"></div>');
      html += sec('edit', 'slate', t3('reflections'), btn('m3-rf-daily', 'Daily') + ' ' + btn('m3-rf-weekly', 'Weekly') + ' ' + btn('m3-rf-monthly', 'Monthly') + ' <div id="m3-rf-list" style="margin-top:12px"></div>');
      html += sec('alert', 'rose', t3('burnout'), btn('m3-bo-go', t3('check')) + '<div id="m3-bo-out" style="margin-top:12px"></div>');
      html += sec('users', 'blue', t3('relationships'), fld(t3('person'), inp('m3-rl-person')) + btn('m3-rl-add', t3('save')) + '<div id="m3-rl-list" style="margin-top:12px"></div>');
      html += sec('flame', 'rose', t3('anger'), '<div class="field-row">' + fld(t3('trigger'), inp('m3-an-trig')) + fld(t3('intensity'), inp('m3-an-int', '5')) + '</div>' + btn('m3-an-add', t3('save')) + ' ' + btn('m3-an-pat', t3('check')) + '<div id="m3-an-out" style="margin-top:12px"></div><div id="m3-an-list"></div>');
      html += sec('sun', 'amber', t3('morning') + ' / ' + t3('evening'), btn('m3-mo-go', t3('morning')) + ' ' + btn('m3-ev-go', t3('evening')) + '<div id="m3-mo-out" style="margin-top:12px"></div>');
      view.innerHTML = html;
      bindTabs();
      const val = (id) => document.querySelector('#' + id).value;
      const listHtml = (items, fmt) => items.length ? items.map(fmt).join('') : ckEmpty('info', t3('empty'), '', 'slate');
      const li = (x) => '<div class="crd-row"><div class="crd-row-main">' + x + '</div></div>';
      const refresh = async () => {
        try {
          const hb = await api('/api/v2/mind/habits');
          document.querySelector('#m3-hb-list').innerHTML = listHtml(hb.items || [], (h) => li('<div>' + esc(h.name) + ' — 🔥 ' + h.streak + ' ' + (LANG === 'bn' ? 'দিন' : 'days') + '</div><button class="btn btn-sm btn-outline" data-m3hbtoggle="' + h.id + '">' + (h.done_today ? '✓ ' + esc(t3('done')) : '✓') + '</button> <button class="btn btn-sm btn-danger" data-m3del="habits/' + h.id + '">✕</button>'));
          const st = await api('/api/v2/mind/stress');
          document.querySelector('#m3-st-list').innerHTML = listHtml(st.items || [], (s) => li('<div>' + esc(s.log_date) + ' — ' + s.level + '/5 ' + esc(s.cause || '') + '</div> <button class="btn btn-sm btn-danger" data-m3del="stress/' + s.id + '">✕</button>'));
          const dx = await api('/api/v2/mind/detox');
          document.querySelector('#m3-dx-list').innerHTML = listHtml(dx.items || [], (d) => li('<div>' + esc(d.duration) + ' — ' + esc(d.start_date) + ' · ' + esc(d.status) + '</div> <button class="btn btn-sm btn-danger" data-m3del="detox/' + d.id + '">✕</button>'));
          const th = await api('/api/v2/mind/therapy');
          document.querySelector('#m3-th-list').innerHTML = listHtml(th.items || [], (t) => li('<div>' + esc(t.session_date) + ' — ' + esc(t.therapist || '') + '</div> <button class="btn btn-sm btn-danger" data-m3del="therapy/' + t.id + '">✕</button>'));
          const sp = await api('/api/v2/mind/safety-plans');
          document.querySelector('#m3-sp-list').innerHTML = listHtml(sp.items || [], (s) => li('<div>' + esc(s.trusted_person || '') + '</div><small class="muted">' + esc(s.warning_signs || '') + '</small> <button class="btn btn-sm btn-danger" data-m3del="safety-plans/' + s.id + '">✕</button>'));
          const cf = await api('/api/v2/mind/confidence');
          document.querySelector('#m3-cf-list').innerHTML = listHtml(cf.items || [], (c) => li('<div>' + esc(c.challenge) + ' · ' + esc(c.status) + '</div> <button class="btn btn-sm btn-danger" data-m3del="confidence/' + c.id + '">✕</button>')) + '<p class="muted">Wins: ' + (cf.wins || []).map((w) => esc(w.title)).join(', ') + '</p>';
          const ln = await api('/api/v2/mind/learning');
          document.querySelector('#m3-ln-list').innerHTML = listHtml(ln.items || [], (l) => li('<div>' + esc(l.topic) + ' — ' + l.minutes_total + ' min (' + l.weeks + ' wks)</div> <button class="btn btn-sm btn-danger" data-m3del="learning/' + l.id + '">✕</button>'));
          const bk = await api('/api/v2/mind/books');
          document.querySelector('#m3-bk-list').innerHTML = listHtml(bk.items || [], (b) => li('<div>' + esc(b.title) + ' — ' + (b.current_page || 0) + '/' + (b.total_pages || '?') + ' (' + b.pct + '%)</div><small class="muted">Daily target: ' + (b.daily_target || '—') + ' pages</small> <button class="btn btn-sm btn-danger" data-m3del="books/' + b.id + '">✕</button>'));
          const sk = await api('/api/v2/mind/skills');
          document.querySelector('#m3-sk-list').innerHTML = listHtml(sk.items || [], (s) => li('<div>' + esc(s.skill) + ' — ' + s.minutes_7d + ' min (7d)</div> <button class="btn btn-sm btn-danger" data-m3del="skills/' + s.id + '">✕</button>'));
          const rf = await api('/api/v2/mind/reflections');
          document.querySelector('#m3-rf-list').innerHTML = listHtml(rf.items || [], (r) => li('<div>' + esc(r.kind) + ' — ' + esc(r.period_date) + '</div><small class="muted">' + esc((r.learned || '').slice(0, 150)) + '</small> <button class="btn btn-sm btn-danger" data-m3del="reflections/' + r.id + '">✕</button>'));
          const rl = await api('/api/v2/mind/relationships');
          document.querySelector('#m3-rl-list').innerHTML = listHtml(rl.items || [], (r) => li('<div>' + esc(r.person) + (r.overdue ? ' ⚠️' : '') + '</div> <button class="btn btn-sm btn-danger" data-m3del="relationships/' + r.id + '">✕</button>'));
          const an = await api('/api/v2/mind/anger');
          document.querySelector('#m3-an-list').innerHTML = listHtml(an.items || [], (a) => li('<div>' + esc(a.trigger_text) + ' — ' + a.intensity + '/10</div> <button class="btn btn-sm btn-danger" data-m3del="anger/' + a.id + '">✕</button>'));
        } catch (e) { toast(e.message); }
      };
      const post = async (path, body) => { await api(path, { method: 'POST', body: JSON.stringify(body || {}) }); toast(t3('saved')); refresh(); };
      document.querySelector('#m3-hb-add').onclick = () => post('/api/v2/mind/habits', { name: val('m3-hb-name') }).catch((e) => toast(e.message));
      document.querySelector('#m3-st-add').onclick = () => post('/api/v2/mind/stress', { level: Number(val('m3-st-level')), cause: val('m3-st-cause') }).catch((e) => toast(e.message));
      document.querySelector('#m3-st-sum').onclick = async () => { try { const d = await api('/api/v2/mind/stress/summary'); document.querySelector('#m3-st-out').innerHTML = '<p>High days (14d): ' + d.high_days + ' · 3 days high: ' + d.three_days_high + '</p>' + (d.plan ? '<p>' + esc(d.plan) + '</p>' : ''); } catch (e) { toast(e.message); } };
      document.querySelector('#m3-sl-add').onclick = () => post('/api/v2/mind/sleep', { bedtime: val('m3-sl-bed'), quality: val('m3-sl-q') ? Number(val('m3-sl-q')) : null }).catch((e) => toast(e.message));
      document.querySelector('#m3-sl-rep').onclick = async () => { try { const d = await api('/api/v2/mind/sleep/report'); document.querySelector('#m3-sl-out').innerHTML = '<p>Avg quality: ' + (d.avg_quality || '—') + ' · Streak: ' + d.streak + ' days</p><p>' + esc(d.challenge) + '</p>'; } catch (e) { toast(e.message); } };
      document.querySelector('#m3-dx-add').onclick = () => post('/api/v2/mind/detox', { duration: val('m3-dx-dur'), start_date: val('m3-dx-date') }).catch((e) => toast(e.message));
      document.querySelector('#m3-sc-add').onclick = () => post('/api/v2/mind/screen', { app: val('m3-sc-app'), minutes: Number(val('m3-sc-min')) }).catch((e) => toast(e.message));
      document.querySelector('#m3-sc-rep').onclick = async () => { try { const d = await api('/api/v2/mind/screen/report'); document.querySelector('#m3-sc-out').innerHTML = '<p>Top app: ' + esc(d.top_app || '—') + '</p>' + (d.by_app || []).map((a) => '<p>' + esc(a.app) + ': ' + a.minutes + ' min</p>').join(''); } catch (e) { toast(e.message); } };
      // Screen limit drafts — suggested from your own logged usage; apply + break reminder
      document.querySelector('#m3-lim-show').onclick = async () => { try { const d = await api('/api/v2/mind/screen/limit-drafts'); document.querySelector('#m3-lim-out').innerHTML = (d.drafts || []).map((x) => '<p>' + esc(x.app) + ': ' + esc(x.avg_minutes_per_day) + ' min/day → ' + (LANG === 'bn' ? 'প্রস্তাবিত লিমিট' : 'suggested limit') + ' ' + esc(x.suggested_limit) + ' min</p>').join('') || '<p class="empty">' + esc(t3('empty')) + '</p>'; } catch (e) { toast(e.message); } };
      document.querySelector('#m3-lim-apply').onclick = async () => { const app = val('m3-lim-app').trim(); const mins = Number(val('m3-lim-min')); if (!app || !mins) return; try { const d = await api('/api/v2/mind/screen/limits/apply', { method: 'POST', body: JSON.stringify({ limits: { [app]: mins } }) }); toast(t3('saved') + ' — ' + app + ' ' + mins + ' min'); } catch (e) { toast(e.message); } };
      document.querySelector('#m3-brk-add').onclick = async () => { try { const d = await api('/api/v2/mind/screen/break-reminder', { method: 'POST', body: JSON.stringify({ time: val('m3-brk-time'), app: val('m3-brk-app') }) }); document.querySelector('#m3-brk-out').innerHTML = '<p class="muted">job #' + esc(d.job_id || '') + ' · ' + esc(d.run_at || '') + '</p>'; } catch (e) { toast(e.message); } };
      document.querySelector('#m3-th-add').onclick = () => post('/api/v2/mind/therapy', { session_date: val('m3-th-date') }).catch((e) => toast(e.message));
      document.querySelector('#m3-th-prep').onclick = async () => { try { const d = await api('/api/v2/mind/therapy/prep', { method: 'POST', body: '{}' }); document.querySelector('#m3-th-out').innerHTML = '<pre>' + esc(d.prep) + '</pre>'; } catch (e) { toast(e.message); } };
      document.querySelector('#m3-sp-add').onclick = () => post('/api/v2/mind/safety-plans', { trusted_person: val('m3-sp-person') }).catch((e) => toast(e.message));
      document.querySelector('#m3-sp-fup').onclick = async () => { try { const d = await api('/api/v2/mind/crisis/followup', { method: 'POST', body: '{}' }); toast('Check-in scheduled: ' + d.run_at); } catch (e) { toast(e.message); } };
      document.querySelector('#m3-cp-add').onclick = async () => { try { const d = await api('/api/v2/mind/compassion', { method: 'POST', body: JSON.stringify({ harsh_text: val('m3-cp-harsh') }) }); document.querySelector('#m3-cp-out').innerHTML = '<p>💛 ' + esc(d.kind_text) + '</p>'; refresh(); } catch (e) { toast(e.message); } };
      document.querySelector('#m3-cf-add').onclick = () => post('/api/v2/mind/confidence', { challenge: val('m3-cf-ch') }).catch((e) => toast(e.message));
      document.querySelector('#m3-wn-add').onclick = () => post('/api/v2/mind/wins', { title: val('m3-wn-title') }).catch((e) => toast(e.message));
      document.querySelector('#m3-ln-add').onclick = () => post('/api/v2/mind/learning', { topic: val('m3-ln-topic') }).catch((e) => toast(e.message));
      document.querySelector('#m3-bk-add').onclick = () => post('/api/v2/mind/books', { title: val('m3-bk-title'), total_pages: val('m3-bk-pages') ? Number(val('m3-bk-pages')) : null }).catch((e) => toast(e.message));
      document.querySelector('#m3-sk-add').onclick = () => post('/api/v2/mind/skills', { skill: val('m3-sk-name') }).catch((e) => toast(e.message));
      document.querySelector('#m3-rf-daily').onclick = () => post('/api/v2/mind/reflections', { kind: 'daily' }).catch((e) => toast(e.message));
      document.querySelector('#m3-rf-weekly').onclick = () => post('/api/v2/mind/reflections', { kind: 'weekly' }).catch((e) => toast(e.message));
      document.querySelector('#m3-rf-monthly').onclick = () => post('/api/v2/mind/reflections', { kind: 'monthly' }).catch((e) => toast(e.message));
      document.querySelector('#m3-bo-go').onclick = async () => { try { const d = await api('/api/v2/mind/burnout'); document.querySelector('#m3-bo-out').innerHTML = '<p>Level: <b>' + esc(d.level) + '</b></p>' + d.signals.map((s) => '<p>• ' + esc(s) + '</p>').join('') + (d.plan ? '<p>' + esc(d.plan) + '</p>' : ''); } catch (e) { toast(e.message); } };
      document.querySelector('#m3-rl-add').onclick = () => post('/api/v2/mind/relationships', { person: val('m3-rl-person') }).catch((e) => toast(e.message));
      document.querySelector('#m3-an-add').onclick = () => post('/api/v2/mind/anger', { trigger_text: val('m3-an-trig'), intensity: Number(val('m3-an-int')) }).catch((e) => toast(e.message));
      document.querySelector('#m3-an-pat').onclick = async () => { try { const d = await api('/api/v2/mind/anger/patterns'); document.querySelector('#m3-an-out').innerHTML = '<p>Avg intensity: ' + (d.avg_intensity || '—') + '</p>' + d.top_triggers.map((t) => '<p>' + esc(t[0]) + ': ' + t[1] + '</p>').join('') + d.calm_steps.map((s) => '<p>• ' + esc(s) + '</p>').join(''); } catch (e) { toast(e.message); } };
      document.querySelector('#m3-mo-go').onclick = async () => { try { const d = await api('/api/v2/mind/morning-plan'); document.querySelector('#m3-mo-out').innerHTML = '<p><b>Morning (10 min)</b></p>' + d.steps.map((s) => '<p>• ' + esc(s) + '</p>').join(''); } catch (e) { toast(e.message); } };
      document.querySelector('#m3-ev-go').onclick = async () => { try { const d = await api('/api/v2/mind/evening-plan'); document.querySelector('#m3-mo-out').innerHTML = '<p><b>Evening (15 min)</b></p>' + d.steps.map((s) => '<p>• ' + esc(s) + '</p>').join(''); } catch (e) { toast(e.message); } };
      view.onclick = async (e) => {
        try {
          const tg = e.target.closest('[data-m3hbtoggle]');
          const del = e.target.closest('[data-m3del]');
          if (tg) { await api('/api/v2/mind/habits/' + tg.dataset.m3hbtoggle + '/toggle', { method: 'POST', body: '{}' }); refresh(); }
          else if (del) { if (!confirm(t3('del') + '?')) return; await api('/api/v2/mind/' + del.dataset.m3del, { method: 'DELETE' }); toast(t3('saved')); refresh(); }
        } catch (err) { toast(err.message); }
      };
      refresh();
    }

    async function render() {
      if (timerId) { clearInterval(timerId); timerId = null; }
      view.innerHTML = '<p class="empty">' + esc(lt('title')) + '…</p>';
      try {
        if (tab === 'summary') await renderSummary();
        else if (tab === 'mood') await renderMood();
        else if (tab === 'gratitude') await renderGratitude();
        else if (tab === 'journal') await renderJournal();
        else if (tab === 'timers') renderTimers();
        else if (tab === 'goals') await renderGoals();
        else if (tab === 'more') await renderMore();
        else await renderRoutines();
      } catch (e) { view.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    }
    await render();
  }
};
