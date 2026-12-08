'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["admission"] = {
  group_bn: "শিক্ষা", group_en: "Education",
  title_bn: "ভর্তি ও স্কলারশিপ", title_en: "Admission & Scholarships", icon: "🎓",
  render: async function () {
    const view = document.getElementById('view');
    const L = {
      bn: { title: "ভর্তি ও স্কলারশিপ", sub: "DU / BUET / মেডিকেল / GST ভর্তি প্রস্তুতি, স্কলারশিপ, শিক্ষা-ঋণ, SOP, প্রথম সিভি ও LinkedIn — সব তারিখ, ফি ও শর্ত আপনার দেওয়া; অফিসিয়াল সূত্র থেকে যাচাই করুন।",
        add: "যোগ করুন", del: "মুছুন", save: "সংরক্ষণ", cancel: "বাতিল", close: "বন্ধ করুন", edit: "সম্পাদনা",
        empty: "এখনো কিছু নেই।", saved: "সংরক্ষিত হয়েছে", confirmDel: "মুছে ফেলবেন?",
        targets: "ভর্তি লক্ষ্য (DU / BUET / মেডিকেল / GST / অন্যান্য)", targetsShort: "ভর্তি লক্ষ্য", institution: "প্রতিষ্ঠান", track: "ধরন",
        unit: "ইউনিট", examDate: "পরীক্ষার তারিখ", deadline: "শেষ তারিখ", applyDeadline: "আবেদনের শেষ তারিখ",
        fee: "ফি (৳, আপনার দেওয়া)", status: "অবস্থা", targetScore: "টার্গেট নম্বর (আপনার)", notes: "নোট",
        daysLeft: "দিন বাকি", plan: "পড়ার পরিকল্পনা", showPlan: "পরিকল্পনা দেখুন", mocks: "মক টেস্ট",
        testName: "টেস্টের নাম", score: "নম্বর", total: "মোট নম্বর", testDate: "তারিখ", avg: "গড়",
        syllabus: "সিলেবাস চেকলিস্ট", subject: "বিষয়", topic: "টপিক", done: "শেষ",
        examday: "অ্যাডমিট কার্ড ও পরীক্ষার দিনের চেকলিস্ট", centre: "কেন্দ্র", admitDl: "অ্যাডমিট ডাউনলোড হয়েছে",
        admitDeadline: "অ্যাডমিট ডাউনলোডের শেষ তারিখ", depart: "রওনার সময়", items: "সঙ্গে নেবেন (তালিকা)",
        scholarships: "স্কলারশিপ ট্র্যাকার (সরকারি / বিদেশি / এনজিও)", schName: "স্কলারশিপের নাম",
        kind: "ধরন", programme: "প্রোগ্রাম (যেমন MEXT / Chevening — আপনার দেওয়া)", documents: "কাগজপত্র (চেকলিস্ট)",
        amount: "টাকার অঙ্ক (আপনার দেওয়া)", upcoming: "আসন্ন সব ডেডলাইন", alert: "অ্যালার্ট বসান",
        daysBefore: "কত দিন আগে", loans: "শিক্ষা-ঋণ (আপনার তথ্য)", bank: "ব্যাংক", purpose: "উদ্দেশ্য",
        loanAmount: "ঋণের অঙ্ক", rate: "সুদের হার % (আপনার দেওয়া)", tenure: "মেয়াদ (মাস)",
        draft: "আবেদনের খসড়া দেখুন", repay: "শোধের পরিকল্পনা", income: "মাসিক আয় (৳)",
        coaching: "কোচিং ও অনলাইন কোর্সের তুলনা", coachName: "কোচিং/কোর্সের নাম", mode: "মাধ্যম",
        classes: "ক্লাসের সংখ্যা", mockTests: "মক টেস্টের সংখ্যা",
        subjects: "বিষয় পছন্দ — আগ্রহ বনাম চাকরির বাজার", interest: "আগ্রহ (১-৫)", hscMarks: "HSC নম্বর",
        jobOutlook: "চাকরির ক্ষেত্র (আপনার লেখা)", ranked: "আমার সাজানো ক্রম দেখুন",
        eligibility: "GPA দিয়ে ভর্তির যোগ্যতা যাচাই", sscGpa: "SSC GPA", hscGpa: "HSC GPA",
        minSsc: "ন্যূনতম SSC GPA (বিজ্ঞপ্তি থেকে)", minHsc: "ন্যূনতম HSC GPA (বিজ্ঞপ্তি থেকে)",
        eligible: "যোগ্য", notEligible: "যোগ্য নয়", gpaScore: "মেডিকেল GPA নম্বর (২০০-তে)",
        quota: "কোটা ভর্তি সহায়তা", quotaType: "কোটার ধরন", certStatus: "সনদের অবস্থা",
        authority: "সনদ দেবে (যেমন জেলা প্রশাসক)", abroad: "বিদেশে পড়া — দেশের তুলনা",
        country: "দেশ", tuition: "টিউশন ফি (আপনার দেওয়া)", living: "মাসিক থাকার খরচ",
        visaNotes: "ভিসার শর্ত (আপনার লেখা)", partTime: "খণ্ডকালীন কাজের নিয়ম",
        abroadApps: "বিদেশের বিশ্ববিদ্যালয়ে আবেদন ট্র্যাকার", university: "বিশ্ববিদ্যালয়",
        sops: "SOP ও মোটিভেশন লেটারের খসড়া (প্রিভিউ — কোথাও পাঠানো হয় না)",
        story: "আমার গল্প", whyThis: "কেন এই বিশ্ববিদ্যালয় ও দেশ", goals: "পড়া শেষে লক্ষ্য",
        wordLimit: "শব্দ-সীমা", genDraft: "খসড়া বানান", viewDraft: "দেখুন", wordCount: "শব্দ",
        internships: "ইন্টার্নশিপ (ভর্তি/ক্যারিয়ার প্রস্তুতি)", company: "প্রতিষ্ঠান", role: "পদ",
        field: "ক্ষেত্র", paid: "বেতনসহ", stipend: "ভাতা (৳)", interviewPrep: "ইন্টার্নশিপের প্রস্তুতি/সাক্ষাৎকার নোট",
        jobs: "খণ্ডকালীন চাকরি", jobTitle: "কাজের নাম", employer: "নিয়োগকারী", hours: "সপ্তাহে ঘণ্টা",
        pay: "বেতন (৳)", location: "জায়গা", clubs: "ক্যাম্পাস অ্যাম্বাসেডর ও ছাত্র-ক্লাব",
        organisation: "সংগঠন", benefits: "সুবিধা", cvPoints: "সিভিতে লেখার পয়েন্ট",
        linkedin: "LinkedIn প্রোফাইল — প্রথম প্রোফাইলের খসড়া", headline: "হেডলাইন", about: "About",
        education: "শিক্ষা", skills: "দক্ষতা", projects: "প্রজেক্ট", volunteering: "স্বেচ্ছাসেবা",
        photoReady: "প্রোফাইল ছবি তৈরি", connections: "সংযোগের পরিকল্পনা",
        cv: "প্রথম সিভি — অভিজ্ঞতা ছাড়া (খসড়া)", fullName: "পুরো নাম", email: "ইমেইল", phone: "ফোন",
        objective: "লক্ষ্য (এক লাইন)", languages: "ভাষা", download: "টেক্সট ডাউনলোড",
        verify: "সব তারিখ, ফি ও শর্ত আপনার দেওয়া — অফিসিয়াল সূত্র থেকে যাচাই করুন।",
        summary: "সারসংক্ষেপ", syllabusPct: "সিলেবাস", mockAvg: "মক টেস্টের গড়", due30: "৩০ দিনে ডেডলাইন",
        progress: "এক নজরে অগ্রগতি", selected: "নির্বাচিত", tests: "টি টেস্ট", topicsDone: "টপিক শেষ",
        noMocks: "এখনো কোনো মক টেস্ট নেই। লক্ষ্যের ভেতর থেকে প্রথম টেস্টটি যোগ করুন।" },
      en: { title: "Admission & Scholarships", sub: "DU / BUET / Medical / GST prep, scholarships, education loans, SOP, first CV and LinkedIn — every date, fee and rule is one you entered; verify with the official source.",
        add: "Add", del: "Delete", save: "Save", cancel: "Cancel", close: "Close", edit: "Edit",
        empty: "Nothing yet.", saved: "Saved", confirmDel: "Delete this?",
        targets: "Admission Targets (DU / BUET / Medical / GST / others)", targetsShort: "Admission Targets", institution: "Institution", track: "Track",
        unit: "Unit", examDate: "Exam date", deadline: "Deadline", applyDeadline: "Application deadline",
        fee: "Fee (৳, your value)", status: "Status", targetScore: "Target score (yours)", notes: "Notes",
        daysLeft: "days left", plan: "Study plan", showPlan: "Show plan", mocks: "Mock Tests",
        testName: "Test name", score: "Score", total: "Total", testDate: "Date", avg: "Average",
        syllabus: "Syllabus Checklist", subject: "Subject", topic: "Topic", done: "Done",
        examday: "Admit Card & Exam-Day Checklist", centre: "Centre", admitDl: "Admit card downloaded",
        admitDeadline: "Admit download deadline", depart: "Departure time", items: "Things to carry (list)",
        scholarships: "Scholarship Tracker (govt / foreign / NGO)", schName: "Scholarship name",
        kind: "Type", programme: "Programme (e.g. MEXT / Chevening — your value)", documents: "Documents (checklist)",
        amount: "Amount (your value)", upcoming: "All Upcoming Deadlines", alert: "Set alert",
        daysBefore: "Days before", loans: "Education Loan (your figures)", bank: "Bank", purpose: "Purpose",
        loanAmount: "Loan amount", rate: "Interest rate % (your value)", tenure: "Tenure (months)",
        draft: "View application draft", repay: "Repayment plan", income: "Monthly income (৳)",
        coaching: "Coaching & Online Course Comparison", coachName: "Coaching / course name", mode: "Mode",
        classes: "No. of classes", mockTests: "No. of mock tests",
        subjects: "Subject Choice — Interest vs Job Market", interest: "Interest (1-5)", hscMarks: "HSC marks",
        jobOutlook: "Job outlook (your words)", ranked: "Show my ranking",
        eligibility: "Admission Eligibility Check from GPA", sscGpa: "SSC GPA", hscGpa: "HSC GPA",
        minSsc: "Minimum SSC GPA (from circular)", minHsc: "Minimum HSC GPA (from circular)",
        eligible: "Eligible", notEligible: "Not eligible", gpaScore: "Medical GPA marks (out of 200)",
        quota: "Quota Admission Help", quotaType: "Quota type", certStatus: "Certificate status",
        authority: "Issuing authority (e.g. DC office)", abroad: "Study Abroad — Country Comparison",
        country: "Country", tuition: "Tuition fee (your value)", living: "Monthly living cost",
        visaNotes: "Visa conditions (your words)", partTime: "Part-time work rules",
        abroadApps: "Study Abroad Application Tracker", university: "University",
        sops: "SOP & Motivation Letter Drafts (preview only — never sent)",
        story: "My story", whyThis: "Why this university & country", goals: "Goals after study",
        wordLimit: "Word limit", genDraft: "Make draft", viewDraft: "View", wordCount: "words",
        internships: "Internships (admission / career prep)", company: "Company", role: "Role",
        field: "Field", paid: "Paid", stipend: "Stipend (৳)", interviewPrep: "Interview prep notes",
        jobs: "Part-Time Jobs", jobTitle: "Job title", employer: "Employer", hours: "Hours / week",
        pay: "Pay (৳)", location: "Location", clubs: "Campus Ambassador & Student Clubs",
        organisation: "Organisation", benefits: "Benefits", cvPoints: "CV points",
        linkedin: "LinkedIn Profile — First Profile Draft", headline: "Headline", about: "About",
        education: "Education", skills: "Skills", projects: "Projects", volunteering: "Volunteering",
        photoReady: "Profile photo ready", connections: "Connection plan",
        cv: "First CV — No Experience (draft)", fullName: "Full name", email: "Email", phone: "Phone",
        objective: "Objective (one line)", languages: "Languages", download: "Download text",
        verify: "Every date, fee and rule is yours — verify with the official source.",
        summary: "Summary", syllabusPct: "Syllabus", mockAvg: "Mock test avg", due30: "Deadlines in 30 days",
        progress: "Progress at a glance", selected: "selected", tests: "tests", topicsDone: "topics done",
        noMocks: "No mock tests yet. Add your first test from inside a target." }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    const K = window.__CARDKIT__ || null;
    const ckTile = (ic, tint, letter) => K ? K.tile(ic, tint, letter) : '<span class="gl-tile">' + esc(letter || '?') + '</span>';
    const ckChip = (t, kind) => K ? K.chip(t, kind) : '<span class="gl-chip">' + esc(t) + '</span>';
    const ckBar = (p, kind) => K ? K.bar(p, kind) : '<div class="gl-bar"><i style="width:' + Math.max(0, Math.min(100, Number(p) || 0)) + '%"></i></div>';
    const ckEmpty = (ic, text, cta, tint) => K ? K.empty(ic, text, cta, tint) : '<div class="gl-empty"><span>' + esc(text) + '</span>' + (cta || '') + '</div>';
    const ckHead = (ic, title, sub, count, tint) => K ? K.cardHead(ic, title, sub, count, tint) : '<h2 class="gl-h"><span>' + esc(title) + '</span>' + (count === undefined || count === null ? '' : '<span class="gl-count">' + esc(count) + '</span>') + '</h2>';
    const daysLeft = (d) => { if (!d) return null; const e = new Date(d); if (isNaN(e)) return null; const t = new Date(new Date().toISOString().slice(0, 10)); return Math.round((e - t) / 86400000); };
    const dlChip = (d) => { if (!d) return ''; const n = daysLeft(d); return ckChip(d, 'neutral') + (n === null ? '' : ckChip(n + ' ' + lt('daysLeft'), n <= 7 ? 'danger' : n <= 30 ? 'ok' : 'neutral')); };
    const adEmpty = (ic, tint, focusId) => ckEmpty(ic, lt('empty'), focusId ? '<button type="button" class="btn btn-primary" onclick="document.getElementById(\'' + focusId + '\').focus()">' + esc(lt('add')) + '</button>' : '', tint);
    const GLSTYLE = '<style>.gl-sec{margin:26px 0 4px}.gl-sec-head{display:flex;align-items:baseline;gap:10px;border-bottom:1px solid var(--border);padding-bottom:9px;margin-bottom:14px}.gl-sec-label{font-size:12px;font-weight:800;letter-spacing:.09em;text-transform:uppercase;color:var(--muted)}.gl-count{margin-left:auto;flex-shrink:0;background:var(--accent-soft);color:var(--accent-text);border-radius:999px;padding:2px 10px;font-size:12px;font-weight:800;font-variant-numeric:tabular-nums}.gl-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin-bottom:16px}.gl-grid>.card{margin-bottom:0}@media(min-width:701px){.gl-grid>.card:last-child:nth-child(odd){grid-column:span 2}}.gl-span2{grid-column:1/-1}@media(max-width:700px){.gl-grid{grid-template-columns:1fr}}h2.gl-h,h3.gl-h{display:flex;align-items:baseline;gap:10px;border-bottom:1px solid var(--border);padding-bottom:10px;margin-bottom:14px;font-size:17px}h2.gl-h>span:first-child,h3.gl-h>span:first-child{flex:1;min-width:0}h2.gl-h .gl-count,h3.gl-h .gl-count{margin-left:0}.gl-chip{display:inline-block;border-radius:999px;padding:2px 9px;font-size:12px;font-weight:800;background:var(--surface-muted);color:var(--text);white-space:nowrap;font-variant-numeric:tabular-nums}.gl-chip-hot{background:var(--danger-soft);color:var(--danger)}.gl-chip-acc{background:var(--accent-soft);color:var(--accent-text)}.gl-tile{width:38px;height:38px;border-radius:11px;background:var(--accent-soft);color:var(--accent-text);display:grid;place-items:center;font-weight:800;font-size:16px;flex-shrink:0}.gl-bar{height:8px;border-radius:99px;background:var(--surface-muted);overflow:hidden;margin-top:8px}.gl-bar>i{display:block;height:100%;background:var(--accent);border-radius:99px}.gl-empty{display:flex;align-items:center;gap:10px;justify-content:space-between;padding:10px 14px;border:1.5px dashed var(--border-strong);border-radius:12px;background:var(--surface-2);color:var(--muted);font-size:13.5px}.card .field-row{flex-wrap:wrap}.card .field-row>.field,.card .field-row>input,.card .field-row>select,.card .field-row>textarea,.card .field-row>button{flex:1 1 170px;min-width:0}.card .field-row>button:not(.btn-primary){flex:0 1 auto}details.gl-col{margin-bottom:16px}details.gl-col>summary{list-style:none;cursor:pointer}details.gl-col>summary::-webkit-details-marker{display:none}details.gl-col>summary .gl-sec-label::before{content:"\u25be  "}details.gl-col:not([open])>summary .gl-sec-label::before{content:"\u25b8  "}.st5{grid-template-columns:repeat(5,minmax(0,1fr))}@media(max-width:700px){.st5{grid-template-columns:repeat(2,minmax(0,1fr))}.st5>.stat-hero{grid-column:span 2}}</style>';
    const ch = (t, c) => '<h2 class="gl-h"><span>' + esc(t) + '</span>' + (c === undefined || c === null ? '' : '<span class="gl-count">' + esc(c) + '</span>') + '</h2>';
    const band = (label, n) => '<div class="crd-band"><h2>' + esc(label) + '</h2><span class="badge">' + esc(n) + '</span></div>';
    const inp = (id, ph, type) => '<input id="' + id + '" type="' + (type || 'text') + '" placeholder="' + esc(ph) + '">';
    /* Progress ring (r=36, C=226.2) — pct always a REAL value from the summary. */
    function ringHtml(pct, label) {
      const p = Math.max(0, Math.min(100, Math.round(Number(pct) || 0)));
      const off = (226.2 * (1 - p / 100)).toFixed(1);
      return '<div class="ring-wrap"><div class="ring"><svg viewBox="0 0 84 84" aria-hidden="true"><circle class="ring-bg" cx="42" cy="42" r="36"></circle><circle class="ring-fg" cx="42" cy="42" r="36" stroke-dasharray="226.2" stroke-dashoffset="' + off + '" data-sweep></circle></svg><span class="ring-val">' + p + '%</span></div><span class="ring-label">' + esc(label) + '</span></div>';
    }
    const row = (inner, btns, ic, tint) => '<div class="crd-row">' + (ic ? ckTile(ic, tint || 'slate') : '') + '<div class="crd-row-main">' + inner + '</div><div class="crd-row-side">' + btns + '</div></div>';
    const TRACKS = [["du_a", "DU A"], ["du_b", "DU B"], ["du_c", "DU C"], ["buet", "BUET"], ["medical", "Medical"], ["dental", "Dental"], ["gst", "GST"], ["ju", "JU"], ["ru", "RU"], ["cu", "CU"], ["private", "Private"], ["nu", "National Univ."], ["seven_college", "Seven College"], ["diploma", "Diploma"], ["nursing", "Nursing"], ["other", "Other"]];
    const TSTAT = ["planning", "applied", "admit_card", "exam_done", "selected", "rejected"];

    async function load() {
      const [s, up, tg, sc, ln, cv, it, jb, cl, ab, aa, so, lo, co, sb, el, qu] = await Promise.all([
        api('/api/v2/admission/summary'), api('/api/v2/admission/upcoming'),
        api('/api/v2/admission/targets'), api('/api/v2/admission/scholarships'),
        api('/api/v2/admission/loans'), api('/api/v2/admission/cv'),
        api('/api/v2/admission/internships'), api('/api/v2/admission/jobs'),
        api('/api/v2/admission/clubs'), api('/api/v2/admission/abroad'),
        api('/api/v2/admission/abroad-apps'), api('/api/v2/admission/sops'),
        api('/api/v2/admission/linkedin'), api('/api/v2/admission/coaching'),
        api('/api/v2/admission/subjects'), api('/api/v2/admission/eligibility'),
        api('/api/v2/admission/quota')
      ]);
      view.innerHTML = GLSTYLE +
        '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>'
        + '<div class="stat-grid">'
        + '<div class="stat stat-hero"><b>' + esc(s.targets_count) + '</b><span>' + esc(lt('targetsShort')) + '</span><div style="margin-top:8px;font-size:13px;font-weight:700;color:rgba(255,255,255,.92)">' + esc((s.targets || []).filter((t) => t.status === 'selected').length) + ' / ' + esc(s.targets_count) + ' ' + esc(lt('selected')) + '</div></div>'
        + '<div class="stat"><b>' + esc(s.syllabus_pct) + '%</b><span>' + esc(lt('syllabusPct')) + '</span></div>'
        + '<div class="stat"><b>' + esc(s.mock_avg_pct === null ? '—' : s.mock_avg_pct + '%') + '</b><span>' + esc(lt('mockAvg')) + '</span></div>'
        + '<div class="stat"><b>' + esc(s.scholarships_due_30d.length + s.abroad_apps_due_30d.length) + '</b><span>' + esc(lt('due30')) + '</span></div>'
        + '</div>'

        + '<div class="card crd">' + ckHead('trend', lt('progress'), null, null, 'slate') + '<div style="display:flex;gap:28px;flex-wrap:wrap;align-items:center">'
        + ringHtml(s.syllabus_pct, lt('syllabusPct') + ' · ' + s.syllabus_done + ' / ' + s.syllabus_total + ' ' + lt('topicsDone'))
        + (s.mock_avg_pct === null
          ? '<div style="flex:1;min-width:220px">' + ckEmpty('chart', lt('noMocks'), '', 'sky') + '</div>'
          : ringHtml(s.mock_avg_pct, lt('mockAvg') + ' · ' + s.mock_count + ' ' + lt('tests')))
        + '</div></div>'

        + band(lt('upcoming'), up.items.length) + '<div class="gl-grid">'
        + '<div class="card crd crd-enter gl-span2">' + ckHead('bell', lt('upcoming'), lt('verify'), up.items.length, 'amber')
        + (up.items.length ? up.items.map((x) => '<div class="crd-row">' + ckTile('bell', Number(x.days_left) <= 7 ? 'rose' : 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.name) + '</div><div class="crd-row-s">' + esc(x.kind) + '</div><div class="crd-chips">' + ckChip(x.due_date, 'neutral') + ckChip(x.days_left + ' ' + lt('daysLeft'), Number(x.days_left) <= 7 ? 'danger' : Number(x.days_left) <= 30 ? 'ok' : 'neutral') + '</div></div><div class="crd-row-side">'
            + '<button class="btn btn-sm btn-outline" data-alert="' + esc(x.kind) + ':' + x.ref_id + '">' + esc(lt('alert')) + '</button></div></div>').join('') : adEmpty('bell', 'amber', null))
        + '<div id="alert-out"></div></div>'

        + '<div class="card crd crd-enter gl-span2">' + ckHead('grad', lt('targets'), null, tg.items.length, 'sky')
        + '<div class="field-row"><div class="field">' + inp('tg-inst', lt('institution')) + '</div><div class="field"><select id="tg-track">' + TRACKS.map((t) => '<option value="' + t[0] + '">' + t[1] + '</option>').join('') + '</select></div><div class="field">' + inp('tg-unit', lt('unit')) + '</div><div class="field">' + inp('tg-exam', lt('examDate'), 'date') + '</div><div class="field">' + inp('tg-apply', lt('applyDeadline'), 'date') + '</div><div class="field">' + inp('tg-fee', lt('fee'), 'number') + '</div><button class="btn btn-primary" id="tg-add">' + esc(lt('add')) + '</button></div>'
        + (tg.items.length ? tg.items.map((x) => '<div class="crd-row">' + ckTile('grad', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.institution) + '</div><div class="crd-row-s">' + esc(x.unit || '') + '</div><div class="crd-chips">' + ckChip(x.track, 'neutral') + ckChip(x.status, x.status === 'selected' ? 'ok' : 'neutral') + (x.exam_date ? dlChip(x.exam_date) : '') + (x.fee !== null && x.fee !== undefined ? ckChip(fmtMoney(x.fee), 'neutral') : '') + '</div></div><div class="crd-row-side">'
            + '<button class="btn btn-sm btn-outline" data-tg-plan="' + x.id + '">' + esc(lt('plan')) + '</button><button class="btn btn-sm btn-outline" data-tg-detail="' + x.id + '">' + esc(lt('syllabus')) + ' / ' + esc(lt('mocks')) + '</button><button class="btn btn-sm btn-danger" data-tg-del="' + x.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : adEmpty('grad', 'sky', 'tg-inst'))
        + '<div id="tg-plan-out"></div><div id="tg-detail-out"></div></div>'

        + '</div>' + band(lt('scholarships'), sc.items.length + ln.items.length + co.items.length) + '<div class="gl-grid">'
        + '<div class="card crd crd-enter">' + ckHead('award', lt('scholarships'), null, sc.items.length, 'gold')
        + '<div class="field-row"><div class="field">' + inp('sc-name', lt('schName')) + '</div><div class="field"><select id="sc-kind"><option value="govt">Govt</option><option value="foreign">Foreign</option><option value="private_ngo">Private / NGO</option></select></div><div class="field">' + inp('sc-prog', lt('programme')) + '</div><div class="field">' + inp('sc-dead', lt('deadline'), 'date') + '</div><div class="field">' + inp('sc-docs', lt('documents')) + '</div><button class="btn btn-primary" id="sc-add">' + esc(lt('add')) + '</button></div>'
        + (sc.items.length ? sc.items.map((x) => row('<strong>' + esc(x.name) + '</strong> <small>· ' + esc(x.programme || '') + ' · ' + esc(x.status) + (x.documents ? ' · ' + esc(x.documents) : '') + '</small><br>' + ckChip(x.kind, 'neutral') + (x.deadline ? ckChip(x.deadline, 'neutral') : ''),
            '<button class="btn btn-sm btn-danger" data-sc-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'award', 'gold')).join('') : adEmpty('award', 'gold', 'sc-name')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('money', lt('loans'), null, ln.items.length, 'green')
        + '<div class="field-row"><div class="field">' + inp('ln-bank', lt('bank')) + '</div><div class="field">' + inp('ln-purp', lt('purpose')) + '</div><div class="field">' + inp('ln-amt', lt('loanAmount'), 'number') + '</div><div class="field">' + inp('ln-rate', lt('rate'), 'number') + '</div><div class="field">' + inp('ln-ten', lt('tenure'), 'number') + '</div><button class="btn btn-primary" id="ln-add">' + esc(lt('add')) + '</button></div>'
        + (ln.items.length ? ln.items.map((x) => row('<strong>' + esc(x.bank) + '</strong> <small>· ' + esc(fmtMoney(x.amount)) + ' · ' + esc(x.interest_rate) + '% · ' + esc(x.tenure_months) + ' ' + esc(lt('tenure')) + '</small> ' + ckChip(x.status, 'neutral'),
            '<button class="btn btn-sm btn-outline" data-ln-draft="' + x.id + '">' + esc(lt('draft')) + '</button> <button class="btn btn-sm btn-outline" data-ln-repay="' + x.id + '">' + esc(lt('repay')) + '</button> <button class="btn btn-sm btn-danger" data-ln-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'money', 'green')).join('') : adEmpty('money', 'green', 'ln-bank'))
        + '<div id="ln-out"></div></div>'

        + '</div>' + band(lt('eligibility'), el.items.length + sb.items.length + qu.items.length) + '<div class="gl-grid">'
        + '<div class="card crd crd-enter">' + ckHead('chart', lt('gpaScore'), 'SSC GPA × 15 + HSC GPA × 25 = 200 — ' + lt('verify'), null, 'teal')
        + '<div class="field-row"><div class="field">' + inp('gp-ssc', lt('sscGpa'), 'number') + '</div><div class="field">' + inp('gp-hsc', lt('hscGpa'), 'number') + '</div><button class="btn btn-outline" id="gp-calc">' + esc(lt('gpaScore')) + '</button></div><div id="gp-out"></div></div>'

        + '<div class="card crd crd-enter">' + ckHead('checkCircle', lt('eligibility'), null, el.items.length, 'teal')
        + '<div class="field-row"><div class="field">' + inp('el-inst', lt('institution')) + '</div><div class="field">' + inp('el-ssc', lt('sscGpa'), 'number') + '</div><div class="field">' + inp('el-hsc', lt('hscGpa'), 'number') + '</div><div class="field">' + inp('el-mins', lt('minSsc'), 'number') + '</div><div class="field">' + inp('el-minh', lt('minHsc'), 'number') + '</div><button class="btn btn-primary" id="el-add">' + esc(lt('add')) + '</button></div>'
        + (el.items.length ? el.items.map((x) => row('<strong>' + esc(x.institution) + '</strong> <small>· SSC ' + esc(x.ssc_gpa) + ' / HSC ' + esc(x.hsc_gpa) + ' · min ' + esc(x.min_ssc) + '/' + esc(x.min_hsc) + ' · <b>' + esc(x.eligible ? lt('eligible') : lt('notEligible')) + '</b></small>',
            '<button class="btn btn-sm btn-danger" data-el-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'checkCircle', 'teal')).join('') : adEmpty('checkCircle', 'teal', 'el-inst')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('star', lt('subjects'), null, sb.items.length, 'amber')
        + '<div class="field-row"><div class="field">' + inp('sb-subj', lt('subject')) + '</div><div class="field">' + inp('sb-int', lt('interest'), 'number') + '</div><div class="field">' + inp('sb-marks', lt('hscMarks'), 'number') + '</div><div class="field">' + inp('sb-job', lt('jobOutlook')) + '</div><button class="btn btn-primary" id="sb-add">' + esc(lt('add')) + '</button> <button class="btn btn-outline" id="sb-rank">' + esc(lt('ranked')) + '</button></div>'
        + '<div id="sb-rank-out"></div>'
        + (sb.items.length ? sb.items.map((x) => row('<strong>' + esc(x.subject) + '</strong> <small>· ' + esc(lt('interest')) + ' ' + esc(x.interest) + (x.hsc_marks !== null ? ' · HSC ' + esc(x.hsc_marks) : '') + (x.job_outlook ? ' · ' + esc(x.job_outlook) : '') + '</small>',
            '<button class="btn btn-sm btn-danger" data-sb-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'star', 'amber')).join('') : adEmpty('star', 'amber', 'sb-subj')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('shield', lt('quota'), null, qu.items.length, 'rose')
        + '<div class="field-row"><div class="field"><select id="qu-type"><option value="freedom_fighter">Freedom fighter</option><option value="tribal">Tribal</option><option value="disabled">Disabled</option><option value="dependent">Dependent</option><option value="other">Other</option></select></div><div class="field">' + inp('qu-auth', lt('authority')) + '</div><div class="field">' + inp('qu-dead', lt('deadline'), 'date') + '</div><button class="btn btn-primary" id="qu-add">' + esc(lt('add')) + '</button></div>'
        + (qu.items.length ? qu.items.map((x) => row('<strong>' + esc(x.quota_type) + '</strong> <small>· ' + esc(x.certificate_status) + (x.authority ? ' · ' + esc(x.authority) : '') + (x.deadline ? ' · ' + esc(x.deadline) : '') + '</small>',
            '<button class="btn btn-sm btn-danger" data-qu-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'shield', 'rose')).join('') : adEmpty('shield', 'rose', 'qu-type')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('users', lt('coaching'), null, co.items.length, 'sky')
        + '<div class="field-row"><div class="field">' + inp('co-name', lt('coachName')) + '</div><div class="field"><select id="co-mode"><option value="offline">Offline</option><option value="online">Online</option><option value="hybrid">Hybrid</option></select></div><div class="field">' + inp('co-fee', lt('fee'), 'number') + '</div><div class="field">' + inp('co-cls', lt('classes'), 'number') + '</div><div class="field">' + inp('co-mock', lt('mockTests'), 'number') + '</div><button class="btn btn-primary" id="co-add">' + esc(lt('add')) + '</button></div>'
        + (co.items.length ? co.items.map((x) => row('<strong>' + esc(x.name) + '</strong> <small>· ' + esc(x.mode) + ' · ' + esc(fmtMoney(x.fee)) + ' · ' + esc(x.classes_count) + ' ' + esc(lt('classes')) + ' · ' + esc(x.mock_tests) + ' ' + esc(lt('mockTests')) + '</small>',
            '<button class="btn btn-sm btn-danger" data-co-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'users', 'sky')).join('') : adEmpty('users', 'sky', 'co-name')) + '</div>'

        + '</div>' + band(lt('abroad'), ab.items.length + aa.items.length + so.items.length) + '<div class="gl-grid">'
        + '<div class="card crd crd-enter">' + ckHead('globe', lt('abroad'), null, ab.items.length, 'olive')
        + '<div class="field-row"><div class="field">' + inp('ab-country', lt('country')) + '</div><div class="field">' + inp('ab-tuit', lt('tuition'), 'number') + '</div><div class="field">' + inp('ab-live', lt('living'), 'number') + '</div><div class="field">' + inp('ab-visa', lt('visaNotes')) + '</div><div class="field">' + inp('ab-pt', lt('partTime')) + '</div><button class="btn btn-primary" id="ab-add">' + esc(lt('add')) + '</button></div>'
        + (ab.items.length ? ab.items.map((x) => row('<strong>' + esc(x.country) + '</strong> <small>· ' + esc(lt('tuition')) + ' ' + esc(fmtMoney(x.tuition_fee)) + ' · ' + esc(lt('living')) + ' ' + esc(fmtMoney(x.living_cost)) + (x.visa_notes ? ' · ' + esc(x.visa_notes) : '') + '</small>',
            '<button class="btn btn-sm btn-danger" data-ab-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'globe', 'olive')).join('') : adEmpty('globe', 'olive', 'ab-country')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('send', lt('abroadApps'), null, aa.items.length, 'teal')
        + '<div class="field-row"><div class="field">' + inp('aa-uni', lt('university')) + '</div><div class="field">' + inp('aa-country', lt('country')) + '</div><div class="field">' + inp('aa-dead', lt('deadline'), 'date') + '</div><div class="field">' + inp('aa-fee', lt('fee'), 'number') + '</div><div class="field">' + inp('aa-docs', lt('documents')) + '</div><button class="btn btn-primary" id="aa-add">' + esc(lt('add')) + '</button></div>'
        + (aa.items.length ? aa.items.map((x) => row('<strong>' + esc(x.university) + '</strong> <small>· ' + esc(x.country || '') + ' · ' + esc(x.status) + (x.deadline ? ' · ' + esc(x.deadline) : '') + (x.documents ? ' · ' + esc(x.documents) : '') + '</small>',
            '<button class="btn btn-sm btn-danger" data-aa-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'send', 'teal')).join('') : adEmpty('send', 'teal', 'aa-uni')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('edit', lt('sops'), null, so.items.length, 'slate')
        + '<div class="field-row"><div class="field">' + inp('so-uni', lt('university')) + '</div><div class="field">' + inp('so-prog', lt('programme')) + '</div><div class="field">' + inp('so-country', lt('country')) + '</div><div class="field">' + inp('so-story', lt('story')) + '</div><div class="field">' + inp('so-why', lt('whyThis')) + '</div><div class="field">' + inp('so-goals', lt('goals')) + '</div><button class="btn btn-primary" id="so-add">' + esc(lt('genDraft')) + '</button></div>'
        + (so.items.length ? so.items.map((x) => row('<strong>' + esc(x.university) + '</strong> <small>· ' + esc(x.programme || '') + ' · ' + esc(x.country || '') + '</small>',
            '<button class="btn btn-sm btn-outline" data-so-view="' + x.id + '">' + esc(lt('viewDraft')) + '</button> <button class="btn btn-sm btn-danger" data-so-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'edit', 'slate')).join('') : adEmpty('edit', 'slate', 'so-uni')) + '</div>'

        + '</div>' + band(lt('internships'), it.items.length + jb.items.length + cl.items.length + cv.items.length) + '<div class="gl-grid">'
        + '<div class="card crd crd-enter">' + ckHead('briefcase', lt('internships'), null, it.items.length, 'slate')
        + '<div class="field-row"><div class="field">' + inp('it-co', lt('company')) + '</div><div class="field">' + inp('it-role', lt('role')) + '</div><div class="field">' + inp('it-field', lt('field')) + '</div><div class="field">' + inp('it-dead', lt('deadline'), 'date') + '</div><div class="field">' + inp('it-prep', lt('interviewPrep')) + '</div><button class="btn btn-primary" id="it-add">' + esc(lt('add')) + '</button></div>'
        + (it.items.length ? it.items.map((x) => row('<strong>' + esc(x.company) + ' — ' + esc(x.role || '') + '</strong> <small>· ' + esc(x.field || '') + ' · ' + esc(x.status) + (x.deadline ? ' · ' + esc(x.deadline) : '') + (x.interview_prep ? ' · ' + esc(x.interview_prep) : '') + '</small>',
            '<button class="btn btn-sm btn-danger" data-it-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'briefcase', 'slate')).join('') : adEmpty('briefcase', 'slate', 'it-co')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('bag', lt('jobs'), null, jb.items.length, 'green')
        + '<div class="field-row"><div class="field">' + inp('jb-title', lt('jobTitle')) + '</div><div class="field">' + inp('jb-emp', lt('employer')) + '</div><div class="field">' + inp('jb-hours', lt('hours'), 'number') + '</div><div class="field">' + inp('jb-pay', lt('pay'), 'number') + '</div><div class="field">' + inp('jb-loc', lt('location')) + '</div><button class="btn btn-primary" id="jb-add">' + esc(lt('add')) + '</button></div>'
        + (jb.items.length ? jb.items.map((x) => row('<strong>' + esc(x.title) + '</strong> <small>· ' + esc(x.employer || '') + ' · ' + esc(x.hours_per_week) + 'h/wk · ' + esc(fmtMoney(x.pay)) + ' · ' + esc(x.status) + '</small>',
            '<button class="btn btn-sm btn-danger" data-jb-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'bag', 'green')).join('') : adEmpty('bag', 'green', 'jb-title')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('users', lt('clubs'), null, cl.items.length, 'gold')
        + '<div class="field-row"><div class="field">' + inp('cl-org', lt('organisation')) + '</div><div class="field">' + inp('cl-role', lt('role')) + '</div><div class="field"><select id="cl-kind"><option value="club">Club</option><option value="ambassador">Ambassador</option></select></div><div class="field">' + inp('cl-ben', lt('benefits')) + '</div><div class="field">' + inp('cl-cv', lt('cvPoints')) + '</div><button class="btn btn-primary" id="cl-add">' + esc(lt('add')) + '</button></div>'
        + (cl.items.length ? cl.items.map((x) => row('<strong>' + esc(x.organisation) + ' — ' + esc(x.role || '') + '</strong> <small>· ' + esc(x.kind) + ' · ' + esc(x.status) + (x.benefits ? ' · ' + esc(x.benefits) : '') + (x.cv_points ? ' · ' + esc(x.cv_points) : '') + '</small>',
            '<button class="btn btn-sm btn-danger" data-cl-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'users', 'gold')).join('') : adEmpty('users', 'gold', 'cl-org')) + '</div>'

        + '<div class="card crd crd-enter">' + ckHead('user', lt('linkedin'), lt('linkedin') + ' — DRAFT only.', null, 'sky')
        + '<div id="li-check"></div>'
        + '<div class="field-row"><div class="field">' + inp('li-head', lt('headline')) + '</div><div class="field">' + inp('li-about', lt('about')) + '</div></div>'
        + '<div class="field-row"><div class="field">' + inp('li-edu', lt('education')) + '</div><div class="field">' + inp('li-skills', lt('skills')) + '</div></div>'
        + '<div class="field-row"><div class="field">' + inp('li-proj', lt('projects')) + '</div><div class="field">' + inp('li-vol', lt('volunteering')) + '</div></div>'
        + '<p><label class="switch"><input type="checkbox" id="li-photo"><span class="switch-track" aria-hidden="true"></span><span class="switch-label">' + esc(lt('photoReady')) + '</span></label></p>'
        + '<button class="btn btn-primary" id="li-save">' + esc(lt('save')) + '</button> <span id="li-out" class="muted"></span></div>'

        + '<div class="card crd crd-enter">' + ckHead('doc', lt('cv'), null, cv.items.length, 'stone')
        + '<div class="field-row"><div class="field">' + inp('cv-name', lt('fullName')) + '</div><div class="field">' + inp('cv-email', lt('email')) + '</div><div class="field">' + inp('cv-phone', lt('phone')) + '</div></div>'
        + '<div class="field-row"><div class="field">' + inp('cv-obj', lt('objective')) + '</div><div class="field">' + inp('cv-edu', lt('education')) + '</div></div>'
        + '<div class="field-row"><div class="field">' + inp('cv-proj', lt('projects')) + '</div><div class="field">' + inp('cv-clubs', lt('clubs')) + '</div></div>'
        + '<div class="field-row"><div class="field">' + inp('cv-skills', lt('skills')) + '</div><div class="field">' + inp('cv-lang', lt('languages')) + '</div><button class="btn btn-primary" id="cv-add">' + esc(lt('genDraft')) + '</button></div>'
        + (cv.items.length ? cv.items.map((x) => row('<strong>' + esc(x.full_name) + '</strong> <small>· ' + esc(x.email || '') + '</small>',
            '<button class="btn btn-sm btn-outline" data-cv-view="' + x.id + '">' + esc(lt('viewDraft')) + '</button> <button class="btn btn-sm btn-outline" data-cv-dl="' + x.id + '">' + esc(lt('download')) + '</button> <button class="btn btn-sm btn-danger" data-cv-del="' + x.id + '">' + esc(lt('del')) + '</button>', 'doc', 'stone')).join('') : adEmpty('doc', 'stone', 'cv-name')) + '</div></div>';

      const val = (id) => { const el = document.getElementById(id); return el ? el.value.trim() : ''; };
      const num = (id) => { const v = val(id); return v === '' ? undefined : Number(v); };
      const post = async (path, body) => { try { await ensureCsrf(); } catch (e) {} return api(path, { method: 'POST', body: JSON.stringify(body) }); };
      const put = async (path, body) => { try { await ensureCsrf(); } catch (e) {} return api(path, { method: 'PUT', body: JSON.stringify(body) }); };
      const del = async (path) => { try { await ensureCsrf(); } catch (e) {} return api(path, { method: 'DELETE', body: '{}' }); };
      const reload = () => load();

      document.getElementById('tg-add').onclick = async () => {
        const d = await post('/api/v2/admission/targets', { institution: val('tg-inst'), track: val('tg-track') || 'other', unit: val('tg-unit'), exam_date: val('tg-exam') || undefined, apply_deadline: val('tg-apply') || undefined, fee: num('tg-fee') });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('sc-add').onclick = async () => {
        const d = await post('/api/v2/admission/scholarships', { name: val('sc-name'), kind: val('sc-kind'), programme: val('sc-prog'), deadline: val('sc-dead') || undefined, documents: val('sc-docs') });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('ln-add').onclick = async () => {
        const d = await post('/api/v2/admission/loans', { bank: val('ln-bank'), purpose: val('ln-purp'), amount: num('ln-amt'), interest_rate: num('ln-rate'), tenure_months: num('ln-ten') });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('el-add').onclick = async () => {
        const d = await post('/api/v2/admission/eligibility', { institution: val('el-inst'), ssc_gpa: num('el-ssc'), hsc_gpa: num('el-hsc'), min_ssc: num('el-mins'), min_hsc: num('el-minh') });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('sb-add').onclick = async () => {
        const d = await post('/api/v2/admission/subjects', { subject: val('sb-subj'), interest: num('sb-int'), hsc_marks: num('sb-marks'), job_outlook: val('sb-job') });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('qu-add').onclick = async () => {
        const d = await post('/api/v2/admission/quota', { quota_type: val('qu-type'), authority: val('qu-auth'), deadline: val('qu-dead') || undefined });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('co-add').onclick = async () => {
        const d = await post('/api/v2/admission/coaching', { name: val('co-name'), mode: val('co-mode'), fee: num('co-fee'), classes_count: num('co-cls'), mock_tests: num('co-mock') });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('ab-add').onclick = async () => {
        const d = await post('/api/v2/admission/abroad', { country: val('ab-country'), tuition_fee: num('ab-tuit'), living_cost: num('ab-live'), visa_notes: val('ab-visa'), part_time_notes: val('ab-pt') });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('aa-add').onclick = async () => {
        const d = await post('/api/v2/admission/abroad-apps', { university: val('aa-uni'), country: val('aa-country'), deadline: val('aa-dead') || undefined, fee: num('aa-fee'), documents: val('aa-docs') });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('so-add').onclick = async () => {
        const d = await post('/api/v2/admission/sops', { university: val('so-uni'), programme: val('so-prog'), country: val('so-country'), story: val('so-story'), why_this: val('so-why'), goals: val('so-goals') });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('it-add').onclick = async () => {
        const d = await post('/api/v2/admission/internships', { company: val('it-co'), role: val('it-role'), field: val('it-field'), deadline: val('it-dead') || undefined, interview_prep: val('it-prep') });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('jb-add').onclick = async () => {
        const d = await post('/api/v2/admission/jobs', { title: val('jb-title'), employer: val('jb-emp'), hours_per_week: num('jb-hours'), pay: num('jb-pay'), location: val('jb-loc') });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('cl-add').onclick = async () => {
        const d = await post('/api/v2/admission/clubs', { organisation: val('cl-org'), role: val('cl-role'), kind: val('cl-kind'), benefits: val('cl-ben'), cv_points: val('cl-cv') });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('cv-add').onclick = async () => {
        const d = await post('/api/v2/admission/cv', { full_name: val('cv-name'), email: val('cv-email'), phone: val('cv-phone'), objective: val('cv-obj'), education: val('cv-edu'), projects: val('cv-proj'), clubs: val('cv-clubs'), skills: val('cv-skills'), languages: val('cv-lang') });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      document.getElementById('gp-calc').onclick = async () => {
        const d = await api('/api/v2/admission/gpa-score?ssc_gpa=' + encodeURIComponent(val('gp-ssc')) + '&hsc_gpa=' + encodeURIComponent(val('gp-hsc')));
        document.getElementById('gp-out').innerHTML = d.ok ? '<p><b>' + esc(d.gpa_marks) + ' / 200</b> <span class="muted">' + esc(d.note) + '</span></p>' : '<p class="error-box">' + esc(d.error || 'error') + '</p>';
      };
      document.getElementById('sb-rank').onclick = async () => {
        const d = await api('/api/v2/admission/subjects/ranked');
        document.getElementById('sb-rank-out').innerHTML = d.ok ? '<p>' + d.items.map((x, i) => (i + 1) + '. <b>' + esc(x.subject) + '</b> (' + esc(x.rank_score) + ')').join('<br>') + '</p><p class="muted">' + esc(d.note) + '</p>' : '';
      };
      document.getElementById('li-save').onclick = async () => {
        const d = await post('/api/v2/admission/linkedin', { headline: val('li-head'), about: val('li-about'), education: val('li-edu'), skills: val('li-skills'), projects: val('li-proj'), volunteering: val('li-vol'), photo_ready: document.getElementById('li-photo').checked ? 1 : 0 });
        if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error');
      };
      // prefill LinkedIn draft
      try {
        const li = await api('/api/v2/admission/linkedin');
        if (li.item) {
          const set = (id, v) => { const el = document.getElementById(id); if (el) el.value = v || ''; };
          set('li-head', li.item.headline); set('li-about', li.item.about); set('li-edu', li.item.education);
          set('li-skills', li.item.skills); set('li-proj', li.item.projects); set('li-vol', li.item.volunteering);
          document.getElementById('li-photo').checked = !!li.item.photo_ready;
          document.getElementById('li-check').innerHTML = '<p class="muted">' + esc(li.done_count) + ' / ' + esc(li.total_count) + ' — ' + li.checklist.map((c) => (c.done ? '✓ ' : '○ ') + esc(LANG === 'bn' ? c.label_bn : c.label_en)).join(' · ') + '</p>';
        }
      } catch (e) {}

      view.querySelectorAll('[data-tg-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/targets/' + b.dataset.tgDel); reload(); } });
      view.querySelectorAll('[data-sc-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/scholarships/' + b.dataset.scDel); reload(); } });
      view.querySelectorAll('[data-ln-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/loans/' + b.dataset.lnDel); reload(); } });
      view.querySelectorAll('[data-el-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/eligibility/' + b.dataset.elDel); reload(); } });
      view.querySelectorAll('[data-sb-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/subjects/' + b.dataset.sbDel); reload(); } });
      view.querySelectorAll('[data-qu-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/quota/' + b.dataset.quDel); reload(); } });
      view.querySelectorAll('[data-co-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/coaching/' + b.dataset.coDel); reload(); } });
      view.querySelectorAll('[data-ab-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/abroad/' + b.dataset.abDel); reload(); } });
      view.querySelectorAll('[data-aa-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/abroad-apps/' + b.dataset.aaDel); reload(); } });
      view.querySelectorAll('[data-so-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/sops/' + b.dataset.soDel); reload(); } });
      view.querySelectorAll('[data-it-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/internships/' + b.dataset.itDel); reload(); } });
      view.querySelectorAll('[data-jb-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/jobs/' + b.dataset.jbDel); reload(); } });
      view.querySelectorAll('[data-cl-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/clubs/' + b.dataset.clDel); reload(); } });
      view.querySelectorAll('[data-cv-del]').forEach((b) => b.onclick = async () => { if (confirm(lt('confirmDel'))) { await del('/api/v2/admission/cv/' + b.dataset.cvDel); reload(); } });
      view.querySelectorAll('[data-tg-plan]').forEach((b) => b.onclick = async () => {
        const d = await api('/api/v2/admission/targets/' + b.dataset.tgPlan + '/plan');
        document.getElementById('tg-plan-out').innerHTML = d.ok ? '<div class="card crd">' + ckHead('target', lt('plan') + ' — ' + d.target.institution, null, null, 'sky') + '<p>' + d.plan.map((p) => esc(p.date) + ': ' + esc(p.topics.join('; '))).join('<br>') + '</p><p class="muted">' + esc(d.note) + '</p></div>' : '';
      });
      view.querySelectorAll('[data-tg-detail]').forEach((b) => b.onclick = async () => {
        const id = b.dataset.tgDetail;
        const [sy, mk, ed] = await Promise.all([api('/api/v2/admission/targets/' + id + '/syllabus'), api('/api/v2/admission/targets/' + id + '/mocks'), api('/api/v2/admission/targets/' + id + '/examday')]);
        const out = document.getElementById('tg-detail-out');
        out.innerHTML = '<div class="card crd">' + ckHead('grad', lt('syllabus') + ' / ' + lt('mocks') + ' / ' + lt('examday'), null, null, 'sky')
          + '<div class="field-row"><div class="field">' + inp('dt-subj', lt('subject')) + '</div><div class="field">' + inp('dt-topic', lt('topic')) + '</div><button class="btn btn-sm btn-outline" id="dt-sy-add">' + esc(lt('add')) + '</button></div>'
          + (sy.items.map((x) => '<div class="crd-row">' + ckTile('checkCircle', x.status === 'done' ? 'green' : 'teal') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.subject) + ' — ' + esc(x.topic) + '</div><div class="crd-chips">' + ckChip(x.status, x.status === 'done' ? 'ok' : 'neutral') + '</div></div><div class="crd-row-side"><button class="btn btn-sm btn-danger" data-dt-sydel="' + x.id + '">×</button></div></div>').join('') || adEmpty('book', 'green', 'dt-subj'))
          + '<div class="field-row"><div class="field">' + inp('dt-mname', lt('testName')) + '</div><div class="field">' + inp('dt-mscore', lt('score'), 'number') + '</div><div class="field">' + inp('dt-mtotal', lt('total'), 'number') + '</div><div class="field">' + inp('dt-mdate', lt('testDate'), 'date') + '</div><button class="btn btn-sm btn-outline" id="dt-mk-add">' + esc(lt('add')) + '</button></div>'
          + (mk.items.map((x) => { const mp = (Number(x.total) > 0) ? Math.round((Number(x.score) / Number(x.total)) * 100) : 0; return '<div class="crd-row">' + ckTile('chart', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.test_name) + ' · ' + esc(x.score) + ' / ' + esc(x.total) + ' · ' + mp + '%</div>' + (x.test_date ? '<div class="crd-row-s">' + esc(x.test_date) + '</div>' : '') + ckBar(mp, mp >= 60 ? 'ok' : mp >= 40 ? 'warn' : 'danger') + '</div></div>'; }).join('') || adEmpty('chart', 'sky', 'dt-mname'))
          + '<div class="field-row"><div class="field">' + inp('dt-centre', lt('centre')) + '</div><div class="field">' + inp('dt-dead', lt('admitDeadline'), 'date') + '</div><div class="field">' + inp('dt-items', lt('items')) + '</div><button class="btn btn-sm btn-outline" id="dt-ed-add">' + esc(lt('add')) + '</button></div>'
          + (ed.items.map((x) => '<div class="crd-row">' + ckTile('calendar', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.centre || '-') + '</div><div class="crd-row-s">' + esc(lt('admitDl')) + ': ' + (x.admit_downloaded ? '✓' : '○') + (x.items ? ' · ' + esc(x.items) : '') + '</div></div></div>').join('') || adEmpty('calendar', 'amber', 'dt-centre'))
          + '</div>';
        document.getElementById('dt-sy-add').onclick = async () => { const d = await post('/api/v2/admission/targets/' + id + '/syllabus', { subject: val('dt-subj'), topic: val('dt-topic') }); if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error'); };
        document.getElementById('dt-mk-add').onclick = async () => { const d = await post('/api/v2/admission/targets/' + id + '/mocks', { test_name: val('dt-mname'), score: num('dt-mscore'), total: num('dt-mtotal'), test_date: val('dt-mdate') || undefined }); if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error'); };
        document.getElementById('dt-ed-add').onclick = async () => { const d = await post('/api/v2/admission/targets/' + id + '/examday', { centre: val('dt-centre'), admit_deadline: val('dt-dead') || undefined, items: val('dt-items') }); if (d.ok) { toast(lt('saved')); reload(); } else toast(d.error || 'error'); };
        out.querySelectorAll('[data-dt-sydel]').forEach((x) => x.onclick = async () => { await del('/api/v2/admission/syllabus/' + x.dataset.dtSydel); reload(); });
      });
      view.querySelectorAll('[data-ln-draft]').forEach((b) => b.onclick = async () => {
        const d = await api('/api/v2/admission/loans/' + b.dataset.lnDraft + '/draft');
        if (d.ok) openModal('<pre style="white-space:pre-wrap">' + esc(d.draft) + '</pre><p class="muted">' + esc(d.note) + '</p>');
      });
      view.querySelectorAll('[data-ln-repay]').forEach((b) => b.onclick = async () => {
        const inc = prompt(lt('income') + ' (৳)');
        const d = await api('/api/v2/admission/loans/' + b.dataset.lnRepay + '/repayment-plan?monthly_income=' + encodeURIComponent(inc || '0'));
        document.getElementById('ln-out').innerHTML = d.ok ? '<p>EMI: <b>' + esc(d.emi) + '</b> · ' + esc(lt('tenure')) + ': ' + esc(d.months_to_repay) + ' · ' + 'total interest (est): ' + esc(d.total_interest_estimate) + '</p><p class="muted">' + esc(d.note) + '</p>' : '';
      });
      view.querySelectorAll('[data-so-view]').forEach((b) => b.onclick = async () => {
        const d = await api('/api/v2/admission/sops/' + b.dataset.soView);
        if (d.ok) openModal('<pre style="white-space:pre-wrap">' + esc(d.item.body) + '</pre>');
      });
      view.querySelectorAll('[data-cv-view]').forEach((b) => b.onclick = async () => {
        const d = await api('/api/v2/admission/cv/' + b.dataset.cvView);
        if (d.ok) openModal('<pre style="white-space:pre-wrap">' + esc(d.item.body) + '</pre>');
      });
      view.querySelectorAll('[data-cv-dl]').forEach((b) => b.onclick = async () => {
        const d = await api('/api/v2/admission/cv/' + b.dataset.cvDl + '/download');
        if (d.ok) { const blob = new Blob([d.text], { type: 'text/plain' }); const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = d.filename; a.click(); }
      });
      view.querySelectorAll('[data-alert]').forEach((b) => b.onclick = async () => {
        const parts = b.dataset.alert.split(':');
        const kindMap = { target_apply: 'target', target_exam: 'target_exam', scholarship: 'scholarship', abroad_app: 'abroad_app', internship: 'internship', part_time_job: 'jobs' };
        const refType = kindMap[parts[0]];
        if (!refType) { toast('alert not available for this kind'); return; }
        const d = await post('/api/v2/admission/alerts', { ref_type: refType, ref_id: Number(parts[1]), days_before: 3 });
        document.getElementById('alert-out').innerHTML = d.ok ? '<p class="muted">' + esc(lt('alert')) + ': ' + esc(d.run_at) + ' — ' + esc(d.note) + '</p>' : '<p class="error-box">' + esc(d.error || 'error') + '</p>';
      });
    }
    load();
  }
};
