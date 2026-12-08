'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["career"] = {
  group_bn: "ক্যারিয়ার", group_en: "Career",
  title_bn: "ক্যারিয়ার ও ব্যবসা", title_en: "Career & Business", icon: "💼",
  render: async function (parts) {
    const L = {
      bn: { title: "ক্যারিয়ার ও ব্যবসা", sub: "সিভি, চাকরির আবেদন, ইন্টারভিউ প্রস্তুতি ও ছোট ব্যবসার হিসাব — কোনো চাকরির বিজ্ঞাপন এখানে নেই; আবেদন আপনার নিজের খোঁজা চাকরির জন্য।",
        cv: "সিভি", apps: "আবেদন", qa: "ইন্টারভিউ প্রস্তুতি", biz: "ব্যবসা",
        fullName: "পুরো নাম", jobTitle: "পদের শিরোনাম (যেমন: Junior Developer)", email: "ইমেইল", phone: "ফোন",
        address: "ঠিকানা", summary: "নিজের সম্পর্কে সংক্ষেপে", education: "শিক্ষা (প্রতি লাইনে একটি করে)",
        experience: "অভিজ্ঞতা (প্রতি লাইনে একটি করে)", skills: "দক্ষতা (প্রতি লাইনে একটি করে)",
        coverLetter: "কভার লেটার", save: "সংরক্ষণ", preview: "প্রিভিউ", download: "HTML ডাউনলোড", print: "প্রিন্ট",
        noCv: "এখনো সিভি তৈরি হয়নি — নিচের ফর্মটি পূরণ করুন।",
        addApp: "আবেদন যোগ করুন", company: "কোম্পানি", role: "পদ", appliedDate: "আবেদনের তারিখ",
        status: "অবস্থা", notes: "নোট", applied: "আবেদন করেছি", interview: "ইন্টারভিউ", offer: "অফার", rejected: "বাতিল",
        noData: "এখনো কোনো তথ্য নেই।", del: "মুছুন", update: "আপডেট", cancel: "বাতিল",
        curated: "সাধারণ প্রশ্ন (তৈরি করা তালিকা)", yourQa: "আপনার নিজের প্রশ্ন ও উত্তর",
        addQa: "প্রশ্ন যোগ করুন", question: "প্রশ্ন", answer: "আপনার উত্তর", category: "ধরন",
        general: "সাধারণ", technical: "টেকনিক্যাল", hr: "এইচআর", salary: "বেতন", other: "অন্যান্য", tip: "পরামর্শ",
        bizRecords: "দৈনিক হিসাব (আয়/খরচ)", bizTitle: "বিবরণ", amount: "পরিমাণ (৳)", kind: "ধরন",
        income: "আয়", expense: "খরচ", source: "উৎস", shop: "দোকান", gig: "গিগ কাজ", online: "অনলাইন",
        service: "সেবা", recordDate: "তারিখ", add: "যোগ করুন",
        inventory: "মজুত (ইনভেন্টরি)", item: "পণ্যের নাম", stock: "মজুত সংখ্যা", buyPrice: "কেনা দাম (৳)",
        sellPrice: "বিক্রি দাম (৳)", stockValue: "মজুতের মূল্য", lowStock: "কম মজুত (৫ বা কম)",
        report: "ব্যবসার রিপোর্ট", profit: "লাভ", incomeTotal: "মোট আয়", expenseTotal: "মোট খরচ",
        month: "মাস", ownRecords: "⚠️ এই হিসাব আপনার নিজের লেখা রেকর্ড — কোনো দাম বা সংখ্যা অ্যাপ নিজে থেকে বানায় না।",
        savedMsg: "সংরক্ষিত হয়েছে।", delMsg: "মুছে ফেলা হয়েছে।", confirmDel: "মুছে ফেলতে চান?",
        edit: "সম্পাদনা", close: "বন্ধ করুন" },
      en: { title: "Career & Business", sub: "CV, job applications, interview prep and small-business records — no job listings here; the tracker is for jobs you find yourself.",
        cv: "CV", apps: "Applications", qa: "Interview prep", biz: "Business",
        fullName: "Full name", jobTitle: "Job title (e.g. Junior Developer)", email: "Email", phone: "Phone",
        address: "Address", summary: "About yourself, briefly", education: "Education (one per line)",
        experience: "Experience (one per line)", skills: "Skills (one per line)",
        coverLetter: "Cover letter", save: "Save", preview: "Preview", download: "Download HTML", print: "Print",
        noCv: "No CV yet — fill in the form below.",
        addApp: "Add an application", company: "Company", role: "Role", appliedDate: "Date applied",
        status: "Status", notes: "Notes", applied: "Applied", interview: "Interview", offer: "Offer", rejected: "Rejected",
        noData: "No data yet.", del: "Delete", update: "Update", cancel: "Cancel",
        curated: "General questions (curated list)", yourQa: "Your own questions & answers",
        addQa: "Add a question", question: "Question", answer: "Your answer", category: "Category",
        general: "General", technical: "Technical", hr: "HR", salary: "Salary", other: "Other", tip: "Tip",
        bizRecords: "Daily records (income/expense)", bizTitle: "Description", amount: "Amount (৳)", kind: "Type",
        income: "Income", expense: "Expense", source: "Source", shop: "Shop", gig: "Gig work", online: "Online",
        service: "Service", recordDate: "Date", add: "Add",
        inventory: "Inventory", item: "Item name", stock: "Stock count", buyPrice: "Buy price (৳)",
        sellPrice: "Sell price (৳)", stockValue: "Stock value", lowStock: "Low stock (5 or fewer)",
        report: "Business report", profit: "Profit", incomeTotal: "Total income", expenseTotal: "Total expense",
        month: "Month", ownRecords: "⚠️ These are your own entered records — the app never invents a price or number.",
        savedMsg: "Saved.", delMsg: "Deleted.", confirmDel: "Delete this?",
        edit: "Edit", close: "Close" }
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
    const crdOpen = (ic, title, sub, count, tint) => '<section class="crd">' + ckHead(ic, title, sub, count, tint) + '<div class="crd-body">';
    const crdClose = '</div></section>';
    const view = document.querySelector('#view');
    let tab = "cv";
    let month = new Date().toISOString().slice(0, 7);
    const csrf = async () => { if (typeof ensureCsrf === "function") await ensureCsrf(); };
    const post = async (path, body, method) => { await csrf(); return api(path, { method: method || "POST", body: JSON.stringify(body || {}) }); };
    const del = async (path) => { await csrf(); return api(path, { method: "DELETE" }); };
    const put = async (path, body) => { await csrf(); return api(path, { method: "PUT", body: JSON.stringify(body || {}) }); };
    const lines = (v) => (v || []).join("\n");
    const today = new Date().toISOString().slice(0, 10);

    function cvHtml(cv) {
      const li = (arr) => (arr || []).map((x) => '<li>' + esc(x) + '</li>').join('');
      return '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>CV — ' + esc(cv.full_name || '') + '</title>'
        + '<style>body{font-family:Arial,sans-serif;max-width:720px;margin:40px auto;padding:0 20px;color:#222}h1{margin-bottom:2px}h2{border-bottom:2px solid #333;padding-bottom:4px;margin-top:28px}ul{padding-left:20px}.muted{color:#666}pre{white-space:pre-wrap;font-family:inherit}</style></head><body>'
        + '<h1>' + esc(cv.full_name || '') + '</h1><p class="muted">' + esc(cv.title || '') + '</p>'
        + '<p>' + esc(cv.email || '') + (cv.phone ? ' · ' + esc(cv.phone) : '') + (cv.address ? '<br>' + esc(cv.address) : '') + '</p>'
        + (cv.summary ? '<h2>Summary</h2><p>' + esc(cv.summary) + '</p>' : '')
        + (cv.education && cv.education.length ? '<h2>Education</h2><ul>' + li(cv.education) + '</ul>' : '')
        + (cv.experience && cv.experience.length ? '<h2>Experience</h2><ul>' + li(cv.experience) + '</ul>' : '')
        + (cv.skills && cv.skills.length ? '<h2>Skills</h2><ul>' + li(cv.skills) + '</ul>' : '')
        + (cv.cover_letter ? '<h2>Cover Letter</h2><pre>' + esc(cv.cover_letter) + '</pre>' : '')
        + '</body></html>';
    }

    async function render() {
      let cv = null, apps = [], counts = {}, qa = { items: [], curated: [] }, records = [], inv = [], rep = null;
      try { cv = (await api('/api/v2/career/cv')).item; } catch (e) {}
      try { const d = await api('/api/v2/career/applications'); apps = d.items || []; counts = d.counts || {}; } catch (e) {}
      try { qa = await api('/api/v2/career/qa'); } catch (e) {}
      try { records = (await api('/api/v2/career/business/records')).items || []; } catch (e) {}
      try { inv = (await api('/api/v2/career/business/inventory')).items || []; } catch (e) {}
      try { rep = await api('/api/v2/career/business/report?month=' + encodeURIComponent(month)); } catch (e) {}

      const tabs = ["cv", "apps", "qa", "biz"];
      view.innerHTML = '<h1>' + esc(lt("title")) + '</h1><p class="muted">' + esc(lt("sub")) + '</p>'
        + '<div class="tabs">' + tabs.map((tb) => '<button class="tab' + (tab === tb ? ' active' : '') + '" data-tab="' + tb + '">' + esc(lt(tb)) + '</button>').join('') + '</div>'
        + '<div id="car-body"></div>';
      view.querySelectorAll('[data-tab]').forEach((b) => b.addEventListener('click', () => { tab = b.getAttribute('data-tab'); render(); }));
      const body = document.querySelector('#car-body');

      if (tab === "cv") {
        body.innerHTML = '<section class="crd">' + ckHead('doc', lt("cv"), null, cv ? 1 : null, 'slate') + '<div class="crd-body">'
          + (cv ? '<div id="cv-preview">' + cvHtml(cv).replace(/^<!DOCTYPE html>[\s\S]*<body>/, '').replace(/<\/body><\/html>$/, '') + '</div>'
            + '<p><button class="btn btn-primary" id="cv-download">' + esc(lt("download")) + '</button> <button class="btn btn-outline" id="cv-print">' + esc(lt("print")) + '</button></p>'
            : ckEmpty('doc', lt("noCv"), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'cv-name\').focus()">' + esc(lt("add")) + '</button>', 'slate'))
          + '<form id="cv-form">'
          + '<div class="field-row"><div class="field"><label>' + esc(lt("fullName")) + '</label><input id="cv-name" maxlength="200" value="' + esc(cv ? cv.full_name : '') + '"></div>'
          + '<div class="field"><label>' + esc(lt("jobTitle")) + '</label><input id="cv-title" maxlength="200" value="' + esc(cv ? cv.title : '') + '"></div></div>'
          + '<div class="field-row"><div class="field"><label>' + esc(lt("email")) + '</label><input id="cv-email" type="email" maxlength="200" value="' + esc(cv ? cv.email : '') + '"></div>'
          + '<div class="field"><label>' + esc(lt("phone")) + '</label><input id="cv-phone" maxlength="50" value="' + esc(cv ? cv.phone : '') + '"></div></div>'
          + '<div class="field"><label>' + esc(lt("address")) + '</label><input id="cv-address" maxlength="500" value="' + esc(cv ? cv.address : '') + '"></div>'
          + '<div class="field"><label>' + esc(lt("summary")) + '</label><textarea id="cv-summary">' + esc(cv ? cv.summary : '') + '</textarea></div>'
          + '<div class="field"><label>' + esc(lt("education")) + '</label><textarea id="cv-edu">' + esc(lines(cv ? cv.education : [])) + '</textarea></div>'
          + '<div class="field"><label>' + esc(lt("experience")) + '</label><textarea id="cv-exp">' + esc(lines(cv ? cv.experience : [])) + '</textarea></div>'
          + '<div class="field"><label>' + esc(lt("skills")) + '</label><textarea id="cv-skills">' + esc(lines(cv ? cv.skills : [])) + '</textarea></div>'
          + '<div class="field"><label>' + esc(lt("coverLetter")) + '</label><textarea id="cv-cover">' + esc(cv ? cv.cover_letter : '') + '</textarea></div>'
          + '<button class="btn btn-primary" type="submit">' + esc(lt("save")) + '</button></form></div></section>';
        const dl = document.querySelector('#cv-download');
        if (dl) dl.addEventListener('click', () => {
          const blob = new Blob([cvHtml(cv)], { type: 'text/html' });
          const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
          a.download = 'cv-' + (cv.full_name || 'my-cv').replace(/\s+/g, '-').toLowerCase() + '.html'; a.click();
          setTimeout(() => URL.revokeObjectURL(a.href), 5000);
        });
        const pr = document.querySelector('#cv-print');
        if (pr) pr.addEventListener('click', () => { const w = window.open('', '_blank'); if (w) { w.document.write(cvHtml(cv)); w.document.close(); w.focus(); w.print(); } });
        document.querySelector('#cv-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          try {
            await put('/api/v2/career/cv', { full_name: document.querySelector('#cv-name').value.trim(), title: document.querySelector('#cv-title').value.trim(), email: document.querySelector('#cv-email').value.trim(), phone: document.querySelector('#cv-phone').value.trim(), address: document.querySelector('#cv-address').value.trim(), summary: document.querySelector('#cv-summary').value, education: document.querySelector('#cv-edu').value, experience: document.querySelector('#cv-exp').value, skills: document.querySelector('#cv-skills').value, cover_letter: document.querySelector('#cv-cover').value });
            toast(lt("savedMsg")); render();
          } catch (err) { toast(err.message); }
        });
      }

      if (tab === "apps") {
        const statuses = ["applied", "interview", "offer", "rejected"];
        body.innerHTML = '<section class="crd">' + ckHead('briefcase', lt("addApp"), null, apps.length, 'gold') + '<div class="crd-body">'
          + '<div class="crd-stats">' + statuses.map((s) => ckStat(counts[s] || 0, lt(s), 'en')).join('') + '</div>'
          + '<form id="app-form">'
          + '<div class="field-row"><div class="field"><label>' + esc(lt("company")) + '</label><input id="ap-company" required maxlength="200"></div>'
          + '<div class="field"><label>' + esc(lt("role")) + '</label><input id="ap-role" required maxlength="200"></div></div>'
          + '<div class="field-row"><div class="field"><label>' + esc(lt("appliedDate")) + '</label><input id="ap-date" type="date" value="' + esc(today) + '"></div>'
          + '<div class="field"><label>' + esc(lt("status")) + '</label><select id="ap-status">' + statuses.map((s) => '<option value="' + s + '">' + esc(lt(s)) + '</option>').join('') + '</select></div></div>'
          + '<div class="field"><label>' + esc(lt("notes")) + '</label><textarea id="ap-notes"></textarea></div>'
          + '<button class="btn btn-primary" type="submit">' + esc(lt("add")) + '</button></form></div></section>'
          + '<section class="crd">' + ckHead('briefcase', lt("apps"), null, apps.length, 'gold') + '<div class="crd-body">'
          + (apps.length ? apps.map((a) => row('<div class="crd-row-t">' + esc(a.role) + ' — ' + esc(a.company) + '</div><div class="crd-row-s">' + esc(a.applied_date || '') + (a.notes ? ' · ' + esc(a.notes) : '') + '</div><div class="crd-chips">' + ckChip(lt(a.status), a.status === 'offer' ? 'ok' : a.status === 'interview' ? 'warn' : a.status === 'rejected' ? 'danger' : 'info') + '</div>', '<select data-app-status="' + a.id + '">' + statuses.map((s) => '<option value="' + s + '"' + (a.status === s ? ' selected' : '') + '>' + esc(lt(s)) + '</option>').join('') + '</select> <button class="btn btn-sm btn-danger" data-app-del="' + a.id + '">' + esc(lt("del")) + '</button>', 'briefcase', 'gold')).join('') : ckEmpty('briefcase', lt("noData"), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'ap-company\').focus()">' + esc(lt("add")) + '</button>', 'gold')) + '</div></section>';
        document.querySelector('#app-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          try { await post('/api/v2/career/applications', { company: document.querySelector('#ap-company').value.trim(), role: document.querySelector('#ap-role').value.trim(), applied_date: document.querySelector('#ap-date').value || undefined, status: document.querySelector('#ap-status').value, notes: document.querySelector('#ap-notes').value.trim() || undefined }); toast(lt("savedMsg")); render(); }
          catch (err) { toast(err.message); }
        });
        body.querySelectorAll('[data-app-status]').forEach((sel) => sel.addEventListener('change', async () => {
          try { await put('/api/v2/career/applications/' + sel.getAttribute('data-app-status'), { status: sel.value }); toast(lt("savedMsg")); render(); } catch (err) { toast(err.message); }
        }));
        body.querySelectorAll('[data-app-del]').forEach((b) => b.addEventListener('click', async () => { if (!confirm(lt("confirmDel"))) return; try { await del('/api/v2/career/applications/' + b.getAttribute('data-app-del')); toast(lt("delMsg")); render(); } catch (err) { toast(err.message); } }));
      }

      if (tab === "qa") {
        const cats = ["general", "technical", "hr", "salary", "other"];
        body.innerHTML = '<section class="crd">' + ckHead('message', lt("curated"), null, (qa.curated || []).length, 'sky') + '<div class="crd-body">'
          + ((qa.curated || []).map((q) => row('<div class="crd-row-t">' + esc(LANG === 'bn' ? q.q_bn : q.q_en) + '</div><div class="crd-row-s">' + esc(lt("tip")) + ': ' + esc(LANG === 'bn' ? q.tip_bn : q.tip_en) + '</div>', '', 'message', 'sky')).join('') || ckEmpty('message', lt("noData"), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'qa-q\').focus()">' + esc(lt("add")) + '</button>', 'sky')) + '</div></section>'
          + '<section class="crd">' + ckHead('edit', lt("addQa"), null, null, 'sky') + '<div class="crd-body"><form id="qa-form">'
          + '<div class="field"><label>' + esc(lt("question")) + '</label><input id="qa-q" required maxlength="1000"></div>'
          + '<div class="field"><label>' + esc(lt("answer")) + '</label><textarea id="qa-a"></textarea></div>'
          + '<div class="field"><label>' + esc(lt("category")) + '</label><select id="qa-cat">' + cats.map((c) => '<option value="' + c + '">' + esc(lt(c)) + '</option>').join('') + '</select></div>'
          + '<button class="btn btn-primary" type="submit">' + esc(lt("add")) + '</button></form></div></section>'
          + '<section class="crd">' + ckHead('checkCircle', lt("yourQa"), null, (qa.items || []).length, 'sky') + '<div class="crd-body">'
          + ((qa.items || []).length ? (qa.items || []).map((q) => row('<div class="crd-row-t">' + esc(q.question) + '</div>' + (q.answer ? '<div class="crd-row-s">' + esc(q.answer) + '</div>' : '') + '<div class="crd-chips">' + ckChip(lt(q.category) || q.category, 'info') + '</div>', '<button class="btn btn-sm btn-outline" data-qa-edit="' + q.id + '">' + esc(lt("edit")) + '</button> <button class="btn btn-sm btn-danger" data-qa-del="' + q.id + '">' + esc(lt("del")) + '</button>', 'checkCircle', 'sky')).join('') : ckEmpty('checkCircle', lt("noData"), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'qa-q\').focus()">' + esc(lt("add")) + '</button>', 'sky')) + '</div></section>';
        document.querySelector('#qa-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          try { await post('/api/v2/career/qa', { question: document.querySelector('#qa-q').value.trim(), answer: document.querySelector('#qa-a').value.trim() || undefined, category: document.querySelector('#qa-cat').value }); toast(lt("savedMsg")); render(); }
          catch (err) { toast(err.message); }
        });
        body.querySelectorAll('[data-qa-del]').forEach((b) => b.addEventListener('click', async () => { if (!confirm(lt("confirmDel"))) return; try { await del('/api/v2/career/qa/' + b.getAttribute('data-qa-del')); toast(lt("delMsg")); render(); } catch (err) { toast(err.message); } }));
        body.querySelectorAll('[data-qa-edit]').forEach((b) => b.addEventListener('click', () => {
          const q = (qa.items || []).find((x) => String(x.id) === b.getAttribute('data-qa-edit'));
          if (!q) return;
          openModal('<h2>' + esc(lt("edit")) + '</h2><div class="field"><label>' + esc(lt("answer")) + '</label><textarea id="qa-edit-a">' + esc(q.answer || '') + '</textarea></div><button class="btn btn-primary" id="qa-edit-go">' + esc(lt("save")) + '</button> <button class="btn btn-sm btn-ghost" id="qa-edit-cancel">' + esc(lt("cancel")) + '</button>');
          document.querySelector('#qa-edit-cancel').addEventListener('click', closeModal);
          document.querySelector('#qa-edit-go').addEventListener('click', async () => {
            try { await put('/api/v2/career/qa/' + q.id, { answer: document.querySelector('#qa-edit-a').value }); closeModal(); toast(lt("savedMsg")); render(); } catch (err) { toast(err.message); }
          });
        }));
      }

      if (tab === "biz") {
        const srcs = ["shop", "gig", "online", "service", "other"];
        body.innerHTML = '<div class="crd"><div class="crd-body" style="display:flex;gap:12px;align-items:flex-start;padding-top:16px"><span class="crd-ico tint-amber">' + (K ? K.icon('alert', 21) : '') + '</span><p style="margin:0;line-height:1.55;font-weight:600">' + esc(lt("ownRecords")) + '</p></div></div>'
          + '<div class="field" style="max-width:220px"><label>' + esc(lt("month")) + '</label><input id="biz-month" type="month" value="' + esc(month) + '"></div>'
          + (rep ? '<div class="crd-stats"><div class="crd-stat"><b>' + esc(fmtMoney(rep.income_total)) + '</b><span>' + esc(lt("incomeTotal")) + '</span></div><div class="crd-stat"><b>' + esc(fmtMoney(rep.expense_total)) + '</b><span>' + esc(lt("expenseTotal")) + '</span></div><div class="crd-stat"><b>' + esc(fmtMoney(rep.profit)) + '</b><span>' + esc(lt("profit")) + '</span></div></div>'
            + ((rep.low_stock || []).length ? '<section class="crd">' + ckHead('alert', lt("lowStock"), null, rep.low_stock.length, 'rose') + '<div class="crd-body">' + rep.low_stock.map((x) => row('<div class="crd-row-t">' + esc(x.item) + '</div><div class="crd-chips">' + ckChip(String(x.stock), 'danger') + '</div>', '', 'alert', 'rose')).join('') + '</div></section>' : '') : '')
          + '<section class="crd">' + ckHead('money', lt("bizRecords"), null, records.length, 'gold') + '<div class="crd-body"><form id="biz-form">'
          + '<div class="field"><label>' + esc(lt("bizTitle")) + '</label><input id="bz-title" required maxlength="200"></div>'
          + '<div class="form-grid form-grid-4"><div class="field"><label>' + esc(lt("kind")) + '</label><select id="bz-kind"><option value="income">' + esc(lt("income")) + '</option><option value="expense">' + esc(lt("expense")) + '</option></select></div>'
          + '<div class="field"><label>' + esc(lt("amount")) + '</label><input id="bz-amount" type="number" min="0.01" max="1000000000" step="0.01" required></div>'
          + '<div class="field"><label>' + esc(lt("source")) + '</label><select id="bz-source">' + srcs.map((s) => '<option value="' + s + '">' + esc(lt(s)) + '</option>').join('') + '</select></div>'
          + '<div class="field"><label>' + esc(lt("recordDate")) + '</label><input id="bz-date" type="date" value="' + esc(today) + '"></div></div>'
          + '<button class="btn btn-primary" type="submit">' + esc(lt("add")) + '</button></form>'
          + (records.length ? records.slice(0, 20).map((r) => row('<div class="crd-row-t">' + esc(r.title) + '</div><div class="crd-row-s">' + esc(lt(r.source) || r.source) + ' · ' + esc(r.record_date || '') + '</div><div class="crd-chips">' + ckChip(lt(r.kind), r.kind === 'income' ? 'ok' : 'danger') + '</div>', '<b>' + esc(fmtMoney(r.amount)) + '</b> <button class="btn btn-sm btn-danger" data-bz-del="' + r.id + '">' + esc(lt("del")) + '</button>', 'money', r.kind === 'income' ? 'green' : 'rose')).join('') : ckEmpty('money', lt("noData"), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'bz-title\').focus()">' + esc(lt("add")) + '</button>', 'gold')) + '</div></section>'
          + '<section class="crd">' + ckHead('bag', lt("inventory"), null, inv.length, 'gold') + '<div class="crd-body"><form id="inv-form">'
          + '<div class="field-row"><div class="field"><label>' + esc(lt("item")) + '</label><input id="iv-item" required maxlength="200"></div>'
          + '<div class="field"><label>' + esc(lt("stock")) + '</label><input id="iv-stock" type="number" min="0" step="1" value="0" required></div></div>'
          + '<div class="field-row"><div class="field"><label>' + esc(lt("buyPrice")) + '</label><input id="iv-buy" type="number" min="0.01" max="1000000000" step="0.01" required></div>'
          + '<div class="field"><label>' + esc(lt("sellPrice")) + '</label><input id="iv-sell" type="number" min="0.01" max="1000000000" step="0.01" required></div></div>'
          + '<button class="btn btn-primary" type="submit">' + esc(lt("add")) + '</button></form>'
          + (inv.length ? inv.map((x) => row('<div class="crd-row-t">' + esc(x.item) + '</div><div class="crd-row-s">' + esc(lt("buyPrice")) + ' ' + esc(fmtMoney(x.buy_price)) + ' · ' + esc(lt("sellPrice")) + ' ' + esc(fmtMoney(x.sell_price)) + ' · ' + esc(lt("stockValue")) + ': ' + esc(fmtMoney(x.stock_value_sell || 0)) + '</div><div class="crd-chips">' + ckChip(lt("stock") + ': ' + x.stock, Number(x.stock) <= 5 ? 'danger' : 'ok') + '</div>', '<button class="btn btn-sm btn-outline" data-inv-edit="' + x.id + '">' + esc(lt("edit")) + '</button> <button class="btn btn-sm btn-danger" data-inv-del="' + x.id + '">' + esc(lt("del")) + '</button>', 'bag', 'gold')).join('') : ckEmpty('bag', lt("noData"), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'iv-item\').focus()">' + esc(lt("add")) + '</button>', 'gold')) + '</div></section>';
        document.querySelector('#biz-month').addEventListener('change', (e) => { month = e.target.value || month; render(); });
        document.querySelector('#biz-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          try { await post('/api/v2/career/business/records', { title: document.querySelector('#bz-title').value.trim(), kind: document.querySelector('#bz-kind').value, amount: Number(document.querySelector('#bz-amount').value), source: document.querySelector('#bz-source').value, record_date: document.querySelector('#bz-date').value || undefined }); toast(lt("savedMsg")); render(); }
          catch (err) { toast(err.message); }
        });
        document.querySelector('#inv-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          try { await post('/api/v2/career/business/inventory', { item: document.querySelector('#iv-item').value.trim(), stock: Number(document.querySelector('#iv-stock').value), buy_price: Number(document.querySelector('#iv-buy').value), sell_price: Number(document.querySelector('#iv-sell').value) }); toast(lt("savedMsg")); render(); }
          catch (err) { toast(err.message); }
        });
        body.querySelectorAll('[data-bz-del]').forEach((b) => b.addEventListener('click', async () => { if (!confirm(lt("confirmDel"))) return; try { await del('/api/v2/career/business/records/' + b.getAttribute('data-bz-del')); toast(lt("delMsg")); render(); } catch (err) { toast(err.message); } }));
        body.querySelectorAll('[data-inv-del]').forEach((b) => b.addEventListener('click', async () => { if (!confirm(lt("confirmDel"))) return; try { await del('/api/v2/career/business/inventory/' + b.getAttribute('data-inv-del')); toast(lt("delMsg")); render(); } catch (err) { toast(err.message); } }));
        body.querySelectorAll('[data-inv-edit]').forEach((b) => b.addEventListener('click', () => {
          const x = inv.find((v) => String(v.id) === b.getAttribute('data-inv-edit'));
          if (!x) return;
          openModal('<h2>' + esc(lt("edit")) + ' — ' + esc(x.item) + '</h2><div class="field"><label>' + esc(lt("stock")) + '</label><input id="iv-edit-stock" type="number" min="0" step="1" value="' + esc(String(x.stock)) + '"></div><div class="field"><label>' + esc(lt("sellPrice")) + '</label><input id="iv-edit-sell" type="number" min="0.01" step="0.01" value="' + esc(String(x.sell_price)) + '"></div><button class="btn btn-primary" id="iv-edit-go">' + esc(lt("save")) + '</button> <button class="btn btn-sm btn-ghost" id="iv-edit-cancel">' + esc(lt("cancel")) + '</button>');
          document.querySelector('#iv-edit-cancel').addEventListener('click', closeModal);
          document.querySelector('#iv-edit-go').addEventListener('click', async () => {
            try { await put('/api/v2/career/business/inventory/' + x.id, { stock: Number(document.querySelector('#iv-edit-stock').value), sell_price: Number(document.querySelector('#iv-edit-sell').value) }); closeModal(); toast(lt("savedMsg")); render(); } catch (err) { toast(err.message); }
          });
        }));
      }
    }
    await render();
    if (window.V2_career_v3) await window.V2_career_v3(view);
  }
};

