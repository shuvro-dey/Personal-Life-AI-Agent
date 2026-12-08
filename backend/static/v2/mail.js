'use strict';
/* Mail — local in-app mailbox (Category 1). Internal mail between app
   users only: no SMTP, no real email. Every AI action is a draft shown
   for preview; nothing is sent without Send / Approve. */
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["mail"] = {
  group_bn: "যোগাযোগ", group_en: "Communication",
  title_bn: "মেইল", title_en: "Mail", icon: "✉",
  render: async function (parts) {
    const L = {
      bn: {
        title: "মেইল", sub: "অ্যাপের ভেতরের মেইল — আসল ইমেইল নয়, শুধু অ্যাপের ব্যবহারকারীদের মধ্যে।",
        compose: "নতুন মেইল", searchPh: "খুঁজুন (বিষয়, প্রেরক, লেখা)…",
        inbox: "ইনবক্স", sent: "পাঠানো", drafts: "ড্রাফট", spam: "স্প্যাম", newsletter: "নিউজলেটার", trash: "ট্র্যাশ",
        unread: "অপঠিত", to: "প্রাপক", subject: "বিষয়", body: "লেখা", send: "পাঠান",
        saveDraft: "ড্রাফট সংরক্ষণ", scheduled: "পাঠানোর পরিকল্পিত সময় (ঐচ্ছিক)",
        pickUser: "ব্যবহারকারী খুঁজুন (নাম/ইমেইল)…", noMail: "এই ফোল্ডারে কোনো মেইল নেই।",
        read: "পড়ুন", markRead: "পঠিত করুন", del: "মুছুন", restore: "ফেরত নিন",
        markSpam: "স্প্যাম চিহ্নিত করুন", notSpam: "স্প্যাম নয়", summary: "সারাংশ",
        smartReply: "উত্তরের ড্রাফট", translate: "অনুবাদ (খসড়া)", tone: "টোন ঠিক করুন",
        calendar: "ক্যালেন্ডার ড্রাফট", attach: "ফাইল সংযুক্ত করুন (সর্বোচ্চ ৫ MB)",
        attachment: "সংযুক্তি", download: "ডাউনলোড", draftOnly: "শুধু ড্রাফট — পাঠানো হয়নি। এডিট করে আপনিই পাঠাবেন।",
        dates: "পাওয়া তারিখ", amounts: "পাওয়া টাকার অঙ্ক", scam: "স্ক্যাম যাচাই",
        risk: "ঝুঁকি", priority: "গুরুত্বপূর্ণ প্রেরক", addPriority: "যোগ করুন",
        followups: "উত্তর না-আসা মেইল", digest: "নিউজলেটার ডাইজেস্ট",
        sendDraftNow: "এখনই পাঠান", toneLabel: "টোন", formal: "ফরমাল", friendly: "বন্ধুত্বপূর্ণ", short: "সংক্ষিপ্ত",
        addReminder: "রিমাইন্ডার হিসেবে যোগ করুন", approved: "যোগ করা হয়েছে।",
        sentOk: "মেইল পাঠানো হয়েছে (অ্যাপের ভেতরে)।", draftOk: "ড্রাফট সংরক্ষিত হয়েছে।",
        trashed: "ট্র্যাশে পাঠানো হয়েছে।", deleted: "মুছে ফেলা হয়েছে।",
        checkScam: "স্ক্যাম যাচাই", checkText: "সন্দেহজনক মেসেজ এখানে পেস্ট করুন…",
        noWarnings: "কোনো সন্দেহজনক লক্ষণ পাওয়া যায়নি।", noFollowups: "উত্তর না-আসা কোনো মেইল নেই।", noPriority: "কোনো গুরুত্বপূর্ণ প্রেরক যোগ করা হয়নি।", noUsers: "কোনো ব্যবহারকারী পাওয়া যায়নি।",
        checkBtn: "যাচাই করুন", advice: "সন্দেহ হলে লিংকে ক্লিক করবেন না, OTP/পিন কাউকে দেবেন না।",
        close: "বন্ধ করুন", from: "প্রেরক", label: "লেবেল", folder: "ফোল্ডার",
        scheduledNote: "পরিকল্পিত সময় শুধু মনে করিয়ে দেওয়ার জন্য — স্বয়ংক্রিয়ভাবে পাঠানো হয় না।",
        noName: "(নাম নেই)", noSubject: "(বিষয় নেই)"
      },
      en: {
        title: "Mail", sub: "In-app mail only — not real email, only between app users.",
        compose: "New mail", searchPh: "Search (subject, sender, text)…",
        inbox: "Inbox", sent: "Sent", drafts: "Drafts", spam: "Spam", newsletter: "Newsletter", trash: "Trash",
        unread: "Unread", to: "To", subject: "Subject", body: "Message", send: "Send",
        saveDraft: "Save draft", scheduled: "Planned send time (optional)",
        pickUser: "Find a user (name/email)…", noMail: "No mail in this folder.",
        read: "Read", markRead: "Mark read", del: "Delete", restore: "Restore",
        markSpam: "Mark as spam", notSpam: "Not spam", summary: "Summary",
        smartReply: "Reply draft", translate: "Translate (draft)", tone: "Fix tone",
        calendar: "Calendar draft", attach: "Attach a file (max 5 MB)",
        attachment: "Attachment", download: "Download", draftOnly: "Draft only — not sent. Edit it and send it yourself.",
        dates: "Dates found", amounts: "Amounts found", scam: "Scam check",
        risk: "Risk", priority: "Priority senders", addPriority: "Add",
        followups: "Mail awaiting a reply", digest: "Newsletter digest",
        sendDraftNow: "Send now", toneLabel: "Tone", formal: "Formal", friendly: "Friendly", short: "Short",
        addReminder: "Add as reminder", approved: "Added.",
        sentOk: "Mail sent (inside the app).", draftOk: "Draft saved.",
        trashed: "Moved to trash.", deleted: "Deleted.",
        checkScam: "Scam check", checkText: "Paste a suspicious message here…",
        noWarnings: "No warning signs found.", noFollowups: "No mail awaiting a reply.", noPriority: "No priority senders added yet.", noUsers: "No users found.",
        checkBtn: "Check", advice: "If in doubt, do not click links and never share an OTP or PIN.",
        close: "Close", from: "From", label: "Label", folder: "Folder",
        scheduledNote: "Planned time is only a reminder — mail is never sent automatically.",
        noName: "(no name)", noSubject: "(no subject)"
      }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;

    const K = window.__CARDKIT__ || null;
    const ckTile = (ic, tint, letter) => K ? K.tile(ic, tint, letter) : '<span class="crd-tile tint-' + (tint || 'slate') + '">' + esc(letter || '?') + '</span>';
    const ckChip = (t, kind) => K ? K.chip(t, kind) : '<span class="chip chip-' + (kind || 'neutral') + '">' + esc(t) + '</span>';
    const ckEmpty = (ic, text, cta, tint) => K ? K.empty(ic, text, cta, tint) : '<div class="crd-empty"><p>' + esc(text) + '</p>' + (cta || '') + '</div>';
    const ckHead = (ic, title, sub, count, tint) => K ? K.cardHead(ic, title, sub, count, tint) : '<div class="crd-head"><div class="crd-head-text"><h3 class="crd-title">' + esc(title) + '</h3>' + (sub ? '<div class="crd-sub">' + esc(sub) + '</div>' : '') + '</div>' + (count !== undefined && count !== null && count !== '' ? '<div class="crd-head-side"><span class="badge">' + esc(count) + '</span></div>' : '') + '</div>';
    const ckStat = (n, label, fmt, pre, suf) => K ? K.stat(n, label, fmt, pre, suf) : '<div class="crd-stat"><b>' + esc(String(n)) + '</b><span>' + esc(label) + '</span></div>';
    const ckBar = (p, kind) => K ? K.bar(p, kind) : '<div class="crd-bar"><i data-w="' + p + '"></i></div>';
    const row = (inner, btns, ic, tint) => '<div class="crd-row">' + (ic ? ckTile(ic, tint || 'slate') : '') + '<div class="crd-row-main">' + inner + '</div>' + (btns ? '<div class="crd-row-side">' + btns + '</div>' : '') + '</div>';
    const view = document.querySelector('#view');
    let folder = (parts && parts[0]) || 'inbox';
    if (!['inbox', 'sent', 'drafts', 'spam', 'newsletter', 'trash'].includes(folder)) folder = 'inbox';
    let counts = {};
    let q = '';

    async function loadCounts() {
      try { const d = await api('/api/v2/mail/counts'); counts = d.counts || {}; } catch (e) { counts = {}; }
    }
    function folderTab(f, label, n, un) {
      return '<button class="btn btn-sm' + (folder === f ? ' btn-primary' : '') + '" data-folder="' + f + '">' +
        esc(label) + (n ? ' (' + n + ')' : '') + (un ? ' · ' + un + ' ' + esc(lt('unread')) : '') + '</button>';
    }
    async function render() {
      await loadCounts();
      const d = await api('/api/v2/mail?folder=' + folder + (q ? '&q=' + encodeURIComponent(q) : ''));
      const items = d.items || [];
      let html = '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>'
        + '<div class="crd-stats">' + ckStat(counts.inbox_unread || 0, lt('unread'), 'en') + ckStat(counts.drafts || 0, lt('drafts'), 'en') + ckStat(counts.spam || 0, lt('spam'), 'en') + ckStat(counts.newsletter || 0, lt('newsletter'), 'en') + '</div>';
      html += '<div class="tabs">' +
        folderTab('inbox', lt('inbox'), counts.inbox, counts.inbox_unread) +
        folderTab('sent', lt('sent'), counts.sent) +
        folderTab('drafts', lt('drafts'), counts.drafts) +
        folderTab('newsletter', lt('newsletter'), counts.newsletter) +
        folderTab('spam', lt('spam'), counts.spam) +
        folderTab('trash', lt('trash'), counts.trash) + '</div>';
      html += '<div class="form-row"><div style="display:flex;align-items:center;gap:8px;flex:1;border:1px solid var(--border);border-radius:999px;padding:0 6px 0 14px;background:var(--surface)">' + (K ? K.icon('search', 18) : '') + '<input id="mail-q" type="search" placeholder="' + esc(lt('searchPh')) + '" value="' + esc(q) + '" style="border:none;flex:1;background:transparent;outline:none;box-shadow:none"></div>' +
        '<button class="btn btn-primary" id="mail-compose">' + esc(lt('compose')) + '</button></div>';
      html += '<div class="crd">' + ckHead('mail', lt(folder), null, items.length, 'sky') + '<div class="crd-body"><div id="mail-list">' + (items.length ? items.map(mailRow).join('') :
        ckEmpty('mail', lt('noMail'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'mail-compose\').click()">' + esc(lt('compose')) + '</button>', 'sky')) + '</div></div></div>';
      html += '<div class="crd-grid" style="margin-top:16px"><div class="crd">' + ckHead('message', lt('followups'), null, null, 'sky') + '<div class="crd-body"><div id="mail-followups"><p class="muted">…</p></div></div></div>' +
        '<div class="crd">' + ckHead('star', lt('priority'), null, null, 'amber') + '<div class="crd-body"><div id="mail-priority"><p class="muted">…</p></div>' +
        '<div class="form-row"><div class="field"><input id="pri-name" placeholder="' + esc(lt('from')) + '"></div><div class="field"><input id="pri-email" type="email" placeholder="email"></div>' +
        '<button class="btn btn-sm btn-primary" id="pri-add">' + esc(lt('addPriority')) + '</button></div></div></div></div>';
      html += '<div class="crd">' + ckHead('shield', lt('checkScam'), lt('advice'), null, 'rose') + '<div class="crd-body">' +
        '<div class="field"><textarea id="scam-text" rows="3" placeholder="' + esc(lt('checkText')) + '"></textarea></div>' +
        '<button class="btn btn-primary" id="scam-check">' + esc(lt('checkBtn')) + '</button><div id="scam-out"></div></div></div>';
      view.innerHTML = '<div class="mail-page">' + html + '</div>';
      view.querySelectorAll('[data-folder]').forEach((b) => b.addEventListener('click', async () => {
        folder = b.getAttribute('data-folder'); await render();
      }));
      view.querySelector('#mail-q').addEventListener('change', async (e) => { q = e.target.value.trim(); await render(); });
      view.querySelector('#mail-compose').addEventListener('click', () => openCompose());
      view.querySelectorAll('[data-open]').forEach((b) => b.addEventListener('click', () => openMail(Number(b.getAttribute('data-open')))));
      view.querySelectorAll('[data-del]').forEach((b) => b.addEventListener('click', async () => {
        if (!confirm(lt('del') + '?')) return;
        try { await api('/api/v2/mail/' + b.getAttribute('data-del'), {method: 'DELETE'}); toast(lt('trashed')); await render(); }
        catch (e) { toast(e.message); }
      }));
      view.querySelector('#pri-add').addEventListener('click', async () => {
        const name = view.querySelector('#pri-name').value.trim();
        const email = view.querySelector('#pri-email').value.trim();
        if (!name && !email) return;
        try { await api('/api/v2/mail/priority', {method: 'POST', body: JSON.stringify({sender_name: name, sender_email: email})}); await render(); }
        catch (e) { toast(e.message); }
      });
      view.querySelector('#scam-check').addEventListener('click', async () => {
        const text = view.querySelector('#scam-text').value.trim();
        if (!text) return;
        try {
          const r = await api('/api/v2/mail/check-scam', {method: 'POST', body: JSON.stringify({text})});
          const c = r.check || {};
          view.querySelector('#scam-out').innerHTML = row('<div class="crd-row-t">' + esc(lt('risk')) + '</div><div class="crd-chips">' + ckChip(c.risk || '', String(c.risk || '').toLowerCase() === 'high' ? 'danger' : String(c.risk || '').toLowerCase() === 'medium' ? 'warn' : String(c.risk || '').toLowerCase() === 'low' ? 'ok' : 'neutral') + '</div>', '', 'shield', 'rose') +
            (c.warnings && c.warnings.length ? c.warnings.map((w) => row('<div class="crd-row-t">' + esc(w) + '</div>', '', 'alert', 'rose')).join('') : ckEmpty('checkCircle', lt('noWarnings'), '', 'green'));
        } catch (e) { toast(e.message); }
      });
      loadSide();
    }
    function mailRow(m) {
      return row('<div class="crd-row-t">' + esc(m.subject || lt('noSubject')) + '</div><div class="crd-row-s">' + esc(m.sender_name || lt('noName')) + ' · ' + esc(fmtDate(m.created_at)) + '</div><div class="crd-row-s muted">' + esc((m.body || '').slice(0, 120)) + '</div><div class="crd-chips">' + (m.label ? ckChip(m.label, 'neutral') : '') + (m.attachment_url ? ckChip('📎', 'neutral') : '') + (m.is_read ? '' : ckChip(lt('unread'), 'info')) + '</div>',
        '<button class="btn btn-sm btn-outline" data-open="' + m.id + '">' + esc(lt('read')) + '</button> <button class="btn btn-sm btn-danger" data-del="' + m.id + '">' + esc(lt('del')) + '</button>', 'mail', 'sky');
    }
    async function loadSide() {
      try {
        const f = await api('/api/v2/mail/followups');
        document.querySelector('#mail-followups').innerHTML = (f.items || []).length ?
          (f.items || []).slice(0, 5).map((m) => row('<div class="crd-row-t">' + esc(m.subject || lt('noSubject')) + '</div><div class="crd-row-s">' + esc(m.sender_name || '') + ' · ' + esc(fmtDate(m.created_at)) + '</div>', '', 'message', 'sky')).join('') :
          ckEmpty('message', lt('noFollowups'), '', 'sky');
      } catch (e) { /* ignore */ }
      try {
        const p = await api('/api/v2/mail/priority');
        document.querySelector('#mail-priority').innerHTML = (p.items || []).length ?
          (p.items || []).map((x) => row('<div class="crd-row-t">' + esc(x.sender_name || x.sender_email) + '</div>', '<button class="btn btn-sm btn-danger" data-pri-del="' + x.id + '">✕</button>', 'star', 'amber')).join('') :
          ckEmpty('star', lt('noPriority'), '', 'amber');
        document.querySelectorAll('[data-pri-del]').forEach((b) => b.addEventListener('click', async () => {
          try { await api('/api/v2/mail/priority/' + b.getAttribute('data-pri-del'), {method: 'DELETE'}); await render(); }
          catch (e) { toast(e.message); }
        }));
      } catch (e) { /* ignore */ }
    }
    function fileToB64(file) {
      return new Promise((resolve, reject) => {
        const r = new FileReader();
        r.onload = () => resolve(String(r.result).split(',')[1] || '');
        r.onerror = () => reject(new Error('read error'));
        r.readAsDataURL(file);
      });
    }
    function openCompose(prefill) {
      prefill = prefill || {};
      openModal('<h2>' + esc(lt('compose')) + '</h2><p class="muted">' + esc(lt('sub')) + '</p><div class="modal-error"></div>' +
        '<div class="form-row"><input id="c-q" placeholder="' + esc(lt('pickUser')) + '"></div>' +
        '<div id="c-users"></div>' +
        '<input type="hidden" id="c-to"><div id="c-to-name" class="muted"></div>' +
        '<div class="field"><label>' + esc(lt('subject')) + '</label><input id="c-subject" value="' + esc(prefill.subject || '') + '"></div>' +
        '<div class="field"><label>' + esc(lt('body')) + '</label><textarea id="c-body" rows="6">' + esc(prefill.body || '') + '</textarea></div>' +
        '<div class="field"><label>' + esc(lt('scheduled')) + '</label><input id="c-sched" type="date" value="' + esc(prefill.scheduled_at || '') + '"></div>' +
        '<p class="muted">' + esc(lt('scheduledNote')) + '</p>' +
        '<div class="field"><label>' + esc(lt('attach')) + '</label><input id="c-file" type="file"></div>' +
        '<div class="form-row"><button class="btn btn-primary" id="c-send">' + esc(lt('send')) + '</button>' +
        '<button class="btn btn-outline" id="c-draft">' + esc(lt('saveDraft')) + '</button>' +
        '<button class="btn btn-ghost" id="c-close">' + esc(lt('close')) + '</button></div>');
      const root = document.querySelector('#modal-root');
      root.querySelector('#c-close').addEventListener('click', closeModal);
      root.querySelector('#c-q').addEventListener('change', async (e) => {
        const qq = e.target.value.trim();
        if (!qq) return;
        try {
          const d = await api('/api/users/search?q=' + encodeURIComponent(qq));
          const list = Array.isArray(d) ? d : (d.users || []);
          root.querySelector('#c-users').innerHTML = list.map((u) =>
            '<button class="btn btn-sm btn-outline" data-uid="' + u.id + '" data-uname="' + esc(u.name) + '">' + esc(u.name) + '</button>').join('') ||
            ckEmpty('user', lt('noUsers'), '', 'sky');
          root.querySelectorAll('[data-uid]').forEach((b) => b.addEventListener('click', () => {
            root.querySelector('#c-to').value = b.getAttribute('data-uid');
            root.querySelector('#c-to-name').textContent = b.getAttribute('data-uname');
          }));
        } catch (e) { toast(e.message); }
      });
      async function submit(saveDraft) {
        const toId = root.querySelector('#c-to').value;
        if (!toId) { toast(lt('pickUser')); return; }
        const payload = {to_user_id: Number(toId), subject: root.querySelector('#c-subject').value,
          body: root.querySelector('#c-body').value, save_draft: saveDraft};
        const sched = root.querySelector('#c-sched').value;
        if (sched) payload.scheduled_at = sched;
        try {
          const d = await api('/api/v2/mail', {method: 'POST', body: JSON.stringify(payload)});
          const file = root.querySelector('#c-file').files[0];
          if (file && d.item) {
            const b64 = await fileToB64(file);
            await api('/api/v2/mail/' + d.item.id + '/attachment', {method: 'POST',
              body: JSON.stringify({filename: file.name, data_b64: b64})});
          }
          closeModal(); toast(saveDraft ? lt('draftOk') : lt('sentOk')); await render();
        } catch (e) { toast(e.message); }
      }
      root.querySelector('#c-send').addEventListener('click', () => submit(false));
      root.querySelector('#c-draft').addEventListener('click', () => submit(true));
    }
    async function openMail(id) {
      try {
        const d = await api('/api/v2/mail/' + id);
        const m = d.item;
        if (!m.is_read && m.folder === 'inbox') { try { await api('/api/v2/mail/' + id + '/read', {method: 'POST', body: '{}'}); } catch (e) {} }
        openModal('<h2>' + esc(m.subject || lt('noSubject')) + '</h2>' +
          '<p class="muted">' + esc(lt('from')) + ': ' + esc(m.sender_name || '') + ' · ' + esc(fmtDate(m.created_at)) +
          ' · ' + esc(lt('label')) + ': ' + esc(m.label || '') + ' · ' + esc(lt('folder')) + ': ' + esc(m.folder || '') + '</p>' +
          '<div class="crd"><div class="crd-body">' + esc(m.body || '') + '</div></div>' +
          (m.attachment_url ? '<p>📎 ' + esc(m.attachment_name || '') + ' <a href="' + esc(m.attachment_url) + '" target="_blank" rel="noopener">' + esc(lt('download')) + '</a></p>' : '') +
          '<div id="mail-tools"></div>' +
          '<div class="form-row"><button class="btn btn-sm btn-outline" data-act="summary">' + esc(lt('summary')) + '</button>' +
          '<button class="btn btn-sm btn-outline" data-act="reply">' + esc(lt('smartReply')) + '</button>' +
          '<button class="btn btn-sm btn-outline" data-act="translate">' + esc(lt('translate')) + '</button>' +
          '<button class="btn btn-sm btn-outline" data-act="tone">' + esc(lt('tone')) + '</button>' +
          '<button class="btn btn-sm btn-outline" data-act="calendar">' + esc(lt('calendar')) + '</button>' +
          (m.folder === 'spam' ? '<button class="btn btn-sm btn-outline" data-act="unspam">' + esc(lt('notSpam')) + '</button>'
            : '<button class="btn btn-sm btn-outline" data-act="spam">' + esc(lt('markSpam')) + '</button>') +
          (m.folder === 'drafts' ? '<button class="btn btn-sm btn-primary" data-act="sendnow">' + esc(lt('sendDraftNow')) + '</button>' : '') +
          '<button class="btn btn-sm btn-ghost" data-act="close">' + esc(lt('close')) + '</button></div>');
        const root = document.querySelector('#modal-root');
        const tools = root.querySelector('#mail-tools');
        root.querySelectorAll('[data-act]').forEach((b) => b.addEventListener('click', async () => {
          const act = b.getAttribute('data-act');
          if (act === 'close') { closeModal(); await render(); return; }
          if (act === 'spam' || act === 'unspam') {
            try { await api('/api/v2/mail/' + id + '/' + act, {method: 'POST', body: '{}'}); closeModal(); await render(); }
            catch (e) { toast(e.message); }
            return;
          }
          if (act === 'sendnow') {
            try { await api('/api/v2/mail/' + id + '/send', {method: 'POST', body: '{}'}); closeModal(); toast(lt('sentOk')); await render(); }
            catch (e) { toast(e.message); }
            return;
          }
          try {
            if (act === 'summary') {
              const r = await api('/api/v2/mail/' + id + '/summarise', {method: 'POST', body: JSON.stringify({sentences: 3})});
              tools.innerHTML = '<div class="crd"><div class="crd-body"><b>' + esc(lt('summary')) + '</b><p>' + esc(r.summary || '') + '</p>' +
                '<p><b>' + esc(lt('dates')) + ':</b> ' + esc((r.dates_found || []).join(', ') || '—') + '<br><b>' +
                esc(lt('amounts')) + ':</b> ' + esc((r.amounts_found || []).join(', ') || '—') + '<br><b>' +
                esc(lt('scam')) + ':</b> ' + esc((r.scam_check || {}).risk || '') + '</p>' +
                '<p class="muted">' + esc(r.note_en || '') + '</p></div></div>';
            } else if (act === 'reply') {
              const r = await api('/api/v2/mail/' + id + '/smart-reply', {method: 'POST', body: JSON.stringify({tone: 'friendly'})});
              tools.innerHTML = '<div class="crd"><div class="crd-body"><b>' + esc(lt('smartReply')) + '</b><p class="muted">' + esc(lt('draftOnly')) + '</p>' +
                '<pre>' + esc(r.draft || '') + '</pre>' +
                '<button class="btn btn-primary btn-sm" id="use-reply">' + esc(lt('compose')) + '</button></div></div>';
              tools.querySelector('#use-reply').addEventListener('click', () => {
                closeModal();
                openCompose({subject: r.subject, body: r.draft});
              });
            } else if (act === 'translate') {
              const r = await api('/api/v2/mail/' + id + '/translate', {method: 'POST', body: '{}'});
              tools.innerHTML = '<div class="crd"><div class="crd-body"><b>' + esc(lt('translate')) + '</b><p>' + esc(r.draft || '') + '</p><p class="muted">' + esc(r.note_en || '') + '</p></div></div>';
            } else if (act === 'tone') {
              const r = await api('/api/v2/mail/' + id + '/tone', {method: 'POST', body: '{}'});
              tools.innerHTML = '<div class="crd"><div class="crd-body"><b>' + esc(lt('tone')) + '</b><p>' + esc(r.draft || '') + '</p><p class="muted">' + esc(r.note_en || '') + '</p></div></div>';
            } else if (act === 'calendar') {
              const r = await api('/api/v2/mail/' + id + '/calendar-draft', {method: 'POST', body: '{}'});
              const dr = r.draft || {};
              tools.innerHTML = '<div class="crd"><div class="crd-body"><b>' + esc(lt('calendar')) + '</b><p>' + esc(dr.title || '') +
                ' — ' + esc(dr.due_at || '') + '</p><p class="muted">' + esc(r.note_en || '') + '</p>' +
                '<button class="btn btn-primary btn-sm" id="add-rem">' + esc(lt('addReminder')) + '</button></div></div>';
              tools.querySelector('#add-rem').addEventListener('click', async () => {
                try {
                  await api('/api/reminders', {method: 'POST', body: JSON.stringify({title: dr.title, due_at: dr.due_at || undefined})});
                  toast(lt('approved'));
                } catch (e) { toast(e.message); }
              });
            }
          } catch (e) { toast(e.message); }
        }));
      } catch (e) { toast(e.message); }
    }
    await render();
  }
};

/* ---- v3 additions (features 4, 9, 11, 12, 14, 16, 17, 22, 23, 24, 25) ----
   Reached at #/v2/mail/v3. A "New in v3" card is added on top of the
   normal Mail page linking here. Live WhatsApp/Facebook/Instagram and
   real SMTP do not exist locally — every v3 section says so where it
   matters, and works on user-pasted / user-entered data only. */
(function () {
  const _orig = window.V2PAGES["mail"].render;

  const K = window.__CARDKIT__ || null;
  const ckTile = (ic, tint, letter) => K ? K.tile(ic, tint, letter) : '<span class="crd-tile tint-' + (tint || 'slate') + '">' + esc(letter || '?') + '</span>';
  const ckChip = (t, kind) => K ? K.chip(t, kind) : '<span class="chip chip-' + (kind || 'neutral') + '">' + esc(t) + '</span>';
  const ckEmpty = (ic, text, cta, tint) => K ? K.empty(ic, text, cta, tint) : '<div class="crd-empty"><p>' + esc(text) + '</p>' + (cta || '') + '</div>';
  const ckHead = (ic, title, sub, count, tint) => K ? K.cardHead(ic, title, sub, count, tint) : '<div class="crd-head"><div class="crd-head-text"><h3 class="crd-title">' + esc(title) + '</h3>' + (sub ? '<div class="crd-sub">' + esc(sub) + '</div>' : '') + '</div>' + (count !== undefined && count !== null && count !== '' ? '<div class="crd-head-side"><span class="badge">' + esc(count) + '</span></div>' : '') + '</div>';
  const ckStat = (n, label, fmt, pre, suf) => K ? K.stat(n, label, fmt, pre, suf) : '<div class="crd-stat"><b>' + esc(String(n)) + '</b><span>' + esc(label) + '</span></div>';
  const ckBar = (p, kind) => K ? K.bar(p, kind) : '<div class="crd-bar"><i data-w="' + p + '"></i></div>';
  const row = (inner, btns, ic, tint) => '<div class="crd-row">' + (ic ? ckTile(ic, tint || 'slate') : '') + '<div class="crd-row-main">' + inner + '</div>' + (btns ? '<div class="crd-row-side">' + btns + '</div>' : '') + '</div>';
  const SECTIONS = [
    ["whatsapp", "WhatsApp সারাংশ", "WhatsApp summary"],
    ["ooo", "আউট-অফ-অফিস", "Out-of-office"],
    ["voice", "ভয়েস থেকে মেইল", "Voice to mail"],
    ["contacts", "কন্ট্যাক্ট", "Contacts"],
    ["unsub", "আনসাবস্ক্রাইব", "Unsubscribe"],
    ["jobs", "চাকরির আবেদন", "Job tracker"],
    ["docs", "ডকুমেন্টের মেয়াদ", "Document expiry"],
    ["dm", "ইউনিফায়েড DM", "Unified DM"],
    ["calls", "মিসড কল / ভয়েসমেইল", "Calls"],
    ["emergency", "জরুরি যোগাযোগ", "Emergency"],
    ["scheduled", "পরিকল্পিত", "Scheduled"],
  ];
  let sec = "whatsapp";
  window.V2PAGES["mail"].render = async function (parts) {
    if (parts && parts[0] === "v3") { await renderV3(parts[1] || "whatsapp"); return; }
    await _orig(parts);
    const view = document.querySelector("#view");
    if (view && !view.querySelector("#v3-nav")) {
      const lang = (typeof LANG !== "undefined" ? LANG : "en");
      const div = document.createElement("div");
      div.id = "v3-nav";
      div.className = "crd";
      div.innerHTML = "<div class=\"crd-body\"><b>" + (lang === "bn" ? "নতুন (v3)" : "New in v3") + "</b> — "
        + "<a href=\"#/v2/mail/v3\">" + esc(lang === "bn" ? "হোয়াটসঅ্যাপ, আউট-অফ-অফিস, চাকরি, ডকুমেন্ট…" : "WhatsApp, out-of-office, jobs, documents…") + "</a>"
        + "<p class=\"muted\">" + esc(lang === "bn" ? "লাইভ হোয়াটসঅ্যাপ/ফেসবুক ও আসল ইমেইল এখানে নেই — শুধু অ্যাপের ভেতরের কাজ।" : "No live WhatsApp/Facebook or real email here — in-app only.") + "</p></div>";
      view.prepend(div);
    }
  };
  async function renderV3(s) {
    sec = SECTIONS.some((x) => x[0] === s) ? s : "whatsapp";
    const lang = (typeof LANG !== "undefined" ? LANG : "en");
    const view = document.querySelector("#view");
    const L = lang === "bn" ? { back: "← মেইলে ফিরুন", title: "মেইল — নতুন ফিচার (v3)", note: "হোয়াটসঅ্যাপ/ফেসবুক/ইনস্টাগ্রাম লাইভ সংযোগ নেই। সব কাজ আপনার পেস্ট করা বা লেখা তথ্য দিয়ে হয়। কিছুই স্বয়ংক্রিয়ভাবে পাঠানো হয় না।" }
      : { back: "← Back to Mail", title: "Mail — new features (v3)", note: "No live WhatsApp/Facebook/Instagram connection. Everything works on information you paste or type. Nothing is ever sent automatically." };
    let html = "<h1>" + esc(L.title) + "</h1><div class=\"crd\"><div class=\"crd-body\" style=\"display:flex;gap:12px;align-items:flex-start;padding-top:16px\"><span class=\"crd-ico tint-sky\">" + (K ? K.icon('info', 21) : '') + "</span><span style=\"line-height:1.55\">" + esc(L.note) + "</span></div></div>"
      + "<p><a href=\"#/v2/mail\">" + esc(L.back) + "</a></p><div style=\"display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px\">"
      + SECTIONS.map((x) => "<button class=\"btn btn-sm " + (x[0] === sec ? "btn-primary" : "btn-outline") + "\" data-sec=\"" + x[0] + "\">" + esc(lang === "bn" ? x[1] : x[2]) + "</button>").join("") + "</div><div id=\"v3-body\"><p class=\"empty\">…</p></div>";
    view.innerHTML = html;
    view.querySelectorAll("[data-sec]").forEach((b) => { b.onclick = () => renderV3(b.getAttribute("data-sec")); });
    const body = view.querySelector("#v3-body");
    try { body.innerHTML = await SECTION_HTML[sec](lang); } catch (e) { body.innerHTML = "<div class=\"error-box\">" + esc(e.message) + "</div>"; }
    bindSection(body, lang);
  }
  function field(label, inner) { return "<div class=\"field\"><label>" + esc(label) + "</label>" + inner + "</div>"; }
  function btn(id, label, cls) { return "<button class=\"btn " + (cls || "") + "\" id=\"" + id + "\">" + esc(label) + "</button>"; }
  const SECTION_HTML = {
    whatsapp: async () => {
      const [wl, sum] = await Promise.all([api("/api/v2/mail/whatsapp"), api("/api/v2/mail/whatsapp/summary")]);
      let h = "<div class=\"crd\"><div class=\"crd-body\"><h3>WhatsApp — " + esc("whitelisted chats only") + "</h3>"
        + "<p class=\"muted\">Only chats you named are read. Paste messages you copied from a named chat.</p>"
        + field("Chat / group name", "<div class=\"form-row\"><input id=\"wa-name\" maxlength=\"200\"> <select id=\"wa-kind\"><option value=\"group\">Group</option><option value=\"chat\">Chat</option></select></div> ")
        + btn("wa-add", "Add chat", "btn-primary") + "<div id=\"wa-list\">"
        + (wl.items || []).map((w) => row("<div class=\"crd-row-t\">" + esc(w.name) + "</div><div class=\"crd-row-s\">" + esc(w.kind) + "</div>", "<button class=\"btn btn-sm btn-outline\" data-wa-msgs=\"" + w.id + "\">Import messages</button> <button class=\"btn btn-sm btn-outline\" data-wa-export=\"" + w.id + "\">Import .txt export</button> <button class=\"btn btn-sm btn-outline\" data-wa-sum=\"" + w.id + "\">Draft reply</button> <button class=\"btn btn-sm btn-danger\" data-wa-del=\"" + w.id + "\">Delete</button>", "message", "teal")).join("") + ((wl.items || []).length ? "" : ckEmpty("message", "No chats added yet — add a whitelisted chat above.", "", "teal")) + "</div>"
        + field("Paste messages (one per line: Sender: text)", "<textarea id=\"wa-paste\" rows=\"4\" placeholder=\"Rahim: Assignment due tomorrow?&#10;Sara: Yes, submit by 5pm\"></textarea>")
        + "<p class=\"muted\">Import messages: paste lines above, then press a chat's Import button. Import .txt export: paste a WhatsApp .txt export (with [date, time] lines) above, then press a chat's Import .txt export button — it parses the export format.</p></div></div>"
        + "<div class=\"crd\"><div class=\"crd-body\"><h3>Summary (5 points per chat)</h3>" + (sum.chats || []).map((c) =>
          "<div class=\"crd-band\"><h2>" + esc(c.name) + "</h2><span class=\"badge\">" + c.message_count + " msgs</span></div>"
          + "<ul>" + c.summary_points.map((p) => "<li>" + esc(p) + "</li>").join("") + "</ul>"
          + (c.urgent.length ? "<p><b>Urgent:</b> " + c.urgent.map((m) => esc(m.sender + ": " + m.body)).join(" | ") + "</p>" : "")).join("") + ((sum.chats || []).length ? "" : ckEmpty("chart", "No summaries yet — import messages first.", "", "sky")) + "</div></div><div id=\"wa-out\"></div>";
      return h;
    },
    ooo: async () => {
      const cur = await api("/api/v2/mail/ooo");
      const d = await api("/api/v2/mail/ooo/draft", { method: "POST", body: "{}" });
      const it = cur.item || {};
      return "<div class=\"crd\"><div class=\"crd-body\"><h3>Out-of-office</h3><p class=\"muted\">Draft from your calendar leave events: " + esc((d.leave_events || []).map((e) => e.title + " " + e.event_date).join(", ") || "none found") + "</p>"
        + field("Start", "<input id=\"ooo-start\" type=\"date\" value=\"" + esc(it.start_date || d.start_date || "") + "\">")
        + field("End", "<input id=\"ooo-end\" type=\"date\" value=\"" + esc(it.end_date || d.end_date || "") + "\">")
        + field("Alternate contact", "<input id=\"ooo-alt\" maxlength=\"200\" value=\"" + esc(it.alt_contact || "") + "\">")
        + field("Internal reply", "<textarea id=\"ooo-mi\">" + esc(it.msg_internal || d.draft_internal || "") + "</textarea>")
        + field("External reply", "<textarea id=\"ooo-me\">" + esc(it.msg_external || d.draft_external || "") + "</textarea>")
        + "<label class=\"switch\"><input type=\"checkbox\" id=\"ooo-on\"" + (it.enabled ? " checked" : "") + "><span class=\"switch-track\" aria-hidden=\"true\"></span><span class=\"switch-label\">Enabled</span></label> "
        + btn("ooo-save", "Save (this is your approval)", "btn-primary") + " <span id=\"ooo-out\"></span></div></div>";
    },
    voice: async () => "<div class=\"crd\"><div class=\"crd-body\"><h3>Voice note → mail draft</h3><p class=\"muted\">No speech-to-text locally: paste or type the transcript you spoke. Draft only — never sent.</p>"
      + field("Transcript (Bangla or English)", "<textarea id=\"vm-text\" rows=\"5\"></textarea>")
      + field("Recipient email (app user)", "<input id=\"vm-to\" placeholder=\"bob@example.com\">")
      + field("Tone", "<select id=\"vm-tone\"><option value=\"friendly\">Friendly</option><option value=\"formal\">Formal</option><option value=\"short\">Short</option></select>")
      + btn("vm-make", "Make draft", "btn-primary") + " <div id=\"vm-out\" style=\"margin-top:10px\"></div></div></div>",
    contacts: async () => {
      const [cs, sug] = await Promise.all([api("/api/v2/mail/contacts"), api("/api/v2/mail/contact-suggestions")]);
      return "<div class=\"crd\"><div class=\"crd-body\"><h3>Contacts</h3>" + btn("ct-scan", "Scan inbox for new numbers / titles / birthdays", "btn-primary")
        + "<div id=\"ct-out\"></div><h4>Suggestions (approve to apply)</h4>"
        + (sug.items || []).map((s) => row("<div class=\"crd-row-t\">" + esc(s.name) + "</div><div class=\"crd-row-s\">" + esc(s.field) + ": " + esc(s.old_value) + " → " + esc(s.new_value) + "</div><div class=\"crd-chips\">" + ckChip(s.status, s.status === "pending" ? "warn" : "ok") + "</div>", s.status === "pending" ? "<button class=\"btn btn-sm btn-outline\" data-sug-ok=\"" + s.id + "\">Approve</button> <button class=\"btn btn-sm btn-danger\" data-sug-no=\"" + s.id + "\">Reject</button>" : "", "user", "sky")).join("") + ((sug.items || []).length ? "" : ckEmpty("user", "No suggestions yet — scan your inbox first.", "", "sky")) + "</div></div>"
        + "<div class=\"crd\"><div class=\"crd-body\"><h3>Saved contacts</h3>" + (cs.items || []).map((c) => row("<div class=\"crd-row-t\">" + esc(c.name) + "</div><div class=\"crd-row-s\">" + esc(c.email) + " · " + esc(c.phone) + " · " + esc(c.title) + "</div>", "", "user", "sky")).join("") + ((cs.items || []).length ? "" : ckEmpty("user", "No contacts saved yet.", "", "sky")) + "</div></div>"
        + "<div class=\"crd\"><div class=\"crd-body\">" + field("Name", "<input id=\"ct-name\">") + field("Email", "<input id=\"ct-email\">") + field("Phone", "<input id=\"ct-phone\">") + btn("ct-add", "Add contact", "btn-primary") + "</div></div>";
    },
    unsub: async () => {
      const [ov, list] = await Promise.all([api("/api/v2/mail/unsubscribe"), api("/api/v2/mail/unsubscribe/list")]);
      return "<div class=\"crd\"><div class=\"crd-body\"><h3>Bulk unsubscribe</h3><p class=\"muted\">Counts from your mail only. The app cannot click unsubscribe for you — it records your choice and shows each sender's unsubscribe link (if found in the mail). Bill/work senders are protected.</p>"
        + (ov.senders || []).map((s) => "<label class=\"crd-row\" style=\"display:flex;gap:10px;align-items:flex-start\"><input type=\"checkbox\" class=\"unsub-cb\" data-email=\"" + esc(s.sender_email) + "\" data-name=\"" + esc(s.sender_name) + "\"" + (s.unsub_status ? " disabled" : "") + "> <span>" + esc(s.sender_name) + " (" + esc(s.sender_email) + ") — " + s.c + " mails, " + (s.never_opened ? "never opened" : "opened") + (s.unsub_status ? " · " + esc(s.unsub_status) : "") + "</span></label>").join("") + ((ov.senders || []).length ? "" : ckEmpty("mail", "No bulk senders found in your mail.", "", "sky"))
        + "<br>" + btn("unsub-go", "Unsubscribe selected", "btn-primary") + " <div id=\"unsub-out\"></div></div></div>"
        + "<div class=\"crd\"><div class=\"crd-body\"><h3>Requested</h3>" + (list.items || []).map((u) => row("<div class=\"crd-row-t\">" + esc(u.sender_email) + "</div><div class=\"crd-chips\">" + ckChip(u.status, "neutral") + "</div>", "<button class=\"btn btn-sm btn-outline\" data-unsub-del=\"" + u.id + "\">Undo</button>", "mail", "sky")).join("") + ((list.items || []).length ? "" : ckEmpty("mail", "No unsubscribe requests yet.", "", "sky")) + "</div></div>";
    },
    jobs: async () => {
      const [jobs, rep] = await Promise.all([api("/api/v2/mail/jobs"), api("/api/v2/mail/jobs/report")]);
      return "<div class=\"crd\"><div class=\"crd-body\"><h3>Job applications</h3><div class=\"crd-stats\">" + ckStat(rep.counts.applied || 0, "Applied", "en") + ckStat(rep.counts.interview || 0, "Interview", "en") + ckStat(rep.counts.offer || 0, "Offer", "en") + ckStat(rep.counts.rejected || 0, "Rejected", "en") + "</div>"
        + btn("job-scan", "Scan inbox for application mail", "btn-primary") + " <div id=\"job-out\"></div>"
        + (jobs.items || []).map((j) => row("<div class=\"crd-row-t\">" + esc(j.company) + "</div><div class=\"crd-row-s\">" + esc(j.role) + (j.interview_date ? " · interview " + esc(j.interview_date) : "") + "</div><div class=\"crd-chips\">" + ckChip(j.status, j.status === "offer" ? "ok" : j.status === "interview" ? "warn" : j.status === "rejected" ? "danger" : "info") + "</div>", "", "briefcase", "gold")).join("") + ((jobs.items || []).length ? "" : ckEmpty("briefcase", "No applications tracked yet.", "", "gold")) + "</div></div>"
        + "<div class=\"crd\"><div class=\"crd-body\">" + field("Company", "<input id=\"job-co\">") + field("Role", "<input id=\"job-role\">")
        + field("Status", "<select id=\"job-st\"><option>applied</option><option>interview</option><option>offer</option><option>rejected</option><option>waiting</option></select>")
        + field("Interview date", "<input id=\"job-date\" type=\"date\">") + btn("job-add", "Add application", "btn-primary") + "</div></div>";
    },
    docs: async () => {
      const [docs, up] = await Promise.all([api("/api/v2/mail/docs"), api("/api/v2/mail/docs/upcoming")]);
      return "<div class=\"crd\"><div class=\"crd-body\"><h3>Document expiry</h3>" + btn("doc-scan", "Scan inbox for passport / visa / licence mail", "btn-primary") + " <div id=\"doc-out\"></div>"
        + (up.items || []).map((d) => row("<div class=\"crd-row-t\">" + esc(d.doc_name) + "</div><div class=\"crd-row-s\">" + esc(d.doc_type) + " · " + esc(d.expiry_date || "—") + " · " + d.days_left + " days</div><div class=\"crd-chips\">" + ckChip(d.alert_level, String(d.alert_level || "").toLowerCase().indexOf("urgent") >= 0 ? "danger" : "warn") + "</div>", "<button class=\"btn btn-sm btn-outline\" data-doc-rem=\"" + d.id + "\">Set 90/30/7-day reminders</button>", "doc", "amber")).join("") + ((up.items || []).length ? "" : ckEmpty("doc", "No documents expiring soon.", "", "amber")) + "</div></div>"
        + "<div class=\"crd\"><div class=\"crd-body\">" + field("Type", "<select id=\"doc-type\"><option>passport</option><option>visa</option><option>license</option><option>certificate</option><option>other</option></select>")
        + field("Document name", "<input id=\"doc-name\">") + field("Expiry date", "<input id=\"doc-exp\" type=\"date\">") + btn("doc-add", "Add document", "btn-primary") + "</div></div>";
    },
    dm: async () => {
      const [dms, sum] = await Promise.all([api("/api/v2/mail/dm?limit=50"), api("/api/v2/mail/dm/summary")]);
      return "<div class=\"crd\"><div class=\"crd-body\"><h3>Unified DM inbox</h3><p class=\"muted\">WhatsApp: only named (whitelisted) chats. Facebook/Instagram: only messages you paste. Unread: " + sum.unread_total + ". " + (sum.summary_points || []).map(esc).join(" ") + "</p>"
        + (dms.items || []).map((m) => row("<div class=\"crd-row-t\">" + esc(m.sender) + "</div><div class=\"crd-row-s\">" + esc(m.body) + "</div><div class=\"crd-chips\">" + ckChip(m.platform, "neutral") + (m.is_read ? "" : ckChip("Unread", "info")) + "</div>", (m.is_read ? "" : "<button class=\"btn btn-sm btn-outline\" data-dm-read=\"" + m.id + "\">Mark read</button> ") + "<button class=\"btn btn-sm btn-outline\" data-dm-draft=\"" + m.id + "\">Draft reply</button>", "message", "sky")).join("") + ((dms.items || []).length ? "" : ckEmpty("message", "No DMs yet — paste one above.", "", "sky")) + "</div></div>"
        + "<div class=\"crd\"><div class=\"crd-body\">" + field("Platform", "<select id=\"dm-pl\"><option>whatsapp</option><option>facebook</option><option>instagram</option></select>")
        + field("Whitelisted chat name (WhatsApp only)", "<input id=\"dm-wl\">") + field("Sender", "<input id=\"dm-sender\">")
        + field("Message (pasted)", "<textarea id=\"dm-body\"></textarea>") + btn("dm-add", "Add DM", "btn-primary") + " <div id=\"dm-out\"></div></div></div>"
        + "<div class=\"crd\"><div class=\"crd-body\"><h3>Import an export file (Facebook / Instagram / WhatsApp)</h3><p class=\"muted\">Paste the export here — Facebook/Instagram: the JSON export (messages array). WhatsApp: the .txt export, plus the whitelisted chat name. Only chats you named are imported.</p>"
        + field("Platform", "<select id=\"dm-imp-pl\"><option value=\"facebook\">facebook</option><option value=\"instagram\">instagram</option><option value=\"whatsapp\">whatsapp</option></select>")
        + field("Whitelisted chat name (WhatsApp only)", "<input id=\"dm-imp-wl\">")
        + field("Export content (paste JSON or .txt)", "<textarea id=\"dm-imp-text\" rows=\"5\"></textarea>")
        + btn("dm-import", "Import export", "btn-primary") + " <div id=\"dm-imp-out\"></div></div></div>";
    },
    calls: async () => {
      const cs = await api("/api/v2/mail/calls");
      return "<div class=\"crd\"><div class=\"crd-body\"><h3>Missed calls & voicemail</h3>" + btn("call-sum", "Callback queue summary", "btn-primary") + " <div id=\"call-sum-out\"></div>"
        + (cs.items || []).map((c) => row("<div class=\"crd-row-t\">" + esc(c.caller_name || c.phone) + "</div><div class=\"crd-row-s\">" + esc(c.kind) + " · " + esc(c.reason || "") + "</div><div class=\"crd-chips\">" + (c.is_urgent ? ckChip("URGENT", "danger") : "") + (c.is_unknown ? ckChip("unknown number", "neutral") : "") + "</div>", "<button class=\"btn btn-sm btn-outline\" data-call-sum=\"" + c.id + "\">Summarise</button> <button class=\"btn btn-sm btn-outline\" data-call-draft=\"" + c.id + "\">Callback draft</button> <button class=\"btn btn-sm btn-outline\" data-call-ret=\"" + c.id + "\">Mark returned</button>", "phone", "rose")).join("") + ((cs.items || []).length ? "" : ckEmpty("phone", "No missed calls or voicemails logged.", "", "rose")) + " <div id=\"call-out\"></div></div></div>"
        + "<div class=\"crd\"><div class=\"crd-body\">" + field("Caller name", "<input id=\"call-name\">") + field("Phone", "<input id=\"call-phone\">")
        + field("Kind", "<select id=\"call-kind\"><option>missed</option><option>voicemail</option></select>")
        + field("Reason / transcript", "<textarea id=\"call-reason\"></textarea>") + btn("call-add", "Log call", "btn-primary") + "</div></div>";
    },
    emergency: async () => {
      const cs = await api("/api/v2/mail/emergency-contacts");
      return "<div class=\"crd\"><div class=\"crd-body\"><h3>Emergency contacts</h3><p class=\"muted\">Draft only — nobody is notified without your approval. App users get an in-app mail; others must be called/texted by you.</p>"
        + (cs.items || []).map((c) => row("<div class=\"crd-row-t\">" + esc(c.name) + "</div><div class=\"crd-row-s\">" + esc(c.relation) + " · " + esc(c.phone) + "</div><div class=\"crd-chips\">" + ckChip("priority " + c.priority, "warn") + "</div>", "<button class=\"btn btn-sm btn-danger\" data-em-del=\"" + c.id + "\">Delete</button>", "alert", "rose")).join("") + ((cs.items || []).length ? "" : ckEmpty("alert", "No emergency contacts yet.", "", "rose")) + "</div></div>"
        + "<div class=\"crd\"><div class=\"crd-body\">" + field("Name", "<input id=\"em-name\">") + field("Phone", "<input id=\"em-phone\">") + field("Relation", "<input id=\"em-rel\">") + field("Priority", "<input id=\"em-prio\" type=\"number\" min=\"1\" max=\"10\" value=\"1\">") + btn("em-add", "Add contact", "btn-primary") + "</div></div>"
        + "<div class=\"crd\"><div class=\"crd-body\">" + field("What happened?", "<textarea id=\"em-ctx\"></textarea>") + field("Hospital (optional)", "<input id=\"em-hosp\">") + btn("em-draft", "Make emergency draft", "btn-primary") + " <div id=\"em-out\"></div></div></div>";
    },
    scheduled: async () => {
      const s = await api("/api/v2/mail/scheduled");
      return "<div class=\"crd\"><div class=\"crd-body\"><h3>Scheduled jobs</h3><p class=\"muted\">Scheduled sends run only for drafts you scheduled yourself. Reminders only create a reminder row.</p>"
        + (s.items || []).map((j) => row("<div class=\"crd-row-t\">" + esc(String(j.kind || "").replace(/_/g, " ")) + "</div><div class=\"crd-row-s\">" + esc(j.run_at) + " · " + esc(j.repeat) + "</div><div class=\"crd-chips\">" + ckChip(j.status, j.status === "pending" ? "warn" : "ok") + "</div>", j.status === "pending" ? "<button class=\"btn btn-sm btn-danger\" data-sch-del=\"" + j.id + "\">Cancel</button>" : "", "clock", "slate")).join("") + ((s.items || []).length ? "" : ckEmpty("clock", "No scheduled jobs.", "", "slate")) + "</div></div>";
    },
  };
  function bindSection(body, lang) {
    const q = (id) => body.querySelector("#" + id);
    const on = (id, fn) => { const el = q(id); if (el) el.onclick = fn; };
    const out = (id, txt) => { const el = q(id); if (el) el.innerHTML = txt; };
    const reload = () => renderV3(sec);
    on("wa-add", async () => { try { await api("/api/v2/mail/whatsapp", { method: "POST", body: JSON.stringify({ name: q("wa-name").value, kind: q("wa-kind").value }) }); toast("Saved."); reload(); } catch (e) { toast(e.message); } });
    let waSel = null;
    body.querySelectorAll("[data-wa-msgs]").forEach((b) => { b.onclick = async () => { waSel = b.getAttribute("data-wa-msgs"); const txt = q("wa-paste").value.trim(); if (!txt) { toast("Paste messages first, then press Import."); return; } const msgs = txt.split("\n").filter(Boolean).map((l) => { const i = l.indexOf(":"); return i > 0 ? { sender: l.slice(0, i).trim(), body: l.slice(i + 1).trim() } : { sender: "?", body: l }; }); try { const r = await api("/api/v2/mail/whatsapp/" + waSel + "/messages", { method: "POST", body: JSON.stringify({ messages: msgs }) }); toast("Imported " + r.imported); reload(); } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-wa-del]").forEach((b) => { b.onclick = async () => { if (!confirm("Delete this chat?")) return; try { await api("/api/v2/mail/whatsapp/" + b.getAttribute("data-wa-del"), { method: "DELETE" }); reload(); } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-wa-sum]").forEach((b) => { b.onclick = async () => { try { const r = await api("/api/v2/mail/whatsapp/" + b.getAttribute("data-wa-sum") + "/draft-reply", { method: "POST", body: "{}" }); out("wa-out", "<div class=\"crd\"><div class=\"crd-body\"><pre>" + esc(r.draft) + "</pre><p class=\"muted\">Draft only — not sent.</p></div></div>"); } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-wa-export]").forEach((b) => { b.onclick = async () => { const txt = q("wa-paste").value.trim(); if (!txt) { toast("Paste the .txt export first, then press Import .txt export."); return; } try { const r = await api("/api/v2/mail/whatsapp/" + b.getAttribute("data-wa-export") + "/export", { method: "POST", body: JSON.stringify({ export_text: txt }) }); toast("Imported " + r.imported + " message(s) from export."); reload(); } catch (e) { toast(e.message); } }; });
    on("ooo-save", async () => { try { await api("/api/v2/mail/ooo", { method: "PUT", body: JSON.stringify({ enabled: q("ooo-on").checked, start_date: q("ooo-start").value || null, end_date: q("ooo-end").value || null, alt_contact: q("ooo-alt").value, msg_internal: q("ooo-mi").value, msg_external: q("ooo-me").value }) }); out("ooo-out", "Saved."); } catch (e) { toast(e.message); } });
    on("vm-make", async () => { try { const r = await api("/api/v2/mail/voice-draft", { method: "POST", body: JSON.stringify({ transcript: q("vm-text").value, to_email: q("vm-to").value || undefined, tone: q("vm-tone").value }) }); out("vm-out", "<div class=\"crd\"><div class=\"crd-body\"><b>Subject:</b> " + esc(r.draft.subject) + "<pre>" + esc(r.draft.body) + "</pre><button class=\"btn btn-primary\" id=\"vm-save\">Save as mail draft</button></div></div>"); const sv = body.querySelector("#vm-save"); if (sv) sv.onclick = async () => { try { await api("/api/v2/mail/voice-drafts/" + r.item.id + "/save", { method: "POST", body: "{}" }); toast("Saved as mail draft."); } catch (e) { toast(e.message); } }; } catch (e) { toast(e.message); } });
    on("ct-scan", async () => { try { const r = await api("/api/v2/mail/scan-contacts", { method: "POST", body: "{}" }); out("ct-out", "Created " + r.created + " suggestion(s)."); reload(); } catch (e) { toast(e.message); } });
    on("ct-add", async () => { try { await api("/api/v2/mail/contacts", { method: "POST", body: JSON.stringify({ name: q("ct-name").value, email: q("ct-email").value, phone: q("ct-phone").value }) }); reload(); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-sug-ok]").forEach((b) => { b.onclick = async () => { try { await api("/api/v2/mail/contact-suggestions/" + b.getAttribute("data-sug-ok") + "/approve", { method: "POST", body: "{}" }); reload(); } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-sug-no]").forEach((b) => { b.onclick = async () => { try { await api("/api/v2/mail/contact-suggestions/" + b.getAttribute("data-sug-no") + "/reject", { method: "POST", body: "{}" }); reload(); } catch (e) { toast(e.message); } }; });
    on("unsub-go", async () => { const sel = Array.from(body.querySelectorAll(".unsub-cb:checked")).map((c) => ({ sender_email: c.getAttribute("data-email"), sender_name: c.getAttribute("data-name") })); if (!sel.length) { toast("Select at least one sender."); return; } try { const r = await api("/api/v2/mail/unsubscribe", { method: "POST", body: JSON.stringify({ senders: sel }) }); out("unsub-out", r.items.map((i) => row("<div class=\"crd-row-t\">" + esc(i.sender_email) + "</div><div class=\"crd-row-s\">" + esc(i.link_note) + "</div>", i.unsubscribe_link ? "<a href=\"" + esc(i.unsubscribe_link) + "\" target=\"_blank\">open link</a>" : "", "mail", "sky")).join("")); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-unsub-del]").forEach((b) => { b.onclick = async () => { try { await api("/api/v2/mail/unsubscribe/" + b.getAttribute("data-unsub-del"), { method: "DELETE" }); reload(); } catch (e) { toast(e.message); } }; });
    on("job-scan", async () => { try { const r = await api("/api/v2/mail/scan-jobs", { method: "POST", body: "{}" }); out("job-out", "<div class=\"crd\"><div class=\"crd-body\">" + r.found.map((f) => row("<div class=\"crd-row-t\">" + esc(f.company) + "</div><div class=\"crd-row-s\">" + esc(f.role) + "</div><div class=\"crd-chips\">" + ckChip(f.status, "info") + "</div>", "<button class=\"btn btn-sm btn-outline\" data-job-add=\"" + esc(JSON.stringify(f)) + "\">Add</button>", "briefcase", "gold")).join("") + "</div></div>"); body.querySelectorAll("[data-job-add]").forEach((b) => { b.onclick = async () => { const f = JSON.parse(b.getAttribute("data-job-add")); try { await api("/api/v2/mail/jobs", { method: "POST", body: JSON.stringify({ company: f.company, role: f.role, status: f.status, interview_date: f.interview_date }) }); reload(); } catch (e) { toast(e.message); } }; }); } catch (e) { toast(e.message); } });
    on("job-add", async () => { try { await api("/api/v2/mail/jobs", { method: "POST", body: JSON.stringify({ company: q("job-co").value, role: q("job-role").value, status: q("job-st").value, interview_date: q("job-date").value || null }) }); reload(); } catch (e) { toast(e.message); } });
    on("doc-scan", async () => { try { const r = await api("/api/v2/mail/scan-docs", { method: "POST", body: "{}" }); out("doc-out", "<div class=\"crd\"><div class=\"crd-body\">" + r.found.map((f) => row("<div class=\"crd-row-t\">" + esc(f.doc_name) + "</div><div class=\"crd-row-s\">" + esc(f.doc_type) + " · expiry " + esc(f.expiry_date || "?") + "</div>", "<button class=\"btn btn-sm btn-outline\" data-doc-add=\"" + esc(JSON.stringify(f)) + "\">Add</button>", "doc", "amber")).join("") + "</div></div>"); body.querySelectorAll("[data-doc-add]").forEach((b) => { b.onclick = async () => { const f = JSON.parse(b.getAttribute("data-doc-add")); try { await api("/api/v2/mail/docs", { method: "POST", body: JSON.stringify({ doc_type: f.doc_type, doc_name: f.doc_name, expiry_date: f.expiry_date }) }); reload(); } catch (e) { toast(e.message); } }; }); } catch (e) { toast(e.message); } });
    on("doc-add", async () => { try { await api("/api/v2/mail/docs", { method: "POST", body: JSON.stringify({ doc_type: q("doc-type").value, doc_name: q("doc-name").value, expiry_date: q("doc-exp").value || null }) }); reload(); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-doc-rem]").forEach((b) => { b.onclick = async () => { try { const r = await api("/api/v2/mail/docs/" + b.getAttribute("data-doc-rem") + "/reminders", { method: "POST", body: "{}" }); toast("Scheduled " + r.jobs.length + " reminder(s)."); } catch (e) { toast(e.message); } }; });
    on("dm-add", async () => { try { await api("/api/v2/mail/dm", { method: "POST", body: JSON.stringify({ platform: q("dm-pl").value, whitelist_name: q("dm-wl").value, sender: q("dm-sender").value, body: q("dm-body").value }) }); reload(); } catch (e) { toast(e.message); } });
    on("dm-import", async () => {
      const pl = q("dm-imp-pl").value;
      const text = q("dm-imp-text").value.trim();
      if (!text) { toast("Paste the export first."); return; }
      try {
        let body;
        if (pl === "whatsapp") {
          const wl = q("dm-imp-wl").value.trim();
          if (!wl) { toast("WhatsApp import needs the whitelisted chat name."); return; }
          body = { platform: "whatsapp", whitelist_name: wl, export_text: text };
        } else {
          let parsed; try { parsed = JSON.parse(text); } catch (e) { toast("Facebook/Instagram export must be JSON."); return; }
          body = { platform: pl, export_json: parsed };
        }
        const r = await api("/api/v2/mail/dm/import-export", { method: "POST", body: JSON.stringify(body) });
        out("dm-imp-out", "Imported " + (r.imported ?? 0) + " message(s).");
        toast("Imported " + (r.imported ?? 0) + " message(s)."); reload();
      } catch (e) { toast(e.message); }
    });
    body.querySelectorAll("[data-dm-read]").forEach((b) => { b.onclick = async () => { try { await api("/api/v2/mail/dm/" + b.getAttribute("data-dm-read") + "/read", { method: "POST", body: "{}" }); reload(); } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-dm-draft]").forEach((b) => { b.onclick = async () => { try { const r = await api("/api/v2/mail/dm/" + b.getAttribute("data-dm-draft") + "/draft-reply", { method: "POST", body: "{}" }); out("dm-out", "<div class=\"crd\"><div class=\"crd-body\"><pre>" + esc(r.draft) + "</pre></div></div>"); } catch (e) { toast(e.message); } }; });
    on("call-add", async () => { try { await api("/api/v2/mail/calls", { method: "POST", body: JSON.stringify({ caller_name: q("call-name").value, phone: q("call-phone").value, kind: q("call-kind").value, reason: q("call-reason").value }) }); reload(); } catch (e) { toast(e.message); } });
    on("call-sum", async () => { try { const d = await api("/api/v2/mail/calls/summary"); const q2 = d.queue || d.items || d.calls || []; out("call-sum-out", "<div class=\"crd\"><div class=\"crd-body\">" + (q2.length ? q2.map((c) => row("<div class=\"crd-row-t\">" + esc(c.caller_name || c.phone || "") + "</div><div class=\"crd-row-s\">" + esc(c.reason || c.summary || "") + "</div>", "", "phone", "rose")).join("") : "<p class=\"muted\">Nothing waiting to call back.</p>") + "</div></div>"); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-call-sum]").forEach((b) => { b.onclick = async () => { try { const r = await api("/api/v2/mail/calls/" + b.getAttribute("data-call-sum") + "/summarise", { method: "POST", body: "{}" }); out("call-out", "<div class=\"crd\"><div class=\"crd-body\"><p><b>Points:</b></p><ul>" + (r.points || []).map((p) => "<li>" + esc(p) + "</li>").join("") + "</ul><p><b>Actions:</b></p><ul>" + (r.actions || []).map((p) => "<li>" + esc(p) + "</li>").join("") + "</ul><p><b>Verdict:</b> " + esc(r.verdict || "") + "</p></div></div>"); } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-call-ret]").forEach((b) => { b.onclick = async () => { try { await api("/api/v2/mail/calls/" + b.getAttribute("data-call-ret") + "/returned", { method: "POST", body: "{}" }); toast("Marked returned."); reload(); } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-call-draft]").forEach((b) => { b.onclick = async () => { try { const r = await api("/api/v2/mail/calls/" + b.getAttribute("data-call-draft") + "/callback-draft", { method: "POST", body: "{}" }); out("call-out", "<div class=\"crd\"><div class=\"crd-body\"><pre>" + esc(r.draft) + "</pre><p class=\"muted\">Draft only — no call made.</p></div></div>"); } catch (e) { toast(e.message); } }; });
    on("em-add", async () => { try { await api("/api/v2/mail/emergency-contacts", { method: "POST", body: JSON.stringify({ name: q("em-name").value, phone: q("em-phone").value, relation: q("em-rel").value, priority: Number(q("em-prio").value) || 1 }) }); reload(); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-em-del]").forEach((b) => { b.onclick = async () => { if (!confirm("Delete?")) return; try { await api("/api/v2/mail/emergency-contacts/" + b.getAttribute("data-em-del"), { method: "DELETE" }); reload(); } catch (e) { toast(e.message); } }; });
    on("em-draft", async () => { try { const r = await api("/api/v2/mail/emergency-draft", { method: "POST", body: JSON.stringify({ context: q("em-ctx").value, hospital: q("em-hosp").value }) }); out("em-out", "<div class=\"crd\"><div class=\"crd-body\"><pre>" + esc(r.draft) + "</pre><p class=\"muted\">To: " + r.contacts.map((c) => esc(c.name)).join(", ") + " — draft only. Approve in AI chat to send.</p></div></div>"); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-sch-del]").forEach((b) => { b.onclick = async () => { if (!confirm("Cancel this scheduled job?")) return; try { await api("/api/v2/mail/scheduled/" + b.getAttribute("data-sch-del"), { method: "DELETE" }); reload(); } catch (e) { toast(e.message); } }; });
  }
})();
