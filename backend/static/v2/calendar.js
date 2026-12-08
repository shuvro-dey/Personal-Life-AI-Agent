'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["calendar"] = {
  group_bn: "সময় ব্যবস্থাপনা", group_en: "Time Management",
  title_bn: "ক্যালেন্ডার", title_en: "Calendar", icon: "📅",
  render: async function () {
    const view = document.querySelector('#view');
    const lang = (typeof LANG !== 'undefined' ? LANG : 'en');
    const L = {
      bn: { title: 'ক্যালেন্ডার', sub: 'আপনার ইভেন্ট, ফাঁকা সময় ও কাউন্টডাউন — সব এক জায়গায়। সময় ঢাকার সময় (Asia/Dhaka)।', add: 'ইভেন্ট যোগ করুন', month: 'মাস', upcoming: 'আসছে', countdown: 'কাউন্টডাউন', briefing: 'আজকের ব্রিফিং', free: 'ফাঁকা সময় খুঁজুন', dup: 'ডুপ্লিকেট', tz: 'সময় অঞ্চল', dhaka: 'ঢাকা (UTC+6)', utc: 'UTC', evTitle: 'শিরোনাম', date: 'তারিখ', start: 'শুরু', end: 'শেষ (ঐচ্ছিক)', loc: 'স্থান', notes: 'নোট / প্রস্তুতি', cat: 'ধরন', rec: 'পুনরাবৃত্তি', buffer: 'যাতায়াত বাফার (মিনিট)', save: 'সেভ করুন', cancel: 'বাতিল', del: 'মুছুন', edit: 'এডিট', remind: 'রিমাইন্ডার সেট করুন', daysLeft: 'দিন বাকি', today: 'আজ', tomorrow: 'আগামীকাল', noEvents: 'কোনো ইভেন্ট নেই।', noSlots: 'এই দিনে ফাঁকা সময় নেই।', duration: 'সময়কাল (মিনিট)', find: 'খুঁজুন', leaveBy: 'রওনা দিন', saved: 'সেভ হয়েছে।', deleted: 'মুছে ফেলা হয়েছে।', reminderSet: 'রিমাইন্ডার সেট হয়েছে।', confirmDel: 'এই ইভেন্টটি মুছে ফেলতে চান?', conflict: 'সংঘাত!', dupNote: 'একই শিরোনাম, তারিখ ও সময়ের ডুপ্লিকেট ইভেন্ট।', freeNote: 'শুধু আপনার নিজের ইভেন্ট দেখা হয় — অন্য কারো ক্যালেন্ডার পড়া হয় না।', cats: { work: 'কাজ', family: 'পরিবার', study: 'পড়া', health: 'স্বাস্থ্য', birthday: 'জন্মদিন', focus: 'ফোকাস', class: 'ক্লাস', exam: 'পরীক্ষা', other: 'অন্যান্য' }, recs: { none: 'একবার', daily: 'প্রতিদিন', weekly: 'সাপ্তাহিক', monthly: 'মাসিক' } },
      en: { title: 'Calendar', sub: 'Your events, free time and countdowns — in one place. Times are Dhaka time (Asia/Dhaka).', add: 'Add event', month: 'Month', upcoming: 'Upcoming', countdown: 'Countdowns', briefing: "Today's briefing", free: 'Find free time', dup: 'Duplicates', tz: 'Timezone', dhaka: 'Dhaka (UTC+6)', utc: 'UTC', evTitle: 'Title', date: 'Date', start: 'Start', end: 'End (optional)', loc: 'Location', notes: 'Notes / prep', cat: 'Category', rec: 'Repeats', buffer: 'Travel buffer (minutes)', save: 'Save', cancel: 'Cancel', del: 'Delete', edit: 'Edit', remind: 'Set reminder', daysLeft: 'days left', today: 'Today', tomorrow: 'Tomorrow', noEvents: 'No events.', noSlots: 'No free time on this day.', duration: 'Duration (minutes)', find: 'Find', leaveBy: 'Leave by', saved: 'Saved.', deleted: 'Deleted.', reminderSet: 'Reminder set.', confirmDel: 'Delete this event?', conflict: 'Conflict!', dupNote: 'Duplicate events with the same title, date and time.', freeNote: 'Only your own events are checked — nobody else’s calendar is read.', cats: { work: 'Work', family: 'Family', study: 'Study', health: 'Health', birthday: 'Birthday', focus: 'Focus', class: 'Class', exam: 'Exam', other: 'Other' }, recs: { none: 'Once', daily: 'Daily', weekly: 'Weekly', monthly: 'Monthly' } }
    }[lang] || {};
    const lt = (k) => L[k] || k;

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
    const catName = (c) => (L.cats && L.cats[c]) || c;
    const recName = (r) => (L.recs && L.recs[r]) || r;
    let tzMode = 'dhaka';
    const now = new Date();
    let year = now.getFullYear(), month = now.getMonth() + 1;

    function showTime(dstr, tstr) {
      // Times are stored as Dhaka wall-clock. UTC = Dhaka - 6h.
      if (tzMode === 'dhaka') return tstr + ' (Dhaka)';
      const [h, m] = tstr.split(':').map(Number);
      let mins = h * 60 + m - 360;
      let d = dstr;
      if (mins < 0) { mins += 1440; const dd = new Date(dstr + 'T00:00:00'); dd.setDate(dd.getDate() - 1); d = dd.toISOString().slice(0, 10); }
      return String(Math.floor(mins / 60)).padStart(2, '0') + ':' + String(mins % 60).padStart(2, '0') + ' UTC (' + d + ')';
    }
    function evLine(ev) {
      const d = ev.occurrence_date || ev.event_date;
      const end = ev.end_time ? '–' + showTime(d, ev.end_time) : '';
      const cd = ev.days_left != null ? ' · <span class="badge">' + esc(String(ev.days_left)) + ' ' + esc(lt('daysLeft')) + '</span>' : '';
      const leave = ev.buffer_minutes ? ' · ' + esc(lt('leaveBy')) + ' ' + esc(ev.leave_by || '') : '';
      return ckRow('<div class="crd-row-t"><strong>' + esc(ev.title) + '</strong></div>'
        + '<div class="crd-row-s">' + esc(d) + ' · ' + esc(showTime(d, ev.start_time)) + esc(end) + '</div>'
        + '<div class="crd-chips">' + ckChip(catName(ev.category), 'info') + (ev.is_occurrence ? ckChip(recName(ev.recurrence), 'neutral') : '') + (ev.days_left != null ? ckChip(String(ev.days_left) + ' ' + lt('daysLeft'), 'neutral') : '') + '</div>'
        + (ev.location ? '<div class="crd-row-s">' + esc(ev.location) + '</div>' : '')
        + (ev.notes ? '<div class="crd-row-s">' + esc(ev.notes) + '</div>' : '')
        + (ev.buffer_minutes ? '<div class="crd-row-s">' + esc(lt('leaveBy')) + ' ' + esc(ev.leave_by || '') + '</div>' : ''),
        '<button class="btn btn-sm btn-outline" data-edit="' + ev.id + '">' + esc(lt('edit')) + '</button>'
        + '<button class="btn btn-sm btn-outline" data-remind="' + ev.id + '">' + esc(lt('remind')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-del="' + ev.id + '">' + esc(lt('del')) + '</button>', 'calendar', 'teal');
    }
    function eventForm(ev) {
      ev = ev || {};
      const f = (id, label, inner) => '<div class="field"><label>' + esc(label) + '</label>' + inner + '</div>';
      openModal('<div style="padding:4px"><h3>' + esc(lt('add')) + '</h3>'
        + '<form id="ev-form">'
        + f('t', lt('evTitle'), '<input id="ev-title" required maxlength="200" value="' + esc(ev.title || '') + '">')
        + '<div class="field-row">' + f('d', lt('date'), '<input id="ev-date" type="date" required value="' + esc(ev.event_date || '') + '">')
        + f('s', lt('start'), '<input id="ev-start" type="time" required value="' + esc(ev.start_time || '') + '">')
        + f('e', lt('end'), '<input id="ev-end" type="time" value="' + esc(ev.end_time || '') + '">') + '</div>'
        + f('l', lt('loc'), '<input id="ev-loc" maxlength="200" value="' + esc(ev.location || '') + '">')
        + f('n', lt('notes'), '<textarea id="ev-notes">' + esc(ev.notes || '') + '</textarea>')
        + '<div class="field-row">'
        + f('c', lt('cat'), '<select id="ev-cat">' + Object.keys(L.cats).map((c) => '<option value="' + c + '"' + (ev.category === c ? ' selected' : '') + '>' + esc(L.cats[c]) + '</option>').join('') + '</select>')
        + f('r', lt('rec'), '<select id="ev-rec">' + Object.keys(L.recs).map((r) => '<option value="' + r + '"' + ((ev.recurrence || 'none') === r ? ' selected' : '') + '>' + esc(L.recs[r]) + '</option>').join('') + '</select>')
        + f('b', lt('buffer'), '<input id="ev-buffer" type="number" min="0" max="180" value="' + esc(String(ev.buffer_minutes || 0)) + '">') + '</div>'
        + '<div style="display:flex;gap:8px"><button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button>'
        + '<button class="btn btn-outline" type="button" id="ev-cancel">' + esc(lt('cancel')) + '</button></div></form></div>');
      document.querySelector('#ev-cancel').onclick = closeModal;
      document.querySelector('#ev-form').onsubmit = async (e) => {
        e.preventDefault();
        const payload = { title: document.querySelector('#ev-title').value, event_date: document.querySelector('#ev-date').value, start_time: document.querySelector('#ev-start').value, end_time: document.querySelector('#ev-end').value || null, location: document.querySelector('#ev-loc').value, notes: document.querySelector('#ev-notes').value, category: document.querySelector('#ev-cat').value, recurrence: document.querySelector('#ev-rec').value, buffer_minutes: parseInt(document.querySelector('#ev-buffer').value || '0', 10) };
        try {
          const res = ev.id ? await api('/api/v2/calendar/' + ev.id, { method: 'PUT', body: JSON.stringify(payload) }) : await api('/api/v2/calendar', { method: 'POST', body: JSON.stringify(payload) });
          closeModal();
          if (res.conflicts && res.conflicts.length) toast(lt('conflict') + ' ' + res.conflicts.map((c) => c.title).join(', '));
          else toast(lt('saved'));
          render();
        } catch (err) { toast(err.message); }
      };
    }

    async function render() {
      view.innerHTML = '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p><p class="empty">…</p>';
      let brief = {}, cds = {}, mon = {}, dups = {};
      try {
        [brief, cds, mon, dups] = await Promise.all([
          api('/api/v2/calendar/briefing'),
          api('/api/v2/calendar/countdowns'),
          api('/api/v2/calendar/month?year=' + year + '&month=' + month),
          api('/api/v2/calendar/duplicates')
        ]);
      } catch (e) { view.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; return; }
      const todayStr = brief.date;
      let html = '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px">'
        + '<button class="btn btn-primary" id="cal-add">' + esc(lt('add')) + '</button>'
        + '<label class="muted" style="align-self:center">' + esc(lt('tz')) + ': <select id="cal-tz"><option value="dhaka">' + esc(lt('dhaka')) + '</option><option value="utc">' + esc(lt('utc')) + '</option></select></label>'
        + '<button class="btn btn-sm btn-outline" id="cal-prev">‹</button><strong style="align-self:center">' + esc(year + '-' + String(month).padStart(2, '0')) + '</strong><button class="btn btn-sm btn-outline" id="cal-next">›</button></div>';
      html += crdOpen('sun', lt('briefing') + ' — ' + todayStr, null, brief.today.length + brief.tomorrow.length, 'teal')
        + (brief.today.length ? brief.today.map(evLine).join('') : ckEmpty('calendar', lt('noEvents'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'cal-add\').click()">' + esc(lt('add')) + '</button>', 'teal'))
        + '<div style="font-weight:800;margin:16px 0 4px">' + esc(lt('tomorrow')) + '</div>'
        + (brief.tomorrow.length ? brief.tomorrow.map(evLine).join('') : ckEmpty('calendar', lt('noEvents'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'cal-add\').click()">' + esc(lt('add')) + '</button>', 'teal')) + crdClose;
      html += crdOpen('clock', lt('countdown'), null, (cds.items || []).length, 'teal')
        + ((cds.items || []).slice(0, 10).map(evLine).join('') || ckEmpty('clock', lt('noEvents'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'cal-add\').click()">' + esc(lt('add')) + '</button>', 'teal')) + crdClose;
      const days = mon.days || {};
      html += crdOpen('calendar', lt('month') + ' ' + (year + '-' + String(month).padStart(2, '0')), null, Object.keys(days).length, 'teal');
      const dim = new Date(year, month, 0).getDate();
      const firstWd = new Date(year, month - 1, 1).getDay();
      const wdNames = lang === 'bn' ? ['রবি', 'সোম', 'মঙ্গল', 'বুধ', 'বৃহ', 'শুক্র', 'শনি'] : ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
      let grid = '<div style="display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px">'
        + wdNames.map((w) => '<div class="muted" style="text-align:center;font-weight:700;font-size:12px;padding:4px 0">' + esc(w) + '</div>').join('');
      for (let b = 0; b < firstWd; b++) grid += '<div></div>';
      for (let dnum = 1; dnum <= dim; dnum++) {
        const dstr = year + '-' + String(month).padStart(2, '0') + '-' + String(dnum).padStart(2, '0');
        const evs = days[dstr] || [];
        const isToday = dstr === todayStr;
        grid += '<div style="min-height:64px;border:' + (isToday ? '2px solid var(--accent)' : '1px solid var(--border)') + ';border-radius:10px;padding:6px;background:' + (isToday ? 'var(--accent-soft)' : 'var(--surface)') + '">'
          + '<div style="font-weight:' + (isToday ? '800' : '600') + ';font-size:13px;color:' + (isToday ? 'var(--accent-text)' : 'var(--text)') + '">' + dnum + '</div>'
          + evs.map((ev) => '<button type="button" class="btn btn-sm btn-outline" data-month-ev="' + ev.id + '" style="display:block;width:100%;text-align:left;margin-top:4px;padding:2px 6px;font-size:12px;line-height:1.35;white-space:normal" title="' + esc(ev.title) + '">' + esc(ev.start_time) + ' ' + esc(ev.title) + '</button>').join('')
          + '</div>';
      }
      grid += '</div>';
      html += grid;
      html += crdClose;
      html += crdOpen('search', lt('free'), lt('freeNote'), null, 'teal')
        + '<div class="field-row"><div class="field"><label>' + esc(lt('date')) + '</label><input id="free-date" type="date" value="' + esc(todayStr) + '"></div>'
        + '<div class="field"><label>' + esc(lt('duration')) + '</label><input id="free-dur" type="number" min="15" max="720" value="60"></div></div>'
        + '<button class="btn btn-primary" id="free-find">' + esc(lt('find')) + '</button><div id="free-out" style="margin-top:8px"></div>' + crdClose;
      if (dups.groups && dups.groups.length) {
        html += crdOpen('list', lt('dup'), lt('dupNote'), dups.groups.length, 'amber')
          + dups.groups.map((g) => ckRow('<div class="crd-row-t">' + esc(g.title) + '</div><div class="crd-row-s">' + esc(g.event_date) + ' ' + esc(g.start_time) + '</div>', ckChip('×' + g.count, 'warn'), 'list', 'amber')).join('') + crdClose;
      }
      view.innerHTML = html;
      document.querySelector('#cal-tz').value = tzMode;
      document.querySelector('#cal-tz').onchange = (e) => { tzMode = e.target.value; render(); };
      document.querySelector('#cal-add').onclick = () => eventForm();
      document.querySelector('#cal-prev').onclick = () => { month -= 1; if (month < 1) { month = 12; year -= 1; } render(); };
      document.querySelector('#cal-next').onclick = () => { month += 1; if (month > 12) { month = 1; year += 1; } render(); };
      document.querySelector('#free-find').onclick = async () => {
        const d = document.querySelector('#free-date').value, dur = document.querySelector('#free-dur').value || '60';
        try {
          const r = await api('/api/v2/calendar/free?date=' + encodeURIComponent(d) + '&duration=' + encodeURIComponent(dur));
          document.querySelector('#free-out').innerHTML = r.slots.length ? r.slots.map((s) => '<span class="badge badge-accent" style="margin:2px">' + esc(s.start) + '–' + esc(s.end) + '</span>').join('') : ckEmpty('clock', lt('noSlots'), '', 'teal');
        } catch (e) { toast(e.message); }
      };
      view.querySelectorAll('[data-edit]').forEach((b) => { b.onclick = async () => { try { const r = await api('/api/v2/calendar/' + b.getAttribute('data-edit')); eventForm(r.event); } catch (e) { toast(e.message); } }; });
      view.querySelectorAll('[data-month-ev]').forEach((b) => { b.onclick = async () => { try { const r = await api('/api/v2/calendar/' + b.getAttribute('data-month-ev')); eventForm(r.event); } catch (e) { toast(e.message); } }; });
      view.querySelectorAll('[data-del]').forEach((b) => { b.onclick = async () => { if (!confirm(lt('confirmDel'))) return; try { await api('/api/v2/calendar/' + b.getAttribute('data-del'), { method: 'DELETE' }); toast(lt('deleted')); render(); } catch (e) { toast(e.message); } }; });
      view.querySelectorAll('[data-remind]').forEach((b) => { b.onclick = async () => { try { await api('/api/v2/calendar/' + b.getAttribute('data-remind') + '/reminder', { method: 'POST', body: JSON.stringify({ minutes_before: 60 }) }); toast(lt('reminderSet')); } catch (e) { toast(e.message); } }; });
    }
    await render();
  }
};

/* ---- v3 additions (features 28, 29, 31, 37, 41, 43, 44, 46, 47, 48, 49, 50) ----
   Reached at #/v2/calendar/v3. Prayer times are a local solar
   estimate (verify with your mosque); Eid/Puja dates are never
   invented — add them yourself. Nothing is booked or moved without
   your explicit approval. */
(function () {
  const _orig = window.V2PAGES["calendar"].render;
  const SECTIONS = [
    ["prayer", "নামাজের সময়", "Prayer times"],
    ["holidays", "ছুটি", "Holidays"],
    ["family", "পরিবার", "Family"],
    ["doctors", "ডাক্তার", "Doctors"],
    ["reschedule", "মিটিং পেছানো", "Reschedule"],
    ["festivals", "উৎসব", "Festivals"],
    ["balance", "ভারসাম্য", "Balance"],
    ["leave", "রওনা", "Leave-now"],
    ["review", "সাপ্তাহিক পর্যালোচনা", "Weekly review"],
    ["sleep", "ঘুম", "Sleep"],
    ["tickets", "টিকিট", "Tickets"],
    ["meetings", "মিটিং সারাংশ", "Meetings"],
  ];
  let sec = "prayer";
  window.V2PAGES["calendar"].render = async function (parts) {
    if (parts && parts[0] === "v3") { await renderV3(parts[1] || "prayer"); return; }
    await _orig(parts);
    const view = document.querySelector("#view");
    if (view && !view.querySelector("#v3-nav")) {
      const lang = (typeof LANG !== "undefined" ? LANG : "en");
      const div = document.createElement("div");
      div.id = "v3-nav"; div.className = "crd";
      div.innerHTML = "<b>" + (lang === "bn" ? "নতুন (v3)" : "New in v3") + "</b> — "
        + "<a href=\"#/v2/calendar/v3\">" + esc(lang === "bn" ? "নামাজের সময়, ছুটি, ডাক্তার, উৎসব, ঘুম…" : "Prayer times, holidays, doctors, festivals, sleep…") + "</a>";
      view.prepend(div);
    }
  };
  async function renderV3(s) {
    sec = SECTIONS.some((x) => x[0] === s) ? s : "prayer";
    const lang = (typeof LANG !== "undefined" ? LANG : "en");
    const view = document.querySelector("#view");
    let html = "<h1>" + esc(lang === "bn" ? "ক্যালেন্ডার — নতুন ফিচার (v3)" : "Calendar — new features (v3)") + "</h1>"
      + "<p class=\"muted\">" + esc(lang === "bn" ? "নামাজের সময় আনুমানিক হিসাব — সঠিক সময় মসজিদে দেখুন। ঈদ/পূজার তারিখ দেওয়া নেই, নিজে যোগ করুন।" : "Prayer times are an approximation — check your mosque. Eid/Puja dates are not listed; add them yourself.") + "</p>"
      + "<p><a href=\"#/v2/calendar\">" + esc(lang === "bn" ? "← ক্যালেন্ডারে ফিরুন" : "← Back to Calendar") + "</a></p><div style=\"display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px\">"
      + SECTIONS.map((x) => "<button class=\"btn btn-sm" + (x[0] === sec ? " btn-primary" : "") + "\" data-sec=\"" + x[0] + "\">" + esc(lang === "bn" ? x[1] : x[2]) + "</button>").join("") + "</div><div id=\"v3-body\"><p class=\"empty\">…</p></div>";
    view.innerHTML = html;
    view.querySelectorAll("[data-sec]").forEach((b) => { b.onclick = () => renderV3(b.getAttribute("data-sec")); });
    const body = view.querySelector("#v3-body");
    try { body.innerHTML = await SECTION_HTML[sec](lang); } catch (e) { body.innerHTML = "<div class=\"error-box\">" + esc(e.message) + "</div>"; }
    bindSection(body);
  }
  function field(label, inner) { return "<div class=\"field\"><label>" + esc(label) + "</label>" + inner + "</div>"; }
  function btn(id, label, cls) { return "<button class=\"btn " + (cls || "") + "\" id=\"" + id + "\">" + esc(label) + "</button>"; }
  const today = () => new Date().toISOString().slice(0, 10);
  const SECTION_HTML = {
    prayer: async () => {
      const p = await api("/api/v2/calendar/prayer?date=" + today());
      const rows = Object.entries(p.times || {}).map(([k, v]) => "<div>• <b>" + esc(k) + "</b>: " + esc(v) + "</div>").join("");
      return "<div class=\"card\"><h3>Prayer times — " + esc(p.date) + " (" + esc(p.source) + ")" + (p.jumuah ? " · Jumuah" : "") + "</h3>" + rows
        + (p.conflicts.length ? "<p><b>Conflicts:</b> " + p.conflicts.map((c) => esc(c.event_title + " vs " + c.prayer)).join("; ") + "</p>" : "<p class=\"muted\">No event conflicts with prayer times today.</p>")
        + "<p class=\"muted\">" + esc(p.note_en || "") + "</p>" + btn("pr-rem", "Remind me 15 min before Maghrib", "btn-primary") + " <span id=\"pr-out\"></span></div>"
        + "<div class=\"card\"><h3>Override a day's times</h3>" + field("Date", "<input id=\"pr-date\" type=\"date\" value=\"" + today() + "\">")
        + ["fajr", "dhuhr", "asr", "maghrib", "isha"].map((k) => field(k, "<input id=\"pr-" + k + "\" type=\"time\">")).join("") + btn("pr-save", "Save times", "btn-primary") + "</div>";
    },
    holidays: async () => {
      const y = new Date().getFullYear();
      const h = await api("/api/v2/calendar/holidays?year=" + y);
      return "<div class=\"card\"><h3>Bangladesh holidays " + y + "</h3><p class=\"muted\">Fixed dates only. Eid/Puja follow the moon — add them yourself below.</p>"
        + h.holidays.map((x) => "<div>• " + esc(x.holiday_date) + " — <b>" + esc(x.name) + "</b> (" + esc(x.kind) + ", " + esc(x.source) + ")</div>").join("")
        + (h.events_on_holidays.length ? "<p><b>Events on holidays:</b> " + h.events_on_holidays.map((e) => esc(e.title + " " + e.event_date)).join("; ") + "</p>" : "")
        + "</div><div class=\"card\">" + field("Name (e.g. Eid-ul-Fitr)", "<input id=\"hol-name\">") + field("Date", "<input id=\"hol-date\" type=\"date\">")
        + field("Kind", "<select id=\"hol-kind\"><option>religious</option><option>govt</option><option>school</option><option>other</option></select>")
        + btn("hol-add", "Add holiday", "btn-primary") + "</div>";
    },
    family: async () => {
      const [fam, free, links] = await Promise.all([api("/api/v2/calendar/family"), api("/api/v2/calendar/family/free?date=" + today()), api("/api/v2/calendar/family/links").catch(() => ({ items: [] }))]);
      return "<div class=\"card\"><h3>Family shared calendar</h3><p class=\"muted\">Nobody else's calendar is read. Free/busy below comes from your own events only; family sees busy blocks without titles.</p>"
        + "<p><b>Free today:</b> " + free.free_slots.map((s) => esc(s.start + "–" + s.end)).join(", ") + "</p>"
        + (fam.items || []).map((f) => "<div>• <b>" + esc(f.name) + "</b> (" + esc(f.relation) + ")" + (f.consent ? " · consented" : "") + " <button class=\"btn btn-sm btn-danger\" data-fam-del=\"" + f.id + "\">Delete</button></div>").join("") + "</div>"
        + "<div class=\"card\">" + field("Name", "<input id=\"fam-name\">") + field("Relation", "<input id=\"fam-rel\">")
        + "<label class=\"switch\"><input type=\"checkbox\" id=\"fam-consent\"><span class=\"switch-track\" aria-hidden=\"true\"></span><span class=\"switch-label\">They consented to share free/busy</span></label> " + btn("fam-add", "Add family member", "btn-primary") + "</div>"
        + "<div class=\"card\"><h3>Link an app user (family link)</h3><p class=\"muted\">Invite another user of this app by their user ID. They must accept before any free/busy is shared; only accepted members' free/busy is ever read.</p>"
        + (links.items || links.links || []).map((l) => "<div>• <b>" + esc(l.relation || "") + "</b> — user #" + esc(String(l.app_user_id ?? l.user_id ?? "")) + " · " + esc(l.status || "pending") + (l.status === "pending" ? " <button class=\"btn btn-sm btn-primary\" data-link-accept=\"" + l.id + "\">Accept</button>" : "") + " <button class=\"btn btn-sm btn-danger\" data-link-del=\"" + l.id + "\">Revoke</button></div>").join("")
        + field("App user ID", "<input id=\"link-uid\" type=\"number\" placeholder=\"e.g. 2\">") + field("Relation", "<select id=\"link-rel\"><option>brother</option><option>sister</option><option>mother</option><option>father</option><option>spouse</option><option>child</option><option>other</option></select>")
        + btn("link-add", "Send link invite", "btn-primary") + "</div>"
        + "<div class=\"card\"><h3>Find a time everyone is free</h3><p class=\"muted\">Only accepted linked members' free/busy is checked — nobody else's calendar is read.</p>"
        + field("Member user IDs (comma separated)", "<input id=\"gf-ids\" placeholder=\"e.g. 2, 3\">")
        + field("Dates (comma separated, YYYY-MM-DD)", "<input id=\"gf-dates\" value=\"" + today() + "\">")
        + btn("gf-find", "Find common free time", "btn-primary") + " <div id=\"gf-out\"></div></div>";
    },
    doctors: async () => {
      const ds = await api("/api/v2/calendar/doctors");
      return "<div class=\"card\"><h3>Doctors</h3><p class=\"muted\">Fees and addresses are user-entered. Nothing is booked — drafts only.</p>"
        + (ds.items || []).map((d) => "<div>• <b>" + esc(d.name) + "</b> (" + esc(d.specialty) + ") — fee " + esc(String(d.fee)) + " · " + esc(d.address) + " <button class=\"btn btn-sm\" data-doc-draft=\"" + d.id + "\">Appointment draft</button> <button class=\"btn btn-sm btn-danger\" data-doc-del=\"" + d.id + "\">Delete</button></div>").join("") + " <div id=\"doc-out\"></div></div>"
        + "<div class=\"card\">" + field("Name", "<input id=\"dr-name\">") + field("Specialty", "<input id=\"dr-spec\">") + field("Fee", "<input id=\"dr-fee\" type=\"number\" min=\"0\">") + field("Address", "<input id=\"dr-addr\">") + field("Phone", "<input id=\"dr-phone\">") + btn("dr-add", "Add doctor", "btn-primary") + "</div>"
        + "<div class=\"card\">" + field("Appointment date", "<input id=\"dr-date\" type=\"date\">") + field("Time", "<input id=\"dr-time\" type=\"time\">") + field("Symptoms", "<textarea id=\"dr-sym\"></textarea>") + "<p class=\"muted\">Use a doctor's Appointment draft button above after filling date/time.</p></div>";
    },
    reschedule: async () => {
      const evs = await api("/api/v2/calendar?from=" + today() + "&to=" + new Date(Date.now() + 7 * 864e5).toISOString().slice(0, 10));
      const hist = await api("/api/v2/calendar/reschedules");
      return "<div class=\"card\"><h3>Reschedule a meeting</h3><p class=\"muted\">Draft only — the meeting is not moved until you apply a new time.</p>"
        + (evs.items || []).map((e) => "<div>• <b>" + esc(e.title) + "</b> " + esc((e.occurrence_date || e.event_date) + " " + e.start_time) + " <button class=\"btn btn-sm\" data-rs-draft=\"" + e.id + "\">3 alternatives + draft message</button></div>").join("") + " <div id=\"rs-out\"></div></div>"
        + "<div class=\"card\"><h3>History</h3>" + (hist.items || []).map((r) => "<div>• " + esc(r.old_date + " " + r.old_time) + " → " + esc((r.new_date || "?") + " " + (r.new_time || "")) + " · " + esc(r.status) + "</div>").join("") + "</div>";
    },
    festivals: async () => {
      const fs = await api("/api/v2/calendar/festivals");
      const tpls = await api("/api/v2/calendar/festivals/templates");
      return "<div class=\"card\"><h3>Festival planner</h3><p class=\"muted\">Budgets are your estimates. Sehri/Iftar times are not computed — add them as checklist items from your mosque's timetable.</p>"
        + (fs.items || []).map((f) => "<div><b>" + esc(f.festival) + " " + f.year + "</b> — " + f.done_count + "/" + f.total_items + " done · budget (estimate) " + esc(String(f.budget_estimate))
          + "<ul>" + f.items.map((i) => "<li><label><input type=\"checkbox\" data-fest-item=\"" + i.id + "\" data-fest-id=\"" + f.id + "\"" + (i.done ? " checked" : "") + "> " + esc(i.item) + "</label></li>").join("") + "</ul></div>").join("") + "</div>"
        + "<div class=\"card\">" + field("Festival", "<select id=\"fes-name\">" + Object.keys(tpls.templates).map((k) => "<option>" + esc(k) + "</option>").join("") + "</select>")
        + field("Year", "<input id=\"fes-year\" type=\"number\" value=\"" + new Date().getFullYear() + "\">") + field("Budget (estimate)", "<input id=\"fes-budget\" type=\"number\" min=\"0\">")
        + btn("fes-add", "Create plan", "btn-primary") + "</div>";
    },
    balance: async () => {
      const b = await api("/api/v2/calendar/balance");
      return "<div class=\"card\"><h3>Work-life balance (last 7 days)</h3>"
        + Object.entries(b.hours || {}).map(([k, v]) => "<div>• " + esc(k) + ": " + v.toFixed(1) + "h</div>").join("")
        + "<p>Total " + b.total_hours + "h · work days " + b.work_days + "</p>"
        + (b.alerts || []).map((a) => "<p><b>⚠</b> " + esc(a) + "</p>").join("")
        + field("Rest block date", "<input id=\"bal-date\" type=\"date\" value=\"" + today() + "\">") + field("Start", "<input id=\"bal-time\" type=\"time\" value=\"18:00\">")
        + btn("bal-draft", "Draft a rest block", "btn-primary") + " <div id=\"bal-out\"></div></div>";
    },
    leave: async () => {
      const evs = await api("/api/v2/calendar?from=" + today() + "&to=" + today());
      return "<div class=\"card\"><h3>Leave-now</h3><p class=\"muted\">No live traffic — computed from the travel time you give.</p>"
        + (evs.items || []).map((e) => "<div>• <b>" + esc(e.title) + "</b> " + esc(e.start_time) + " @ " + esc(e.location || "—") + " <button class=\"btn btn-sm\" data-lv=\"" + e.id + "\">When to leave?</button> <button class=\"btn btn-sm\" data-lv-rem=\"" + e.id + "\">Remind me</button></div>").join("") + " <div id=\"lv-out\"></div></div>"
        + "<div class=\"card\">" + field("Travel minutes", "<input id=\"lv-travel\" type=\"number\" value=\"30\">") + field("Rain extra (minutes)", "<input id=\"lv-rain\" type=\"number\" value=\"0\">") + "</div>";
    },
    review: async () => {
      const r = await api("/api/v2/calendar/weekly-review");
      return "<div class=\"card\"><h3>Weekly review (" + esc(r.week_start) + " – " + esc(r.week_end) + ")</h3>"
        + "<div>Events: " + r.events + " · Top category: " + esc(r.top_category || "—") + "</div>"
        + "<div>Tasks done: " + r.tasks_done + " · created: " + r.tasks_created + " · overdue: " + r.tasks_overdue + "</div>"
        + "<div>Category hours: " + Object.entries(r.category_hours || {}).map(([k, v]) => esc(k) + " " + v + "h").join(", ") + "</div>"
        + "<h4>Postponed tasks</h4>" + (r.postponed_tasks || []).map((t) => "<div>• " + esc(t.title) + " (due " + esc(t.due_date || "—") + ")</div>").join("")
        + "<h4>Next week's priorities</h4>" + (r.next_week_priorities || []).map((p) => "<div>• " + esc(p) + "</div>").join("") + "</div>";
    },
    sleep: async () => {
      const s = await api("/api/v2/calendar/sleep");
      const it = s.item || {};
      return "<div class=\"card\"><h3>Sleep planner</h3><p class=\"muted\">No alarm is set — this is only a time plan.</p>"
        + (it.bedtime ? "<div>Wake " + esc(it.wake_time) + " · target " + it.target_hours + "h · bedtime <b>" + esc(it.bedtime) + "</b> · screen off <b>" + esc(it.screen_off) + "</b></div>" : "<p>No plan yet.</p>")
        + field("Wake time", "<input id=\"sl-wake\" type=\"time\" value=\"" + esc(it.wake_time || "06:00") + "\">")
        + field("Target hours", "<input id=\"sl-hours\" type=\"number\" step=\"0.5\" min=\"4\" max=\"12\" value=\"" + (it.target_hours || 8) + "\">")
        + btn("sl-save", "Save plan", "btn-primary") + " " + btn("sl-rem", "Remind at screen-off time") + " <span id=\"sl-out\"></span></div>";
    },
    tickets: async () => {
      const ts = await api("/api/v2/calendar/tickets");
      return "<div class=\"card\"><h3>Tickets → calendar</h3><p class=\"muted\">Paste ticket text; the ticket itself is never changed.</p>"
        + (ts.items || []).map((t) => "<div>• <b>" + esc(t.title) + "</b> " + esc((t.event_date || "") + " " + (t.start_time || "")) + " · seat " + esc(t.seat || "—") + " · gate " + esc(t.gate || "—") + " · " + esc(t.venue || "") + "</div>").join("") + "</div>"
        + "<div class=\"card\">" + field("Ticket text (paste)", "<textarea id=\"tk-text\" rows=\"5\"></textarea>") + btn("tk-parse", "Parse ticket", "btn-primary")
        + " <label class=\"switch\"><input type=\"checkbox\" id=\"tk-event\" checked><span class=\"switch-track\" aria-hidden=\"true\"></span><span class=\"switch-label\">Also create calendar event (your approval)</span></label> <div id=\"tk-out\"></div></div>";
    },
    meetings: async () => {
      const ms = await api("/api/v2/calendar/meetings");
      return "<div class=\"card\"><h3>Meeting summaries</h3><p class=\"muted\">Extractive summary from your notes — sent to nobody.</p>"
        + (ms.items || []).map((m) => "<div><b>" + esc(m.title) + "</b> (" + esc(m.meeting_date || "") + ")<p>" + esc(m.summary) + "</p><p>Decisions: " + (m.decisions || []).map(esc).join("; ") + "</p><p>Actions: " + (m.action_items || []).map(esc).join("; ") + "</p> <button class=\"btn btn-sm\" data-mt=\"" + m.id + "\">Add actions to Tasks</button></div>").join("") + " <div id=\"mt-out\"></div></div>"
        + "<div class=\"card\">" + field("Title", "<input id=\"mt-title\">") + field("Date", "<input id=\"mt-date\" type=\"date\">")
        + field("Notes (paste)", "<textarea id=\"mt-notes\" rows=\"5\"></textarea>") + btn("mt-make", "Summarise", "btn-primary") + "</div>";
    },
  };
  function bindSection(body) {
    const q = (id) => body.querySelector("#" + id);
    const on = (id, fn) => { const el = q(id); if (el) el.onclick = fn; };
    const reload = () => renderV3(sec);
    on("pr-save", async () => { try { await api("/api/v2/calendar/prayer", { method: "POST", body: JSON.stringify({ prayer_date: q("pr-date").value, fajr: q("pr-fajr").value || null, dhuhr: q("pr-dhuhr").value || null, asr: q("pr-asr").value || null, maghrib: q("pr-maghrib").value || null, isha: q("pr-isha").value || null }) }); toast("Saved."); reload(); } catch (e) { toast(e.message); } });
    on("pr-rem", async () => { try { const r = await api("/api/v2/calendar/prayer/reminder", { method: "POST", body: JSON.stringify({ date: today(), prayer: "maghrib" }) }); q("pr-out").textContent = "Reminder set for " + r.run_at; } catch (e) { toast(e.message); } });
    on("hol-add", async () => { try { await api("/api/v2/calendar/holidays", { method: "POST", body: JSON.stringify({ name: q("hol-name").value, holiday_date: q("hol-date").value, kind: q("hol-kind").value }) }); reload(); } catch (e) { toast(e.message); } });
    on("fam-add", async () => { try { await api("/api/v2/calendar/family", { method: "POST", body: JSON.stringify({ name: q("fam-name").value, relation: q("fam-rel").value, consent: q("fam-consent").checked }) }); reload(); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-fam-del]").forEach((b) => { b.onclick = async () => { if (!confirm("Delete?")) return; try { await api("/api/v2/calendar/family/" + b.getAttribute("data-fam-del"), { method: "DELETE" }); reload(); } catch (e) { toast(e.message); } }; });
    on("link-add", async () => { const uid = Number(q("link-uid").value); if (!uid) { toast("Enter the other user's ID."); return; } try { await api("/api/v2/calendar/family/links", { method: "POST", body: JSON.stringify({ app_user_id: uid, relation: q("link-rel").value }) }); toast("Invite sent — they must accept."); reload(); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-link-accept]").forEach((b) => { b.onclick = async () => { try { await api("/api/v2/calendar/family/links/" + b.getAttribute("data-link-accept") + "/accept", { method: "POST", body: "{}" }); toast("Link accepted."); reload(); } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-link-del]").forEach((b) => { b.onclick = async () => { if (!confirm("Revoke this link?")) return; try { await api("/api/v2/calendar/family/links/" + b.getAttribute("data-link-del"), { method: "DELETE" }); reload(); } catch (e) { toast(e.message); } }; });
    on("gf-find", async () => {
      const ids = q("gf-ids").value.split(",").map((s) => Number(s.trim())).filter(Boolean);
      const dates = q("gf-dates").value.split(",").map((s) => s.trim()).filter(Boolean);
      if (!ids.length || !dates.length) { toast("Enter member IDs and dates."); return; }
      try {
        const d = await api("/api/v2/calendar/group-free", { method: "POST", body: JSON.stringify({ member_user_ids: ids, dates: dates }) });
        const slots = d.free_slots || d.slots || d.common_free || d.results || [];
        const out = q("gf-out");
        out.innerHTML = slots.length ? slots.map((s) => "<div>• " + esc(typeof s === "string" ? s : (s.date || "") + " " + (s.start || "") + "–" + (s.end || "") + (s.members_free ? " (" + s.members_free + ")" : "")) + "</div>").join("") : "<p class=\"muted\">No common free time on those dates — or a member has not accepted the link yet.</p>" + (d.note_en ? "<p class=\"muted\">" + esc(d.note_en) + "</p>" : "");
      } catch (e) { toast(e.message); }
    });
    on("dr-add", async () => { try { await api("/api/v2/calendar/doctors", { method: "POST", body: JSON.stringify({ name: q("dr-name").value, specialty: q("dr-spec").value, fee: Number(q("dr-fee").value) || 0, address: q("dr-addr").value, phone: q("dr-phone").value }) }); reload(); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-doc-del]").forEach((b) => { b.onclick = async () => { if (!confirm("Delete?")) return; try { await api("/api/v2/calendar/doctors/" + b.getAttribute("data-doc-del"), { method: "DELETE" }); reload(); } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-doc-draft]").forEach((b) => { b.onclick = async () => { try { const r = await api("/api/v2/calendar/doctors/" + b.getAttribute("data-doc-draft") + "/appointment-draft", { method: "POST", body: JSON.stringify({ date: q("dr-date").value, start_time: q("dr-time").value, symptoms: q("dr-sym").value }) }); q("doc-out").innerHTML = "<div class=\"card\"><pre>" + esc(JSON.stringify(r.draft, null, 2)) + "</pre><p class=\"muted\">Draft only — approve in AI chat (event_create) or add it from the Calendar page.</p></div>"; } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-rs-draft]").forEach((b) => { b.onclick = async () => { try { const r = await api("/api/v2/calendar/" + b.getAttribute("data-rs-draft") + "/reschedule-draft", { method: "POST", body: JSON.stringify({ reason: "" }) }); const alts = r.alternatives.map((a) => "<button class=\"btn btn-sm\" data-rs-apply=\"" + b.getAttribute("data-rs-draft") + "\" data-d=\"" + a.date + "\" data-t=\"" + a.start_time + "\">" + esc(a.date + " " + a.start_time) + "</button>").join(" "); q("rs-out").innerHTML = "<div class=\"card\"><pre>" + esc(r.draft_message) + "</pre><p>Apply a new time:</p>" + alts + "</div>"; body.querySelectorAll("[data-rs-apply]").forEach((x) => { x.onclick = async () => { try { await api("/api/v2/calendar/" + x.getAttribute("data-rs-apply") + "/reschedule-apply", { method: "POST", body: JSON.stringify({ new_date: x.getAttribute("data-d"), new_time: x.getAttribute("data-t") }) }); toast("Rescheduled."); reload(); } catch (e) { toast(e.message); } }; }); } catch (e) { toast(e.message); } }; });
    on("fes-add", async () => { try { await api("/api/v2/calendar/festivals", { method: "POST", body: JSON.stringify({ festival: q("fes-name").value, year: Number(q("fes-year").value), budget_estimate: Number(q("fes-budget").value) || 0 }) }); reload(); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-fest-item]").forEach((cb) => { cb.onchange = async () => { try { await api("/api/v2/calendar/festivals/" + cb.getAttribute("data-fest-id") + "/items/" + cb.getAttribute("data-fest-item") + "/toggle", { method: "POST", body: "{}" }); } catch (e) { toast(e.message); reload(); } }; });
    on("bal-draft", async () => { try { const r = await api("/api/v2/calendar/balance/rest-draft", { method: "POST", body: JSON.stringify({ date: q("bal-date").value, start_time: q("bal-time").value }) }); q("bal-out").innerHTML = "<div class=\"card\"><pre>" + esc(JSON.stringify(r.draft, null, 2)) + "</pre><p class=\"muted\">Draft only — approve via AI chat (event_create).</p></div>"; } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-lv]").forEach((b) => { b.onclick = async () => { try { const r = await api("/api/v2/calendar/" + b.getAttribute("data-lv") + "/leave-now", { method: "POST", body: JSON.stringify({ travel_minutes: Number(q("lv-travel").value) || 30, rain_extra_minutes: Number(q("lv-rain").value) || 0 }) }); q("lv-out").innerHTML = "<div class=\"card\">Leave by <b>" + esc(r.leave_by) + "</b> on " + esc(r.leave_by_date) + "</div>"; } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-lv-rem]").forEach((b) => { b.onclick = async () => { try { const r = await api("/api/v2/calendar/" + b.getAttribute("data-lv-rem") + "/leave-reminder", { method: "POST", body: JSON.stringify({ travel_minutes: Number(q("lv-travel").value) || 30, rain_extra_minutes: Number(q("lv-rain").value) || 0 }) }); toast("Leave reminder set for " + r.run_at); } catch (e) { toast(e.message); } }; });
    on("sl-save", async () => { try { await api("/api/v2/calendar/sleep", { method: "POST", body: JSON.stringify({ wake_time: q("sl-wake").value, target_hours: Number(q("sl-hours").value) || 8 }) }); reload(); } catch (e) { toast(e.message); } });
    on("sl-rem", async () => { try { const r = await api("/api/v2/calendar/sleep/reminder", { method: "POST", body: JSON.stringify({ date: today() }) }); q("sl-out").textContent = "Reminder set for " + r.run_at; } catch (e) { toast(e.message); } });
    on("tk-parse", async () => { try { const r = await api("/api/v2/calendar/ticket-parse", { method: "POST", body: JSON.stringify({ text: q("tk-text").value }) }); const p = r.parsed; q("tk-out").innerHTML = "<div class=\"card\"><pre>" + esc(JSON.stringify(p, null, 2)) + "</pre><button class=\"btn btn-primary\" id=\"tk-save\">Save ticket" + (q("tk-event").checked ? " + create event" : "") + "</button></div>"; body.querySelector("#tk-save").onclick = async () => { try { await api("/api/v2/calendar/tickets", { method: "POST", body: JSON.stringify({ title: p.title, event_date: p.event_date, start_time: p.start_time, venue: p.venue, seat: p.seat, gate: p.gate, raw_text: q("tk-text").value, create_event: q("tk-event").checked }) }); toast("Saved."); reload(); } catch (e) { toast(e.message); } }; } catch (e) { toast(e.message); } });
    on("mt-make", async () => { try { await api("/api/v2/calendar/meeting-summary", { method: "POST", body: JSON.stringify({ title: q("mt-title").value, meeting_date: q("mt-date").value || null, notes: q("mt-notes").value }) }); reload(); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-mt]").forEach((b) => { b.onclick = async () => { try { const r = await api("/api/v2/calendar/meetings/" + b.getAttribute("data-mt") + "/to-tasks", { method: "POST", body: "{}" }); q("mt-out").textContent = "Created " + r.count + " task(s)."; } catch (e) { toast(e.message); } }; });
  }
})();
