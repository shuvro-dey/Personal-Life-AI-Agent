'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["student"] = {
  group_bn: "শিক্ষা", group_en: "Education",
  title_bn: "শিক্ষার্থী", title_en: "Student", icon: "🎓",
  render: async function () {
    const view = document.getElementById('view');
    const L = {
      bn: { title: "শিক্ষার্থী", sub: "সিলেবাস, পরীক্ষা, রিভিশন, খসড়া, স্কলারশিপ, ভর্তি, মেস, টিউশন, উপস্থিতি ও অভিভাবক রিপোর্ট — সব তারিখ আপনার দেওয়া।",
        add: "যোগ করুন", del: "মুছুন", save: "সংরক্ষণ", cancel: "বাতিল", close: "বন্ধ করুন", edit: "সম্পাদনা",
        empty: "এখনো কিছু নেই।", saved: "সংরক্ষিত হয়েছে", confirmDel: "মুছে ফেলবেন?",
        syllabus: "সিলেবাস অগ্রগতি", subject: "বিষয়", chapter: "অধ্যায়", status: "অবস্থা",
        examDate: "পরীক্ষার তারিখ", exams: "পরীক্ষা ও কাউন্টডাউন", examTitle: "পরীক্ষার নাম",
        daysLeft: "দিন বাকি", plan: "পরিকল্পনা", showPlan: "পরিকল্পনা দেখুন",
        revision: "স্পেসড রিভিশন পরিকল্পনা", reviewDate: "রিভিশনের তারিখ", round: "রাউন্ড", done: "শেষ",
        drafts: "খসড়া (প্রিভিউ — কখনো নিজে জমা হয় না)", draftKind: "ধরন", topic: "বিষয়/টপিক",
        viewDraft: "দেখুন", draftNote: "খসড়া মাত্র — নিজের ভাষায় লিখে যাচাই করুন।",
        citations: "সাইটেশন ফরম্যাটার", author: "লেখক", bookTitle: "বইয়ের নাম", year: "বছর", publisher: "প্রকাশক", style: "স্টাইল",
        scholarships: "স্কলারশিপ ট্র্যাকার", schName: "স্কলারশিপের নাম", deadline: "শেষ তারিখ", documents: "কাগজপত্র (চেকলিস্ট)",
        admissions: "ভর্তি ট্র্যাকার (DU / BUET / মেডিকেল / GST)", institution: "প্রতিষ্ঠান", unit: "ইউনিট",
        mess: "মেস বিল ভাগ", month: "মাস (YYYY-MM)", member: "সদস্য", amount: "টাকা", share: "জনপ্রতি ভাগ",
        tuition: "টিউশন আয়", studentName: "ছাত্রের নাম", paid: "পেয়েছি", total: "মোট", received: "পাওয়া", pending: "বাকি",
        attendance: "উপস্থিতি", totalClasses: "মোট ক্লাস", attended: "উপস্থিত", pct: "%",
        results: "পরীক্ষার ফলাফল", score: "নম্বর", weak: "দুর্বল বিষয়", reason: "কারণ", recoveryPlan: "পুনরুদ্ধার পরিকল্পনা",
        weakAuto: "ফলাফল থেকে (৬০%-এর নিচে)", weakNone: "কোনো ফলাফল নেই", parentReport: "অভিভাবক রিপোর্ট", showReport: "রিপোর্ট দেখুন",
        goals: "সেমিস্টার লক্ষ্য ও গ্র্যাজুয়েশন কাউন্টডাউন", goalTitle: "লক্ষ্য", targetDate: "লক্ষ্যের তারিখ",
        mcqLink: "নিজের নোট থেকে MCQ অনুশীলন করতে Learning পাতায় যান →", notes: "নোট", summary: "সারসংক্ষেপ",
        syllabusPct: "সিলেবাস", attendancePct: "উপস্থিতি", weakCount: "দুর্বল বিষয়", messMonth: "এই মাসের মেস", tutMonth: "এই মাসের টিউশন",
        planNote: "পরিকল্পনাটি শুধু আপনার দেওয়া তারিখ ও অধ্যায় থেকে তৈরি।", genDraft: "খসড়া বানান",
        experiment: "পরীক্ষা/এক্সপেরিমেন্ট", apparatus: "যন্ত্রপাতি", data: "তথ্য/ডেটা",
        progress: "এক নজরে অগ্রগতি", chaptersDone: "অধ্যায় শেষ", revisionDone: "রিভিশন শেষ", tuitionReceived: "টিউশন পাওয়া",
        avgScore: "গড় নম্বর", test: "টি পরীক্ষা", tests: "টি পরীক্ষা", progressEmpty: "এখনো কিছু নেই। সিলেবাস, উপস্থিতি বা ফলাফল যোগ করলে এখানে অগ্রগতি দেখা যাবে।" },
      en: { title: "Student", sub: "Syllabus, exams, revision, drafts, scholarships, admissions, mess, tuition, attendance and parent report — every date is one you entered.",
        add: "Add", del: "Delete", save: "Save", cancel: "Cancel", close: "Close", edit: "Edit",
        empty: "Nothing yet.", saved: "Saved", confirmDel: "Delete this?",
        syllabus: "Syllabus Progress", subject: "Subject", chapter: "Chapter", status: "Status",
        examDate: "Exam date", exams: "Exams & Countdown", examTitle: "Exam name",
        daysLeft: "days left", plan: "Plan", showPlan: "Show plan",
        revision: "Spaced Revision Planner", reviewDate: "Review date", round: "Round", done: "Done",
        drafts: "Drafts (preview only — never submitted by itself)", draftKind: "Type", topic: "Topic",
        viewDraft: "View", draftNote: "Draft only — rewrite in your own words and verify.",
        citations: "Citation Formatter", author: "Author", bookTitle: "Book title", year: "Year", publisher: "Publisher", style: "Style",
        scholarships: "Scholarship Tracker", schName: "Scholarship name", deadline: "Deadline", documents: "Documents (checklist)",
        admissions: "Admission Tracker (DU / BUET / Medical / GST)", institution: "Institution", unit: "Unit",
        mess: "Mess Bill Split", month: "Month (YYYY-MM)", member: "Member", amount: "Amount (৳)", share: "Per-person share",
        tuition: "Tuition Income", studentName: "Student name", paid: "Paid", total: "Total", received: "Received", pending: "Pending",
        attendance: "Attendance", totalClasses: "Total classes", attended: "Attended", pct: "%",
        results: "Test Results", score: "Score", weak: "Weak Subjects", reason: "Reason", recoveryPlan: "Recovery plan",
        weakAuto: "From results (below 60%)", weakNone: "No results yet", parentReport: "Parent Report", showReport: "Show report",
        goals: "Semester Goals & Graduation Countdown", goalTitle: "Goal", targetDate: "Target date",
        mcqLink: "Practice MCQ from your own notes on the Learning page →", notes: "Notes", summary: "Summary",
        syllabusPct: "Syllabus", attendancePct: "Attendance", weakCount: "Weak subjects", messMonth: "Mess this month", tutMonth: "Tuition this month",
        planNote: "This plan is built only from the date and chapters you entered.", genDraft: "Make draft",
        experiment: "Experiment", apparatus: "Apparatus", data: "Data",
        progress: "Progress at a glance", chaptersDone: "chapters done", revisionDone: "revisions done", tuitionReceived: "tuition received",
        avgScore: "Average score", test: "test", tests: "tests", progressEmpty: "Nothing yet. Add syllabus items, attendance or a result and your progress will show here." }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    const K = window.__CARDKIT__ || null;
    const ckTile = (ic, tint, letter) => K ? K.tile(ic, tint, letter) : '<span class="gl-tile">' + esc(letter || '?') + '</span>';
    const ckChip = (t, kind) => K ? K.chip(t, kind) : '<span class="gl-chip">' + esc(t) + '</span>';
    const ckBar = (p, kind) => K ? K.bar(p, kind) : barHtml(p);
    const ckEmpty = (ic, text, cta, tint) => K ? K.empty(ic, text, cta, tint) : '<div class="gl-empty"><span>' + esc(text) + '</span>' + (cta || '') + '</div>';
    const ckHead = (ic, title, sub, count, tint) => K ? K.cardHead(ic, title, sub, count, tint) : '<h2 class="gl-h"><span>' + esc(title) + '</span>' + (count === undefined || count === null ? '' : '<span class="gl-count">' + esc(count) + '</span>') + '</h2>';
    const GLSTYLE = '<style>.gl-sec{margin:26px 0 4px}.gl-sec-head{display:flex;align-items:baseline;gap:10px;border-bottom:1px solid var(--border);padding-bottom:9px;margin-bottom:14px}.gl-sec-label{font-size:12px;font-weight:800;letter-spacing:.09em;text-transform:uppercase;color:var(--muted)}.gl-count{margin-left:auto;flex-shrink:0;background:var(--accent-soft);color:var(--accent-text);border-radius:999px;padding:2px 10px;font-size:12px;font-weight:800;font-variant-numeric:tabular-nums}.gl-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin-bottom:16px}.gl-grid>.card{margin-bottom:0}@media(min-width:701px){.gl-grid>.card:last-child:nth-child(odd){grid-column:span 2}}.gl-span2{grid-column:1/-1}@media(max-width:700px){.gl-grid{grid-template-columns:1fr}}h2.gl-h,h3.gl-h{display:flex;align-items:baseline;gap:10px;border-bottom:1px solid var(--border);padding-bottom:10px;margin-bottom:14px;font-size:17px}h2.gl-h>span:first-child,h3.gl-h>span:first-child{flex:1;min-width:0}h2.gl-h .gl-count,h3.gl-h .gl-count{margin-left:0}.gl-chip{display:inline-block;border-radius:999px;padding:2px 9px;font-size:12px;font-weight:800;background:var(--surface-muted);color:var(--text);white-space:nowrap;font-variant-numeric:tabular-nums}.gl-chip-hot{background:var(--danger-soft);color:var(--danger)}.gl-chip-acc{background:var(--accent-soft);color:var(--accent-text)}.gl-tile{width:38px;height:38px;border-radius:11px;background:var(--accent-soft);color:var(--accent-text);display:grid;place-items:center;font-weight:800;font-size:16px;flex-shrink:0}.gl-bar{height:8px;border-radius:99px;background:var(--surface-muted);overflow:hidden;margin-top:8px}.gl-bar>i{display:block;height:100%;background:var(--accent);border-radius:99px}.gl-empty{display:flex;align-items:center;gap:10px;justify-content:space-between;padding:10px 14px;border:1.5px dashed var(--border-strong);border-radius:12px;background:var(--surface-2);color:var(--muted);font-size:13.5px}.card .field-row{flex-wrap:wrap}.card .field-row>.field,.card .field-row>input,.card .field-row>select,.card .field-row>textarea,.card .field-row>button{flex:1 1 170px;min-width:0}.card .field-row>button:not(.btn-primary){flex:0 1 auto}details.gl-col{margin-bottom:16px}details.gl-col>summary{list-style:none;cursor:pointer}details.gl-col>summary::-webkit-details-marker{display:none}details.gl-col>summary .gl-sec-label::before{content:"\u25be  "}details.gl-col:not([open])>summary .gl-sec-label::before{content:"\u25b8  "}.st5{grid-template-columns:repeat(5,minmax(0,1fr))}@media(max-width:700px){.st5{grid-template-columns:repeat(2,minmax(0,1fr))}.st5>.stat-hero{grid-column:span 2}}</style>';
    const ch = (t, c) => '<h2 class="gl-h"><span>' + esc(t) + '</span>' + (c === undefined || c === null ? '' : '<span class="gl-count">' + esc(c) + '</span>') + '</h2>';
    const band = (label, n) => '<div class="crd-band"><h2>' + esc(label) + '</h2><span class="badge">' + esc(n) + '</span></div>';
    const csrf = async () => { try { await ensureCsrf(); } catch (e) {} };
    /* Progress ring (r=36, C=226.2) + thin bar — pct always a REAL fraction. */
    function ringHtml(pct, label) {
      const p = Math.max(0, Math.min(100, Math.round(Number(pct) || 0)));
      const off = (226.2 * (1 - p / 100)).toFixed(1);
      return '<div class="ring-wrap"><div class="ring"><svg viewBox="0 0 84 84" aria-hidden="true"><circle class="ring-bg" cx="42" cy="42" r="36"></circle><circle class="ring-fg" cx="42" cy="42" r="36" stroke-dasharray="226.2" stroke-dashoffset="' + off + '" data-sweep></circle></svg><span class="ring-val">' + p + '%</span></div><span class="ring-label">' + esc(label) + '</span></div>';
    }
    function barHtml(pct) {
      const p = Math.max(0, Math.min(100, Math.round(Number(pct) || 0)));
      if (K) return K.bar(p, p >= 60 ? 'ok' : p >= 40 ? 'warn' : 'danger');
      return '<div style="height:8px;border-radius:99px;background:var(--surface-muted);margin-top:8px;overflow:hidden"><div style="width:' + p + '%;height:100%;border-radius:99px;background:var(--accent)"></div></div>';
    }
    const inp = (id, ph, type) => '<input id="' + id + '" type="' + (type || 'text') + '" placeholder="' + esc(ph) + '">';
    const row = (inner, btns, ic, tint) => '<div class="crd-row">' + (ic ? ckTile(ic, tint || 'slate') : '') + '<div class="crd-row-main">' + inner + '</div><div class="crd-row-side">' + btns + '</div></div>';
    const emptyState = (ico, focusSel) => {
      const map = { '📅': 'calendar', '📚': 'book', '🔁': 'refresh', '✍️': 'edit', '📖': 'book', '🎓': 'grad', '🏫': 'home', '🍲': 'coffee', '💰': 'money', '✅': 'checkCircle', '📊': 'chart', '🎯': 'target', '📈': 'trend' };
      const cta = focusSel ? '<button type="button" class="btn btn-primary" data-focus="' + focusSel + '">' + esc(lt('add')) + '</button>' : '';
      return ckEmpty(map[ico] || 'info', lt('empty'), cta, 'slate');
    };

    async function load() {
      const [s, syl, ex, rev, dr, ci, sc, ad, me, tu, at, re, wk, wkC, go] = await Promise.all([
        api('/api/v2/student/summary'), api('/api/v2/student/syllabus'), api('/api/v2/student/exams'),
        api('/api/v2/student/revisions'), api('/api/v2/student/drafts'), api('/api/v2/student/citations'),
        api('/api/v2/student/scholarships'), api('/api/v2/student/admissions'), api('/api/v2/student/mess'),
        api('/api/v2/student/tuition'), api('/api/v2/student/attendance'), api('/api/v2/student/results'),
        api('/api/v2/student/weak'), api('/api/v2/student/weak/computed'), api('/api/v2/student/goals')
      ]);
      /* Real progress fractions, computed here from the fetched records only. */
      const attA = at.items.reduce((a, x) => a + (Number(x.attended) || 0), 0);
      const attT = at.items.reduce((a, x) => a + (Number(x.total_classes) || 0), 0);
      const revDone = rev.items.filter((x) => x.done).length;
      const tuPaid = tu.items.filter((x) => x.paid).reduce((a, x) => a + (Number(x.amount) || 0), 0);
      const tuTotal = tu.items.reduce((a, x) => a + (Number(x.amount) || 0), 0);
      const avgPct = re.items.length ? Math.round(re.items.reduce((a, x) => a + (Number(x.pct) || 0), 0) / re.items.length) : null;
      const anyProgress = attT > 0 || rev.items.length > 0 || tuTotal > 0 || avgPct !== null;
      const ringSlot = (has, pct, label) => has ? ringHtml(pct, label) : '';
      view.innerHTML = GLSTYLE +
        '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>'
        + '<div class="stat-grid st5">'
        + '<div class="stat stat-hero"><b>' + esc(s.syllabus_pct) + '%</b><span>' + esc(lt('syllabusPct')) + '</span><div style="margin-top:8px;font-size:13px;font-weight:700;color:rgba(255,255,255,.92)">' + esc(s.syllabus_done) + ' / ' + esc(s.syllabus_total) + ' ' + esc(lt('chaptersDone')) + '</div></div>'
        + '<div class="stat"><b>' + esc(s.attendance_pct) + '%</b><span>' + esc(lt('attendancePct')) + '</span></div>'
        + '<div class="stat"><b>' + esc(s.weak_count) + '</b><span>' + esc(lt('weakCount')) + '</span></div>'
        + '<div class="stat"><b>' + esc(fmtMoney(s.mess_total_this_month)) + '</b><span>' + esc(lt('messMonth')) + '</span></div>'
        + '<div class="stat"><b>' + esc(fmtMoney(s.tuition_this_month)) + '</b><span>' + esc(lt('tutMonth')) + '</span></div>'
        + '</div>'
        + '<div class="card crd">' + ckHead('trend', lt('progress'), null, null, 'slate')
        + (anyProgress
          ? '<div style="display:flex;gap:28px;flex-wrap:wrap;align-items:center">'
            + ringSlot(attT > 0, s.attendance_pct, lt('attendancePct') + ' · ' + attA + ' / ' + attT)
            + ringSlot(rev.items.length > 0, rev.items.length ? Math.round((revDone / rev.items.length) * 100) : 0, lt('revisionDone') + ' · ' + revDone + ' / ' + rev.items.length)
            + ringSlot(tuTotal > 0, tuTotal ? Math.round((tuPaid / tuTotal) * 100) : 0, lt('tuitionReceived') + ' · ' + fmtMoney(tuPaid) + ' / ' + fmtMoney(tuTotal))
            + ringSlot(avgPct !== null, avgPct, lt('avgScore') + ' (' + re.items.length + ' ' + (re.items.length === 1 ? lt('test') : lt('tests')) + ')')
            + '</div>'
          : ckEmpty('trend', lt('progressEmpty'), '', 'slate'))
        + '</div>'
        + '<p><a href="#/v2/learn">' + esc(lt('mcqLink')) + '</a></p>'

        + band(lt('exams'), ex.items.length + syl.items.length + rev.items.length) + '<div class="gl-grid">'
        + '<div class="card crd crd-enter">' + ckHead('calendar', lt('exams'), null, ex.items.length, 'sky')
        + '<div class="field-row"><div class="field">' + inp('ex-title', lt('examTitle')) + '</div><div class="field">' + inp('ex-subj', lt('subject')) + '</div><div class="field">' + inp('ex-date', lt('examDate'), 'date') + '</div><button class="btn btn-primary" id="ex-add">' + esc(lt('add')) + '</button></div>'
        + (ex.items.length ? ex.items.map((x) => '<div class="crd-row">' + ckTile('calendar', Number(x.days_left) <= 7 ? 'rose' : 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.title) + '</div><div class="crd-row-s">' + esc(x.subject || '') + '</div><div class="crd-chips">' + ckChip(x.exam_date, 'neutral') + ckChip(x.days_left + ' ' + lt('daysLeft'), Number(x.days_left) <= 7 ? 'danger' : 'ok') + '</div></div><div class="crd-row-side">'
            + '<button class="btn btn-sm btn-outline" data-ex-plan="' + x.id + '">' + esc(lt('plan')) + '</button><button class="btn btn-sm btn-danger" data-ex-del="' + x.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : emptyState('📅', '#ex-title'))
        + '<div id="ex-plan-out"></div></div>'

        + '<div class="card crd crd-enter">' + ckHead('book', lt('syllabus'), null, syl.items.length, 'teal')
        + '<div class="field-row"><div class="field">' + inp('sy-subj', lt('subject')) + '</div><div class="field">' + inp('sy-ch', lt('chapter')) + '</div><div class="field">' + inp('sy-exam', lt('examDate'), 'date') + '</div><button class="btn btn-primary" id="sy-add">' + esc(lt('add')) + '</button></div>'
        + (syl.items.length ? syl.items.map((x) => '<div class="crd-row">' + ckTile('book', x.status === 'done' ? 'green' : 'teal') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.subject) + ' — ' + esc(x.chapter) + '</div><div class="crd-chips">' + ckChip(x.status, x.status === 'done' ? 'ok' : 'neutral') + (x.exam_date ? ckChip(x.exam_date, 'neutral') : '') + '</div></div><div class="crd-row-side">'
            + '<button class="btn btn-sm btn-outline" data-sy-done="' + x.id + '">' + esc(lt('done')) + '</button><button class="btn btn-sm btn-danger" data-sy-del="' + x.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : emptyState('📚', '#sy-subj')) + '</div>'

        + '<div class="card crd crd-enter gl-span2">' + ckHead('refresh', lt('revision'), null, rev.items.length, 'amber')
        + '<div class="field-row"><div class="field">' + inp('rv-subj', lt('subject')) + '</div><div class="field">' + inp('rv-exam', lt('examDate'), 'date') + '</div><button class="btn btn-sm btn-outline" id="rv-plan">' + esc(lt('showPlan')) + '</button></div>'
        + '<div id="rv-plan-out"></div>'
        + '<div class="field-row"><div class="field">' + inp('rv2-subj', lt('subject')) + '</div><div class="field">' + inp('rv2-ch', lt('chapter')) + '</div><div class="field">' + inp('rv2-date', lt('reviewDate'), 'date') + '</div><button class="btn btn-primary" id="rv-add">' + esc(lt('add')) + '</button></div>'
        + (rev.items.length ? rev.items.map((x) => row('<strong>' + esc(x.subject) + ' — ' + esc(x.chapter) + '</strong><br><small>' + esc(lt('round')) + ' ' + esc(x.round_no) + ' · ' + esc(x.review_date) + (x.done ? ' · ✓' : '') + '</small>',
            (x.done ? '' : '<button class="btn btn-sm btn-outline" data-rv-done="' + x.id + '">' + esc(lt('done')) + '</button> ') + '<button class="btn btn-sm btn-danger" data-rv-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'refresh', 'amber')).join('') : emptyState('🔁', '#rv2-subj')) + '</div>'

        + '</div>' + band(lt('drafts'), dr.items.length + ci.items.length + sc.items.length + ad.items.length) + '<div class="gl-grid">'
        + '<div class="card crd crd-enter">' + ckHead('edit', lt('drafts'), lt('draftNote'), dr.items.length, 'slate')
        + '<div class="field-row"><div class="field"><select id="dr-kind"><option value="assignment_outline">Assignment outline</option><option value="lab_report">Lab report</option><option value="thesis_proposal">Thesis proposal</option></select></div><div class="field">' + inp('dr-topic', lt('topic')) + '</div><button class="btn btn-primary" id="dr-add">' + esc(lt('genDraft')) + '</button></div>'
        + '<div class="field-row"><div class="field">' + inp('dr-exp', lt('experiment')) + '</div><div class="field">' + inp('dr-app', lt('apparatus')) + '</div><div class="field">' + inp('dr-data', lt('data')) + '</div></div>'
        + (dr.items.length ? dr.items.map((x) => row('<strong>' + esc(x.kind) + ' — ' + esc(x.topic) + '</strong><br><small>' + esc(fmtDate(x.created_at)) + '</small>',
            '<button class="btn btn-sm btn-outline" data-dr-view="' + x.id + '">' + esc(lt('viewDraft')) + '</button> <button class="btn btn-sm btn-danger" data-dr-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'edit', 'slate')).join('') : emptyState('✍️', '#dr-topic')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('doc', lt('citations'), null, ci.items.length, 'stone')
        + '<div class="field-row"><div class="field"><select id="ci-style"><option value="apa">APA</option><option value="mla">MLA</option><option value="chicago">Chicago</option></select></div><div class="field">' + inp('ci-author', lt('author')) + '</div><div class="field">' + inp('ci-title', lt('bookTitle')) + '</div><div class="field">' + inp('ci-year', lt('year'), 'number') + '</div><div class="field">' + inp('ci-pub', lt('publisher')) + '</div><button class="btn btn-primary" id="ci-add">' + esc(lt('add')) + '</button></div>'
        + (ci.items.length ? ci.items.map((x) => row('<strong>' + esc(x.style.toUpperCase()) + '</strong><br>' + esc(x.formatted),
            '<button class="btn btn-sm btn-danger" data-ci-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'doc', 'stone')).join('') : emptyState('📖', '#ci-author')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('grad', lt('scholarships'), null, sc.items.length, 'gold')
        + '<div class="field-row"><div class="field">' + inp('sc-name', lt('schName')) + '</div><div class="field">' + inp('sc-dead', lt('deadline'), 'date') + '</div><div class="field">' + inp('sc-docs', lt('documents')) + '</div><button class="btn btn-primary" id="sc-add">' + esc(lt('add')) + '</button></div>'
        + (sc.items.length ? sc.items.map((x) => row('<strong>' + esc(x.name) + '</strong><br><small>' + esc(x.status) + (x.deadline ? ' · ' + esc(lt('deadline')) + ': ' + esc(x.deadline) : '') + (x.documents ? ' · ' + esc(x.documents) : '') + '</small>',
            '<button class="btn btn-sm btn-danger" data-sc-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'grad', 'gold')).join('') : emptyState('🎓', '#sc-name')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('home', lt('admissions'), null, ad.items.length, 'sky')
        + '<div class="field-row"><div class="field">' + inp('ad-inst', lt('institution')) + '</div><div class="field">' + inp('ad-unit', lt('unit')) + '</div><div class="field">' + inp('ad-exam', lt('examDate'), 'date') + '</div><button class="btn btn-primary" id="ad-add">' + esc(lt('add')) + '</button></div>'
        + (ad.items.length ? ad.items.map((x) => row('<strong>' + esc(x.institution) + '</strong> <small>· ' + esc(x.unit || '') + ' · ' + esc(x.status) + (x.exam_date ? ' · ' + esc(x.exam_date) : '') + '</small>',
            '<button class="btn btn-sm btn-danger" data-ad-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'home', 'sky')).join('') : emptyState('🏫', '#ad-inst')) + '</div>'

        + '</div>' + band(lt('mess'), me.items.length + tu.items.length + at.items.length + re.items.length) + '<div class="gl-grid">'
        + '<div class="card crd crd-enter">' + ckHead('coffee', lt('mess'), null, me.items.length, 'amber')
        + '<div class="field-row"><div class="field">' + inp('me-month', lt('month'), 'month') + '</div><div class="field">' + inp('me-member', lt('member')) + '</div><div class="field">' + inp('me-amt', lt('amount'), 'number') + '</div><button class="btn btn-primary" id="me-add">' + esc(lt('add')) + '</button></div>'
        + '<button class="btn btn-sm btn-outline" id="me-sum">' + esc(lt('share')) + '</button> <span id="me-sum-out" class="muted"></span>'
        + (me.items.length ? me.items.slice(0, 15).map((x) => row('<strong>' + esc(x.member_name) + '</strong> · ' + esc(fmtMoney(x.amount)) + '<br><small>' + esc(x.month) + ' · ' + esc(x.note || '') + '</small>',
            '<button class="btn btn-sm btn-danger" data-me-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'coffee', 'amber')).join('') : emptyState('🍲', '#me-member')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('money', lt('tuition'), null, tu.items.length, 'green')
        + '<div class="field-row"><div class="field">' + inp('tu-name', lt('studentName')) + '</div><div class="field">' + inp('tu-amt', lt('amount'), 'number') + '</div><div class="field">' + inp('tu-month', lt('month'), 'month') + '</div><button class="btn btn-primary" id="tu-add">' + esc(lt('add')) + '</button></div>'
        + (tu.items.length ? tu.items.map((x) => '<div class="crd-row">' + ckTile('money', 'gold') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.student_name) + ' · ' + esc(fmtMoney(x.amount)) + '</div><div class="crd-row-s">' + esc(x.month) + '</div><div class="crd-chips">' + ckChip(x.paid ? lt('paid') : lt('pending'), x.paid ? 'ok' : 'warn') + '</div></div><div class="crd-row-side">' +
            '<button class="btn btn-sm btn-outline" data-tu-paid="' + x.id + '" data-paid="' + (x.paid ? 0 : 1) + '">' + esc(x.paid ? lt('pending') : lt('paid')) + '</button><button class="btn btn-sm btn-danger" data-tu-del="' + x.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : emptyState('💰', '#tu-name')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('checkCircle', lt('attendance'), null, at.items.length, 'teal')
        + '<div class="field-row"><div class="field">' + inp('at-subj', lt('subject')) + '</div><div class="field">' + inp('at-total', lt('totalClasses'), 'number') + '</div><div class="field">' + inp('at-att', lt('attended'), 'number') + '</div><button class="btn btn-primary" id="at-add">' + esc(lt('add')) + '</button></div>'
        + (at.items.length ? at.items.map((x) => row('<strong>' + esc(x.subject) + '</strong> · ' + esc(x.attended) + ' / ' + esc(x.total_classes) + ' (' + esc(x.pct) + '%)' + barHtml(x.pct),
            '<button class="btn btn-sm btn-danger" data-at-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'checkCircle', 'teal')).join('') : emptyState('✅', '#at-subj')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('chart', lt('results') + ' / ' + lt('weak'), null, re.items.length + wk.items.length, 'rose')
        + '<div class="field-row"><div class="field">' + inp('re-subj', lt('subject')) + '</div><div class="field">' + inp('re-score', lt('score'), 'number') + '</div><div class="field">' + inp('re-total', lt('total'), 'number') + '</div><button class="btn btn-primary" id="re-add">' + esc(lt('add')) + '</button></div>'
        + (re.items.length ? re.items.slice(0, 8).map((r) => '<div class="crd-row">' + ckTile('chart', Number(r.pct) >= 60 ? 'green' : 'rose') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(r.subject) + ' · ' + esc(r.score) + ' / ' + esc(r.total) + ' · ' + esc(r.pct) + '%</div>' + ckBar(r.pct, Number(r.pct) >= 60 ? 'ok' : 'danger') + '</div></div>').join('') : '')
        + (wkC.weak.length ? '<p class="muted">' + esc(lt('weakAuto')) + ': ' + wkC.weak.map((w) => esc(w.subject) + ' (' + esc(w.avg_pct) + '%)').join(', ') + '</p>' : ckEmpty('chart', lt('weakAuto') + ': ' + lt('weakNone'), '', 'rose'))
        + '<div class="field-row"><div class="field">' + inp('wk-subj', lt('subject')) + '</div><div class="field">' + inp('wk-reason', lt('reason')) + '</div><div class="field">' + inp('wk-plan', lt('recoveryPlan')) + '</div><button class="btn btn-primary" id="wk-add">' + esc(lt('add')) + '</button></div>'
        + (wk.items.length ? wk.items.map((x) => row('<strong>' + esc(x.subject) + '</strong><br><small>' + esc(x.reason || '') + ' · ' + esc(x.plan || '') + '</small>',
            '<button class="btn btn-sm btn-danger" data-wk-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'chart', 'rose')).join('') : emptyState('📉', '#wk-subj')) + '</div>'

        + '</div>' + band(lt('goals'), go.items.length) + '<div class="gl-grid">'
        + '<div class="card crd crd-enter">' + ckHead('target', lt('goals'), null, go.items.length, 'sky')
        + '<div class="field-row"><div class="field">' + inp('go-title', lt('goalTitle')) + '</div><div class="field">' + inp('go-date', lt('targetDate'), 'date') + '</div><button class="btn btn-primary" id="go-add">' + esc(lt('add')) + '</button></div>'
        + (go.items.length ? go.items.map((x) => row('<strong>' + esc(x.title) + '</strong><br><small>' + (x.target_date ? esc(x.target_date) + ' · ' + esc(x.days_left) + ' ' + esc(lt('daysLeft')) : '') + '</small>',
            '<button class="btn btn-sm btn-danger" data-go-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'target', 'sky')).join('') : emptyState('🎯', '#go-title')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('users', lt('parentReport'), null, null, 'slate')
        + '<button class="btn btn-primary" id="pr-show">' + esc(lt('showReport')) + '</button><div id="pr-out"></div></div></div>' + '<div id="v3"></div>';
      bind();
      await loadV3();
      bindV3();
    }

    function bind() {
      const $ = (s) => view.querySelector(s);
      const post = async (path, body) => { await csrf(); return api(path, { method: 'POST', body: JSON.stringify(body) }); };
      const del = async (path) => { await csrf(); return api(path, { method: 'DELETE' }); };
      const val = (id) => { const el = $(id); return el ? el.value.trim() : ''; };
      const num = (id) => Number(val(id));

      $('#ex-add').onclick = async () => { try { await post('/api/v2/student/exams', { title: val('#ex-title'), subject: val('#ex-subj'), exam_date: val('#ex-date') }); toast(lt('saved')); load(); } catch (e) { toast(e.message); } };
      $('#sy-add').onclick = async () => { try { await post('/api/v2/student/syllabus', { subject: val('#sy-subj'), chapter: val('#sy-ch'), exam_date: val('#sy-exam') || undefined }); toast(lt('saved')); load(); } catch (e) { toast(e.message); } };
      $('#rv-plan').onclick = async () => {
        try {
          const d = await api('/api/v2/student/revision-plan?exam_date=' + encodeURIComponent(val('#rv-exam')) + '&subject=' + encodeURIComponent(val('#rv-subj')));
          $('#rv-plan-out').innerHTML = '<p class="muted">' + esc(lt('planNote')) + '</p>' + (d.plan.length ? d.plan.map((p) => '<div class="crd-row">' + ckTile('refresh', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(p.review_date) + '</div><div class="crd-row-s">' + esc(p.subject) + ' — ' + esc(p.chapter) + ' (' + esc(lt('round')) + ' ' + p.round_no + ')</div></div></div>').join('') : emptyState('🔁'));
        } catch (e) { toast(e.message); }
      };
      $('#rv-add').onclick = async () => { try { await post('/api/v2/student/revisions', { subject: val('#rv2-subj'), chapter: val('#rv2-ch'), review_date: val('#rv2-date') }); toast(lt('saved')); load(); } catch (e) { toast(e.message); } };
      $('#dr-add').onclick = async () => { try { await post('/api/v2/student/drafts', { kind: val('#dr-kind'), topic: val('#dr-topic'), experiment: val('#dr-exp'), apparatus: val('#dr-app'), data: val('#dr-data') }); toast(lt('saved')); load(); } catch (e) { toast(e.message); } };
      $('#ci-add').onclick = async () => { try { await post('/api/v2/student/citations', { style: val('#ci-style'), author: val('#ci-author'), title: val('#ci-title'), year: num('#ci-year'), publisher: val('#ci-pub') }); toast(lt('saved')); load(); } catch (e) { toast(e.message); } };
      $('#sc-add').onclick = async () => { try { await post('/api/v2/student/scholarships', { name: val('#sc-name'), deadline: val('#sc-dead') || undefined, documents: val('#sc-docs') }); toast(lt('saved')); load(); } catch (e) { toast(e.message); } };
      $('#ad-add').onclick = async () => { try { await post('/api/v2/student/admissions', { institution: val('#ad-inst'), unit: val('#ad-unit'), exam_date: val('#ad-exam') || undefined }); toast(lt('saved')); load(); } catch (e) { toast(e.message); } };
      $('#me-add').onclick = async () => { try { await post('/api/v2/student/mess', { month: val('#me-month') || undefined, member_name: val('#me-member'), amount: num('#me-amt') }); toast(lt('saved')); load(); } catch (e) { toast(e.message); } };
      $('#me-sum').onclick = async () => {
        try { const d = await api('/api/v2/student/mess/summary?month=' + encodeURIComponent(val('#me-month') || new Date().toISOString().slice(0, 7))); $('#me-sum-out').textContent = lt('total') + ': ' + fmtMoney(d.total) + ' · ' + lt('share') + ': ' + fmtMoney(d.per_person_share) + ' (' + d.members.join(', ') + ')'; }
        catch (e) { toast(e.message); }
      };
      $('#tu-add').onclick = async () => { try { await post('/api/v2/student/tuition', { student_name: val('#tu-name'), amount: num('#tu-amt'), month: val('#tu-month') || undefined }); toast(lt('saved')); load(); } catch (e) { toast(e.message); } };
      $('#at-add').onclick = async () => { try { await post('/api/v2/student/attendance', { subject: val('#at-subj'), total_classes: num('#at-total'), attended: num('#at-att') }); toast(lt('saved')); load(); } catch (e) { toast(e.message); } };
      $('#re-add').onclick = async () => { try { await post('/api/v2/student/results', { subject: val('#re-subj'), score: num('#re-score'), total: num('#re-total') }); toast(lt('saved')); load(); } catch (e) { toast(e.message); } };
      $('#wk-add').onclick = async () => { try { await post('/api/v2/student/weak', { subject: val('#wk-subj'), reason: val('#wk-reason'), plan: val('#wk-plan') }); toast(lt('saved')); load(); } catch (e) { toast(e.message); } };
      $('#go-add').onclick = async () => { try { await post('/api/v2/student/goals', { title: val('#go-title'), target_date: val('#go-date') || undefined }); toast(lt('saved')); load(); } catch (e) { toast(e.message); } };
      $('#pr-show').onclick = async () => {
        try {
          const d = await api('/api/v2/student/parent-report');
          $('#pr-out').innerHTML = '<hr><p class="muted">' + esc(d.note) + ' · ' + esc(d.generated_at) + '</p>'
            + '<p><strong>' + esc(lt('syllabusPct')) + ':</strong> ' + esc(d.syllabus_done) + ' / ' + esc(d.syllabus_total) + '</p>'
            + '<p><strong>' + esc(lt('attendancePct')) + ':</strong> ' + (d.attendance.length ? d.attendance.map((a) => esc(a.subject) + ' ' + esc(a.pct) + '%').join(', ') : '—') + '</p>'
            + '<p><strong>' + esc(lt('results')) + ':</strong> ' + (d.results.length ? d.results.map((r) => esc(r.subject) + ' ' + esc(r.avg_pct) + '%').join(', ') : '—') + '</p>'
            + '<p><strong>' + esc(lt('weak')) + ':</strong> ' + (d.weak_subjects.length ? d.weak_subjects.map((w) => esc(w.subject)).join(', ') : '—') + '</p>'
            + '<p><strong>' + esc(lt('messMonth')) + ':</strong> ' + esc(fmtMoney(d.mess_total_this_month)) + ' · <strong>' + esc(lt('tutMonth')) + ':</strong> ' + esc(fmtMoney(d.tuition_this_month)) + '</p>'
            + '<p><strong>' + esc(lt('exams')) + ':</strong> ' + (d.upcoming_exams.length ? d.upcoming_exams.map((x) => esc(x.title) + ' (' + esc(x.exam_date) + ')').join(', ') : '—') + '</p>';
        } catch (e) { toast(e.message); }
      };

      view.onclick = async (e) => {
        const b = e.target.closest('button'); if (!b) return;
        const get = (a) => b.getAttribute(a);
        try {
          if (get('data-focus')) { const el = view.querySelector(get('data-focus')); if (el) { el.focus(); el.scrollIntoView({ block: 'nearest' }); } }
          else if (get('data-ex-del')) { if (confirm(lt('confirmDel'))) { await del('/api/v2/student/exams/' + get('data-ex-del')); load(); } }
          else if (get('data-sy-del')) { if (confirm(lt('confirmDel'))) { await del('/api/v2/student/syllabus/' + get('data-sy-del')); load(); } }
          else if (get('data-sy-done')) { await csrf(); await api('/api/v2/student/syllabus/' + get('data-sy-done'), { method: 'PUT', body: JSON.stringify({ status: 'done' }) }); load(); }
          else if (get('data-rv-done')) { await post('/api/v2/student/revisions/' + get('data-rv-done') + '/done', {}); load(); }
          else if (get('data-rv-del')) { if (confirm(lt('confirmDel'))) { await del('/api/v2/student/revisions/' + get('data-rv-del')); load(); } }
          else if (get('data-dr-del')) { if (confirm(lt('confirmDel'))) { await del('/api/v2/student/drafts/' + get('data-dr-del')); load(); } }
          else if (get('data-ci-del')) { if (confirm(lt('confirmDel'))) { await del('/api/v2/student/citations/' + get('data-ci-del')); load(); } }
          else if (get('data-sc-del')) { if (confirm(lt('confirmDel'))) { await del('/api/v2/student/scholarships/' + get('data-sc-del')); load(); } }
          else if (get('data-ad-del')) { if (confirm(lt('confirmDel'))) { await del('/api/v2/student/admissions/' + get('data-ad-del')); load(); } }
          else if (get('data-me-del')) { if (confirm(lt('confirmDel'))) { await del('/api/v2/student/mess/' + get('data-me-del')); load(); } }
          else if (get('data-tu-del')) { if (confirm(lt('confirmDel'))) { await del('/api/v2/student/tuition/' + get('data-tu-del')); load(); } }
          else if (get('data-tu-paid')) { await csrf(); await api('/api/v2/student/tuition/' + get('data-tu-paid'), { method: 'PUT', body: JSON.stringify({ paid: Number(get('data-paid')) }) }); load(); }
          else if (get('data-at-del')) { if (confirm(lt('confirmDel'))) { await del('/api/v2/student/attendance/' + get('data-at-del')); load(); } }
          else if (get('data-wk-del')) { if (confirm(lt('confirmDel'))) { await del('/api/v2/student/weak/' + get('data-wk-del')); load(); } }
          else if (get('data-go-del')) { if (confirm(lt('confirmDel'))) { await del('/api/v2/student/goals/' + get('data-go-del')); load(); } }
          else if (get('data-ex-plan')) {
            const d = await api('/api/v2/student/exams/' + get('data-ex-plan') + '/plan');
            $('#ex-plan-out').innerHTML = '<p class="muted">' + esc(d.days_left) + ' ' + esc(lt('daysLeft')) + ' · ' + esc(d.remaining_chapters) + ' ' + esc(lt('chapter')) + ' · ' + esc(lt('planNote')) + '</p>'
              + (d.plan.length ? d.plan.map((p) => '<div class="crd-row">' + ckTile('calendar', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(p.date) + '</div><div class="crd-row-s">' + p.chapters.map(esc).join('<br>') + '</div></div></div>').join('') : emptyState('📅'));
          }
          else if (get('data-dr-view')) {
            const d = await api('/api/v2/student/drafts/' + get('data-dr-view'));
            openModal('<h2>' + esc(d.draft.topic) + '</h2><p class="muted">' + esc(lt('draftNote')) + '</p><pre style="white-space:pre-wrap;font-family:inherit">' + esc(d.draft.body) + '</pre><button class="btn btn-primary" onclick="closeModal()">' + esc(lt('close')) + '</button>');
          }
        } catch (err) { toast(err.message); }
      };
    }


    async function loadV3() {
      const v3 = view.querySelector('#v3');
      if (!v3) return;
      const V3L = {
        bn: { v3title: "নতুন — পড়াশোনা, গবেষণা ও ছাত্রজীবন", v3sub: "নোট থেকে MCQ, বোর্ড প্রশ্নের ধারা, গবেষণা খসড়া, মেস/হোস্টেল, বাজেট ও সুস্থতা — সব তথ্য আপনার দেওয়া। অফিসিয়াল তারিখ/ফি কখনো আনা হয় না।",
          mcq: "নোট থেকে MCQ", gen: "MCQ বানান", scores: "অধ্যায়ভিত্তিক স্কোর", tools: "বিশ্লেষণ ও পরিকল্পনার টুল", toolsSub: "এক ট্যাপে যেকোনো টুল চালান — ফলাফল নিচে দেখা যাবে।", bandStudy: "পড়াশোনা", bandResearch: "গবেষণা", bandLife: "ছাত্রজীবন", bandPlan: "পরিকল্পনা",
          boardAn: "বোর্ড প্রশ্নের ধারা", timePlan: "পরীক্ষার সময়-ভাগ", templates: "চেকলিস্ট টেমপ্লেট", saveTpl: "চেকলিস্ট হিসেবে সংরক্ষণ",
          vivaGen: "ভাইভা প্রশ্ন বানান", gap: "নোটের ফাঁক খুঁজুন", plag: "নিজের ডকুমেন্টে মিল যাচাই (স্থানীয়)", plagBtn: "যাচাই করুন",
          resAn: "ফলাফল বিশ্লেষণ ও GPA পরিকল্পনা", litGaps: "সাহিত্য-পর্যালোচনার ফাঁক", surveyAn: "জরিপ বিশ্লেষণ",
          budgetSum: "মাসিক বাজেট সারাংশ", hostelCmp: "মেস/হোস্টেল তুলনা", transCmp: "যাতায়াত ভাড়া তুলনা", booksCmp: "পুরনো বইয়ের সাশ্রয়",
          stressPlan: "৭ দিনের পরীক্ষা-চাপ পরিকল্পনা", weeklyConf: "সাপ্তাহিক সময়ের সংঘর্ষ", tutConf: "টিউশন সময়ের সংঘর্ষ",
          routineCh: "রুটিন পরিবর্তন (শুধু নাম-দেওয়া গ্রুপ)", accept: "গ্রহণ করুন", reminders: "রিমাইন্ডার সময়সূচি (শুধু রিমাইন্ডার — কিছুই নিজে জমা হয় না)",
          routineMsg: "গ্রুপের বার্তা থেকে রুটিন পরিবর্তন (নাম-দেওয়া গ্রুপ)", answerCoach: "উত্তরপত্র কোচ (কাঠামো ও নম্বর অনুযায়ী)", writingCoach: "ইংরেজি লেখা কোচ (ব্যাকরণ ও সংশোধন)", essayOutline: "বাংলা রচনার রূপরেখা",
          coord: "স্টাডি গ্রুপ সমন্বয় (সেরা সময় ও অধ্যায় ভাগ)", peers: "পিয়ার বোর্ড", shareNote: "ক্লাস নোট শেয়ার (প্রিভিউ → অনুমোদন)",
          metroFare: "মেট্রো ভাড়া (DTCA MRT-6 চার্ট)", discExp: "মেয়াদোত্তীর্ণ হতে যাওয়া ছাড়", discMatch: "ছাড় মেলান", roomMatch: "রুমমেট মেলান",
          answerGuide: "উত্তরপত্রের কাঠামো", check: "যাচাই করুন", run: "চালান", out: "ফলাফল",
          verify: "অফিসিয়াল উৎসে যাচাই করুন — এই তথ্য আপনার দেওয়া।", correct: "সঠিক ✓", wrong: "ভুল ✗ — সঠিক উত্তর: " },
        en: { v3title: "New — Study, Research & Student Life", v3sub: "MCQ from notes, board-question patterns, research drafts, mess/hostel, budget and wellbeing — all data is yours. Official dates/fees are never fetched.",
          mcq: "MCQ from Your Notes", gen: "Make MCQs", scores: "Chapter-wise scores", tools: "Analysis & Planning Tools", toolsSub: "Tap any tool to run it — the result appears below.", bandStudy: "Study", bandResearch: "Research", bandLife: "Student life", bandPlan: "Planning",
          boardAn: "Board Question Patterns", timePlan: "Exam Time Split", templates: "Checklist Templates", saveTpl: "Save as checklist",
          vivaGen: "Make Viva Questions", gap: "Find Note Gaps", plag: "Self Plagiarism Check (local, your docs only)", plagBtn: "Check",
          resAn: "Result Analysis & GPA Plan", litGaps: "Literature-Review Gaps", surveyAn: "Survey Analysis",
          budgetSum: "Monthly Budget Summary", hostelCmp: "Mess / Hostel Compare", transCmp: "Transport Fare Compare", booksCmp: "Second-hand Book Savings",
          stressPlan: "7-Day Exam-Stress Plan", weeklyConf: "Weekly Time Conflicts", tutConf: "Tuition Time Conflicts",
          routineCh: "Routine Changes (named group only)", accept: "Accept", reminders: "Schedule a Reminder (reminder only — nothing is auto-submitted)",
          routineMsg: "Routine Change from Group Message (named group only)", answerCoach: "Answer-Script Coach (structure by marks)", writingCoach: "English Writing Coach (grammar & fixes)", essayOutline: "Bangla Essay Outline",
          coord: "Study-Group Coordinator (best slot & chapter split)", peers: "Peer Board", shareNote: "Share Class Note (preview → approve)",
          metroFare: "Metro Fare (DTCA MRT-6 chart)", discExp: "Discounts Expiring Soon", discMatch: "Match Discounts", roomMatch: "Match Roommates",
          answerGuide: "Answer-Script Structure", check: "Check", run: "Run", out: "Result",
          verify: "Verify with the official source — this is your entered data.", correct: "Correct ✓", wrong: "Wrong ✗ — correct answer: " }
      };
      const lt3 = (k) => (V3L[LANG] || V3L.en)[k] || k;
      const ch3 = (t, c) => '<h2 class="gl-h"><span>' + esc(t) + '</span>' + (c === undefined || c === null ? '' : '<span class="gl-count">' + esc(c) + '</span>') + '</h2>';
      const sel = (opts) => opts.split(',').map((o) => '<option value="' + o + '">' + o + '</option>').join('');
      const RES = [
        { slug: 'notes', t: 'Notes / নোট', f: [['subject', 'Subject', 'text'], ['chapter', 'Chapter', 'text'], ['title', 'Title', 'text'], ['body', 'Note text', 'textarea'], ['source', 'Source', 'select:own,board_photo,class,other'], ['group_name', 'Class group (named only)', 'text']], show: ['subject', 'chapter', 'title', 'source'] },
        { slug: 'board', t: 'Board / BCS Past Questions (your entries)', f: [['board', 'Board (e.g. Dhaka, BCS)', 'text'], ['year', 'Year', 'number'], ['subject', 'Subject', 'text'], ['chapter', 'Chapter', 'text'], ['qtype', 'Type', 'select:mcq,short,creative,written,other'], ['marks', 'Marks', 'number'], ['question', 'Question', 'textarea'], ['times_asked', 'Times asked', 'number']], show: ['board', 'year', 'subject', 'chapter', 'qtype', 'marks'] },
        { slug: 'time-plans', t: 'Exam Time Plans', f: [['title', 'Title', 'text'], ['total_minutes', 'Total minutes', 'number'], ['total_marks', 'Total marks', 'number'], ['reserve_minutes', 'Reserve (revision) min', 'number']], show: ['title', 'total_minutes', 'total_marks'] },
        { slug: 'checklists', t: 'Checklists (pre-exam night, practical, presentation, defence…)', f: [['kind', 'Kind', 'select:pre_exam_night,practical_prep,presentation_qa,defense_rehearsal,exam_centre,supervisor_meeting,certificate,other'], ['title', 'Title', 'text'], ['subject', 'Subject', 'text'], ['detail_date', 'Date', 'date'], ['items', 'Items (comma separated)', 'csv'], ['notes', 'Notes', 'text']], show: ['kind', 'title', 'subject'] },
        { slug: 'viva', t: 'Viva Practice Questions', f: [['subject', 'Subject', 'text'], ['chapter', 'Chapter', 'text'], ['question', 'Question', 'textarea'], ['hint', 'Hint', 'text'], ['answer', 'Answer', 'textarea'], ['difficulty', 'Difficulty', 'select:easy,medium,hard'], ['rating', 'Rating 0-5', 'number']], show: ['subject', 'chapter', 'question', 'difficulty', 'rating'] },
        { slug: 'formulas', t: 'Formula Sheet', f: [['subject', 'Subject', 'text'], ['chapter', 'Chapter', 'text'], ['formula', 'Formula', 'text'], ['meaning', 'Meaning', 'text']], show: ['subject', 'chapter', 'formula'] },
        { slug: 'mistakes', t: 'Mistake Log', f: [['subject', 'Subject', 'text'], ['chapter', 'Chapter', 'text'], ['problem', 'Problem', 'textarea'], ['cause', 'Cause', 'select:formula,sign,calculation,concept,other'], ['fix', 'Fix', 'textarea'], ['repeat_count', 'Times repeated', 'number']], show: ['subject', 'chapter', 'problem', 'cause', 'repeat_count'] },
        { slug: 'diagrams', t: 'Science Diagrams & Labels', f: [['subject', 'Subject', 'text'], ['title', 'Title', 'text'], ['labels', 'Labels (comma separated)', 'csv'], ['steps', 'Drawing steps', 'textarea'], ['description', 'Description under diagram', 'textarea']], show: ['subject', 'title'] },
        { slug: 'writing', t: 'Writing (English freehand / Bangla essay / paragraph / answer script)', f: [['kind', 'Kind', 'select:english_freehand,bangla_essay,paragraph,answer_script'], ['title', 'Title', 'text'], ['topic', 'Topic', 'text'], ['body', 'Your writing', 'textarea']], show: ['kind', 'title', 'topic'], extra: 'wcheck' },
        { slug: 'memo', t: 'Memorisation (chunks)', f: [['subject', 'Subject', 'text'], ['title', 'Title', 'text'], ['text', 'Text to memorise', 'textarea'], ['chunks', 'Chunks (comma separated)', 'csv']], show: ['subject', 'title'] },
        { slug: 'missed', t: 'Missed Class Catch-up', f: [['subject', 'Subject', 'text'], ['topic', 'Topic', 'text'], ['missed_date', 'Missed date', 'date'], ['homework', 'Homework', 'text'], ['caught_up', 'Caught up (0/1)', 'number']], show: ['subject', 'topic', 'missed_date', 'caught_up'] },
        { slug: 'circulars', t: 'Admission Circulars (your dates — verify!)', f: [['institution', 'Institution', 'text'], ['programme', 'Programme', 'text'], ['deadline', 'Deadline (your entry)', 'date'], ['fee', 'Fee (your entry)', 'number'], ['eligibility', 'Eligibility notes', 'text'], ['status', 'Status', 'select:watching,applied,exam_done,closed'], ['exam_date', 'Exam date (your entry)', 'date'], ['centre', 'Centre', 'text']], show: ['institution', 'programme', 'deadline', 'status'] },
        { slug: 'stipends', t: 'Stipend / Scholarship Results', f: [['name', 'Name', 'text'], ['amount', 'Amount', 'number'], ['installment_no', 'Installment no.', 'number'], ['result_date', 'Result date', 'date'], ['status', 'Status', 'select:applied,result_waiting,received,rejected'], ['paid_amount', 'Paid so far', 'number'], ['documents', 'Documents needed', 'text']], show: ['name', 'amount', 'installment_no', 'status'] },
        { slug: 'study-groups', t: 'Study / Peer Groups (named group only)', f: [['group_name', 'Group name (named only)', 'text'], ['subject', 'Subject', 'text'], ['purpose', 'Purpose', 'select:study_group,peer_group,class_group'], ['members', 'Members (comma separated)', 'csv'], ['schedule', 'Schedule', 'text'], ['topic', 'Topic', 'text'], ['notes', 'Notes', 'text']], show: ['group_name', 'subject', 'purpose', 'schedule'] },
        { slug: 'travel', t: 'Exam Centre Travel Plans', f: [['centre_address', 'Centre address', 'text'], ['depart_time', 'Depart time', 'text'], ['arrive_time', 'Arrive time', 'text'], ['transport', 'Transport', 'text'], ['fare', 'Fare (your entry)', 'number'], ['alt_route', 'Alternative route', 'text'], ['emergency_contacts', 'Emergency contacts', 'text']], show: ['centre_address', 'depart_time', 'transport', 'fare'] },
        { slug: 'lab-tables', t: 'Lab Data Tables & Graphs', f: [['experiment', 'Experiment', 'text'], ['subject', 'Subject', 'text'], ['columns', 'Columns (comma separated)', 'csv'], ['rows', 'Rows (JSON list, e.g. [{"length":1},{"length":2}])', 'json'], ['conclusion', 'Conclusion', 'text']], show: ['experiment', 'subject'] },
        { slug: 'lit', t: 'Literature Review by Theme', f: [['theme', 'Theme', 'text'], ['paper_title', 'Paper title', 'text'], ['author', 'Author', 'text'], ['year', 'Year', 'number'], ['summary', 'One-line summary', 'textarea'], ['findings', 'Findings', 'textarea']], show: ['theme', 'paper_title', 'author', 'year'] },
        { slug: 'plag-checks', t: 'Plagiarism Check History', f: [], show: ['overlap_pct', 'text'], noAdd: true },
        { slug: 'surveys', t: 'Research Surveys', f: [['title', 'Title', 'text'], ['questions', 'Questions (JSON: [{"q":"...","options":["a","b"]}])', 'json'], ['purpose', 'Purpose', 'text']], show: ['title', 'purpose'] },
        { slug: 'survey-responses', t: 'Survey Responses', f: [['survey_id', 'Survey ID', 'number'], ['answers', 'Answers (JSON list)', 'json']], show: ['survey_id'] },
        { slug: 'meetings', t: 'Supervisor Meetings & Minutes', f: [['supervisor', 'Supervisor', 'text'], ['meeting_date', 'Meeting date', 'date'], ['questions', 'Questions (comma separated)', 'csv'], ['decisions', 'Decisions', 'textarea'], ['next_steps', 'Next steps', 'textarea'], ['notes', 'Notes', 'text']], show: ['supervisor', 'meeting_date'] },
        { slug: 'projects', t: 'Group Projects & Final Year Projects', f: [['title', 'Title', 'text'], ['kind', 'Kind', 'select:group_project,fyp'], ['members', 'Members (JSON: [{"name":"..","role":".."}])', 'json'], ['milestones', 'Milestones (JSON: [{"title":"..","due":"..","status":".."}])', 'json'], ['files_note', 'Files / versions note', 'text']], show: ['title', 'kind'] },
        { slug: 'submissions', t: 'Assignment Submission Receipts', f: [['assignment_title', 'Assignment', 'text'], ['submitted_date', 'Submitted date', 'date'], ['place', 'Place', 'text'], ['confirmation_no', 'Confirmation no.', 'text'], ['receipt_note', 'Receipt note', 'text'], ['acknowledged', 'Acknowledged (0/1)', 'number']], show: ['assignment_title', 'submitted_date', 'confirmation_no', 'acknowledged'] },
        { slug: 'improvement', t: 'Improvement Exam Planner', f: [['subject', 'Subject', 'text'], ['prev_score', 'Previous score', 'number'], ['prev_total', 'Previous total', 'number'], ['target_score', 'Target score', 'number'], ['apply_date', 'Apply date (your entry)', 'date'], ['fee', 'Fee (your entry)', 'number'], ['plan', 'Plan', 'textarea']], show: ['subject', 'prev_score', 'target_score'] },
        { slug: 'library', t: 'Library Books & Return Dates', f: [['book_title', 'Book title', 'text'], ['author', 'Author', 'text'], ['borrowed_date', 'Borrowed', 'date'], ['due_date', 'Due date', 'date'], ['returned', 'Returned (0/1)', 'number'], ['shelf', 'Shelf', 'text'], ['library_name', 'Library', 'text']], show: ['book_title', 'author', 'due_date', 'returned'] },
        { slug: 'roommates', t: 'Roommate Board (your entries — verify in person)', f: [['name', 'Name', 'text'], ['area', 'Area', 'text'], ['budget', 'Budget (৳)', 'number'], ['campus', 'Campus', 'text'], ['looking_for', 'Looking for', 'text']], show: ['name', 'area', 'budget', 'campus'] },
        { slug: 'hostels', t: 'Mess & Hostel Finder (your entries — verify with landlord)', f: [['name', 'Name', 'text'], ['area', 'Area', 'text'], ['rent', 'Rent', 'number'], ['food_included', 'Food included (0/1)', 'number'], ['food_cost', 'Food cost', 'number'], ['rules', 'Rules', 'text'], ['contact_note', 'Contact note', 'text'], ['roommate_prefs', 'Roommate prefs', 'text']], show: ['name', 'area', 'rent', 'food_included'] },
        { slug: 'budgets', t: 'Monthly Student Budget', f: [['month', 'Month (YYYY-MM)', 'month'], ['income', 'Income / pocket money', 'number'], ['categories', 'Categories (JSON: {"mess":3000,"transport":500})', 'json'], ['notes', 'Notes', 'text']], show: ['month', 'income'] },
        { slug: 'funds', t: 'Emergency Fund (exam fee, books, medical)', f: [['purpose', 'Purpose', 'text'], ['goal_amount', 'Goal amount', 'number'], ['saved_amount', 'Saved so far', 'number'], ['month', 'Month (YYYY-MM)', 'month']], show: ['purpose', 'goal_amount', 'saved_amount'] },
        { slug: 'tutoring', t: 'Private Tuition Students & Schedule', f: [['student_name', 'Student', 'text'], ['subject', 'Subject', 'text'], ['class_level', 'Class', 'text'], ['area', 'Area', 'text'], ['day', 'Day', 'select:Sat,Sun,Mon,Tue,Wed,Thu,Fri'], ['time', 'Time (e.g. 16:00)', 'text'], ['fee', 'Fee (your entry)', 'number'], ['first_lesson_plan', 'First lesson plan', 'text']], show: ['student_name', 'subject', 'day', 'time', 'fee'] },
        { slug: 'transport', t: 'Transport Pass & Fares (your entries)', f: [['route', 'Route', 'text'], ['mode', 'Mode', 'select:bus,metro,rickshaw,campus_bus,other'], ['fare', 'Fare', 'number'], ['pass_type', 'Pass type', 'text'], ['monthly_cost', 'Monthly cost', 'number']], show: ['route', 'mode', 'fare', 'monthly_cost'] },
        { slug: 'discounts', t: 'Student Discounts (your entries only)', f: [['category', 'Category', 'text'], ['offer', 'Offer', 'text'], ['provider', 'Provider', 'text'], ['valid_until', 'Valid until', 'date'], ['needs_id', 'Needs student ID (0/1)', 'number']], show: ['category', 'offer', 'provider'] },
        { slug: 'books', t: 'Second-hand Books Buy / Sell', f: [['title', 'Title', 'text'], ['author', 'Author', 'text'], ['subject', 'Subject', 'text'], ['semester', 'Semester', 'text'], ['condition', 'Condition', 'select:new,like_new,good,fair'], ['price', 'Price', 'number'], ['new_price', 'New-book price (your entry)', 'number'], ['listing_type', 'Type', 'select:buy,sell'], ['status', 'Status', 'select:available,sold,closed']], show: ['title', 'condition', 'price', 'new_price', 'listing_type', 'status'] },
        { slug: 'stress', t: 'Exam Stress Check-ins', f: [['plan_date', 'Date', 'date'], ['mood', 'Mood', 'select:calm,okay,stressed,very_stressed'], ['breathing_done', 'Breathing done (0/1)', 'number'], ['note', 'Note', 'text']], show: ['plan_date', 'mood', 'breathing_done'] },
        { slug: 'weekly', t: 'Weekly Time Plan (class, tuition, study, rest)', f: [['week_start', 'Week start', 'date'], ['slots', 'Slots (JSON: [{"day":"Sat","time":"16:00","kind":"study"}])', 'json'], ['notes', 'Notes', 'text']], show: ['week_start'] },
        { slug: 'health', t: 'Student Health (tiffin, sleep, eye care, water)', f: [['kind', 'Kind', 'select:tiffin,sleep,eye,water,other'], ['detail', 'Detail', 'text'], ['log_date', 'Date', 'date'], ['done', 'Done (0/1)', 'number']], show: ['kind', 'detail', 'log_date', 'done'] },
        { slug: 'wellness', t: 'Mental Wellness Diary (homesickness & loneliness)', f: [['kind', 'Kind', 'select:homesick,lonely,low_mood,okay'], ['entry', 'Entry', 'textarea'], ['mood', 'Mood 1-5', 'number'], ['log_date', 'Date', 'date']], show: ['kind', 'mood', 'log_date'] },
        { slug: 'routine', t: 'Class Routine (named group only)', f: [['group_name', 'Group name (named only)', 'text'], ['day', 'Day', 'select:Sat,Sun,Mon,Tue,Wed,Thu,Fri'], ['subject', 'Subject', 'text'], ['time', 'Time', 'text'], ['room', 'Room', 'text'], ['teacher', 'Teacher', 'text']], show: ['group_name', 'day', 'subject', 'time', 'room', 'teacher'] },
        { slug: 'routine-changes', t: 'Routine Changes (paste the notice — group is never read)', f: [['group_name', 'Group name (named only)', 'text'], ['day', 'Day', 'text'], ['old_subject', 'Old subject', 'text'], ['new_subject', 'New subject', 'text'], ['old_time', 'Old time', 'text'], ['new_time', 'New time', 'text'], ['old_room', 'Old room', 'text'], ['new_room', 'New room', 'text'], ['teacher', 'Teacher', 'text'], ['notice_text', 'Notice text (pasted by you)', 'textarea']], show: ['group_name', 'day', 'old_subject', 'new_subject', 'status'], extra: 'accept' },
        { slug: 'internships', t: 'Internships (your entries)', f: [['field', 'Field', 'text'], ['institution', 'Institution', 'text'], ['deadline', 'Deadline (your entry)', 'date'], ['status', 'Status', 'select:watching,applied,interview,closed'], ['notes', 'Notes', 'text'], ['stipend_amount', 'Stipend (your entry)', 'number']], show: ['field', 'institution', 'deadline', 'status'] },
        { slug: 'mcq-attempts', t: 'MCQ Attempts', f: [], show: ['mcq_id', 'chosen_idx', 'correct'], noAdd: true }
      ];
      const fieldHtml = (slug, f) => {
        const id = 'v3-' + slug + '-' + f[0];
        const ph = esc(f[1]);
        if (f[2] === 'textarea') return '<div class="field"><textarea id="' + id + '" placeholder="' + ph + '"></textarea></div>';
        if (f[2].indexOf('select:') === 0) return '<div class="field"><select id="' + id + '">' + sel(f[2].slice(7)) + '</select></div>';
        return '<div class="field"><input id="' + id + '" type="' + (f[2] === 'number' ? 'number' : f[2] === 'date' ? 'date' : f[2] === 'month' ? 'month' : 'text') + '" placeholder="' + ph + '"></div>';
      };
      const showVal = (v) => {
        if (v === null || v === undefined) return '';
        if (typeof v === 'object') return esc(JSON.stringify(v).slice(0, 120));
        return esc(String(v).slice(0, 120));
      };
      let html = '<h2 style="margin-top:24px">' + esc(lt3('v3title')) + '</h2><p class="muted">' + esc(lt3('v3sub')) + '</p>';
      // --- MCQ special card ---
      let mcq = { items: [] }, scores = { scores: [] };
      try { mcq = await api('/api/v2/student/mcq'); scores = await api('/api/v2/student/mcq/scores'); } catch (e) {}
      html += '<div class="card crd crd-enter">' + ckHead('list', lt3('mcq'), null, mcq.items.length, 'sky')
        + '<div class="field-row"><div class="field"><input id="v3-mcq-subj" placeholder="Subject"></div><div class="field"><input id="v3-mcq-ch" placeholder="Chapter"></div><div class="field"><input id="v3-mcq-count" type="number" value="5" placeholder="Count"></div><button class="btn btn-primary" id="v3-mcq-gen">' + esc(lt3('gen')) + '</button></div>'
        + '<p class="muted">' + esc(lt3('scores')) + ': ' + (scores.scores.length ? scores.scores.map((s) => ckChip(s.subject + ' ' + (s.chapter || '') + ' ' + s.pct + '% (' + s.correct + '/' + s.attempts + ')', 'ok')).join(' ') : '—') + '</p>'
        + (mcq.items.length ? mcq.items.slice(0, 10).map((q) => '<div class="crd-row">' + ckTile('checkCircle', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(q.question) + '</div><div class="crd-row-s">' + esc(q.subject) + ' · ' + esc(q.chapter || '') + ' · ' + esc(q.difficulty) + '</div><div style="margin-top:8px;display:flex;gap:6px;flex-wrap:wrap">' + q.options.map((o, i) => '<button class="btn btn-sm btn-outline" data-v3-mcq="' + q.id + ':' + i + '">' + esc(String.fromCharCode(65 + i)) + '. ' + esc(o) + '</button>').join('') + '<span id="v3-mcq-out-' + q.id + '" class="muted"></span></div></div><div class="crd-row-side"><button class="btn btn-sm btn-danger" data-v3-del="mcq:' + q.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : ckEmpty('list', lt('empty'), '<button type="button" class="btn btn-primary" data-focus="#v3-mcq-subj">' + esc(lt('add')) + '</button>', 'slate'))
        + '</div>';
      // --- tools card: designed grid of tool tiles, grouped in bands ---
      const toolTile = (ic, tint, title, desc, body) => '<div class="crd crd-tool crd-enter"><span class="crd-ico tint-' + tint + '">' + (K ? K.icon(ic, 22) : '') + '</span><h4>' + esc(title) + '</h4>' + (desc ? '<p>' + esc(desc) + '</p>' : '') + body + '</div>';
      const tBand = (label, n) => '<div class="crd-band"><h2>' + esc(label) + '</h2><span class="badge">' + esc(n) + '</span></div>';
      const tRow = (inner) => '<div class="field-row">' + inner + '</div>';
      html += '<div class="card crd">' + ckHead('sliders', lt3('tools'), lt3('toolsSub'), null, 'slate')
        + tBand(lt3('bandStudy'), 8) + '<div class="crd-grid">'
        + toolTile('chart', 'sky', lt3('boardAn'), 'Board (e.g. Dhaka / BCS)', tRow('<div class="field"><input id="v3-t-board" placeholder="Board (e.g. Dhaka / BCS)"></div><div class="field"><input id="v3-t-subj" placeholder="Subject"></div><button class="btn btn-outline" id="v3-t-board-btn">' + esc(lt3('boardAn')) + '</button>'))
        + toolTile('clock', 'amber', lt3('timePlan'), 'Total minutes · Total marks', tRow('<div class="field"><input id="v3-t-tp-min" type="number" placeholder="Total minutes"></div><div class="field"><input id="v3-t-tp-marks" type="number" placeholder="Total marks"></div><div class="field"><input id="v3-t-tp-q" placeholder=\'Questions JSON: [{"label":"Q1","marks":10}]\'></div><button class="btn btn-outline" id="v3-t-tp-btn">' + esc(lt3('timePlan')) + '</button>'))
        + toolTile('checkCircle', 'green', lt3('templates'), '', tRow('<div class="field"><select id="v3-t-tpl-kind"><option value="pre_exam_night">pre_exam_night</option><option value="practical_prep">practical_prep</option><option value="presentation_qa">presentation_qa</option><option value="defense_rehearsal">defense_rehearsal</option><option value="exam_centre">exam_centre</option><option value="supervisor_meeting">supervisor_meeting</option><option value="certificate">certificate</option></select></div><button class="btn btn-outline" id="v3-t-tpl-btn">' + esc(lt3('templates')) + '</button><button class="btn btn-primary" id="v3-t-tpl-save">' + esc(lt3('saveTpl')) + '</button>') + '<div id="v3-t-tpl-out"></div>')
        + toolTile('mic', 'rose', lt3('vivaGen'), 'Subject · Chapter', tRow('<div class="field"><input id="v3-t-viva-subj" placeholder="Subject"></div><div class="field"><input id="v3-t-viva-ch" placeholder="Chapter"></div><button class="btn btn-outline" id="v3-t-viva-btn">' + esc(lt3('vivaGen')) + '</button><button class="btn btn-outline" id="v3-t-gap-btn">' + esc(lt3('gap')) + '</button>'))
        + toolTile('doc', 'teal', lt3('answerGuide'), 'Marks (e.g. 10)', tRow('<div class="field"><input id="v3-t-ag-marks" type="number" placeholder="Marks (e.g. 10)"></div><button class="btn btn-outline" id="v3-t-ag-btn">' + esc(lt3('answerGuide')) + '</button>'))
        + toolTile('edit', 'sky', lt3('answerCoach'), 'Paste your answer script draft', tRow('<div class="field"><textarea id="v3-t-ac-text" placeholder="Paste your answer script draft"></textarea></div><div class="field"><input id="v3-t-ac-marks" type="number" value="10" placeholder="Total marks"></div><button class="btn btn-outline" id="v3-t-ac-btn">' + esc(lt3('answerCoach')) + '</button>'))
        + toolTile('edit', 'teal', lt3('writingCoach'), 'Paste your English writing', tRow('<div class="field"><textarea id="v3-t-wc-text" placeholder="Paste your English writing"></textarea></div><div class="field"><select id="v3-t-wc-lang"><option value="en">English</option><option value="bn">Bangla</option></select></div><div class="field"><input id="v3-t-wc-title" placeholder="Title (if saving)"></div><label class="switch"><input type="checkbox" id="v3-t-wc-save"><span class="switch-track" aria-hidden="true"></span><span class="switch-label">' + esc(lt3('save')) + '</span></label><button class="btn btn-outline" id="v3-t-wc-btn">' + esc(lt3('writingCoach')) + '</button>'))
        + toolTile('book', 'gold', lt3('essayOutline'), 'Essay topic (e.g. বাংলাদেশের নদী)', tRow('<div class="field"><input id="v3-t-eo-topic" placeholder="Essay topic (e.g. বাংলাদেশের নদী)"></div><div class="field"><input id="v3-t-eo-points" placeholder="Points, comma separated (গুরুত্ব, সমস্যা, সমাধান)"></div><button class="btn btn-outline" id="v3-t-eo-btn">' + esc(lt3('essayOutline')) + '</button>'))
        + '</div>'
        + tBand(lt3('bandResearch'), 4) + '<div class="crd-grid">'
        + toolTile('shield', 'rose', lt3('plag'), 'Paste your draft text here', tRow('<div class="field"><textarea id="v3-t-plag" placeholder="Paste your draft text here"></textarea></div><button class="btn btn-outline" id="v3-t-plag-btn">' + esc(lt3('plagBtn')) + '</button>'))
        + toolTile('trend', 'green', lt3('resAn'), '', tRow('<button class="btn btn-outline" id="v3-t-res-btn">' + esc(lt3('resAn')) + '</button>'))
        + toolTile('book', 'amber', lt3('litGaps'), '', tRow('<button class="btn btn-outline" id="v3-t-lit-btn">' + esc(lt3('litGaps')) + '</button>'))
        + toolTile('chart', 'teal', lt3('surveyAn'), 'Survey ID', tRow('<div class="field"><input id="v3-t-surv" type="number" placeholder="Survey ID"></div><button class="btn btn-outline" id="v3-t-surv-btn">' + esc(lt3('surveyAn')) + '</button>'))
        + '</div>'
        + tBand(lt3('bandLife'), 9) + '<div class="crd-grid">'
        + toolTile('home', 'olive', lt3('hostelCmp'), '', tRow('<button class="btn btn-outline" id="v3-t-hostel-btn">' + esc(lt3('hostelCmp')) + '</button>'))
        + toolTile('truck', 'stone', lt3('transCmp'), '', tRow('<button class="btn btn-outline" id="v3-t-trans-btn">' + esc(lt3('transCmp')) + '</button>'))
        + toolTile('tag', 'gold', lt3('booksCmp'), '', tRow('<button class="btn btn-outline" id="v3-t-books-btn">' + esc(lt3('booksCmp')) + '</button>'))
        + toolTile('wallet', 'green', lt3('budgetSum'), 'YYYY-MM', tRow('<div class="field"><input id="v3-t-bud-month" type="month" placeholder="YYYY-MM"></div><button class="btn btn-outline" id="v3-t-bud-btn">' + esc(lt3('budgetSum')) + '</button>'))
        + toolTile('heart', 'rose', lt3('stressPlan'), 'Exam ID', tRow('<div class="field"><input id="v3-t-stress-exam" type="number" placeholder="Exam ID"></div><button class="btn btn-outline" id="v3-t-stress-btn">' + esc(lt3('stressPlan')) + '</button>'))
        + toolTile('truck', 'sky', lt3('metroFare'), 'From station (e.g. Uttara North)', tRow('<div class="field"><input id="v3-t-mf-from" placeholder="From station (e.g. Uttara North)"></div><div class="field"><input id="v3-t-mf-to" placeholder="To station (e.g. Motijheel)"></div><label class="switch"><input type="checkbox" id="v3-t-mf-pass"><span class="switch-track" aria-hidden="true"></span><span class="switch-label">MRT/Rapid Pass</span></label><button class="btn btn-outline" id="v3-t-mf-btn">' + esc(lt3('metroFare')) + '</button>'))
        + toolTile('tag', 'amber', lt3('discExp'), 'Days', tRow('<div class="field"><input id="v3-t-de-days" type="number" value="7" placeholder="Days"></div><button class="btn btn-outline" id="v3-t-de-exp-btn">' + esc(lt3('discExp')) + '</button>'))
        + toolTile('percent', 'gold', lt3('discMatch'), 'Categories, comma separated (food)', tRow('<div class="field"><input id="v3-t-de-cat" placeholder="Categories, comma separated (food)"></div><button class="btn btn-outline" id="v3-t-de-match-btn">' + esc(lt3('discMatch')) + '</button>'))
        + toolTile('users', 'teal', lt3('roomMatch'), 'Area (e.g. Dhanmondi)', tRow('<div class="field"><input id="v3-t-rm-area" placeholder="Area (e.g. Dhanmondi)"></div><div class="field"><input id="v3-t-rm-budget" type="number" placeholder="Max budget ৳"></div><button class="btn btn-outline" id="v3-t-rm-match-btn">' + esc(lt3('roomMatch')) + '</button>'))
        + '</div>'
        + tBand(lt3('bandPlan'), 7) + '<div class="crd-grid">'
        + toolTile('calendar', 'sky', lt3('weeklyConf'), 'Week start', tRow('<div class="field"><input id="v3-t-wk" type="date" placeholder="Week start"></div><button class="btn btn-outline" id="v3-t-wk-btn">' + esc(lt3('weeklyConf')) + '</button>'))
        + toolTile('clock', 'amber', lt3('tutConf'), 'Time e.g. 16:00', tRow('<div class="field"><select id="v3-t-tu-day"><option>Sat</option><option>Sun</option><option>Mon</option><option>Tue</option><option>Wed</option><option>Thu</option><option>Fri</option></select></div><div class="field"><input id="v3-t-tu-time" placeholder="Time e.g. 16:00"></div><button class="btn btn-outline" id="v3-t-tu-btn">' + esc(lt3('tutConf')) + '</button>'))
        + toolTile('bell', 'rose', lt3('reminders'), 'Run at YYYY-MM-DD HH:MM:SS', tRow('<div class="field"><select id="v3-t-rem-kind"><option value="student_revision_reminder">Revision reminder</option><option value="student_exam_countdown">Exam countdown</option><option value="student_assignment_deadline">Assignment deadline</option><option value="student_library_return">Library return</option></select></div><div class="field"><input id="v3-t-rem-ref" type="number" placeholder="Ref ID (revision/exam/book)"></div><div class="field"><input id="v3-t-rem-title" placeholder="Title (assignment)"></div><div class="field"><input id="v3-t-rem-due" type="date" placeholder="Due date"></div><div class="field"><input id="v3-t-rem-at" placeholder="Run at YYYY-MM-DD HH:MM:SS"></div><button class="btn btn-primary" id="v3-t-rem-btn">' + esc(lt3('reminders')) + '</button>'))
        + toolTile('refresh', 'teal', lt3('routineMsg'), 'Group name (named only, e.g. Bio group A)', tRow('<div class="field"><input id="v3-t-rm-group" placeholder="Group name (named only, e.g. Bio group A)"></div><div class="field"><textarea id="v3-t-rm-msg" placeholder="Paste the group message, e.g. Chemistry instead of Physics on Saturday. New time 12:00, room 202."></textarea></div><button class="btn btn-primary" id="v3-t-rm-btn">' + esc(lt3('routineMsg')) + '</button>'))
        + toolTile('users', 'green', lt3('coord'), 'Study-group ID', tRow('<div class="field"><input id="v3-t-sg-id" type="number" placeholder="Study-group ID"></div><div class="field"><textarea id="v3-t-sg-avail" placeholder=\'Availability JSON: [{"member":"Rahim","days":["Sat","Sun"],"times":["16:00"]}]\'></textarea></div><div class="field"><input id="v3-t-sg-ch" placeholder="Chapters, comma separated"></div><button class="btn btn-primary" id="v3-t-sg-coord-btn">' + esc(lt3('coord')) + '</button>'))
        + toolTile('users', 'sky', lt3('peers'), 'Peer name · Subject', tRow('<div class="field"><input id="v3-t-peer-name" placeholder="Peer name"></div><div class="field"><input id="v3-t-peer-subj" placeholder="Subject"></div><div class="field"><input id="v3-t-peer-avail" placeholder="Availability e.g. Sat 16:00"></div><button class="btn btn-outline" id="v3-t-peer-add-btn">' + esc(lt3('peers')) + ' +</button><button class="btn btn-outline" id="v3-t-peer-list-btn">' + esc(lt3('peers')) + '</button>'))
        + toolTile('send', 'slate', lt3('shareNote'), 'Note ID · Shared by', tRow('<div class="field"><input id="v3-t-sn-note" type="number" placeholder="Note ID"></div><div class="field"><input id="v3-t-sn-by" placeholder="Shared by"></div><button class="btn btn-outline" id="v3-t-sn-btn">' + esc(lt3('shareNote')) + '</button><div class="field"><input id="v3-t-sn-share" type="number" placeholder="Share ID to approve"></div><button class="btn btn-outline" id="v3-t-sn-appr-btn">' + esc(lt3('accept')) + '</button><button class="btn btn-outline" id="v3-t-sn-list-btn">shares</button>'))
        + '</div>'
        + '<pre id="v3-tools-out" style="white-space:pre-wrap;font-family:inherit"></pre></div>';
      // --- generic resource cards ---
      const RES_ICON = { notes: 'doc', board: 'list', 'time-plans': 'clock', checklists: 'checkCircle', viva: 'mic', formulas: 'zap', mistakes: 'alert', diagrams: 'eye', writing: 'edit', memo: 'book', missed: 'calendar', circulars: 'mail', stipends: 'money', 'study-groups': 'users', travel: 'map', 'lab-tables': 'chart', lit: 'book', 'plag-checks': 'shield', surveys: 'list', 'survey-responses': 'message', meetings: 'users', projects: 'folder', submissions: 'send', improvement: 'trend', library: 'book', roommates: 'home', hostels: 'home', budgets: 'wallet', funds: 'money', tutoring: 'grad', transport: 'truck', discounts: 'tag', books: 'book', stress: 'heart', weekly: 'calendar', health: 'activity', wellness: 'heart', routine: 'calendar', 'routine-changes': 'refresh', internships: 'briefcase', 'mcq-attempts': 'check' };
      const RES_TINT = { notes: 'slate', board: 'sky', 'time-plans': 'amber', checklists: 'green', viva: 'rose', formulas: 'gold', mistakes: 'rose', diagrams: 'teal', writing: 'sky', memo: 'amber', missed: 'sky', circulars: 'teal', stipends: 'gold', 'study-groups': 'green', travel: 'olive', 'lab-tables': 'teal', lit: 'amber', 'plag-checks': 'rose', surveys: 'sky', 'survey-responses': 'slate', meetings: 'green', projects: 'stone', submissions: 'teal', improvement: 'green', library: 'amber', roommates: 'olive', hostels: 'olive', budgets: 'green', funds: 'gold', tutoring: 'sky', transport: 'stone', discounts: 'gold', books: 'amber', stress: 'rose', weekly: 'sky', health: 'green', wellness: 'rose', routine: 'teal', 'routine-changes': 'amber', internships: 'slate', 'mcq-attempts': 'teal' };
      const lists = {};
      await Promise.all(RES.map(async (r) => {
        try { lists[r.slug] = await api('/api/v2/student/' + r.slug); } catch (e) { lists[r.slug] = { items: [] }; }
      }));
      for (let ri = 0; ri < RES.length; ri++) {
        const r = RES[ri];
        if (ri === 0 || ri === 11 || ri === 24) {
          const gEnd = ri === 0 ? 11 : ri === 11 ? 24 : 41;
          html += '<details class="gl-col"' + (ri === 0 ? ' open' : '') + '><summary class="gl-sec-head"><span class="gl-sec-label">' + esc(r.t) + '</span><span class="gl-count">' + esc(gEnd - ri) + '</span></summary><div class="gl-grid">';
        }
        const items = (lists[r.slug] && lists[r.slug].items) || [];
        html += '<div class="card crd crd-enter">' + ckHead(RES_ICON[r.slug] || 'doc', r.t, null, items.length, RES_TINT[r.slug] || 'slate');
        if (!r.noAdd) {
          html += '<div class="field-row">' + r.f.map((f) => fieldHtml(r.slug, f)).join('') + '<button class="btn btn-primary" data-v3-add="' + r.slug + '">' + esc(lt('add')) + '</button></div>';
        }
        html += (items.length ? items.slice(0, 10).map((x) => {
          let extraBtn = '';
          if (r.extra === 'wcheck') extraBtn = '<button class="btn btn-sm btn-outline" data-v3-wcheck="' + x.id + '">' + esc(lt3('check')) + '</button>';
          if (r.extra === 'accept' && x.status === 'pending') extraBtn = '<button class="btn btn-sm btn-primary" data-v3-accept="' + x.id + '">' + esc(lt3('accept')) + '</button>';
          const showParts = r.show.map((k) => '<strong>' + esc(k) + ':</strong> ' + showVal(x[k]));
          return '<div class="crd-row">' + ckTile(RES_ICON[r.slug] || 'doc', RES_TINT[r.slug] || 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + showParts[0] + '</div>' + (showParts.length > 1 ? '<div class="crd-row-s">' + showParts.slice(1).join(' · ') + '</div>' : '') + '</div><div class="crd-row-side">' + extraBtn + '<button class="btn btn-sm btn-danger" data-v3-del="' + r.slug + ':' + x.id + '">' + esc(lt('del')) + '</button></div></div>';
        }).join('') : ckEmpty(RES_ICON[r.slug] || 'doc', lt('empty'), r.noAdd ? '' : '<button type="button" class="btn btn-primary" data-focus="#v3-' + r.slug + '-' + (r.f[0] ? r.f[0][0] : '') + '">' + esc(lt('add')) + '</button>', RES_TINT[r.slug] || 'slate')) + '</div>';
        if (ri === 10 || ri === 23 || ri === 40) html += '</div></details>';
      }
      html += '<p class="muted">' + esc(lt3('verify')) + '</p>';
      v3.innerHTML = html;
      window._V3RES = RES;
    }

    function bindV3() {
      const $ = (s) => view.querySelector(s);
      const post = async (path, body) => { try { await ensureCsrf(); } catch (e) {} return api(path, { method: 'POST', body: JSON.stringify(body) }); };
      const val = (id) => { const el = $(id); return el ? el.value.trim() : ''; };
      const showOut = (d) => { const o = $('#v3-tools-out'); if (o) o.textContent = JSON.stringify(d, null, 2).slice(0, 6000); };
      const tool = async (fn) => { try { const d = await fn(); showOut(d); } catch (e) { toast(e.message); } };
      const q = (id) => encodeURIComponent(val(id));
      const on = (id, fn) => { const el = $(id); if (el) el.onclick = fn; };
      on('#v3-mcq-gen', () => tool(async () => {
        const d = await api('/api/v2/student/mcq/generate?subject=' + q('#v3-mcq-subj') + '&chapter=' + q('#v3-mcq-ch') + '&count=' + (Number(val('#v3-mcq-count')) || 5));
        toast(lt('saved')); loadV3(); return d;
      }));
      on('#v3-t-board-btn', () => tool(() => api('/api/v2/student/board-analysis?board=' + q('#v3-t-board') + '&subject=' + q('#v3-t-subj'))));
      on('#v3-t-tp-btn', () => tool(async () => {
        let qs = []; try { qs = JSON.parse(val('#v3-t-tp-q') || '[]'); } catch (e) { throw new Error('Questions must be JSON'); }
        return post('/api/v2/student/time-plans/compute', { title: 'Exam plan', total_minutes: Number(val('#v3-t-tp-min')), total_marks: Number(val('#v3-t-tp-marks')), questions: qs });
      }));
      on('#v3-t-tpl-btn', async () => {
        try { const d = await api('/api/v2/student/checklists/templates/' + val('#v3-t-tpl-kind')); const o = $('#v3-t-tpl-out'); if (o) o.innerHTML = d.items.map((i) => '<div class="crd-row">' + ckTile('checkCircle', 'green') + '<div class="crd-row-main"><div class="crd-row-t">☐ ' + esc(i.text) + '</div></div></div>').join(''); window._V3TPL = d; }
        catch (e) { toast(e.message); }
      });
      on('#v3-t-tpl-save', async () => {
        try {
          const d = window._V3TPL || await api('/api/v2/student/checklists/templates/' + val('#v3-t-tpl-kind'));
          await post('/api/v2/student/checklists', { kind: d.kind, title: d.kind + ' checklist', items: d.items });
          toast(lt('saved')); loadV3();
        } catch (e) { toast(e.message); }
      });
      on('#v3-t-viva-btn', () => tool(async () => { const d = await post('/api/v2/student/viva/generate', { subject: val('#v3-t-viva-subj'), chapter: val('#v3-t-viva-ch'), count: 3 }); loadV3(); return d; }));
      on('#v3-t-gap-btn', () => tool(() => api('/api/v2/student/notes/gap-finder?subject=' + q('#v3-t-viva-subj'))));
      on('#v3-t-plag-btn', () => tool(() => post('/api/v2/student/plagiarism-check', { text: val('#v3-t-plag') })));
      on('#v3-t-res-btn', () => tool(() => api('/api/v2/student/results/analysis')));
      on('#v3-t-lit-btn', () => tool(() => api('/api/v2/student/lit/gaps')));
      on('#v3-t-hostel-btn', () => tool(() => api('/api/v2/student/hostels/compare')));
      on('#v3-t-trans-btn', () => tool(() => api('/api/v2/student/transport/compare')));
      on('#v3-t-books-btn', () => tool(() => api('/api/v2/student/books/compare')));
      on('#v3-t-bud-btn', () => tool(() => api('/api/v2/student/budgets/summary?month=' + q('#v3-t-bud-month'))));
      on('#v3-t-stress-btn', () => tool(async () => { const d = await post('/api/v2/student/stress/plan', { exam_id: Number(val('#v3-t-stress-exam')) }); loadV3(); return d; }));
      on('#v3-t-wk-btn', () => tool(() => api('/api/v2/student/weekly/conflicts?week_start=' + q('#v3-t-wk'))));
      on('#v3-t-tu-btn', () => tool(() => api('/api/v2/student/tutoring/conflicts?day=' + q('#v3-t-tu-day') + '&time=' + q('#v3-t-tu-time'))));
      on('#v3-t-surv-btn', () => tool(() => api('/api/v2/student/surveys/' + val('#v3-t-surv') + '/analysis')));
      on('#v3-t-ag-btn', () => tool(() => api('/api/v2/student/answer-guide?marks=' + (Number(val('#v3-t-ag-marks')) || 10))));
      on('#v3-t-rem-btn', () => tool(async () => {
        const kind = val('#v3-t-rem-kind');
        const body = { kind, run_at: val('#v3-t-rem-at'), repeat: 'once' };
        if (kind === 'student_assignment_deadline') { body.title = val('#v3-t-rem-title'); body.due_date = val('#v3-t-rem-due'); }
        else body.ref_id = Number(val('#v3-t-rem-ref'));
        const d = await post('/api/v2/student/reminders/schedule', body);
        toast(lt('saved')); return d;
      }));
      // --- newly wired tools (partial-completion round) ---
      on('#v3-t-rm-btn', () => tool(async () => {
        const d = await post('/api/v2/student/routine-changes/from-message', { group_name: val('#v3-t-rm-group'), message: val('#v3-t-rm-msg') });
        toast(lt('saved')); loadV3(); return d;
      }));
      on('#v3-t-ac-btn', () => tool(() => post('/api/v2/student/answer-coach', { text: val('#v3-t-ac-text'), total_marks: Number(val('#v3-t-ac-marks')) || 10 })));
      on('#v3-t-wc-btn', () => tool(async () => {
        const d = await post('/api/v2/student/writing-coach', { text: val('#v3-t-wc-text'), lang: val('#v3-t-wc-lang') || 'en', save: !!document.querySelector('#v3-t-wc-save')?.checked, title: val('#v3-t-wc-title') });
        if (d.saved_id) loadV3();
        return d;
      }));
      on('#v3-t-eo-btn', () => tool(async () => {
        const d = await post('/api/v2/student/essay-outline', { topic: val('#v3-t-eo-topic'), points: val('#v3-t-eo-points') });
        toast(lt('saved')); loadV3(); return d;
      }));
      on('#v3-t-sg-coord-btn', () => tool(async () => {
        let avail = []; try { avail = JSON.parse(val('#v3-t-sg-avail') || '[]'); } catch (e) { throw new Error('Availability must be JSON'); }
        return post('/api/v2/student/study-groups/' + val('#v3-t-sg-id') + '/coordinate', { availability: avail, chapters: val('#v3-t-sg-ch').split(',').map((s) => s.trim()).filter(Boolean) });
      }));
      on('#v3-t-peer-add-btn', () => tool(async () => {
        const d = await post('/api/v2/student/study-groups/' + val('#v3-t-sg-id') + '/peers', { name: val('#v3-t-peer-name'), subject: val('#v3-t-peer-subj'), availability: val('#v3-t-peer-avail') });
        toast(lt('saved')); return d;
      }));
      on('#v3-t-peer-list-btn', () => tool(() => api('/api/v2/student/study-groups/' + val('#v3-t-sg-id') + '/peers')));
      on('#v3-t-sn-btn', () => tool(async () => {
        const d = await post('/api/v2/student/study-groups/' + val('#v3-t-sg-id') + '/share-note', { note_id: Number(val('#v3-t-sn-note')), shared_by: val('#v3-t-sn-by') });
        toast(lt('saved')); return d;
      }));
      on('#v3-t-sn-list-btn', () => tool(() => api('/api/v2/student/study-groups/' + val('#v3-t-sg-id') + '/shares')));
      on('#v3-t-sn-appr-btn', () => tool(async () => {
        const d = await post('/api/v2/student/study-groups/' + val('#v3-t-sg-id') + '/share-note/' + val('#v3-t-sn-share') + '/approve', {});
        toast(lt('saved')); return d;
      }));
      on('#v3-t-mf-btn', () => tool(() => api('/api/v2/student/transport/metro-fare?from=' + q('#v3-t-mf-from') + '&to=' + q('#v3-t-mf-to') + (document.querySelector('#v3-t-mf-pass')?.checked ? '&pass=1' : ''))));
      on('#v3-t-de-exp-btn', () => tool(() => api('/api/v2/student/discounts/expiring?days=' + (Number(val('#v3-t-de-days')) || 7))));
      on('#v3-t-de-match-btn', () => tool(() => post('/api/v2/student/discounts/match', { categories: val('#v3-t-de-cat').split(',').map((s) => s.trim()).filter(Boolean) })));
      on('#v3-t-rm-match-btn', () => tool(() => api('/api/v2/student/roommates/match?area=' + q('#v3-t-rm-area') + '&max_budget=' + (Number(val('#v3-t-rm-budget')) || 5000))));
      view.addEventListener('click', async (e) => {
        const b = e.target.closest('button'); if (!b) return;
        const get = (a) => b.getAttribute(a);
        try {
          if (get('data-v3-add')) {
            const slug = get('data-v3-add');
            const r = (window._V3RES || []).find((x) => x.slug === slug);
            if (!r) return;
            const body = {};
            for (const f of r.f) {
              const el = $('#v3-' + slug + '-' + f[0]);
              if (!el || el.value.trim() === '') continue;
              const v = el.value.trim();
              if (f[2] === 'number') body[f[0]] = Number(v);
              else if (f[2] === 'csv') body[f[0]] = v.split(',').map((s) => s.trim()).filter(Boolean);
              else if (f[2] === 'json') { try { body[f[0]] = JSON.parse(v); } catch (err) { toast('Invalid JSON for ' + f[0]); return; } }
              else body[f[0]] = v;
            }
            await post('/api/v2/student/' + slug, body);
            toast(lt('saved')); loadV3();
          } else if (get('data-v3-del')) {
            const parts = get('data-v3-del').split(':');
            if (confirm(lt('confirmDel'))) {
              try { await ensureCsrf(); } catch (err) {}
              await api('/api/v2/student/' + parts[0] + '/' + parts[1], { method: 'DELETE' });
              loadV3();
            }
          } else if (get('data-v3-mcq')) {
            const parts = get('data-v3-mcq').split(':');
            const d = await post('/api/v2/student/mcq/' + parts[0] + '/attempt', { chosen_idx: Number(parts[1]) });
            const out = $('#v3-mcq-out-' + parts[0]);
            if (out) out.textContent = d.correct ? ' ' + lt('saved') + ' ✓' : ' ✗ ' + d.correct_answer;
            toast(d.correct ? 'Correct ✓' : 'Wrong — see the correct answer');
          } else if (get('data-v3-wcheck')) {
            const d = await post('/api/v2/student/writing/' + get('data-v3-wcheck') + '/check', {});
            openModal('<h2>Writing check</h2><pre style="white-space:pre-wrap;font-family:inherit">' + esc(JSON.stringify(d.feedback, null, 2)) + '</pre><button class="btn btn-primary" onclick="closeModal()">' + esc(lt('close')) + '</button>');
          } else if (get('data-v3-accept')) {
            await post('/api/v2/student/routine-changes/' + get('data-v3-accept') + '/accept', {});
            toast(lt('saved')); loadV3();
          }
        } catch (err) { toast(err.message); }
      });
    }

    try { await load(); }
    catch (e) { view.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
  }
};
