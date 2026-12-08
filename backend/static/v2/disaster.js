'use strict';
/* Disaster help — Category 22, feature 630.
   Preparedness checklist (progress saved), verified emergency numbers
   only (999, 333, 16263, 109, 1098 from numbers.json), user-entered
   shelters (never invented), user's own emergency contacts, disaster
   diary, live rain alert (Open-Meteo, place the user types — never
   guessed). Works offline — all data is local. Photo hero is a real
   Padma River sunset, stored locally (static/img/disaster-hero.jpg). */
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["disaster"] = {
  group_bn: "সকল শ্রেণির মানুষ", group_en: "All People",
  title_bn: "দুর্যোগ সহায়তা", title_en: "Disaster Help", icon: "🌀",
  render: async function (parts) {
    const view = document.getElementById('view');
    const L = {
      bn: {
        sub: "বন্যা ও ঘূর্ণিঝড়ের আগে প্রস্তুতি, জরুরি নম্বর, আশ্রয় ও ডায়েরি — সব আপনার ফোনেই থাকে।",
        checklist: "প্রস্তুতির চেকলিস্ট", numbers: "জরুরি নম্বর (যাচাই করা)",
        contacts: "আমার জরুরি যোগাযোগ", shelters: "আশ্রয়কেন্দ্র (আমার লেখা)",
        diary: "দুর্যোগের ডায়েরি", offline: "অফলাইনে কাজ করে",
        save: "সংরক্ষণ করুন", del: "মুছুন", empty: "এখনো কিছু লেখা হয়নি।",
        saved: "সংরক্ষিত হয়েছে", deleted: "মুছে ফেলা হয়েছে",
        confirmDel: "মুছে ফেলবেন?", title: "শিরোনাম", body: "লেখা",
        addShelter: "আশ্রয় যোগ করুন", addDiary: "ডায়েরি লিখুন",
        date: "তারিখ", name: "নাম", relation: "সম্পর্ক", phone: "ফোন নম্বর",
        loc: "জায়গার বিবরণ (আপনি লিখুন)", capacity: "ধারণক্ষমতা",
        addItem: "নিজের আইটেম যোগ করুন", itemLabel: "আইটেমের নাম",
        progress: "প্রস্তুতি", shelterNote: "আশ্রয়কেন্দ্রের ঠিকানা অ্যাপ বানিয়ে দেয় না — আপনি নিজে যেটা জানেন, সেটাই লিখুন।",
        numbersNote: "শুধু যাচাই করা জাতীয় নম্বর দেখানো হয়েছে। অন্য কোনো নম্বর এখানে বসানো হয়নি।",
        offlineNote: "এই পাতার সব তথ্য আপনার ফোনেই থাকে — ইন্টারনেট ছাড়াই কাজ করে।",
        bag: "জরুরি ব্যাগ", home: "বাড়ি", family: "পরিবার", other: "অন্যান্য",
        rain: "বৃষ্টির সতর্কতা", checkRain: "বৃষ্টি দেখুন"
      },
      en: {
        sub: "Flood and cyclone preparation, emergency numbers, shelters and diary — all on your phone.",
        checklist: "Preparedness checklist", numbers: "Emergency numbers (verified)",
        contacts: "My emergency contacts", shelters: "Shelters (my notes)",
        diary: "Disaster diary", offline: "Works offline",
        save: "Save", del: "Delete", empty: "Nothing written yet.",
        saved: "Saved", deleted: "Deleted",
        confirmDel: "Delete this?", title: "Title", body: "Note",
        addShelter: "Add a shelter", addDiary: "Write a diary entry",
        date: "Date", name: "Name", relation: "Relation", phone: "Phone number",
        loc: "Location notes (you write it)", capacity: "Capacity",
        addItem: "Add your own item", itemLabel: "Item name",
        progress: "Ready", shelterNote: "The app never invents a shelter address — write only the one you know yourself.",
        numbersNote: "Only verified national numbers are shown. No other number has been added here.",
        offlineNote: "Everything on this page lives on your phone — it works without internet.",
        bag: "Emergency bag", home: "Home", family: "Family", other: "Other",
        rain: "Rain alert", checkRain: "Check rain"
      }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    /* CARDKIT (shared card system) + defensive fallback if it failed to load. */
    const K = window.__CARDKIT__ || {
      icon: function (n, s) { return ''; },
      tile: function () { return ''; },
      cardHead: function (i, t, s, c) { return '<div class="crd-head"><div class="crd-head-text"><h3 class="crd-title">' + esc(t) + '</h3>' + (s ? '<div class="crd-sub">' + esc(s) + '</div>' : '') + '</div>' + (c != null && c !== '' ? '<div class="crd-head-side"><span class="badge">' + esc(c) + '</span></div>' : '') + '</div>'; },
      empty: function (i, tx, cta) { return '<div class="crd-empty"><p>' + esc(tx) + '</p>' + (cta || '') + '</div>'; },
      chip: function (tx, k) { return '<span class="chip chip-' + (k || 'neutral') + '">' + esc(tx) + '</span>'; },
      bar: function (p, k) { return '<div class="crd-bar"><i data-w="' + p + '" class="' + (k || '') + '"></i></div>'; }
    };
    const today = () => new Date().toISOString().slice(0, 10);
    const catLabel = (c) => lt(c) || c;
    const CAT_KIT = { bag: 'bag', home: 'home', family: 'users', other: 'archive' };
    function secHead(iconName, text, count) {
      return '<div class="crd-band"><span style="display:inline-grid;place-items:center;width:30px;height:30px;border-radius:9px;background:var(--gold-soft);color:var(--gold);flex-shrink:0">' + K.icon(iconName, 17) + '</span><h2>' + esc(text) + '</h2>' + (count != null ? '<span class="badge">' + esc(String(count)) + '</span>' : '') + '</div>';
    }
    function ringHtml(pct, labelHtml) {
      const p = Math.max(0, Math.min(100, Number(pct) || 0));
      const off = (226.2 * (1 - p / 100)).toFixed(1);
      return '<div class="ring-wrap"><div class="ring"><svg viewBox="0 0 84 84" aria-hidden="true"><circle class="ring-bg" cx="42" cy="42" r="36"></circle><circle data-sweep class="ring-fg" cx="42" cy="42" r="36" stroke-dasharray="226.2" stroke-dashoffset="' + off + '"></circle></svg><span class="ring-val">' + p + '%</span></div><span class="ring-label">' + labelHtml + '</span></div>';
    }
    function fieldRow(label, inner) {
      return '<div class="field"><label>' + esc(label) + '</label>' + inner + '</div>';
    }
    function listHtml(items, fmt, base, ico, ctaLabel, ctaFocus, tint) {
      if (!items.length) {
        const cta = ctaLabel ? '<button type="button" class="btn btn-primary" data-focus="' + ctaFocus + '">' + esc(ctaLabel) + '</button>' : '';
        return K.empty(ico || 'doc', lt('empty'), cta, tint || 'amber');
      }
      return '<div class="crd"><div class="crd-body">' + items.map((it) => '<div class="crd-row">' + fmt(it) +
        '<div class="crd-row-side"><button class="btn btn-danger btn-sm" data-del="' + it.id + '" data-base="' + base + '">' + esc(lt('del')) + '</button></div></div>').join('') + '</div></div>';
    }

    view.innerHTML = '<p class="empty">…</p>';
    let sum, nums, checks, contacts, shelters, diary;
    try {
      [sum, nums, checks, contacts, shelters, diary] = await Promise.all([
        api('/api/v2/disaster/summary'),
        api('/api/v2/disaster/numbers'),
        api('/api/v2/disaster/checklist'),
        api('/api/v2/disaster/contacts?limit=100'),
        api('/api/v2/disaster/shelters?limit=100'),
        api('/api/v2/disaster/diary?limit=100')
      ]);
    } catch (e) {
      view.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>';
      return;
    }

    /* ---- photo hero: Padma River sunset, title + offline note on it ---- */
    let html = '<div style="position:relative;border-radius:18px;overflow:hidden;margin-bottom:16px;box-shadow:var(--shadow-sm)">'
      + '<img src="/static/img/disaster-hero.jpg" alt="" style="display:block;width:100%;height:220px;object-fit:cover;object-position:center 68%">'
      + '<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(24,16,4,0) 28%,rgba(24,16,4,.30) 55%,rgba(24,16,4,.68) 100%)"></div>'
      + '<div style="position:absolute;left:0;right:0;bottom:0;padding:20px 20px 16px;color:#fff">'
      + '<h1 style="color:#fff;margin:0 0 4px;font-size:27px;line-height:1.2">🌀 ' + esc(LANG === 'bn' ? 'দুর্যোগ সহায়তা' : 'Disaster Help') + '</h1>'
      + '<p style="color:rgba(255,255,255,.93);margin:0 0 10px;font-size:14.5px;line-height:1.5">' + esc(lt('sub')) + '</p>'
      + '<span style="display:inline-block;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.38);color:#fff;border-radius:999px;padding:6px 13px;font-size:13px;font-weight:700;line-height:1.55;text-align:left">📶 <strong>' + esc(lt('offline')) + '</strong> — ' + esc(lt('offlineNote')) + '</span>'
      + '</div></div>';

    /* ---- readiness ring (real counts) + your safety net ---- */
    html += '<div class="card" style="display:flex;gap:22px;align-items:center;flex-wrap:wrap">'
      + ringHtml(checks.pct, esc(lt('progress')) + '<br><strong style="color:var(--text)">' + esc(String(checks.pct)) + '% · <span data-count="' + checks.done + '">' + esc(String(checks.done)) + '</span>/<span data-count="' + checks.total + '">' + esc(String(checks.total)) + '</span></strong>')
      + '<div style="flex:1;min-width:200px;display:flex;gap:26px;flex-wrap:wrap">'
      + '<div><div style="font-size:25px;font-weight:800;color:var(--accent-text);line-height:1.1"><span data-count="' + sum.contacts + '">' + esc(String(sum.contacts)) + '</span></div><div class="muted" style="font-size:12.5px;font-weight:700">' + esc(lt('contacts')) + '</div></div>'
      + '<div><div style="font-size:25px;font-weight:800;color:var(--accent-text);line-height:1.1"><span data-count="' + sum.shelters + '">' + esc(String(sum.shelters)) + '</span></div><div class="muted" style="font-size:12.5px;font-weight:700">' + esc(lt('shelters')) + '</div></div>'
      + '<div><div style="font-size:25px;font-weight:800;color:var(--accent-text);line-height:1.1"><span data-count="' + sum.diary_entries + '">' + esc(String(sum.diary_entries)) + '</span></div><div class="muted" style="font-size:12.5px;font-weight:700">' + esc(lt('diary')) + '</div></div>'
      + '</div></div>';

    /* ---- checklist: one designed card per group, real per-group progress ---- */
    html += secHead('list', lt('checklist'));
    html += '<div id="checklist">';
    const cats = ['bag', 'home', 'family', 'other'];
    cats.forEach((c) => {
      const items = (checks.items || []).filter((i) => i.category === c);
      if (!items.length) return;
      const gDone = items.filter((i) => i.done).length;
      const gPct = items.length ? Math.round((gDone / items.length) * 100) : 0;
      html += '<div class="crd">' + K.cardHead(CAT_KIT[c] || 'list', catLabel(c), lt('progress') + ' ' + gDone + '/' + items.length, gPct + '%', 'amber')
        + '<div class="crd-body">' + K.bar(gPct, 'warn');
      items.forEach((it) => {
        html += '<div style="display:flex;gap:10px;align-items:center;padding:6px 0"><label class="switch"><input type="checkbox" data-chk="' + it.id + '"' + (it.done ? ' checked' : '') + '><span class="switch-track" aria-hidden="true"></span><span class="switch-label">' + esc(LANG === 'bn' ? it.label_bn : it.label_en) + '</span></label>' +
          (it.custom ? ' <button class="btn btn-danger btn-sm" data-del="' + it.id + '" data-base="checklist">✕</button>' : '') + '</div>';
      });
      html += '</div></div>';
    });
    html += '</div>';
    html += '<div class="crd">' + K.cardHead('plus', lt('addItem'), null, null, 'amber') + '<div class="crd-body"><form id="f-chk">' + fieldRow(lt('itemLabel'), '<input id="chk-label" type="text" required>') +
      '<button class="btn btn-primary" type="submit">' + esc(lt('addItem')) + '</button></form></div></div>';

    /* ---- rain alert (live Open-Meteo; place typed by the user, never guessed) ---- */
    html += secHead('rain', lt('rain'));
    html += '<div class="crd">' + K.cardHead('rain', lt('rain'), null, null, 'sky') + '<div class="crd-body"><form id="f-rain" style="display:flex;gap:10px;flex-wrap:wrap;align-items:flex-end">'
      + '<div class="field" style="flex:1;min-width:180px;margin:0"><input id="rain-place" type="text" aria-label="' + esc(lt('rain')) + '"></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('checkRain')) + '</button></form>'
      + '<div id="rain-out"></div></div></div>';

    /* ---- numbers: designed cards, tap-to-call, numbers exactly as verified ---- */
    html += secHead('phone', lt('numbers'), (nums.items || []).length) + '<p class="muted">' + esc(lt('numbersNote')) + '</p>';
    html += '<div class="crd-grid">';
    (nums.items || []).forEach((n) => {
      const hot = String(n.number) === '999';
      html += '<div class="crd">' + K.cardHead('phone', LANG === 'bn' ? n.name_bn : n.name_en, n.service_bn || '', null, hot ? 'rose' : 'amber')
        + '<div class="crd-body"><a href="tel:' + esc(n.number) + '" style="font-size:1.6rem;font-weight:800;color:var(--accent-text);text-decoration:none">' + esc(n.number) + '</a></div></div>';
    });
    html += '</div>';

    /* ---- contacts ---- */
    html += secHead('users', lt('contacts'), (contacts.items || []).length);
    html += '<div class="crd">' + K.cardHead('plus', lt('contacts'), null, null, 'amber') + '<div class="crd-body"><form id="f-con">' +
      fieldRow(lt('name'), '<input id="con-name" type="text" required>') +
      '<div class="field-row">' + fieldRow(lt('relation'), '<input id="con-rel" type="text">') + fieldRow(lt('phone'), '<input id="con-phone" type="tel" required>') + '</div>' +
      '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form></div></div>';
    html += '<div id="con-list">' + listHtml(contacts.items || [], (it) =>
      K.tile('user', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(it.name) + ' <span class="muted">' + esc(it.relation || '') + '</span></div>' +
      '<div class="crd-row-s"><a href="tel:' + esc(it.phone) + '" style="color:var(--accent-text);font-weight:700">' + esc(it.phone) + '</a></div></div>', 'contacts', 'users', null, null, 'amber') + '</div>';

    /* ---- shelters ---- */
    html += secHead('home', lt('shelters'), (shelters.items || []).length);
    html += '<div class="crd">' + K.cardHead('plus', lt('addShelter'), lt('shelterNote'), null, 'amber') + '<div class="crd-body"><form id="f-sh">' +
      fieldRow(lt('name'), '<input id="sh-name" type="text" required>') +
      fieldRow(lt('loc'), '<textarea id="sh-loc"></textarea>') +
      fieldRow(lt('capacity'), '<input id="sh-cap" type="text">') +
      '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form></div></div>';
    html += '<div id="sh-list">' + listHtml(shelters.items || [], (it) =>
      K.tile('home', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(it.name) + '</div>' +
      (it.location_notes ? '<div class="crd-row-s">' + esc(it.location_notes) + '</div>' : '') +
      (it.capacity ? '<div class="crd-chips">' + K.chip(it.capacity, 'neutral') + '</div>' : '') + '</div>', 'shelters', 'home', lt('addShelter'), '#sh-name', 'amber') + '</div>';

    /* ---- diary ---- */
    html += secHead('doc', lt('diary'), (diary.items || []).length);
    html += '<div class="crd">' + K.cardHead('plus', lt('addDiary'), null, null, 'amber') + '<div class="crd-body"><form id="f-di">' +
      fieldRow(lt('title'), '<input id="di-title" type="text" required>') +
      fieldRow(lt('date'), '<input id="di-date" type="date" value="' + today() + '">') +
      fieldRow(lt('body'), '<textarea id="di-body"></textarea>') +
      '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form></div></div>';
    html += '<div id="di-list">' + listHtml(diary.items || [], (it) =>
      K.tile('doc', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(it.title) + ' <span class="muted">' + esc(it.diary_date || '') + '</span></div>' +
      (it.body ? '<div class="crd-row-s">' + esc(it.body) + '</div>' : '') + '</div>', 'diary', 'doc', lt('addDiary'), '#di-title', 'amber') + '</div>';

    view.innerHTML = html;

    async function reload() { window.V2PAGES["disaster"].render(parts); }
    async function delItem(base, id) {
      if (!confirm(lt('confirmDel'))) return;
      const path = base === 'checklist' ? '/api/v2/disaster/checklist/' + id : '/api/v2/disaster/' + base + '/' + id;
      await api(path, {method: 'DELETE'});
      toast(lt('deleted')); reload();
    }
    Array.from(view.querySelectorAll('[data-del]')).forEach((b) => {
      b.addEventListener('click', () => delItem(b.getAttribute('data-base'), b.getAttribute('data-del')));
    });
    view.querySelectorAll('[data-focus]').forEach((b) => {
      b.addEventListener('click', () => { const el = view.querySelector(b.getAttribute('data-focus')); if (el) { el.focus(); el.scrollIntoView({ block: 'nearest' }); } });
    });
    Array.from(view.querySelectorAll('[data-chk]')).forEach((c) => {
      c.addEventListener('change', async () => {
        await api('/api/v2/disaster/checklist/' + c.getAttribute('data-chk') + '/toggle', {method: 'POST', body: JSON.stringify({})});
        reload();
      });
    });
    view.querySelector('#f-chk').addEventListener('submit', async (e) => {
      e.preventDefault();
      const label = view.querySelector('#chk-label').value.trim();
      await api('/api/v2/disaster/checklist', {method: 'POST', body: JSON.stringify({label_bn: label, label_en: label, category: 'other'})});
      toast(lt('saved')); reload();
    });
    view.querySelector('#f-rain').addEventListener('submit', async (e) => {
      e.preventDefault();
      const out = view.querySelector('#rain-out');
      const place = view.querySelector('#rain-place').value.trim();
      if (!place) return;
      out.innerHTML = '<p class="muted" style="margin:12px 0 0">…</p>';
      try {
        const d = await api('/api/v2/disaster/rain-alert?place=' + encodeURIComponent(place));
        out.innerHTML = '<div style="margin-top:12px;background:var(--surface-muted);border:1px solid var(--border);border-radius:12px;padding:13px 15px"><strong>' + esc(LANG === 'bn' ? d.message_bn : d.message_en) + '</strong>'
          + '<div class="muted" style="margin-top:6px;font-size:13px">' + esc(d.resolved_as || '') + ' · ' + esc(d.source || '') + '</div></div>';
      } catch (err) {
        out.innerHTML = '<div class="error-box" style="margin-top:12px">' + esc(err.message) + '</div>';
      }
    });
    view.querySelector('#f-con').addEventListener('submit', async (e) => {
      e.preventDefault();
      await api('/api/v2/disaster/contacts', {method: 'POST', body: JSON.stringify({
        name: view.querySelector('#con-name').value, relation: view.querySelector('#con-rel').value,
        phone: view.querySelector('#con-phone').value})});
      toast(lt('saved')); reload();
    });
    view.querySelector('#f-sh').addEventListener('submit', async (e) => {
      e.preventDefault();
      await api('/api/v2/disaster/shelters', {method: 'POST', body: JSON.stringify({
        name: view.querySelector('#sh-name').value, location_notes: view.querySelector('#sh-loc').value,
        capacity: view.querySelector('#sh-cap').value})});
      toast(lt('saved')); reload();
    });
    view.querySelector('#f-di').addEventListener('submit', async (e) => {
      e.preventDefault();
      await api('/api/v2/disaster/diary', {method: 'POST', body: JSON.stringify({
        title: view.querySelector('#di-title').value, body: view.querySelector('#di-body').value,
        diary_date: view.querySelector('#di-date').value || null})});
      toast(lt('saved')); reload();
    });
  }
};