/* v3 additions — features 401, 405-409, 412-417, 419, 421, 423-425. */
window.V2_career_v3 = async function (view) {
  const L = {
    bn: { t: "নতুন: চাকরি খোঁজা, বেতন, প্রপোজাল, ইনভয়েস, কর্মচারী, মিটিং ও আরও অনেক কিছু",
      note: "লাইভ চাকরি/টেন্ডার খোঁজা ও লিংকডইনে পোস্ট করা এখানে হয় না — সবকিছু আপনার নিজের লেখা রেকর্ড ও খসড়া। বাজারের বেতন, করের হার বা ফি অ্যাপ জানে না।",
      liStudio: "লিংকডইন ব্র্যান্ডিং স্টুডিও (খসড়া)", field: "ক্ষেত্র", headline: "হেডলাইন", experience: "অভিজ্ঞতা", skills: "দক্ষতা (কমা দিয়ে)", achievements: "অর্জন", generate: "প্রোফাইল তৈরি করুন", postIdeas: "পোস্টের ধারণা", trending: "ট্রেন্ডিং বিষয়", showTrends: "ট্রেন্ড দেখুন", liNote: "লিংকডইনে পোস্ট করা যায় না — এখানে শুধু খসড়া তৈরি হয়, নিজে কপি করে পোস্ট করুন। ট্রেন্ডের তালিকাটি লাইভ নয়, কিউরেট করা।",
      jobs: "সংরক্ষিত চাকরি (নিজে খুঁজে পাওয়া)", source: "উৎস", company: "কোম্পানি", role: "পদ",
      deadline: "আবেদনের শেষ তারিখ", url: "লিংক", status: "অবস্থা", notes: "নোট",
      add: "যোগ করুন", del: "মুছুন", remind: "রিমাইন্ডার", save: "সংরক্ষণ",
      salary: "বেতন নেগোসিয়েশন", city: "শহর", current: "বর্তমান বেতন (৳)", minExp: "ন্যূনতম প্রত্যাশা (৳)",
      ideal: "আদর্শ প্রত্যাশা (৳)", script: "কথার খসড়া দেখুন", clauses: "অফার লেটারের শর্ত",
      proposals: "আপওয়ার্ক/ফাইভার প্রপোজাল", platform: "প্ল্যাটফর্ম", client: "ক্লায়েন্ট",
      jobTitle: "কাজের শিরোনাম", rate: "দাম (৳)", duration: "সময় (দিন)", text: "প্রপোজালের লেখা",
      invoices: "ফ্রিল্যান্স ইনভয়েস", items: "আইটেম (বিবরণ:টাকা, প্রতি লাইনে একটি)", due: "জমার তারিখ",
      method: "পেমেন্ট মাধ্যম", followup: "ফলো-আপ খসড়া", summary: "হিসাব",
      bizreg: "ব্যবসা রেজিস্ট্রেশন", bizType: "ব্যবসার ধরন", bizName: "ব্যবসার নাম",
      licences: "ট্রেড লাইসেন্স", licNo: "লাইসেন্স নম্বর", authority: "কর্তৃপক্ষ",
      expiry: "মেয়াদ", fee: "ফি (৳, আপনার লেখা)",
      vat: "ভ্যাট (মাসিক)", tax: "আয়কর রিটার্ন", month: "মাস (YYYY-MM)", sales: "বিক্রি (৳)",
      vatColl: "ভ্যাট সংগ্রহ (৳)", year: "বছর", tin: "টিআইএন", income: "আয় (৳)",
      deductions: "কর ছাড়ের খাত (প্রতি লাইনে একটি)", returnDead: "রিটার্ন জমার শেষ তারিখ",
      employees: "কর্মচারী", empName: "নাম", phone: "ফোন", joining: "যোগদানের তারিখ",
      att: "হাজিরা", attDate: "তারিখ", attStatus: "হাজিরা", attSummary: "মাসের হাজিরা",
      payroll: "বেতন ও পে-রোল", basic: "মূল বেতন (৳)", allow: "ভাতা (৳)", deduct: "কাটছাঁট (৳)",
      overtime: "ওভারটাইম (৳)", bonus: "বোনাস (৳)", payslip: "পে-স্লিপ", report: "মাসের রিপোর্ট",
      meetings: "মিটিং", title: "শিরোনাম", date: "তারিখ", start: "শুরু", end: "শেষ",
      attendees: "অংশগ্রহণকারী", agenda: "এজেন্ডা", decisions: "সিদ্ধান্ত", actions: "করণীয় (প্রতি লাইনে একটি)",
      emails: "পেশাদার ইমেইল", audience: "প্রাপক", lang: "ভাষা", subject: "বিষয়",
      toName: "প্রাপকের নাম", points: "মূল কথা (প্রতি লাইনে একটি)", generate: "খসড়া বানান",
      portfolio: "পোর্টফোলিও", skill: "দক্ষতা", description: "বিবরণ", feedback: "ক্লায়েন্টের মতামত",
      posts: "লিংকডইন ব্র্যান্ডিং (খসড়া)", topic: "বিষয়", draftText: "পোস্টের খসড়া",
      postDate: "পোস্টের তারিখ", plan: "সপ্তাহের পরিকল্পনা",
      clients: "ক্লায়েন্ট (CRM)", email: "ইমেইল", preferences: "পছন্দ", lastContact: "শেষ যোগাযোগ",
      interaction: "যোগাযোগের নোট", followup: "ফলো-আপ রিমাইন্ডার",
      tenders: "টেন্ডার", org: "প্রতিষ্ঠান", documents: "কাগজপত্র (প্রতি লাইনে একটি)", result: "ফলাফল",
      roadmaps: "ক্যারিয়ার রোডম্যাপ", targetRole: "লক্ষ্যের পদ", currentLevel: "বর্তমান স্তর",
      resource: "শেখার উৎস", certificate: "সার্টিফিকেট",
      leave: "ছুটি ও অফিসের কাগজ", leaveType: "ছুটির ধরন", startDate: "শুরুর তারিখ",
      endDate: "শেষের তারিখ", reason: "কারণ", totalDays: "মোট দিন", balance: "ছুটির ব্যালেন্স",
      officeDocs: "অফিসের কাগজ (খসড়া)", docType: "কাগজের ধরন",
      noData: "এখনো কোনো তথ্য নেই।", saved: "সংরক্ষিত হয়েছে।", ownNote: "সব অঙ্ক ও তারিখ আপনার নিজের লেখা।" },
    en: { t: "New: Job Search, Salary, Proposals, Invoices, Staff, Meetings & more",
      note: "Live job/tender search and LinkedIn posting are not available here — everything is your own records and drafts. The app knows no market salary, tax rate or fee.",
      liStudio: "LinkedIn branding studio (drafts)", field: "Field", headline: "Headline", experience: "Experience", skills: "Skills (comma separated)", achievements: "Achievements", generate: "Generate profile", postIdeas: "Post ideas", trending: "Trending topics", showTrends: "Show trends", liNote: "Posting to LinkedIn is not possible — drafts are made here, copy and post them yourself. The trends list is curated, not live.",
      jobs: "Saved Jobs (found by you)", source: "Source", company: "Company", role: "Role",
      deadline: "Application deadline", url: "Link", status: "Status", notes: "Notes",
      add: "Add", del: "Delete", remind: "Reminder", save: "Save",
      salary: "Salary Negotiation", city: "City", current: "Current pay (৳)", minExp: "Minimum expected (৳)",
      ideal: "Ideal expected (৳)", script: "Show talking points", clauses: "Offer-letter clauses",
      proposals: "Upwork/Fiverr Proposals", platform: "Platform", client: "Client",
      jobTitle: "Job title", rate: "Rate (৳)", duration: "Duration (days)", text: "Proposal text",
      invoices: "Freelance Invoices", items: "Items (desc:amount, one per line)", due: "Due date",
      method: "Payment method", followup: "Follow-up draft", summary: "Summary",
      bizreg: "Business Registration", bizType: "Business type", bizName: "Business name",
      licences: "Trade Licence", licNo: "Licence number", authority: "Authority",
      expiry: "Expiry", fee: "Fee (৳, your entry)",
      vat: "VAT (monthly)", tax: "Income Tax Return", month: "Month (YYYY-MM)", sales: "Sales (৳)",
      vatColl: "VAT collected (৳)", year: "Year", tin: "TIN", income: "Income (৳)",
      deductions: "Deduction heads (one per line)", returnDead: "Return deadline",
      employees: "Employees", empName: "Name", phone: "Phone", joining: "Joining date",
      att: "Attendance", attDate: "Date", attStatus: "Attendance", attSummary: "Monthly attendance",
      payroll: "Payroll & Salary", basic: "Basic (৳)", allow: "Allowances (৳)", deduct: "Deductions (৳)",
      overtime: "Overtime (৳)", bonus: "Bonus (৳)", payslip: "Payslip", report: "Monthly report",
      meetings: "Meetings", title: "Title", date: "Date", start: "Start", end: "End",
      attendees: "Attendees", agenda: "Agenda", decisions: "Decisions", actions: "Action items (one per line)",
      emails: "Professional Emails", audience: "Audience", lang: "Language", subject: "Subject",
      toName: "Recipient name", points: "Key points (one per line)", generate: "Generate draft",
      portfolio: "Portfolio", skill: "Skill", description: "Description", feedback: "Client feedback",
      posts: "LinkedIn Branding (drafts)", topic: "Topic", draftText: "Post draft",
      postDate: "Post date", plan: "Weekly plan",
      clients: "Clients (CRM)", email: "Email", preferences: "Preferences", lastContact: "Last contact",
      interaction: "Interaction note", followup: "Follow-up reminder",
      tenders: "Tenders", org: "Organisation", documents: "Documents (one per line)", result: "Result",
      roadmaps: "Career Roadmap", targetRole: "Target role", currentLevel: "Current level",
      resource: "Learning resource", certificate: "Certificate",
      leave: "Leave & Office Documents", leaveType: "Leave type", startDate: "Start date",
      endDate: "End date", reason: "Reason", totalDays: "Total days", balance: "Leave balance",
      officeDocs: "Office Documents (drafts)", docType: "Document type",
      noData: "No data yet.", saved: "Saved.", ownNote: "All figures and dates are your own entries." }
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
  const CARD_ICON = {};
  const CARD_TINT = {};
  const ci = (key, ic, tint) => { CARD_ICON[key] = ic; CARD_TINT[key] = tint; };
  ci(lt('jobs'), 'briefcase', 'gold'); ci(lt('salary'), 'money', 'gold'); ci(lt('proposals'), 'doc', 'sky');
  ci(lt('invoices'), 'money', 'gold'); ci(lt('bizreg'), 'doc', 'slate'); ci(lt('licences'), 'award', 'amber');
  ci(lt('vat') + ' / ' + lt('tax'), 'percent', 'gold');
  ci(lt('employees') + ' / ' + lt('att') + ' / ' + lt('payroll'), 'users', 'teal');
  ci(lt('meetings'), 'users', 'sky'); ci(lt('emails'), 'mail', 'sky'); ci(lt('portfolio'), 'star', 'gold');
  ci(lt('posts'), 'edit', 'slate'); ci(lt('clients'), 'users', 'teal'); ci(lt('tenders'), 'doc', 'amber');
  ci(lt('roadmaps'), 'target', 'sky'); ci(lt('leave') + ' / ' + lt('officeDocs'), 'calendar', 'teal');
  ci(lt('liStudio'), 'globe', 'sky');
  const csrf = async () => { try { if (typeof ensureCsrf === 'function') await ensureCsrf(); } catch (e) {} };
  const post = async (p, b, m) => { await csrf(); return api(p, { method: m || 'POST', body: JSON.stringify(b || {}) }); };
  const put = async (p, b) => { await csrf(); return api(p, { method: 'PUT', body: JSON.stringify(b || {}) }); };
  const del = async (p) => { await csrf(); return api(p, { method: 'DELETE' }); };
  const box = document.createElement('div');
  box.id = 'v3-career';
  view.appendChild(box);
  const card = (t, sub, inner) => '<section class="crd">' + ckHead(CARD_ICON[t] || 'info', t, sub, null, CARD_TINT[t] || 'slate') + '<div class="crd-body">' + inner + '</div></section>';
  const inp = (id, label, type, extra) => '<div class="field"><label>' + esc(label) + '</label><input id="' + id + '" type="' + (type || 'text') + '" ' + (extra || '') + '></div>';
  const sel = (id, label, opts) => '<div class="field"><label>' + esc(label) + '</label><select id="' + id + '">' + opts.map((o) => '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>').join('') + '</select></div>';
  const ta = (id, label, rows) => '<div class="field"><label>' + esc(label) + '</label><textarea id="' + id + '" rows="' + (rows || 2) + '"></textarea></div>';
  const val = (id) => { const el = box.querySelector('#' + id); return el ? el.value.trim() : ''; };
  async function renderAll() {
    let html = '<h2>' + esc(lt('t')) + '</h2>' + '<div class="crd"><div class="crd-body" style="display:flex;gap:12px;align-items:flex-start;padding-top:16px"><span class="crd-ico tint-sky">' + (K ? K.icon('info', 21) : '') + '</span><span style="line-height:1.55">' + esc(lt('note')) + '</span></div></div>';
    // saved jobs
    let jobs = [];
    try { jobs = (await api('/api/v2/career/saved-jobs')).items || []; } catch (e) {}
    html += card(lt('jobs'), '',
      '<div class="form-grid form-grid-4">' + sel('j-src', lt('source'), [['bdjobs', 'BDJobs'], ['linkedin', 'LinkedIn'], ['other', 'Other / অন্যান্য']]) + inp('j-comp', lt('company')) + inp('j-role', lt('role')) + inp('j-dead', lt('deadline'), 'date') + '</div>'
      + inp('j-url', lt('url'))
      + '<button class="btn btn-primary btn-sm" id="j-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (jobs.length ? jobs.map((j) => row('<div class="crd-row-t">' + esc(j.role) + ' — ' + esc(j.company) + '</div><div class="crd-row-s">' + esc(j.deadline || '—') + '</div><div class="crd-chips">' + ckChip('match ' + j.match_score + ' skills', 'info') + '</div>', '<button class="btn btn-sm btn-outline" data-j-rem="' + j.id + '">' + esc(lt('remind')) + '</button> <button class="btn btn-sm btn-danger" data-j-del="' + j.id + '">' + esc(lt('del')) + '</button>', 'briefcase', 'gold')).join('') : ckEmpty('briefcase', lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+ esc(lt('add')) + '</button>', 'gold')) + '</div>');
    // salary
    let sals = [];
    try { sals = (await api('/api/v2/career/salary')).items || []; } catch (e) {}
    html += card(lt('salary'), '',
      '<div class="form-grid form-grid-4">' + inp('s-role', lt('role')) + inp('s-city', lt('city')) + inp('s-cur', lt('current'), 'number', 'step="0.01"') + inp('s-min', lt('minExp'), 'number', 'step="0.01"') + inp('s-ideal', lt('ideal'), 'number', 'step="0.01"') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="s-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (sals.length ? sals.map((s) => row('<div class="crd-row-t">' + esc(s.role) + '</div><div class="crd-row-s">' + esc(fmtMoney(s.min_expected || 0)) + ' – ' + esc(fmtMoney(s.ideal || 0)) + '</div>', '<button class="btn btn-sm btn-outline" data-s-script="' + s.id + '">' + esc(lt('script')) + '</button> <button class="btn btn-sm btn-danger" data-s-del="' + s.id + '">' + esc(lt('del')) + '</button>', 'money', 'gold')).join('') : ckEmpty('briefcase', lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+ esc(lt('add')) + '</button>', 'gold')) + '</div><div id="s-out"></div>');
    // proposals
    let props = [];
    try { props = (await api('/api/v2/career/proposals')).items || []; } catch (e) {}
    html += card(lt('proposals'), '',
      '<div class="form-grid form-grid-3">' + sel('pp-plat', lt('platform'), [['upwork', 'Upwork'], ['fiverr', 'Fiverr'], ['direct', 'Direct / সরাসরি'], ['other', 'Other / অন্যান্য']]) + inp('pp-client', lt('client')) + inp('pp-title', lt('jobTitle')) + '</div>'
      + '<div class="field-row">' + inp('pp-rate', lt('rate'), 'number', 'step="0.01"') + inp('pp-dur', lt('duration'), 'number') + '</div>'
      + ta('pp-text', lt('text'), 3)
      + '<button class="btn btn-primary btn-sm" id="pp-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (props.length ? props.map((p) => row('<div class="crd-row-t">' + esc(p.job_title) + '</div><div class="crd-row-s">' + esc(p.platform) + ' · ' + esc(fmtMoney(p.rate || 0)) + '</div><div class="crd-chips">' + ckChip(p.status, p.status === 'accepted' ? 'ok' : p.status === 'rejected' ? 'danger' : 'info') + '</div>', '<button class="btn btn-sm btn-danger" data-pp-del="' + p.id + '">' + esc(lt('del')) + '</button>', 'doc', 'sky')).join('') : ckEmpty('briefcase', lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+ esc(lt('add')) + '</button>', 'gold')) + '</div>');
    // invoices
    let invs = [];
    try { invs = (await api('/api/v2/career/invoices')).items || []; } catch (e) {}
    html += card(lt('invoices'), '',
      '<div class="form-grid form-grid-3">' + inp('iv-client', lt('client')) + inp('iv-due', lt('due'), 'date') + sel('iv-method', lt('method'), [['bkash', 'bKash'], ['nagad', 'Nagad'], ['bank', 'Bank / ব্যাংক'], ['paypal', 'PayPal'], ['cash', 'Cash / নগদ'], ['other', 'Other / অন্যান্য']]) + '</div>'
      + ta('iv-items', lt('items'), 2)
      + '<button class="btn btn-primary btn-sm" id="iv-add">' + esc(lt('add')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="iv-sum">' + esc(lt('summary')) + '</button><div id="iv-out"></div>'
      + '<div>' + (invs.length ? invs.map((v) => row('<div class="crd-row-t">' + esc(v.client) + ' — ' + esc(fmtMoney(v.total)) + '</div><div class="crd-row-s">' + esc(v.due_date || '—') + '</div><div class="crd-chips">' + ckChip(v.status, v.status === 'paid' ? 'ok' : 'warn') + '</div>', '<button class="btn btn-sm btn-outline" data-iv-fu="' + v.id + '">' + esc(lt('followup')) + '</button> <button class="btn btn-sm btn-danger" data-iv-del="' + v.id + '">' + esc(lt('del')) + '</button>', 'money', 'gold')).join('') : ckEmpty('briefcase', lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+ esc(lt('add')) + '</button>', 'gold')) + '</div>');
    // biz reg + licences
    let regs = [];
    try { regs = (await api('/api/v2/career/biz-reg')).items || []; } catch (e) {}
    html += card(lt('bizreg'), '',
      '<div class="field-row">' + sel('br-type', lt('bizType'), [['proprietorship', 'Proprietorship / একক মালিকানা'], ['partnership', 'Partnership / অংশীদারি'], ['company', 'Company / কোম্পানি'], ['other', 'Other / অন্যান্য']]) + inp('br-name', lt('bizName')) + '</div>'
      + '<button class="btn btn-primary btn-sm" id="br-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (regs.length ? regs.map((r) => row('<div class="crd-row-t">' + esc(r.business_name) + '</div><div class="crd-row-s">' + esc(r.business_type) + '</div><div class="crd-chips">' + ckChip(String(r.steps.filter((s) => s.done).length) + '/' + String(r.steps.length), 'info') + ckChip(r.status, 'neutral') + '</div>', '<button class="btn btn-sm btn-danger" data-br-del="' + r.id + '">' + esc(lt('del')) + '</button>', 'doc', 'slate')).join('') : ckEmpty('briefcase', lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+ esc(lt('add')) + '</button>', 'gold')) + '</div>');
    let lics = [];
    try { lics = (await api('/api/v2/career/licences')).items || []; } catch (e) {}
    html += card(lt('licences'), '',
      '<div class="form-grid form-grid-4">' + inp('lc-name', lt('bizName')) + inp('lc-no', lt('licNo')) + sel('lc-auth', lt('authority'), [['city', 'City Corporation / সিটি'], ['union', 'Union / ইউনিয়ন'], ['other', 'Other / অন্যান্য']]) + inp('lc-exp', lt('expiry'), 'date') + inp('lc-fee', lt('fee'), 'number', 'step="0.01"') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="lc-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (lics.length ? lics.map((l) => row('<div class="crd-row-t">' + esc(l.business_name) + '</div><div class="crd-row-s">' + esc(l.expiry_date || '—') + '</div>', '<button class="btn btn-sm btn-outline" data-lc-rem="' + l.id + '">' + esc(lt('remind')) + '</button> <button class="btn btn-sm btn-danger" data-lc-del="' + l.id + '">' + esc(lt('del')) + '</button>', 'award', 'amber')).join('') : ckEmpty('briefcase', lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+ esc(lt('add')) + '</button>', 'gold')) + '</div>');
    // VAT + tax
    html += card(lt('vat') + ' / ' + lt('tax'), lt('ownNote'),
      '<div class="form-grid form-grid-3">' + inp('vt-month', lt('month'), 'month') + inp('vt-sales', lt('sales'), 'number', 'step="0.01"') + inp('vt-vat', lt('vatColl'), 'number', 'step="0.01"') + '</div>'
      + '<button class="btn btn-sm btn-outline" id="vt-add">' + esc(lt('add')) + '</button>'
      + '<div class="form-grid form-grid-4">' + inp('tx-year', lt('year'), 'number') + inp('tx-tin', lt('tin')) + inp('tx-inc', lt('income'), 'number', 'step="0.01"') + inp('tx-dead', lt('returnDead'), 'date') + '</div>'
      + ta('tx-ded', lt('deductions'))
      + '<button class="btn btn-primary btn-sm" id="tx-add">' + esc(lt('add')) + '</button><div id="tx-list"></div>');
    // employees + attendance + payroll
    let emps = [];
    try { emps = (await api('/api/v2/career/employees')).items || []; } catch (e) {}
    html += card(lt('employees') + ' / ' + lt('att') + ' / ' + lt('payroll'), '',
      '<div class="form-grid form-grid-4">' + inp('em-name', lt('empName')) + inp('em-role', lt('role')) + inp('em-phone', lt('phone')) + inp('em-join', lt('joining'), 'date') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="em-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (emps.length ? emps.map((e) => row('<div class="crd-row-t">' + esc(e.name) + '</div><div class="crd-row-s">' + esc(e.role) + '</div>', '<button class="btn btn-sm btn-outline" data-em-att="' + e.id + '">' + esc(lt('att')) + '</button> <button class="btn btn-sm btn-danger" data-em-del="' + e.id + '">' + esc(lt('del')) + '</button>', 'users', 'teal')).join('') : ckEmpty('briefcase', lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+ esc(lt('add')) + '</button>', 'gold')) + '</div>'
      + '<div class="field-row">' + inp('at-date', lt('attDate'), 'date') + inp('at-month', lt('month'), 'month') + '</div>'
      + '<button class="btn btn-sm btn-outline" id="at-sum">' + esc(lt('attSummary')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="pr-rep">' + esc(lt('report')) + '</button><div id="at-out"></div>'
      + '<div id="pr-form"></div>');
    // meetings
    let cm = [];
    try { cm = (await api('/api/v2/career/meetings')).items || []; } catch (e) {}
    html += card(lt('meetings'), '',
      '<div class="form-grid form-grid-4">' + inp('cm-title', lt('title')) + inp('cm-date', lt('date'), 'date') + inp('cm-start', lt('start'), 'time') + inp('cm-end', lt('end'), 'time') + '</div>'
      + inp('cm-att', lt('attendees')) + ta('cm-agenda', lt('agenda')) + ta('cm-actions', lt('actions'))
      + '<button class="btn btn-primary btn-sm" id="cm-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (cm.length ? cm.map((m) => row('<div class="crd-row-t">' + esc(m.title) + '</div><div class="crd-row-s">' + esc(m.meeting_date) + ' · ' + esc(m.start_time) + '–' + esc(m.end_time) + '</div>', '<button class="btn btn-sm btn-outline" data-cm-rem="' + m.id + '">' + esc(lt('remind')) + '</button> <button class="btn btn-sm btn-danger" data-cm-del="' + m.id + '">' + esc(lt('del')) + '</button>', 'users', 'sky')).join('') : ckEmpty('briefcase', lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+ esc(lt('add')) + '</button>', 'gold')) + '</div>');
    // emails + portfolio + posts
    html += card(lt('emails'), '',
      '<div class="form-grid form-grid-4">' + sel('em-aud', lt('audience'), [['client', 'Client / ক্লায়েন্ট'], ['boss', 'Boss / বস'], ['colleague', 'Colleague / সহকর্মী'], ['other', 'Other / অন্যান্য']]) + sel('em-lang', lt('lang'), [['en', 'English'], ['bn', 'বাংলা']]) + inp('em-subj', lt('subject')) + inp('em-to', lt('toName')) + '</div>'
      + ta('em-points', lt('points'))
      + '<button class="btn btn-primary btn-sm" id="em-gen">' + esc(lt('generate')) + '</button><div id="em-out"></div>');
    let pf = [];
    try { pf = (await api('/api/v2/career/portfolio')).items || []; } catch (e) {}
    html += card(lt('portfolio'), '',
      '<div class="form-grid form-grid-3">' + inp('pf-title', lt('title')) + inp('pf-skill', lt('skill')) + inp('pf-url', lt('url')) + '</div>'
      + ta('pf-desc', lt('description')) + ta('pf-fb', lt('feedback'))
      + '<button class="btn btn-primary btn-sm" id="pf-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (pf.length ? pf.map((p) => row('<div class="crd-row-t">' + esc(p.title) + '</div><div class="crd-row-s">' + esc(p.skill) + '</div>', '<button class="btn btn-sm btn-danger" data-pf-del="' + p.id + '">' + esc(lt('del')) + '</button>', 'star', 'gold')).join('') : ckEmpty('briefcase', lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+ esc(lt('add')) + '</button>', 'gold')) + '</div>');
    html += card(lt('posts'), '',
      '<div class="field-row">' + inp('po-topic', lt('topic')) + inp('po-date', lt('postDate'), 'date') + '</div>'
      + ta('po-text', lt('draftText'), 3)
      + '<button class="btn btn-primary btn-sm" id="po-add">' + esc(lt('add')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="po-plan">' + esc(lt('plan')) + '</button><div id="po-out"></div>');
    // clients CRM
    let cc = [];
    try { cc = (await api('/api/v2/career/clients')).items || []; } catch (e) {}
    html += card(lt('clients'), '',
      '<div class="form-grid form-grid-4">' + inp('cc-name', lt('empName')) + inp('cc-phone', lt('phone')) + inp('cc-email', lt('email')) + inp('cc-comp', lt('company')) + '</div>'
      + ta('cc-pref', lt('preferences'))
      + '<button class="btn btn-primary btn-sm" id="cc-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (cc.length ? cc.map((c) => row('<div class="crd-row-t">' + esc(c.name) + '</div><div class="crd-row-s">' + esc(c.company) + ' · ' + esc(c.last_interaction || '—') + '</div>', '<button class="btn btn-sm btn-outline" data-cc-fu="' + c.id + '">' + esc(lt('followup')) + '</button> <button class="btn btn-sm btn-danger" data-cc-del="' + c.id + '">' + esc(lt('del')) + '</button>', 'users', 'teal')
        + '<div class="field-row"><div class="field"><label>' + esc(lt('interaction')) + '</label><input data-cc-note="' + c.id + '"></div>'
        + '<button class="btn btn-sm btn-outline" data-cc-note-add="' + c.id + '">' + esc(lt('add')) + '</button></div>').join('') : ckEmpty('briefcase', lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+ esc(lt('add')) + '</button>', 'gold')) + '</div>');
    // tenders + roadmaps
    let tn = [];
    try { tn = (await api('/api/v2/career/tenders')).items || []; } catch (e) {}
    html += card(lt('tenders'), '',
      '<div class="form-grid form-grid-3">' + inp('tn-title', lt('title')) + inp('tn-org', lt('org')) + inp('tn-dead', lt('deadline'), 'date') + '</div>'
      + ta('tn-docs', lt('documents'))
      + '<button class="btn btn-primary btn-sm" id="tn-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (tn.length ? tn.map((t) => row('<div class="crd-row-t">' + esc(t.title) + '</div><div class="crd-row-s">' + esc(t.organisation) + ' · ' + esc(t.deadline || '—') + '</div><div class="crd-chips">' + ckChip(t.status, 'info') + '</div>', '<button class="btn btn-sm btn-outline" data-tn-rem="' + t.id + '">' + esc(lt('remind')) + '</button> <button class="btn btn-sm btn-danger" data-tn-del="' + t.id + '">' + esc(lt('del')) + '</button>', 'doc', 'amber')).join('') : ckEmpty('briefcase', lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+ esc(lt('add')) + '</button>', 'gold')) + '</div>');
    let rms = [];
    try { rms = (await api('/api/v2/career/roadmaps')).items || []; } catch (e) {}
    html += card(lt('roadmaps'), '',
      '<div class="field-row">' + inp('rm-target', lt('targetRole')) + inp('rm-level', lt('currentLevel')) + '</div>'
      + '<button class="btn btn-primary btn-sm" id="rm-add">' + esc(lt('add')) + '</button>'
      + '<div>' + (rms.length ? rms.map((r) => row('<div class="crd-row-t">' + esc(r.target_role) + '</div><div class="crd-row-s">' + esc(String(r.done_steps)) + '/' + esc(String(r.total_steps)) + '</div>' + ckBar(r.total_steps > 0 ? Math.round((r.done_steps / r.total_steps) * 100) : 0, 'info'), '<button class="btn btn-sm btn-danger" data-rm-del="' + r.id + '">' + esc(lt('del')) + '</button>', 'target', 'sky')
        + '<div class="field-row"><div class="field"><label>' + esc(lt('skill')) + '</label><input data-rm-skill="' + r.id + '"></div>'
        + '<div class="field"><label>' + esc(lt('resource')) + '</label><input data-rm-res="' + r.id + '"></div>'
        + '<button class="btn btn-sm btn-outline" data-rm-step="' + r.id + '">' + esc(lt('add')) + '</button></div>').join('') : ckEmpty('briefcase', lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+ esc(lt('add')) + '</button>', 'gold')) + '</div>');
    // leave + office docs
    html += card(lt('leave') + ' / ' + lt('officeDocs'), '',
      '<div class="form-grid form-grid-3">' + inp('lv-year', lt('year'), 'number') + sel('lv-type', lt('leaveType'), [['annual', 'Annual / বার্ষিক'], ['sick', 'Sick / অসুস্থতা'], ['emergency', 'Emergency / জরুরি'], ['other', 'Other / অন্যান্য']]) + inp('lv-total', lt('totalDays'), 'number') + '</div>'
      + '<button class="btn btn-sm btn-outline" id="lv-allow">' + esc(lt('save')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="lv-bal">' + esc(lt('balance')) + '</button><div id="lv-bal-out"></div>'
      + '<div class="field-row">' + inp('lv-start', lt('startDate'), 'date') + inp('lv-end', lt('endDate'), 'date') + '</div>'
      + ta('lv-reason', lt('reason'))
      + '<button class="btn btn-primary btn-sm" id="lv-add">' + esc(lt('add')) + '</button>'
      + '<div class="field-row">' + sel('od-type', lt('docType'), [['leave_application', 'Leave Application / ছুটির আবেদন'], ['experience_certificate', 'Experience Certificate / অভিজ্ঞতার সনদ'], ['noc', 'NOC / এনওসি'], ['resignation', 'Resignation / পদত্যাগপত্র'], ['joining_letter', 'Joining Letter / যোগদানপত্র']]) + inp('od-title', lt('title')) + '</div>'
      + '<button class="btn btn-sm btn-outline" id="od-add">' + esc(lt('add')) + '</button><div id="od-out"></div>');
    // LinkedIn branding studio (419)
    html += card(lt('liStudio'), lt('liNote'),
      '<div class="field-row">' + sel('li-field', lt('field'), [['tech', 'Tech / প্রযুক্তি'], ['business', 'Business / ব্যবসা'], ['education', 'Education / শিক্ষা'], ['health', 'Health / স্বাস্থ্য'], ['design', 'Design / ডিজাইন'], ['other', 'Other / অন্যান্য']]) + inp('li-head', lt('headline')) + '</div>'
      + ta('li-exp', lt('experience'), 2)
      + '<div class="field-row">' + inp('li-skills', lt('skills')) + inp('li-ach', lt('achievements')) + '</div>'
      + '<button class="btn btn-primary btn-sm" id="li-gen">' + esc(lt('generate')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="li-trend">' + esc(lt('showTrends')) + '</button><div id="li-out"></div>');
    box.innerHTML = html;
    const bind = (id, fn) => { const el = box.querySelector('#' + id); if (el) el.onclick = fn; };
    const toastErr = (e) => toast(e.message);
    bind('li-gen', async () => {
      try {
        const r = await post('/api/v2/career/linkedin/generate', { field: box.querySelector('#li-field').value, headline: val('li-head'), experience: val('li-exp'), skills: val('li-skills').split(',').map((x) => x.trim()).filter(Boolean), achievements: val('li-ach') });
        const ideas = r.post_ideas || [];
        box.querySelector('#li-out').innerHTML = '<div class="crd"><div class="crd-body"><p><b>' + esc(LANG === 'bn' ? 'সারাংশ' : 'Summary') + ':</b></p><p>' + esc(r.summary || '') + '</p>'
          + (r.skills ? '<p class="muted">' + esc(r.skills.join(', ')) + '</p>' : '')
          + '<p><b>' + esc(lt('postIdeas')) + ':</b></p><ol>' + ideas.map((i) => '<li>' + esc(typeof i === 'string' ? i : (i.title || i.text || '')) + '</li>').join('') + '</ol>'
          + '<p class="muted">' + esc(LANG === 'bn' ? 'খসড়া সংরক্ষিত হয়েছে — লিংকডইনে নিজে কপি করে পোস্ট করুন।' : 'Draft saved — copy and post it on LinkedIn yourself.') + '</p></div></div>';
      } catch (e) { toastErr(e); }
    });
    bind('li-trend', async () => {
      try {
        const r = await api('/api/v2/career/linkedin/trending?field=' + encodeURIComponent(box.querySelector('#li-field').value));
        const topics = r.topics || [];
        box.querySelector('#li-out').innerHTML = '<div class="crd"><div class="crd-body"><p><b>' + esc(lt('trending')) + ':</b></p><ol>' + topics.map((t) => '<li>' + esc(typeof t === 'string' ? t : (t.title || t.topic || '')) + '</li>').join('') + '</ol>'
          + '<p class="muted">' + esc(r.note_en || r.note || (LANG === 'bn' ? 'এই তালিকা লাইভ নয়।' : 'This list is not live.')) + '</p></div></div>';
      } catch (e) { toastErr(e); }
    });
    bind('j-add', async () => { try { await post('/api/v2/career/saved-jobs', { source: box.querySelector('#j-src').value, company: val('j-comp'), role: val('j-role'), deadline: val('j-dead') || null, url: val('j-url') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('s-add', async () => { try { await post('/api/v2/career/salary', { role: val('s-role'), city: val('s-city'), current_pay: val('s-cur') ? Number(val('s-cur')) : null, min_expected: val('s-min') ? Number(val('s-min')) : null, ideal: val('s-ideal') ? Number(val('s-ideal')) : null }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('pp-add', async () => { try { await post('/api/v2/career/proposals', { platform: box.querySelector('#pp-plat').value, client: val('pp-client'), job_title: val('pp-title'), rate: val('pp-rate') ? Number(val('pp-rate')) : null, duration_days: val('pp-dur') ? Number(val('pp-dur')) : null, proposal_text: val('pp-text') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('iv-add', async () => {
      try {
        const items = val('iv-items').split('\n').filter((x) => x.trim()).map((line) => { const i = line.lastIndexOf(':'); return { desc: line.slice(0, i).trim() || line.trim(), amount: Number(line.slice(i + 1)) || 0 }; });
        await post('/api/v2/career/invoices', { client: val('iv-client'), items, due_date: val('iv-due') || null, payment_method: box.querySelector('#iv-method').value }); toast(lt('saved')); renderAll();
      } catch (e) { toastErr(e); }
    });
    bind('iv-sum', async () => { try { const r = await api('/api/v2/career/invoices/summary'); box.querySelector('#iv-out').innerHTML = '<p>' + esc(lt('summary')) + ': unpaid ' + esc(fmtMoney(r.unpaid_total)) + ' · paid ' + esc(fmtMoney(r.paid_total)) + '</p>'; } catch (e) { toastErr(e); } });
    bind('br-add', async () => { try { await post('/api/v2/career/biz-reg', { business_type: box.querySelector('#br-type').value, business_name: val('br-name') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('lc-add', async () => { try { await post('/api/v2/career/licences', { business_name: val('lc-name'), licence_no: val('lc-no'), authority: box.querySelector('#lc-auth').value, expiry_date: val('lc-exp') || null, fee: val('lc-fee') ? Number(val('lc-fee')) : null }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('vt-add', async () => { try { await post('/api/v2/career/vat', { month: val('vt-month'), sales: Number(val('vt-sales')) || 0, vat_collected: Number(val('vt-vat')) || 0 }); toast(lt('saved')); } catch (e) { toastErr(e); } });
    bind('tx-add', async () => { try { const r = await post('/api/v2/career/tax', { year: Number(val('tx-year')), tin: val('tx-tin'), income: val('tx-inc') ? Number(val('tx-inc')) : null, deductions: val('tx-ded') ? val('tx-ded').split('\n') : [], return_deadline: val('tx-dead') || null }); box.querySelector('#tx-list').innerHTML = '<p>' + esc(String(r.item.year)) + ' — ' + esc(r.item.status) + '</p>'; } catch (e) { toastErr(e); } });
    bind('em-add', async () => { try { await post('/api/v2/career/employees', { name: val('em-name'), role: val('em-role'), phone: val('em-phone'), joining_date: val('em-join') || null }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('at-sum', async () => { try { const r = await api('/api/v2/career/attendance/summary?month=' + encodeURIComponent(val('at-month') || new Date().toISOString().slice(0, 7))); box.querySelector('#at-out').innerHTML = r.summary.map((s) => row('<div class="crd-row-t">' + esc(s.employee) + '</div><div class="crd-chips">' + ckChip('✓ ' + s.present, 'ok') + ckChip('✗ ' + s.absent, 'danger') + ckChip('late ' + s.late, 'warn') + '</div>', '', 'checkCircle', 'green')).join(''); } catch (e) { toastErr(e); } });
    bind('pr-rep', async () => { try { const r = await api('/api/v2/career/payroll/report?month=' + encodeURIComponent(val('at-month') || new Date().toISOString().slice(0, 7))); box.querySelector('#at-out').innerHTML = '<p>' + esc(lt('report')) + ': ' + esc(fmtMoney(r.total_net)) + ' (' + esc(String(r.employees_paid)) + ')</p>'; } catch (e) { toastErr(e); } });
    bind('cm-add', async () => { try { await post('/api/v2/career/meetings', { title: val('cm-title'), meeting_date: val('cm-date'), start_time: val('cm-start') || '10:00', end_time: val('cm-end') || '10:30', attendees: val('cm-att'), agenda: val('cm-agenda'), actions: val('cm-actions') ? val('cm-actions').split('\n') : [] }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('em-gen', async () => { try { const r = await post('/api/v2/career/emails/generate', { audience: box.querySelector('#em-aud').value, lang: box.querySelector('#em-lang').value, subject: val('em-subj'), to_name: val('em-to'), points: val('em-points') ? val('em-points').split('\n') : [] }); box.querySelector('#em-out').innerHTML = '<pre style="white-space:pre-wrap">' + esc(r.draft) + '</pre><button class="btn btn-sm btn-outline" id="em-save">' + esc(lt('save')) + '</button>'; box.querySelector('#em-save').onclick = async () => { try { await post('/api/v2/career/emails', { audience: box.querySelector('#em-aud').value, lang: box.querySelector('#em-lang').value, subject: val('em-subj'), body: r.draft }); toast(lt('saved')); } catch (e) { toastErr(e); } }; } catch (e) { toastErr(e); } });
    bind('pf-add', async () => { try { await post('/api/v2/career/portfolio', { title: val('pf-title'), skill: val('pf-skill'), url: val('pf-url'), description: val('pf-desc'), feedback: val('pf-fb') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('po-add', async () => { try { await post('/api/v2/career/posts', { topic: val('po-topic'), draft_text: val('po-text'), post_date: val('po-date') || null }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('po-plan', async () => { try { const r = await api('/api/v2/career/posts/plan'); box.querySelector('#po-out').innerHTML = '<ol>' + r.plan.map((p) => '<li>' + esc(p.date) + ' — ' + esc(p.topic) + '</li>').join('') + '</ol>'; } catch (e) { toastErr(e); } });
    bind('cc-add', async () => { try { await post('/api/v2/career/clients', { name: val('cc-name'), phone: val('cc-phone'), email: val('cc-email'), company: val('cc-comp'), preferences: val('cc-pref') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('tn-add', async () => { try { await post('/api/v2/career/tenders', { title: val('tn-title'), organisation: val('tn-org'), deadline: val('tn-dead') || null, documents: val('tn-docs') ? val('tn-docs').split('\n') : [] }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('rm-add', async () => { try { await post('/api/v2/career/roadmaps', { target_role: val('rm-target'), current_level: val('rm-level') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('lv-allow', async () => { try { await post('/api/v2/career/leave/allowance', { year: Number(val('lv-year')), leave_type: box.querySelector('#lv-type').value, total_days: Number(val('lv-total')) || 0 }); toast(lt('saved')); } catch (e) { toastErr(e); } });
    bind('lv-bal', async () => { try { const r = await api('/api/v2/career/leave/balance?year=' + encodeURIComponent(val('lv-year') || new Date().getFullYear())); box.querySelector('#lv-bal-out').innerHTML = r.balance.map((b) => row('<div class="crd-row-t">' + esc(b.leave_type) + '</div><div class="crd-row-s">' + esc(String(b.remaining)) + '/' + esc(String(b.total_days)) + '</div>' + ckBar(b.total_days > 0 ? Math.round((b.remaining / b.total_days) * 100) : 0, 'info'), '', 'calendar', 'teal')).join('') || ckEmpty('briefcase', lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+ esc(lt('add')) + '</button>', 'gold'); } catch (e) { toastErr(e); } });
    bind('lv-add', async () => { try { await post('/api/v2/career/leave', { leave_type: box.querySelector('#lv-type').value, start_date: val('lv-start'), end_date: val('lv-end'), reason: val('lv-reason') }); toast(lt('saved')); } catch (e) { toastErr(e); } });
    bind('od-add', async () => { try { const r = await post('/api/v2/career/office-docs', { doc_type: box.querySelector('#od-type').value, title: val('od-title'), fields: { name: '[fill in]', date: val('lv-start') || '' } }); box.querySelector('#od-out').innerHTML = '<pre style="white-space:pre-wrap">' + esc(r.item.body) + '</pre>'; } catch (e) { toastErr(e); } });
    const delBind = (attr, path) => box.querySelectorAll('[' + attr + ']').forEach((b) => b.onclick = async () => { if (!confirm(lt('del') + '?')) return; try { await del(path + b.getAttribute(attr)); renderAll(); } catch (e) { toastErr(e); } });
    delBind('data-j-del', '/api/v2/career/saved-jobs/');
    delBind('data-s-del', '/api/v2/career/salary/');
    delBind('data-pp-del', '/api/v2/career/proposals/');
    delBind('data-iv-del', '/api/v2/career/invoices/');
    delBind('data-br-del', '/api/v2/career/biz-reg/');
    delBind('data-lc-del', '/api/v2/career/licences/');
    delBind('data-em-del', '/api/v2/career/employees/');
    delBind('data-cm-del', '/api/v2/career/meetings/');
    delBind('data-pf-del', '/api/v2/career/portfolio/');
    delBind('data-cc-del', '/api/v2/career/clients/');
    delBind('data-tn-del', '/api/v2/career/tenders/');
    delBind('data-rm-del', '/api/v2/career/roadmaps/');
    box.querySelectorAll('[data-j-rem]').forEach((b) => b.onclick = async () => { try { const r = await post('/api/v2/career/saved-jobs/' + b.dataset.jRem + '/remind', {}); toast(lt('saved') + ' — ' + r.run_at); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-s-script]').forEach((b) => b.onclick = async () => { try { const r = await api('/api/v2/career/salary/' + b.dataset.sScript + '/script'); box.querySelector('#s-out').innerHTML = '<pre style="white-space:pre-wrap">' + esc(r.script) + '</pre>'; } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-iv-fu]').forEach((b) => b.onclick = async () => { try { const r = await api('/api/v2/career/invoices/' + b.dataset.ivFu + '/followup'); openModal('<pre style="white-space:pre-wrap">' + esc(r.draft) + '</pre><button class="btn btn-primary" onclick="closeModal()">OK</button>'); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-lc-rem]').forEach((b) => b.onclick = async () => { try { const r = await post('/api/v2/career/licences/' + b.dataset.lcRem + '/remind', {}); toast(lt('saved')); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-em-att]').forEach((b) => b.onclick = async () => { try { await post('/api/v2/career/attendance', { employee_id: Number(b.dataset.emAtt), att_date: val('at-date') || undefined, status: 'present' }); toast(lt('saved')); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-cm-rem]').forEach((b) => b.onclick = async () => { try { const r = await post('/api/v2/career/meetings/' + b.dataset.cmRem + '/remind', {}); toast(lt('saved') + ' — ' + r.run_at); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-cc-fu]').forEach((b) => b.onclick = async () => { try { const r = await post('/api/v2/career/clients/' + b.dataset.ccFu + '/followup', { days: 7 }); toast(lt('saved') + ' — ' + r.run_at); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-cc-note-add]').forEach((b) => b.onclick = async () => { const id = b.dataset.ccNoteAdd; try { await post('/api/v2/career/clients/' + id + '/interactions', { kind: 'call', note: box.querySelector('[data-cc-note="' + id + '"]').value }); toast(lt('saved')); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-tn-rem]').forEach((b) => b.onclick = async () => { try { const r = await post('/api/v2/career/tenders/' + b.dataset.tnRem + '/remind', {}); toast(lt('saved') + ' — ' + r.run_at); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-rm-step]').forEach((b) => b.onclick = async () => { const id = b.dataset.rmStep; try { await post('/api/v2/career/roadmaps/' + id + '/steps', { skill: box.querySelector('[data-rm-skill="' + id + '"]').value, resource: box.querySelector('[data-rm-res="' + id + '"]').value }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
  }
  await renderAll();
};
