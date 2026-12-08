'use strict';
/* Documents — notes, drafts, vault, goals & habits (Category 10).
   Drafts are previews only; summaries are extractive; translations
   are word-list drafts. No password is ever stored here. */
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["docs"] = {
  group_bn: "কাজ", group_en: "Work",
  title_bn: "ডকুমেন্ট", title_en: "Documents", icon: "📄",
  render: async function (parts) {
    const L = {
      bn: {
        title: "ডকুমেন্ট", sub: "নোট, ডকুমেন্টের খসড়া, ফাইল ভল্ট, লক্ষ্য ও অভ্যাস — সব লোকাল।",
        notes: "নোট", documents: "ডকুমেন্ট", vault: "ফাইল ভল্ট", goals: "লক্ষ্য ও অভ্যাস", tools: "টুলস",
        briefing: "আজকের ব্রিফিং", newNote: "নতুন নোট", noteTitle: "শিরোনাম", noteBody: "লেখা", tags: "ট্যাগ (কমা দিয়ে)",
        save: "সংরক্ষণ", searchPh: "খুঁজুন…", del: "মুছুন", edit: "এডিট", view: "দেখুন",
        summary: "সারাংশ", actions: "করণীয় তালিকা", noItems: "এখনো কিছু নেই।",
        newDoc: "নতুন ডকুমেন্টের খসড়া", docType: "ধরন", docTitle: "শিরোনাম",
        createDraft: "খসড়া বানান", download: "ডাউনলোড", downloadHtml: "HTML ডাউনলোড",
        draftNote: "খসড়া মাত্র — জমা দেওয়া হয়নি। খালি ঘর [fill in] হিসেবে থাকে।",
        upload: "ফাইল আপলোড (সর্বোচ্চ ৫ MB)", folder: "ফোল্ডার", backup: "ব্যাকআপ ডাউনলোড (ZIP)",
        newGoal: "নতুন লক্ষ্য", target: "লক্ষ্য মান", unit: "একক", progress: "অগ্রগতি",
        update: "আপডেট", newHabit: "নতুন অভ্যাস", checkin: "আজ সম্পন্ন ✓", checked: "আজ সম্পন্ন হয়েছে",
        summariseTool: "লেখার সারাংশ", translateTool: "অনুবাদ (খসড়া)", pdfTool: "PDF সারাংশ",
        focusTool: "ফোকাস টাইমার (পোমোডোরো)", startFocus: "২৫ মিনিট ফোকাস শুরু", startBreak: "৫ মিনিট বিরতি",
        focusTask: "কাজের নাম", timerDone: "সময় শেষ! সেশন সংরক্ষিত হয়েছে।",
        accounts: "অ্যাকাউন্ট তালিকা (পাসওয়ার্ড নয়)", service: "সার্ভিস", username: "ইউজারনেম", hint: "হিন্ট",
        add: "যোগ করুন", noPw: "এখানে কখনো পাসওয়ার্ড রাখা হয় না।",
        leave: "ছুটির হিসাব", leaveType: "ছুটির ধরন", days: "দিন", start: "শুরু", end: "শেষ", reason: "কারণ",
        close: "বন্ধ করুন", extractive: "মূল লেখা থেকে নেওয়া বাক্যের সারাংশ।",
        draftWarn: "শব্দ-তালিকার খসড়া অনুবাদ — ব্যবহারের আগে যাচাই করুন।",
        unreadMail: "অপঠিত মেইল", notesToday: "আজকের নোট", focusToday: "আজকের ফোকাস (মিনিট)",
        habitsPending: "আজকের বাকি অভ্যাস", leavePlanned: "পরিকল্পিত ছুটি (দিন)"
      },
      en: {
        title: "Documents", sub: "Notes, document drafts, file vault, goals & habits — all local.",
        notes: "Notes", documents: "Documents", vault: "File vault", goals: "Goals & habits", tools: "Tools",
        briefing: "Today's briefing", newNote: "New note", noteTitle: "Title", noteBody: "Text", tags: "Tags (comma separated)",
        save: "Save", searchPh: "Search…", del: "Delete", edit: "Edit", view: "View",
        summary: "Summary", actions: "Action items", noItems: "Nothing yet.",
        newDoc: "New document draft", docType: "Type", docTitle: "Title",
        createDraft: "Create draft", download: "Download", downloadHtml: "Download HTML",
        draftNote: "Draft only — not submitted. Empty fields stay as [fill in].",
        upload: "Upload a file (max 5 MB)", folder: "Folder", backup: "Download backup (ZIP)",
        newGoal: "New goal", target: "Target value", unit: "Unit", progress: "Progress",
        update: "Update", newHabit: "New habit", checkin: "Done today ✓", checked: "Done today",
        summariseTool: "Text summary", translateTool: "Translate (draft)", pdfTool: "PDF summary",
        focusTool: "Focus timer (Pomodoro)", startFocus: "Start 25-min focus", startBreak: "5-min break",
        focusTask: "Task name", timerDone: "Time's up! Session saved.",
        accounts: "Account list (not passwords)", service: "Service", username: "Username", hint: "Hint",
        add: "Add", noPw: "No password is ever stored here.",
        leave: "Leave tracking", leaveType: "Leave type", days: "Days", start: "Start", end: "End", reason: "Reason",
        close: "Close", extractive: "Extractive summary — sentences copied from the original text.",
        draftWarn: "Word-list draft translation — verify before using.",
        unreadMail: "Unread mail", notesToday: "Notes today", focusToday: "Focus today (min)",
        habitsPending: "Habits left today", leavePlanned: "Planned leave (days)"
      }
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
    let tab = (parts && parts[0]) || 'notes';
    if (!['notes', 'documents', 'vault', 'goals', 'tools'].includes(tab)) tab = 'notes';

    const DOC_TYPES = {
      letter: ["subject", "to", "body", "name", "date"],
      cv: ["name", "title", "email", "phone", "education", "experience", "skills"],
      cover_letter: ["name", "position", "company", "intro", "body", "email", "phone"],
      application: ["to", "subject", "body", "name", "date"],
      email_draft: ["to", "subject", "body", "name"],
      invoice: ["client", "date", "payment", "due", "items"],
      presentation: ["topic", "audience", "points", "closing"],
      leave_application: ["manager", "leave_type", "start", "end", "days", "reason", "name", "date"],
      tax_checklist: ["name", "year"],
      interview_prep: ["position", "company", "notes"]
    };
    const DOC_LABELS = {
      letter: "Letter / চিঠি", cv: "CV / সিভি", cover_letter: "Cover letter / কভার লেটার",
      application: "Application / আবেদনপত্র", email_draft: "Email draft / ইমেইল খসড়া",
      invoice: "Invoice / ইনভয়েস", presentation: "Presentation outline / প্রেজেন্টেশন খসড়া",
      leave_application: "Leave application / ছুটির আবেদন", tax_checklist: "Tax checklist / কর চেকলিস্ট",
      interview_prep: "Interview prep / ইন্টারভিউ প্রস্তুতি"
    };

    function fileToB64(file) {
      return new Promise((resolve, reject) => {
        const r = new FileReader();
        r.onload = () => resolve(String(r.result).split(',')[1] || '');
        r.onerror = () => reject(new Error('read error'));
        r.readAsDataURL(file);
      });
    }
    function downloadText(filename, content, mime) {
      const blob = new Blob([content], {type: mime || 'text/plain;charset=utf-8'});
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob); a.download = filename; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    }
    function tabsHtml() {
      return '<div class="tabs">' + ['notes', 'documents', 'vault', 'goals', 'tools'].map((t) =>
        '<button class="btn btn-sm' + (tab === t ? ' btn-primary' : '') + '" data-tab="' + t + '">' + esc(lt(t)) + '</button>').join('') + '</div>';
    }
    async function render() {
      let html = '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p><div id="brief"></div>' + tabsHtml() + '<div id="tab-body"><p class="empty">…</p></div>';
      view.innerHTML = html;
      view.querySelectorAll('[data-tab]').forEach((b) => b.addEventListener('click', () => { tab = b.getAttribute('data-tab'); render(); }));
      try {
        const b = await api('/api/v2/docs/briefing');
        view.querySelector('#brief').innerHTML = crdOpen('sun', lt('briefing'), null, null, 'sky') + '<div class="crd-stats">'
          + ckStat(b.unread_mail || 0, lt('unreadMail'))
          + ckStat(b.notes_today || 0, lt('notesToday'))
          + ckStat(b.focus_minutes_today || 0, lt('focusToday'))
          + ckStat((b.habits_pending_today || []).length, lt('habitsPending'))
          + ckStat(b.leave_days_planned || 0, lt('leavePlanned'))
          + '</div>' + crdClose;
      } catch (e) { /* briefing is best-effort */ }
      if (tab === 'notes') await renderNotes();
      else if (tab === 'documents') await renderDocuments();
      else if (tab === 'vault') await renderVault();
      else if (tab === 'goals') await renderGoals();
      else await renderTools();
    }

    /* ---------- notes ---------- */
    async function renderNotes() {
      const body = view.querySelector('#tab-body');
      const d = await api('/api/v2/docs/notes');
      const items = d.items || [];
      body.innerHTML = crdOpen('doc', lt('newNote'), null, items.length, 'sky') +
        '<div class="form-grid form-grid-2"><div class="field"><label>' + esc(lt('noteTitle')) + '</label><input id="n-title"></div>'
        + '<div class="field"><label>' + esc(lt('tags')) + '</label><input id="n-tags"></div></div>'
        + '<div class="field"><label>' + esc(lt('noteBody')) + '</label><textarea id="n-body" rows="4"></textarea></div>'
        + '<button class="btn btn-primary" id="n-save">' + esc(lt('save')) + '</button>' + crdClose +
        '<div class="form-row"><input id="n-q" type="search" placeholder="' + esc(lt('searchPh')) + '"></div>' +
        '<div id="n-list">' + (items.length ? items.map((n) =>
          '<div class="crd-row">' + ckTile('doc', 'sky') + '<div class="crd-row-main"><strong>' + esc(n.title) + '</strong><br><small>' +
          esc(n.tags || '') + ' · ' + esc(fmtDate(n.updated_at || n.created_at)) + '</small><br><span class="muted">' +
          esc((n.body || '').slice(0, 140)) + '</span></div>' +
          '<button class="btn btn-sm btn-outline" data-open="' + n.id + '">' + esc(lt('view')) + '</button>' +
          '<button class="btn btn-sm btn-danger" data-del="' + n.id + '">' + esc(lt('del')) + '</button></div>').join('') :
          ckEmpty('doc', lt('noItems'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'n-title\').focus()">' + esc(lt('newNote')) + '</button>', 'sky')) + '</div>';
      body.querySelector('#n-save').addEventListener('click', async () => {
        try {
          await api('/api/v2/docs/notes', {method: 'POST', body: JSON.stringify({
            title: body.querySelector('#n-title').value, body: body.querySelector('#n-body').value,
            tags: body.querySelector('#n-tags').value})});
          await render();
        } catch (e) { toast(e.message); }
      });
      body.querySelector('#n-q').addEventListener('change', async (e) => {
        const qq = e.target.value.trim();
        const r = qq ? await api('/api/v2/docs/search?q=' + encodeURIComponent(qq)) : null;
        const list = body.querySelector('#n-list');
        if (r) {
          list.innerHTML = (r.notes || []).length ? (r.notes || []).map((n) =>
            '<div class="crd-row">' + ckTile('doc', 'sky') + '<div class="crd-row-main"><strong>' + esc(n.title) + '</strong><br><span class="muted">' +
            esc(n.snippet || '') + '</span></div><button class="btn btn-sm btn-outline" data-open="' + n.id + '">' + esc(lt('view')) + '</button></div>').join('') :
            ckEmpty('doc', lt('noItems'), '', 'sky');
          list.querySelectorAll('[data-open]').forEach((b) => b.addEventListener('click', () => openNote(Number(b.getAttribute('data-open')))));
        } else { await render(); }
      });
      body.querySelectorAll('[data-open]').forEach((b) => b.addEventListener('click', () => openNote(Number(b.getAttribute('data-open')))));
      body.querySelectorAll('[data-del]').forEach((b) => b.addEventListener('click', async () => {
        if (!confirm(lt('del') + '?')) return;
        try { await api('/api/v2/docs/notes/' + b.getAttribute('data-del'), {method: 'DELETE'}); await render(); }
        catch (e) { toast(e.message); }
      }));
    }
    async function openNote(id) {
      try {
        const d = await api('/api/v2/docs/notes/' + id);
        const n = d.item;
        openModal('<h2>' + esc(n.title) + '</h2><p class="muted">' + esc(n.tags || '') + '</p>' +
          '<div class="crd"><div class="crd-body">' + esc(n.body || '') + '</div></div><div id="n-tools"></div>' +
          '<div class="form-row"><button class="btn btn-sm btn-outline" data-act="summary">' + esc(lt('summary')) + '</button>' +
          '<button class="btn btn-sm btn-outline" data-act="actions">' + esc(lt('actions')) + '</button>' +
          '<button class="btn btn-sm btn-ghost" data-act="close">' + esc(lt('close')) + '</button></div>');
        const root = document.querySelector('#modal-root');
        const tools = root.querySelector('#n-tools');
        root.querySelectorAll('[data-act]').forEach((b) => b.addEventListener('click', async () => {
          const act = b.getAttribute('data-act');
          if (act === 'close') { closeModal(); return; }
          try {
            if (act === 'summary') {
              const r = await api('/api/v2/docs/notes/' + id + '/summarise', {method: 'POST', body: JSON.stringify({sentences: 3})});
              tools.innerHTML = '<div class="crd"><div class="crd-body"><b>' + esc(lt('summary')) + '</b><p>' + esc(r.summary || '') + '</p><p class="muted">' + esc(lt('extractive')) + '</p></div></div>';
            } else {
              const r = await api('/api/v2/docs/notes/' + id + '/actions', {method: 'POST', body: '{}'});
              tools.innerHTML = '<div class="crd"><div class="crd-body"><b>' + esc(lt('actions')) + '</b>' +
                ((r.action_items || []).length ? '<ul>' + r.action_items.map((x) => '<li>' + esc(x) + '</li>').join('') + '</ul>' : '<p class="muted">—</p>') + '</div></div>';
            }
          } catch (e) { toast(e.message); }
        }));
      } catch (e) { toast(e.message); }
    }

    /* ---------- documents ---------- */
    async function renderDocuments() {
      const body = view.querySelector('#tab-body');
      const d = await api('/api/v2/docs/documents');
      const items = d.items || [];
      body.innerHTML = crdOpen('doc', lt('newDoc'), lt('draftNote'), null, 'sky') +
        '<label>' + esc(lt('docType')) + '</label><select id="d-type">' +
        Object.keys(DOC_TYPES).map((k) => '<option value="' + k + '">' + esc(DOC_LABELS[k]) + '</option>').join('') + '</select>' +
        '<label>' + esc(lt('docTitle')) + '</label><input id="d-title">' +
        '<div id="d-fields"></div>' +
        '<button class="btn btn-primary" id="d-create">' + esc(lt('createDraft')) + '</button>' + crdClose +
        '<div id="d-list">' + (items.length ? items.map((x) =>
          '<div class="crd-row">' + ckTile('doc', 'sky') + '<div class="crd-row-main"><strong>' + esc(x.title) + '</strong><br><small>' +
          esc(DOC_LABELS[x.doc_type] || x.doc_type) + ' · ' + esc(x.status || '') + ' · ' + esc(fmtDate(x.updated_at || x.created_at)) + '</small></div>' +
          '<button class="btn btn-sm btn-outline" data-open="' + x.id + '">' + esc(lt('view')) + '</button>' +
          '<button class="btn btn-sm btn-danger" data-del="' + x.id + '">' + esc(lt('del')) + '</button></div>').join('') :
          ckEmpty('doc', lt('noItems'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'d-title\').focus()">' + esc(lt('newDoc')) + '</button>', 'sky')) + '</div>';
      function drawFields() {
        const type = body.querySelector('#d-type').value;
        body.querySelector('#d-fields').innerHTML = DOC_TYPES[type].map((f) =>
          '<label>' + esc(f) + '</label>' +
          ((f === 'body' || f === 'education' || f === 'experience' || f === 'skills' || f === 'points' || f === 'items' || f === 'notes' || f === 'intro')
            ? '<textarea data-f="' + f + '" rows="3" placeholder="' + (f === 'items' ? 'desc | 500' : '') + '"></textarea>'
            : '<input data-f="' + f + '">')).join('');
      }
      drawFields();
      body.querySelector('#d-type').addEventListener('change', drawFields);
      body.querySelector('#d-create').addEventListener('click', async () => {
        const type = body.querySelector('#d-type').value;
        const title = body.querySelector('#d-title').value.trim();
        if (!title) { toast(lt('docTitle')); return; }
        const fields = {};
        body.querySelectorAll('[data-f]').forEach((el) => {
          const k = el.getAttribute('data-f');
          const v = el.value.trim();
          if (!v) return;
          if (k === 'points') fields[k] = v.split('\n').map((s) => s.trim()).filter(Boolean);
          else if (k === 'items') fields[k] = v.split('\n').map((s) => {
            const parts = s.split('|');
            return {desc: (parts[0] || '').trim(), amount: Number((parts[1] || '0').replace(/[^0-9.]/g, '')) || 0};
          });
          else fields[k] = v;
        });
        try {
          await api('/api/v2/docs/documents', {method: 'POST', body: JSON.stringify({doc_type: type, title, fields})});
          await render();
        } catch (e) { toast(e.message); }
      });
      body.querySelectorAll('[data-open]').forEach((b) => b.addEventListener('click', () => openDoc(Number(b.getAttribute('data-open')))));
      body.querySelectorAll('[data-del]').forEach((b) => b.addEventListener('click', async () => {
        if (!confirm(lt('del') + '?')) return;
        try { await api('/api/v2/docs/documents/' + b.getAttribute('data-del'), {method: 'DELETE'}); await render(); }
        catch (e) { toast(e.message); }
      }));
    }
    async function openDoc(id) {
      try {
        const d = await api('/api/v2/docs/documents/' + id);
        const x = d.item;
        openModal('<h2>' + esc(x.title) + '</h2><p class="muted">' + esc(DOC_LABELS[x.doc_type] || x.doc_type) + ' · ' + esc(lt('draftNote')) + '</p>' +
          '<div class="crd"><div class="crd-body"><pre style="white-space:pre-wrap">' + esc(x.body || '') + '</pre></div></div>' +
          '<div class="form-row"><button class="btn btn-sm btn-outline" id="dl-txt">' + esc(lt('download')) + '</button>' +
          '<button class="btn btn-sm btn-outline" id="dl-html">' + esc(lt('downloadHtml')) + '</button>' +
          '<button class="btn btn-sm btn-ghost" id="dl-close">' + esc(lt('close')) + '</button></div>');
        const root = document.querySelector('#modal-root');
        root.querySelector('#dl-close').addEventListener('click', closeModal);
        root.querySelector('#dl-txt').addEventListener('click', async () => {
          const r = await api('/api/v2/docs/documents/' + id + '/download?format=text');
          downloadText(r.filename, r.content, 'text/plain');
        });
        root.querySelector('#dl-html').addEventListener('click', async () => {
          const r = await api('/api/v2/docs/documents/' + id + '/download?format=html');
          downloadText(r.filename, r.content, 'text/html');
        });
      } catch (e) { toast(e.message); }
    }

    /* ---------- vault ---------- */
    async function renderVault() {
      const body = view.querySelector('#tab-body');
      const d = await api('/api/v2/docs/vault');
      const items = d.items || [];
      body.innerHTML = crdOpen('upload', lt('upload'), null, items.length, 'sky') +
        '<input id="v-file" type="file">' +
        '<input id="v-folder" placeholder="' + esc(lt('folder')) + '" value="general">' +
        '<input id="v-tags" placeholder="' + esc(lt('tags')) + '">' +
        '<button class="btn btn-primary" id="v-up">' + esc(lt('upload')) + '</button> ' +
        '<button class="btn btn-outline" id="v-backup">' + esc(lt('backup')) + '</button>' + crdClose +
        '<div id="v-list">' + (items.length ? items.map((f) =>
          '<div class="crd-row">' + ckTile('folder', 'sky') + '<div class="crd-row-main"><strong>' + esc(f.filename) + '</strong><br><small>' +
          esc(f.folder || '') + ' · ' + esc(f.mime_kind || '') + ' · ' + Number(f.size || 0).toLocaleString() + ' B · ' +
          esc(fmtDate(f.created_at)) + '</small></div>' +
          '<a class="btn btn-sm btn-outline" href="' + esc(f.stored_url) + '" target="_blank" rel="noopener">' + esc(lt('download')) + '</a>' +
          '<button class="btn btn-sm btn-danger" data-del="' + f.id + '">' + esc(lt('del')) + '</button></div>').join('') :
          ckEmpty('folder', lt('noItems'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'v-file\').focus()">' + esc(lt('upload')) + '</button>', 'sky')) + '</div>';
      body.querySelector('#v-up').addEventListener('click', async () => {
        const file = body.querySelector('#v-file').files[0];
        if (!file) { toast(lt('upload')); return; }
        try {
          const b64 = await fileToB64(file);
          await api('/api/v2/docs/vault/upload', {method: 'POST', body: JSON.stringify({
            filename: file.name, data_b64: b64,
            folder: body.querySelector('#v-folder').value.trim() || 'general',
            tags: body.querySelector('#v-tags').value.trim()})});
          await render();
        } catch (e) { toast(e.message); }
      });
      body.querySelector('#v-backup').addEventListener('click', async () => {
        try {
          const r = await api('/api/v2/docs/vault/export', {method: 'POST', body: '{}'});
          const a = document.createElement('a');
          a.href = r.url; a.download = 'vault-backup.zip'; a.target = '_blank'; a.click();
        } catch (e) { toast(e.message); }
      });
      body.querySelectorAll('[data-del]').forEach((b) => b.addEventListener('click', async () => {
        if (!confirm(lt('del') + '?')) return;
        try { await api('/api/v2/docs/vault/' + b.getAttribute('data-del'), {method: 'DELETE'}); await render(); }
        catch (e) { toast(e.message); }
      }));
    }

    /* ---------- goals & habits ---------- */
    async function renderGoals() {
      const body = view.querySelector('#tab-body');
      const g = await api('/api/v2/docs/goals');
      const hb = await api('/api/v2/docs/habits');
      const lv = await api('/api/v2/docs/leave');
      const ac = await api('/api/v2/docs/accounts');
      body.innerHTML =
        crdOpen('target', lt('newGoal'), null, (g.items || []).length, 'sky') +
        '<div class="form-row"><input id="g-title" placeholder="' + esc(lt('newGoal')) + '">' +
        '<input id="g-target" type="number" min="0" placeholder="' + esc(lt('target')) + '">' +
        '<input id="g-unit" placeholder="' + esc(lt('unit')) + '">' +
        '<button class="btn btn-primary" id="g-add">' + esc(lt('add')) + '</button></div>' +
        ((g.items || []).map((x) => '<div class="crd-row">' + ckTile('target', 'sky') + '<div class="crd-row-main"><strong>' + esc(x.title) + '</strong><br><small>' +
          esc(lt('progress')) + ': ' + x.progress_value + ' / ' + x.target_value + ' ' + esc(x.unit || '') + '</small>' + ckBar(x.target_value ? Math.min(100, Math.round((x.progress_value / x.target_value) * 100)) : 0, x.target_value && x.progress_value >= x.target_value ? 'ok' : '') + '</div>' +
          '<input type="number" min="0" style="width:90px" id="gp-' + x.id + '" value="' + x.progress_value + '">' +
          '<button class="btn btn-sm btn-outline" data-gp="' + x.id + '">' + esc(lt('update')) + '</button>' +
          '<button class="btn btn-sm btn-danger" data-gdel="' + x.id + '">✕</button></div>').join('') || ckEmpty('target', lt('noItems'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'g-title\').focus()">' + esc(lt('newGoal')) + '</button>', 'sky')) + crdClose +
        crdOpen('flame', lt('newHabit'), null, (hb.items || []).length, 'sky') +
        '<div class="form-row"><input id="h-title" placeholder="' + esc(lt('newHabit')) + '">' +
        '<button class="btn btn-primary" id="h-add">' + esc(lt('add')) + '</button></div>' +
        ((hb.items || []).map((x) => '<div class="crd-row">' + ckTile('flame', 'sky') + '<div class="crd-row-main"><strong>' + esc(x.title) + '</strong><br><small>' +
          (x.checks_7d || 0) + '/7</small>' + ckBar(Math.min(100, Math.round(((x.checks_7d || 0) / 7) * 100)), x.checked_today ? 'ok' : '') + '</div>' +
          (x.checked_today ? '<span class="badge">' + esc(lt('checked')) + '</span>'
            : '<button class="btn btn-sm btn-outline" data-hc="' + x.id + '">' + esc(lt('checkin')) + '</button>') +
          '<button class="btn btn-sm btn-danger" data-hdel="' + x.id + '">✕</button></div>').join('') || ckEmpty('flame', lt('noItems'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'h-title\').focus()">' + esc(lt('newHabit')) + '</button>', 'sky')) + crdClose +
        crdOpen('calendar', lt('leave'), null, (lv.items || []).length, 'sky') +
        '<div class="form-row"><select id="l-type"><option value="casual">casual</option><option value="sick">sick</option><option value="annual">annual</option><option value="other">other</option></select>' +
        '<input id="l-days" type="number" min="0" placeholder="' + esc(lt('days')) + '">' +
        '<input id="l-start" type="date"><input id="l-end" type="date">' +
        '<input id="l-reason" placeholder="' + esc(lt('reason')) + '">' +
        '<button class="btn btn-primary" id="l-add">' + esc(lt('add')) + '</button></div>' +
        ((lv.items || []).map((x) => '<div class="crd-row">' + ckTile('calendar', 'sky') + '<div class="crd-row-main"><strong>' + esc(x.leave_type) + ' — ' + x.days + ' ' + esc(lt('days')) + '</strong><br><small>' +
          esc(x.start_date || '') + ' → ' + esc(x.end_date || '') + ' · ' + esc(x.reason || '') + ' · ' + esc(x.status || '') + '</small></div>' +
          '<button class="btn btn-sm btn-danger" data-ldel="' + x.id + '">✕</button></div>').join('') || ckEmpty('calendar', lt('noItems'), '', 'sky')) + crdClose +
        crdOpen('lock', lt('accounts'), lt('noPw'), (ac.items || []).length, 'sky') +
        '<div class="form-row"><input id="a-service" placeholder="' + esc(lt('service')) + '">' +
        '<input id="a-user" placeholder="' + esc(lt('username')) + '">' +
        '<input id="a-hint" placeholder="' + esc(lt('hint')) + '">' +
        '<button class="btn btn-primary" id="a-add">' + esc(lt('add')) + '</button></div>' +
        ((ac.items || []).map((x) => '<div class="crd-row">' + ckTile('lock', 'sky') + '<div class="crd-row-main"><strong>' + esc(x.service) + '</strong><br><small>' +
          esc(x.username || '') + ' · ' + esc(x.hint || '') + '</small></div>' +
          '<button class="btn btn-sm btn-danger" data-adel="' + x.id + '">✕</button></div>').join('') || ckEmpty('lock', lt('noItems'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'a-service\').focus()">' + esc(lt('accounts')) + '</button>', 'sky')) + crdClose;
      body.querySelector('#g-add').addEventListener('click', async () => {
        try { await api('/api/v2/docs/goals', {method: 'POST', body: JSON.stringify({title: body.querySelector('#g-title').value, target_value: Number(body.querySelector('#g-target').value) || 0, unit: body.querySelector('#g-unit').value})}); await render(); }
        catch (e) { toast(e.message); }
      });
      body.querySelectorAll('[data-gp]').forEach((b) => b.addEventListener('click', async () => {
        const id = b.getAttribute('data-gp');
        try { await api('/api/v2/docs/goals/' + id + '/progress', {method: 'POST', body: JSON.stringify({progress_value: Number(body.querySelector('#gp-' + id).value) || 0})}); await render(); }
        catch (e) { toast(e.message); }
      }));
      body.querySelectorAll('[data-gdel]').forEach((b) => b.addEventListener('click', async () => {
        try { await api('/api/v2/docs/goals/' + b.getAttribute('data-gdel'), {method: 'DELETE'}); await render(); } catch (e) { toast(e.message); }
      }));
      body.querySelector('#h-add').addEventListener('click', async () => {
        try { await api('/api/v2/docs/habits', {method: 'POST', body: JSON.stringify({title: body.querySelector('#h-title').value})}); await render(); }
        catch (e) { toast(e.message); }
      });
      body.querySelectorAll('[data-hc]').forEach((b) => b.addEventListener('click', async () => {
        try { await api('/api/v2/docs/habits/' + b.getAttribute('data-hc') + '/checkin', {method: 'POST', body: '{}'}); await render(); }
        catch (e) { toast(e.message); }
      }));
      body.querySelectorAll('[data-hdel]').forEach((b) => b.addEventListener('click', async () => {
        try { await api('/api/v2/docs/habits/' + b.getAttribute('data-hdel'), {method: 'DELETE'}); await render(); } catch (e) { toast(e.message); }
      }));
      body.querySelector('#l-add').addEventListener('click', async () => {
        try { await api('/api/v2/docs/leave', {method: 'POST', body: JSON.stringify({leave_type: body.querySelector('#l-type').value, days: Number(body.querySelector('#l-days').value) || 0, start_date: body.querySelector('#l-start').value || undefined, end_date: body.querySelector('#l-end').value || undefined, reason: body.querySelector('#l-reason').value})}); await render(); }
        catch (e) { toast(e.message); }
      });
      body.querySelectorAll('[data-ldel]').forEach((b) => b.addEventListener('click', async () => {
        try { await api('/api/v2/docs/leave/' + b.getAttribute('data-ldel'), {method: 'DELETE'}); await render(); } catch (e) { toast(e.message); }
      }));
      body.querySelector('#a-add').addEventListener('click', async () => {
        try { await api('/api/v2/docs/accounts', {method: 'POST', body: JSON.stringify({service: body.querySelector('#a-service').value, username: body.querySelector('#a-user').value, hint: body.querySelector('#a-hint').value})}); await render(); }
        catch (e) { toast(e.message); }
      });
      body.querySelectorAll('[data-adel]').forEach((b) => b.addEventListener('click', async () => {
        try { await api('/api/v2/docs/accounts/' + b.getAttribute('data-adel'), {method: 'DELETE'}); await render(); } catch (e) { toast(e.message); }
      }));
    }

    /* ---------- tools ---------- */
    async function renderTools() {
      const body = view.querySelector('#tab-body');
      body.innerHTML =
        crdOpen('doc', lt('summariseTool'), lt('extractive'), null, 'sky') +
        '<textarea id="t-text" rows="5" placeholder="…"></textarea>' +
        '<button class="btn btn-primary" id="t-sum">' + esc(lt('summary')) + '</button><div id="t-sum-out"></div>' + crdClose +
        crdOpen('globe', lt('translateTool'), lt('draftWarn'), null, 'sky') +
        '<textarea id="tr-text" rows="3" placeholder="…"></textarea>' +
        '<button class="btn btn-primary" id="tr-go">' + esc(lt('translateTool')) + '</button><div id="tr-out"></div>' + crdClose +
        crdOpen('doc', lt('pdfTool'), lt('extractive'), null, 'sky') +
        '<input id="pdf-file" type="file" accept=".pdf">' +
        '<button class="btn btn-primary" id="pdf-go">' + esc(lt('summary')) + '</button><div id="pdf-out"></div>' + crdClose +
        crdOpen('clock', lt('focusTool'), null, null, 'sky') +
        '<div class="form-row"><input id="f-task" placeholder="' + esc(lt('focusTask')) + '">' +
        '<button class="btn btn-primary" id="f-start">' + esc(lt('startFocus')) + '</button>' +
        '<button class="btn btn-outline" id="f-break">' + esc(lt('startBreak')) + '</button></div>' +
        '<div id="f-clock" style="font-size:28px;font-weight:700">25:00</div>' + crdClose;
      let timer = null;
      function startTimer(mins, kind) {
        if (timer) clearInterval(timer);
        let left = mins * 60;
        const clock = body.querySelector('#f-clock');
        const task = body.querySelector('#f-task').value.trim();
        const tick = () => {
          const mm = String(Math.floor(left / 60)).padStart(2, '0');
          const ss = String(left % 60).padStart(2, '0');
          clock.textContent = mm + ':' + ss;
          if (left <= 0) {
            clearInterval(timer); timer = null;
            toast(lt('timerDone'));
            api('/api/v2/docs/focus', {method: 'POST', body: JSON.stringify({task, minutes: mins, kind})}).catch(() => {});
            return;
          }
          left -= 1;
        };
        tick(); timer = setInterval(tick, 1000);
      }
      body.querySelector('#f-start').addEventListener('click', () => startTimer(25, 'focus'));
      body.querySelector('#f-break').addEventListener('click', () => startTimer(5, 'break'));
      body.querySelector('#t-sum').addEventListener('click', async () => {
        const text = body.querySelector('#t-text').value.trim();
        if (!text) return;
        try {
          const r = await api('/api/v2/docs/summarise', {method: 'POST', body: JSON.stringify({text, sentences: 3})});
          body.querySelector('#t-sum-out').innerHTML = '<p>' + esc(r.summary || '') + '</p><p class="muted">' + esc(lt('extractive')) + '</p>';
        } catch (e) { toast(e.message); }
      });
      body.querySelector('#tr-go').addEventListener('click', async () => {
        const text = body.querySelector('#tr-text').value.trim();
        if (!text) return;
        try {
          const r = await api('/api/v2/docs/translate', {method: 'POST', body: JSON.stringify({text})});
          body.querySelector('#tr-out').innerHTML = '<p>' + esc(r.draft || '') + '</p><p class="muted">' + esc(lt('draftWarn')) + '</p>';
        } catch (e) { toast(e.message); }
      });
      body.querySelector('#pdf-go').addEventListener('click', async () => {
        const file = body.querySelector('#pdf-file').files[0];
        if (!file) return;
        try {
          const b64 = await fileToB64(file);
          const r = await api('/api/v2/docs/pdf/summarise', {method: 'POST', body: JSON.stringify({filename: file.name, data_b64: b64, sentences: 5})});
          body.querySelector('#pdf-out').innerHTML = '<p>' + esc(r.summary || '') + '</p><p class="muted">' + esc(lt('extractive')) + '</p>';
        } catch (e) { toast(e.message); }
      });
    }
    await render();
    if (window.V2_docs_v3) await window.V2_docs_v3(document.getElementById('view'));
  }
};

/* v3 additions — features 227, 229, 232, 235. */
window.V2_docs_v3 = async function (view) {
  const L = {
    bn: { t: "নতুন: মিটিং, অগ্রাধিকার, স্প্রেডশিট ও ক্লায়েন্ট",
      meetings: "মিটিং সময়সূচি (খসড়া)", freeSlots: "ফাঁকা সময় খুঁজুন", date: "তারিখ",
      minutes: "মিনিট", start: "শুরু", end: "শেষ", title: "শিরোনাম", guests: "অতিথি",
      agenda: "এজেন্ডা", add: "যোগ করুন", save: "সংরক্ষণ", del: "মুছুন", remind: "রিমাইন্ডার", cancel: "বাতিল",
      conflict: "সংঘর্ষ", draftNote: "খসড়া মাত্র — কাউকে আমন্ত্রণ পাঠানো হয় না।",
      prio: "কাজের অগ্রাধিকার", plan: "আজকের পরিকল্পনা দেখুন", importance: "গুরুত্ব (১–৫)",
      urgency: "জরুরি (১–৫)", due: "শেষ তারিখ", category: "ধরন", status: "অবস্থা",
      subtasks: "ছোট ধাপ (প্রতি লাইনে একটি)", rollover: "আগামীকাল নিন", score: "স্কোর",
      sheets: "স্প্রেডশিট", sheetName: "শিটের নাম", kind: "ধরন", addRow: "সারি যোগ করুন",
      label: "বিবরণ", amount: "পরিমাণ (৳)", source: "উৎস (বিকাশ/নগদ/ব্যাংক)",
      summary: "হিসাব দেখুন", export: "CSV ডাউনলোড", total: "মোট", emptyRows: "খালি ঘর",
      outliers: "অস্বাভাবিক সংখ্যা", clients: "ফ্রিল্যান্স ক্লায়েন্ট", clientName: "ক্লায়েন্টের নাম",
      platform: "প্ল্যাটফর্ম", project: "প্রকল্প", budget: "বাজেট (৳)", deadline: "ডেডলাইন",
      contact: "যোগাযোগ", notes: "নোট", task: "কাজের ধাপ", waiting: "পেমেন্ট বাকি",
      noData: "এখনো কোনো তথ্য নেই।", saved: "সংরক্ষিত হয়েছে।", ownNote: "সব অঙ্ক ও তারিখ আপনার নিজের লেখা।",
      sig: "স্বাক্ষর (ই-সাইন খসড়া)", sigTitle: "ডকুমেন্টের শিরোনাম", signerName: "স্বাক্ষরকারীর নাম", signerRole: "ভূমিকা",
      signerEmail: "ইমেইল", pageNo: "পৃষ্ঠা নম্বর", position: "অবস্থান (যেমন: নিচে ডানে)", docId: "ডকুমেন্ট ID (যদি থাকে)",
      sign: "স্বাক্ষর করুন", clear: "মুছে ফেলুন", signed: "স্বাক্ষরিত", pending: "অপেক্ষমাণ", drawHere: "এখানে আঙুল/মাউস দিয়ে স্বাক্ষর আঁকুন" },
    en: { t: "New: Meetings, Priorities, Spreadsheets & Clients",
      meetings: "Meeting Scheduling (drafts)", freeSlots: "Find free slots", date: "Date",
      minutes: "Minutes", start: "Start", end: "End", title: "Title", guests: "Guests",
      agenda: "Agenda", add: "Add", save: "Save", del: "Delete", remind: "Reminder", cancel: "Cancel",
      conflict: "Conflict", draftNote: "Drafts only — no invitation is ever sent.",
      prio: "Task Prioritisation", plan: "Show today's plan", importance: "Importance (1–5)",
      urgency: "Urgency (1–5)", due: "Due date", category: "Category", status: "Status",
      subtasks: "Sub-steps (one per line)", rollover: "Move to tomorrow", score: "Score",
      sheets: "Spreadsheets", sheetName: "Sheet name", kind: "Type", addRow: "Add row",
      label: "Label", amount: "Amount (৳)", source: "Source (bKash/Nagad/bank)",
      summary: "Show summary", export: "Download CSV", total: "Total", emptyRows: "Empty cells",
      outliers: "Unusual values", clients: "Freelance Clients", clientName: "Client name",
      platform: "Platform", project: "Project", budget: "Budget (৳)", deadline: "Deadline",
      contact: "Contact", notes: "Notes", task: "Delivery step", waiting: "Payment waiting",
      noData: "No data yet.", saved: "Saved.", ownNote: "All figures and dates are your own entries.",
      sig: "Signatures (e-sign drafts)", sigTitle: "Document title", signerName: "Signer name", signerRole: "Role",
      signerEmail: "Email", pageNo: "Page no.", position: "Position (e.g. bottom right)", docId: "Document ID (if any)",
      sign: "Sign", clear: "Clear", signed: "Signed", pending: "Pending", drawHere: "Draw your signature here with finger/mouse" }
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
  const csrf = async () => { try { if (typeof ensureCsrf === 'function') await ensureCsrf(); } catch (e) {} };
  const post = async (p, b, m) => { await csrf(); return api(p, { method: m || 'POST', body: JSON.stringify(b || {}) }); };
  const put = async (p, b) => { await csrf(); return api(p, { method: 'PUT', body: JSON.stringify(b || {}) }); };
  const del = async (p) => { await csrf(); return api(p, { method: 'DELETE' }); };
  const box = document.createElement('div');
  box.id = 'v3-docs';
  view.appendChild(box);
  const V3_META = {};
  const card = (t, sub, inner) => { const m = V3_META[t] || {}; return crdOpen(m.ic || 'doc', t, sub, m.n, 'sky') + inner + crdClose; };
  const inp = (id, label, type, extra) => '<div class="field"><label>' + esc(label) + '</label><input id="' + id + '" type="' + (type || 'text') + '" ' + (extra || '') + '></div>';
  const sel = (id, label, opts) => '<div class="field"><label>' + esc(label) + '</label><select id="' + id + '">' + opts.map((o) => '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>').join('') + '</select></div>';
  const ta = (id, label, rows) => '<div class="field"><label>' + esc(label) + '</label><textarea id="' + id + '" rows="' + (rows || 2) + '"></textarea></div>';
  const val = (id) => { const el = box.querySelector('#' + id); return el ? el.value.trim() : ''; };

  async function renderAll() {
    let html = '<div class="crd-band"><h2>' + esc(lt('t')) + '</h2></div><p class="muted">' + esc(lt('ownNote')) + '</p>';
    // --- 227 meetings ---
    let mtg = [];
    try { mtg = (await api('/api/v2/docs/meetings')).items || []; } catch (e) {}
    V3_META[lt('meetings')] = { ic: 'calendar', n: mtg.length };
    html += card(lt('meetings'), lt('draftNote'),
      '<div class="field-row">' + inp('mt-title', lt('title')) + inp('mt-date', lt('date'), 'date') + '</div>'
      + '<div class="field-row">' + inp('mt-start', lt('start'), 'time') + inp('mt-end', lt('end'), 'time') + '</div>'
      + inp('mt-guests', lt('guests')) + ta('mt-agenda', lt('agenda'))
      + '<button class="btn btn-primary btn-sm" id="mt-add">' + esc(lt('add')) + '</button> '
      + '<div class="field-row" style="margin-top:10px">' + inp('fs-date', lt('date'), 'date') + inp('fs-min', lt('minutes'), 'number', 'value="30"') + '</div>'
      + '<button class="btn btn-sm btn-outline" id="fs-go">' + esc(lt('freeSlots')) + '</button> <span id="fs-out"></span>'
      + '<div id="mt-list">' + (mtg.length ? mtg.map((m) => '<p><strong>' + esc(m.title) + '</strong> — ' + esc(m.meeting_date) + ' ' + esc(m.start_time) + '–' + esc(m.end_time)
        + ' <button class="btn btn-sm btn-outline" data-mt-remind="' + m.id + '">' + esc(lt('remind')) + '</button>'
        + ' <button class="btn btn-sm btn-danger" data-mt-del="' + m.id + '">' + esc(lt('del')) + '</button></p>').join('') : ckEmpty('doc', lt('noData'), '', 'sky')) + '</div>');
    // --- 229 priorities ---
    let pr = [];
    try { pr = (await api('/api/v2/docs/priorities')).items || []; } catch (e) {}
    V3_META[lt('prio')] = { ic: 'target', n: pr.length };
    html += card(lt('prio'), '',
      '<div class="field-row">' + inp('pr-title', lt('title')) + sel('pr-cat', lt('category'), [['work', 'Work / কাজ'], ['study', 'Study / পড়াশোনা'], ['personal', 'Personal / ব্যক্তিগত'], ['other', 'Other / অন্যান্য']]) + '</div>'
      + '<div class="field-row">' + inp('pr-imp', lt('importance'), 'number', 'min="1" max="5" value="3"') + inp('pr-urg', lt('urgency'), 'number', 'min="1" max="5" value="3"') + inp('pr-due', lt('due'), 'date') + '</div>'
      + ta('pr-sub', lt('subtasks'))
      + '<button class="btn btn-primary btn-sm" id="pr-add">' + esc(lt('add')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="pr-plan">' + esc(lt('plan')) + '</button><div id="pr-plan-out"></div>'
      + '<div id="pr-list">' + (pr.length ? pr.map((p) => '<p><strong>' + esc(p.title) + '</strong> — ' + esc(lt('score')) + ' ' + esc(String(p.score)) + ' · ' + esc(p.due_date || '—')
        + ' <button class="btn btn-sm btn-outline" data-pr-roll="' + p.id + '">' + esc(lt('rollover')) + '</button>'
        + ' <button class="btn btn-sm btn-danger" data-pr-del="' + p.id + '">' + esc(lt('del')) + '</button></p>').join('') : ckEmpty('doc', lt('noData'), '', 'sky')) + '</div>');
    // --- 232 sheets ---
    let sh = [];
    try { sh = (await api('/api/v2/docs/sheets')).items || []; } catch (e) {}
    V3_META[lt('sheets')] = { ic: 'grid', n: sh.length };
    html += card(lt('sheets'), lt('ownNote'),
      '<div class="field-row">' + inp('sh-name', lt('sheetName')) + sel('sh-kind', lt('kind'), [['expense', 'Expense / খরচ'], ['income', 'Income / আয়'], ['sales', 'Sales / বিক্রি'], ['attendance', 'Attendance / হাজিরা'], ['other', 'Other / অন্যান্য']]) + '</div>'
      + '<button class="btn btn-primary btn-sm" id="sh-add">' + esc(lt('add')) + '</button>'
      + '<div id="sh-list">' + (sh.length ? sh.map((s) => '<p><strong>' + esc(s.name) + '</strong> (' + esc(s.kind) + ') — ' + esc(String(s.row_count || 0)) + ' rows · ' + esc(lt('total')) + ' ' + esc(fmtMoney(s.total || 0))
        + ' <button class="btn btn-sm btn-outline" data-sh-sum="' + s.id + '">' + esc(lt('summary')) + '</button>'
        + ' <button class="btn btn-sm btn-outline" data-sh-exp="' + s.id + '">' + esc(lt('export')) + '</button>'
        + ' <button class="btn btn-sm btn-danger" data-sh-del="' + s.id + '">' + esc(lt('del')) + '</button></p>'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('label')) + '</label><input data-sh-label="' + s.id + '"></div>'
        + '<div class="field"><label>' + esc(lt('amount')) + '</label><input type="number" step="0.01" data-sh-amt="' + s.id + '"></div>'
        + '<div class="field"><label>' + esc(lt('source')) + '</label><input data-sh-src="' + s.id + '"></div>'
        + '<button class="btn btn-sm btn-outline" data-sh-row="' + s.id + '">' + esc(lt('addRow')) + '</button></div>'
        + '<div id="sh-sum-' + s.id + '"></div>').join('') : ckEmpty('doc', lt('noData'), '', 'sky')) + '</div>');
    // --- 235 clients ---
    let cl = [], cs = {};
    try { cl = (await api('/api/v2/docs/clients')).items || []; cs = await api('/api/v2/docs/clients/summary'); } catch (e) {}
    V3_META[lt('clients')] = { ic: 'briefcase', n: cl.length };
    html += card(lt('clients'), lt('ownNote') + ' ' + lt('waiting') + ': ' + esc(fmtMoney(cs.waiting_payment_user_entered || 0)),
      '<div class="field-row">' + inp('cl-name', lt('clientName')) + sel('cl-plat', lt('platform'), [['fiverr', 'Fiverr'], ['upwork', 'Upwork'], ['direct', 'Direct / সরাসরি'], ['other', 'Other / অন্যান্য']]) + '</div>'
      + '<div class="field-row">' + inp('cl-proj', lt('project')) + inp('cl-budget', lt('budget'), 'number', 'step="0.01"') + inp('cl-dead', lt('deadline'), 'date') + '</div>'
      + inp('cl-contact', lt('contact')) + ta('cl-notes', lt('notes'))
      + '<button class="btn btn-primary btn-sm" id="cl-add">' + esc(lt('add')) + '</button>'
      + '<div id="cl-list">' + (cl.length ? cl.map((c) => '<p><strong>' + esc(c.name) + '</strong> (' + esc(c.platform) + ') — ' + esc(c.project) + ' · ' + esc(fmtMoney(c.budget || 0)) + ' · ' + esc(c.deadline || '—') + ' · ' + esc(c.status)
        + ' <button class="btn btn-sm btn-outline" data-cl-remind="' + c.id + '">' + esc(lt('remind')) + '</button>'
        + ' <button class="btn btn-sm btn-danger" data-cl-del="' + c.id + '">' + esc(lt('del')) + '</button></p>'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('task')) + '</label><input data-cl-task="' + c.id + '"></div>'
        + '<button class="btn btn-sm btn-outline" data-cl-task-add="' + c.id + '">' + esc(lt('add')) + '</button></div>').join('') : ckEmpty('doc', lt('noData'), '', 'sky')) + '</div>');
    // --- signatures (e-sign drafts) ---
    let sg = [];
    try { sg = (await api('/api/v2/docs/signatures')).items || []; } catch (e) {}
    V3_META[lt('sig')] = { ic: 'edit', n: sg.length };
    html += card(lt('sig'), lt('draftNote'),
      '<div class="field-row">' + inp('sg-title', lt('sigTitle')) + inp('sg-name', lt('signerName')) + '</div>'
      + '<div class="field-row">' + inp('sg-role', lt('signerRole')) + inp('sg-email', lt('signerEmail')) + '</div>'
      + '<div class="field-row">' + inp('sg-page', lt('pageNo'), 'number', 'value="1"') + inp('sg-pos', lt('position')) + inp('sg-doc', lt('docId'), 'number') + '</div>'
      + ta('sg-note', lt('notes'))
      + '<button class="btn btn-primary btn-sm" id="sg-add">' + esc(lt('add')) + '</button>'
      + '<div id="sg-list">' + (sg.length ? sg.map((s) => '<p><strong>' + esc(s.title) + '</strong> — ' + esc(s.signer_name || '') + ' (' + esc(s.signer_role || '') + ') · ' + esc(s.status || lt('pending')) + ' · ' + esc(lt('pageNo')) + ' ' + esc(String(s.page_no || 1))
        + (s.status !== 'signed' ? ' <button class="btn btn-sm btn-primary" data-sg-sign="' + s.id + '">' + esc(lt('sign')) + '</button>' : ' ✓')
        + ' <button class="btn btn-sm btn-danger" data-sg-del="' + s.id + '">' + esc(lt('del')) + '</button></p>').join('') : ckEmpty('doc', lt('noData'), '', 'sky')) + '</div>');
    box.innerHTML = html;
    box.querySelector('#mt-add').onclick = async () => {
      try { const r = await post('/api/v2/docs/meetings', { title: val('mt-title'), meeting_date: val('mt-date'), start_time: val('mt-start') || '10:00', end_time: val('mt-end') || '10:30', guests: val('mt-guests'), agenda: val('mt-agenda') }); toast(lt('saved') + (r.conflicts && r.conflicts.length ? ' — ' + lt('conflict') + ': ' + r.conflicts.map((c) => c.title).join(', ') : '')); renderAll(); } catch (e) { toast(e.message); }
    };
    box.querySelector('#fs-go').onclick = async () => {
      try { const r = await api('/api/v2/docs/meetings/free-slots?date=' + encodeURIComponent(val('fs-date')) + '&minutes=' + encodeURIComponent(val('fs-min') || '30')); box.querySelector('#fs-out').innerHTML = esc(r.free_slots.map((s) => s.start + '–' + s.end).join(', ') || lt('noData')); } catch (e) { toast(e.message); }
    };
    box.querySelector('#pr-add').onclick = async () => {
      try { await post('/api/v2/docs/priorities', { title: val('pr-title'), category: box.querySelector('#pr-cat').value, importance: Number(val('pr-imp')) || 3, urgency: Number(val('pr-urg')) || 3, due_date: val('pr-due') || null, subtasks: val('pr-sub') ? val('pr-sub').split('\n') : [] }); toast(lt('saved')); renderAll(); } catch (e) { toast(e.message); }
    };
    box.querySelector('#pr-plan').onclick = async () => {
      try { const r = await post('/api/v2/docs/priorities/plan', {}); box.querySelector('#pr-plan-out').innerHTML = '<ol>' + r.plan.map((p) => '<li>' + esc(p.title) + ' — ' + esc(lt('score')) + ' ' + esc(String(p.score)) + '</li>').join('') + '</ol>'; } catch (e) { toast(e.message); }
    };
    box.querySelector('#sh-add').onclick = async () => {
      try { await post('/api/v2/docs/sheets', { name: val('sh-name'), kind: box.querySelector('#sh-kind').value }); toast(lt('saved')); renderAll(); } catch (e) { toast(e.message); }
    };
    box.querySelector('#cl-add').onclick = async () => {
      try { await post('/api/v2/docs/clients', { name: val('cl-name'), platform: box.querySelector('#cl-plat').value, project: val('cl-proj'), budget: val('cl-budget') ? Number(val('cl-budget')) : null, deadline: val('cl-dead') || null, contact: val('cl-contact'), notes: val('cl-notes') }); toast(lt('saved')); renderAll(); } catch (e) { toast(e.message); }
    };
    box.querySelectorAll('[data-mt-del]').forEach((b) => b.onclick = async () => { if (!confirm(lt('del') + '?')) return; try { await del('/api/v2/docs/meetings/' + b.dataset.mtDel); renderAll(); } catch (e) { toast(e.message); } });
    box.querySelectorAll('[data-mt-remind]').forEach((b) => b.onclick = async () => { try { const r = await post('/api/v2/docs/meetings/' + b.dataset.mtRemind + '/remind', {}); toast(lt('saved') + ' — ' + r.run_at); } catch (e) { toast(e.message); } });
    box.querySelectorAll('[data-pr-del]').forEach((b) => b.onclick = async () => { if (!confirm(lt('del') + '?')) return; try { await del('/api/v2/docs/priorities/' + b.dataset.prDel); renderAll(); } catch (e) { toast(e.message); } });
    box.querySelectorAll('[data-pr-roll]').forEach((b) => b.onclick = async () => { try { await post('/api/v2/docs/priorities/' + b.dataset.prRoll + '/rollover', {}); toast(lt('saved')); renderAll(); } catch (e) { toast(e.message); } });
    box.querySelectorAll('[data-sh-del]').forEach((b) => b.onclick = async () => { if (!confirm(lt('del') + '?')) return; try { await del('/api/v2/docs/sheets/' + b.dataset.shDel); renderAll(); } catch (e) { toast(e.message); } });
    box.querySelectorAll('[data-sh-sum]').forEach((b) => b.onclick = async () => {
      try { const r = await api('/api/v2/docs/sheets/' + b.dataset.shSum + '/summary'); box.querySelector('#sh-sum-' + b.dataset.shSum).innerHTML = '<p>' + esc(lt('total')) + ': ' + esc(fmtMoney(r.total)) + ' · ' + esc(lt('emptyRows')) + ': ' + esc(String(r.empty_amount_rows.length)) + ' · ' + esc(lt('outliers')) + ': ' + esc(String(r.outlier_rows.length)) + '</p><p class="muted">' + esc(JSON.stringify(r.by_category)) + '</p>'; } catch (e) { toast(e.message); }
    });
    box.querySelectorAll('[data-sh-exp]').forEach((b) => b.onclick = async () => {
      try { const r = await api('/api/v2/docs/sheets/' + b.dataset.shExp + '/export'); const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([r.content], { type: 'text/csv' })); a.download = r.filename; a.click(); } catch (e) { toast(e.message); }
    });
    box.querySelectorAll('[data-sh-row]').forEach((b) => b.onclick = async () => {
      const id = b.dataset.shRow;
      try { await post('/api/v2/docs/sheets/' + id + '/rows', { label: box.querySelector('[data-sh-label="' + id + '"]').value, amount: box.querySelector('[data-sh-amt="' + id + '"]').value ? Number(box.querySelector('[data-sh-amt="' + id + '"]').value) : null, source: box.querySelector('[data-sh-src="' + id + '"]').value }); toast(lt('saved')); renderAll(); } catch (e) { toast(e.message); }
    });
    box.querySelectorAll('[data-cl-del]').forEach((b) => b.onclick = async () => { if (!confirm(lt('del') + '?')) return; try { await del('/api/v2/docs/clients/' + b.dataset.clDel); renderAll(); } catch (e) { toast(e.message); } });
    box.querySelectorAll('[data-cl-remind]').forEach((b) => b.onclick = async () => { try { const r = await post('/api/v2/docs/clients/' + b.dataset.clRemind + '/remind', {}); toast(lt('saved') + ' — ' + r.run_at); } catch (e) { toast(e.message); } });
    box.querySelectorAll('[data-cl-task-add]').forEach((b) => b.onclick = async () => {
      const id = b.dataset.clTaskAdd;
      try { await post('/api/v2/docs/clients/' + id + '/tasks', { title: box.querySelector('[data-cl-task="' + id + '"]').value }); toast(lt('saved')); } catch (e) { toast(e.message); }
    });
    box.querySelector('#sg-add').onclick = async () => {
      try {
        await post('/api/v2/docs/signatures', { title: val('sg-title'), signer_name: val('sg-name'), signer_role: val('sg-role'), signer_email: val('sg-email'), page_no: Number(val('sg-page')) || 1, position: val('sg-pos'), note: val('sg-note'), doc_id: val('sg-doc') ? Number(val('sg-doc')) : null });
        toast(lt('saved')); renderAll();
      } catch (e) { toast(e.message); }
    };
    box.querySelectorAll('[data-sg-del]').forEach((b) => b.onclick = async () => { if (!confirm(lt('del') + '?')) return; try { await del('/api/v2/docs/signatures/' + b.dataset.sgDel); renderAll(); } catch (e) { toast(e.message); } });
    box.querySelectorAll('[data-sg-sign]').forEach((b) => b.onclick = async () => {
      const id = b.dataset.sgSign;
      openModal('<h2>' + esc(lt('sign')) + '</h2><p class="muted">' + esc(lt('drawHere')) + '</p><canvas id="sg-canvas" width="420" height="160" style="border:1px solid var(--border,#ccc);border-radius:8px;touch-action:none"></canvas><br><button class="btn btn-sm btn-outline" id="sg-clear">' + esc(lt('clear')) + '</button> <button class="btn btn-primary btn-sm" id="sg-do">' + esc(lt('sign')) + '</button> <button class="btn btn-sm btn-outline" id="sg-cancel">' + esc(lt('cancel') || 'Cancel') + '</button>');
      const cv = document.querySelector('#sg-canvas');
      const ctx = cv.getContext('2d');
      ctx.lineWidth = 2; ctx.strokeStyle = '#111';
      let drawing = false, last = null;
      const pos = (e) => { const r = cv.getBoundingClientRect(); const t = e.touches ? e.touches[0] : e; return { x: (t.clientX - r.left) * (cv.width / r.width), y: (t.clientY - r.top) * (cv.height / r.height) }; };
      const start = (e) => { e.preventDefault(); drawing = true; last = pos(e); };
      const move = (e) => { if (!drawing) return; e.preventDefault(); const p = pos(e); ctx.beginPath(); ctx.moveTo(last.x, last.y); ctx.lineTo(p.x, p.y); ctx.stroke(); last = p; };
      const stop = () => { drawing = false; };
      cv.addEventListener('mousedown', start); cv.addEventListener('mousemove', move); cv.addEventListener('mouseup', stop); cv.addEventListener('mouseleave', stop);
      cv.addEventListener('touchstart', start, { passive: false }); cv.addEventListener('touchmove', move, { passive: false }); cv.addEventListener('touchend', stop);
      document.querySelector('#sg-clear').onclick = () => ctx.clearRect(0, 0, cv.width, cv.height);
      document.querySelector('#sg-cancel').onclick = closeModal;
      document.querySelector('#sg-do').onclick = async () => {
        try { await post('/api/v2/docs/signatures/' + id + '/sign', { signature_data: cv.toDataURL('image/png') }); closeModal(); toast(lt('saved')); renderAll(); } catch (e) { toast(e.message); }
      };
    });
  }
  await renderAll();
};
