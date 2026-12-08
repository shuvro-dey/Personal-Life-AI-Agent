'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["automation"] = {
  group_bn: "অটোমেশন", group_en: "Automation",
  title_bn: "অটোমেশন ও কন্ট্রোল সেন্টার", title_en: "Automation & Control Centre", icon: "⚙",
  render: async function () {
    const L = {
      bn: { t: "অটোমেশন ও কন্ট্রোল সেন্টার", sub: "রুল বানান, শিডিউল করুন, ড্যাশবোর্ড সাজান, খুঁজুন, ব্যাকআপ নিন। শিডিউল করা রুল শুধু সার্ভার চললে চলে; পোস্ট/পাঠানোর কাজ শুধু প্রিভিউ বানায়।",
        rules: "আমার রুল", newRule: "নতুন রুল", name: "রুলের নাম", trigger: "ট্রিগার", action: "কাজ",
        time: "সময়", enabled: "চালু", run: "চালান", del: "মুছুন", save: "সংরক্ষণ করুন",
        runMorning: "সকালের রুল চালান", outputs: "রুলের ফলাফল", runs: "চালানোর ইতিহাস",
        widgets: "ড্যাশবোর্ড উইজেট", search: "সব খুঁজুন", searchPh: "পোস্ট, রিমাইন্ডার, খরচ, রুল, যোগাযোগ…",
        backup: "ব্যাকআপ ও পুনরুদ্ধার", dlBackup: "ব্যাকআপ ডাউনলোড (JSON)", restore: "ব্যাকআপ থেকে ফেরান",
        restoreHint: "JSON ব্যাকআপ ফাইল বেছে নিন — শুধু আপনার অ্যাকাউন্টেই যোগ হবে।",
        noRules: "এখনো কোনো রুল নেই।", empty: "কোনো ফলাফল নেই।",
        trigDaily: "প্রতিদিন", trigTime: "নির্দিষ্ট সময়ে", trigLogin: "লগইনের সময়", trigLoc: "স্থানে পৌঁছালে", trigBill: "বিলের তারিখে",
        actTasks: "আজকের কাজের সারাংশ", actBills: "বিলের কথা মনে করিয়ে দিন", actWeather: "আবহাওয়ার কথা (AI চ্যাটে পাঠাবে)",
        actEvening: "সন্ধ্যার হিসাব", actExpense: "খরচের সারাংশ", actFollow: "ফলো-আপের তালিকা", actDraftPost: "পোস্টের খসড়া (প্রিভিউ)", actScan: "নিরাপত্তা স্ক্যান",
        jobs: "শিডিউল করা কাজ (সার্ভার চললে তবেই চলবে)", jobKind: "ধরন", jobRunAt: "চলবে (YYYY-MM-DD HH:MM:SS)", jobRepeat: "পুনরাবৃত্তি", jobAdd: "শিডিউল করুন", jobStatus: "অবস্থা", jobPayload: "অতিরিক্ত তথ্য",
        approvals: "অনুমোদন কিউ (এক ট্যাপে অনুমোদন)", approve: "অনুমোদন", reject: "বাতিল",
        drafts: "খসড়া", gmailDraft: "Gmail খসড়া (আসল Gmail নয় — নিজের মেইল থেকে)", mailId: "মেইল ID", makeDraft: "খসড়া বানান",
        calCheck: "ক্যালেন্ডার দেখে সময় বাছাই", calDate: "তারিখ", calStart: "শুরু", calEnd: "শেষ", check: "দেখুন",
        classify: "লেনদেন শ্রেণিবিন্যাস (bKash/ব্যাংক নয় — নিজের খরচের তালিকা)", applyClassify: "শ্রেণি প্রয়োগ করুন",
        inbox: "সোশ্যাল ইনবক্স (শুধু এই অ্যাপ)", home: "স্মার্ট হোম (রেজিস্ট্রি মাত্র)", room: "ঘর", state: "অবস্থা",
        sync: "ডিভাইস সিঙ্কের লগ", perms: "অনুমতি ও অ্যাক্সেস", scope: "কীসের অনুমতি", level: "মাত্রা",
        audit: "অডিট লগ — AI যা করেছে", undo: "আনডু / ফিরিয়ে নিন", undoBtn: "ফেরান",
        family: "পরিবারের শেয়ার্ড অ্যাক্সেস", role: "ভূমিকা",
        alerts: "নিরাপত্তা সতর্কতা", scan: "স্ক্যান চালান", ack: "দেখেছি",
        conns: "নিজের অ্যাপ সংযোগ ও ওয়েবহুক", url: "URL", test: "পরীক্ষা করুন",
        shortcuts: "শর্টকাট ও উইজেট ডেটা", widgetData: "উইজেট ডেটা দেখুন",
        reports: "নির্ধারিত রিপোর্ট", gen: "এখনই বানান", genReports: "বানানো রিপোর্ট",
        emergency: "জরুরি মোড", trusted: "বিশ্বস্ত ব্যক্তি (নাম, কমা দিয়ে)", locNote: "অবস্থানের নোট", healthNote: "স্বাস্থ্য তথ্য", activate: "জরুরি সতর্কতার খসড়া বানান",
        bills: "বিল পেমেন্ট (খসড়া মাত্র — টাকা কাটে না)", amount: "পরিমাণ", dueDay: "মাসের তারিখ", method: "মাধ্যম", paid: "দেওয়া হয়েছে", dueSoon: "শীঘ্রই দিতে হবে",
        syncC: "সিঙ্ক সেন্টার (ডিভাইস)", syncStatus: "স্ট্যাটাস দেখুন", syncPreview: "পরিবর্তন দেখুন (প্রিভিউ)", syncRefresh: "সিঙ্ক করুন", notif: "নোটিফিকেশন ইনবক্স", device: "ডিভাইস",
        routines: "হোম রুটিন (ডিভাইস বন্ধ/চালুর পরিকল্পনা)", plan: "পরিকল্পনা দেখুন", schedRemind: "রিমাইন্ডার শিডিউল", trigger: "ট্রিগার", devId: "ডিভাইস ID", devState: "অবস্থা",
        smsTools: "SMS পার্স ও প্রয়োগ (বিল/খরচ/আয়)", smsText: "SMS-এর লেখা", parse: "পার্স করুন", apply: "প্রয়োগ করুন (অনুমোদন সহ)",
        places: "স্থানভিত্তিক রুল", lat: "অক্ষাংশ", lon: "দ্রাঘিমাংশ", radius: "ব্যাসার্ধ (মিটার)", actionText: "কী মনে করিয়ে দেবে", checkLoc: "আমার অবস্থান দেখে মিলান",
        market: "ইন্টিগ্রেশন মার্কেটপ্লেস", enable: "চালু", disable: "বন্ধ" },
      en: { t: "Automation & Control Centre", sub: "Build rules, schedule them, arrange your dashboard, search, back up. Scheduled rules only run while the server runs; send/post actions only create a preview.",
        rules: "My rules", newRule: "New rule", name: "Rule name", trigger: "Trigger", action: "Action",
        time: "Time", enabled: "Enabled", run: "Run", del: "Delete", save: "Save",
        runMorning: "Run my morning rules", outputs: "Rule outputs", runs: "Run history",
        widgets: "Dashboard widgets", search: "Search everything", searchPh: "posts, reminders, expenses, rules, contacts…",
        backup: "Backup & restore", dlBackup: "Download backup (JSON)", restore: "Restore from backup",
        restoreHint: "Pick a JSON backup file — it merges into your account only.",
        noRules: "No rules yet.", empty: "No results.",
        trigDaily: "Daily", trigTime: "Time of day", trigLogin: "On login", trigLoc: "On arriving at a place", trigBill: "On bill date",
        actTasks: "Today's tasks summary", actBills: "Remind about bills due", actWeather: "Weather note (points to AI chat)",
        actEvening: "Evening recap", actExpense: "Expense summary", actFollow: "Follow-ups list", actDraftPost: "Post draft (preview)", actScan: "Security scan",
        jobs: "Scheduled jobs (only while the server runs)", jobKind: "Kind", jobRunAt: "Run at (YYYY-MM-DD HH:MM:SS)", jobRepeat: "Repeat", jobAdd: "Schedule", jobStatus: "Status", jobPayload: "Extra details",
        approvals: "Approval queue (one-tap approve)", approve: "Approve", reject: "Reject",
        drafts: "Drafts", gmailDraft: "Gmail draft (not real Gmail — from your own mail)", mailId: "Mail ID", makeDraft: "Make draft",
        calCheck: "Smart scheduling from calendar", calDate: "Date", calStart: "Start", calEnd: "End", check: "Check",
        classify: "Transaction classification (not bKash/bank — your own expenses)", applyClassify: "Apply categories",
        inbox: "Social inbox (this app only)", home: "Smart home (registry only)", room: "Room", state: "State",
        sync: "Device sync log", perms: "Permissions & access", scope: "Scope", level: "Level",
        audit: "Audit log — what the AI did", undo: "Undo / roll back", undoBtn: "Restore",
        family: "Family shared access", role: "Role",
        alerts: "Security alerts", scan: "Run scan", ack: "Acknowledge",
        conns: "Own-app connections & webhooks", url: "URL", test: "Test",
        shortcuts: "Shortcuts & widget data", widgetData: "Show widget data",
        reports: "Scheduled reports", gen: "Generate now", genReports: "Generated reports",
        emergency: "Emergency mode", trusted: "Trusted people (names, comma-separated)", locNote: "Location note", healthNote: "Health info", activate: "Draft an emergency alert",
        bills: "Bill payment (drafts only — no money moves)", amount: "Amount", dueDay: "Day of month", method: "Method", paid: "Paid", dueSoon: "Due soon",
        syncC: "Sync centre (devices)", syncStatus: "Show status", syncPreview: "Preview changes", syncRefresh: "Sync now", notif: "Notification inbox", device: "Device",
        routines: "Home routines (device on/off plans)", plan: "Show plan", schedRemind: "Schedule reminder", trigger: "Trigger", devId: "Device ID", devState: "State",
        smsTools: "SMS parse & apply (bill / expense / income)", smsText: "SMS text", parse: "Parse", apply: "Apply (with approval)",
        places: "Location-based rules", lat: "Latitude", lon: "Longitude", radius: "Radius (m)", actionText: "What to remind", checkLoc: "Match my location",
        market: "Integration marketplace", enable: "Enable", disable: "Disable" }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;

    const K = window.__CARDKIT__ || null;
    const ckTile = (ic, tint, letter) => K ? K.tile(ic, tint, letter) : '<span class="crd-tile tint-' + (tint || 'slate') + '">' + esc(letter || '?') + '</span>';
    const ckChip = (t, kind) => K ? K.chip(t, kind) : '<span class="chip chip-' + (kind || 'neutral') + '">' + esc(t) + '</span>';
    const ckEmpty = (ic, text, cta, tint) => K ? K.empty(ic, text, cta, tint) : '<div class="crd-empty"><p>' + esc(text) + '</p>' + (cta || '') + '</div>';
    const ckHead = (ic, title, sub, count, tint) => K ? K.cardHead(ic, title, sub, count, tint) : '<div class="crd-head"><div class="crd-head-text"><h3 class="crd-title">' + esc(title) + '</h3>' + (sub ? '<div class="crd-sub">' + esc(sub) + '</div>' : '') + '</div>' + (count !== undefined && count !== null && count !== '' ? '<div class="crd-head-side"><span class="badge">' + esc(count) + '</span></div>' : '') + '</div>';
    const ckStat = (n, label, fmt, pre, suf) => K ? K.stat(n, label, fmt, pre, suf) : '<div class="crd-stat"><b>' + esc(String(n)) + '</b><span>' + esc(label) + '</span></div>';
    const row = (inner, btns, ic, tint) => '<div class="crd-row">' + (ic ? ckTile(ic, tint || 'slate') : '') + '<div class="crd-row-main">' + inner + '</div>' + (btns ? '<div class="crd-row-side">' + btns + '</div>' : '') + '</div>';
    const crdOpen = (ic, title, sub, count, tint) => '<div class="crd">' + ckHead(ic, title, sub, count, tint) + '<div class="crd-body">';
    const crdClose = '</div></div>';
    const view = document.getElementById('view');
    const trigOpts = [['daily', 'trigDaily'], ['time-of-day', 'trigTime'], ['on-login', 'trigLogin'], ['location', 'trigLoc'], ['bill-due', 'trigBill']];
    const actOpts = [['tasks_summary', 'actTasks'], ['bills_due', 'actBills'], ['weather_note', 'actWeather'], ['evening_briefing', 'actEvening'], ['expense_summary', 'actExpense'], ['followups_due', 'actFollow'], ['draft_post', 'actDraftPost'], ['security_scan', 'actScan']];
    const CARD_META = [['rules', 'zap', 'amber'], ['jobs', 'clock', 'sky'], ['approvals', 'checkCircle', 'green'], ['gmailDraft', 'mail', 'sky'], ['calCheck', 'calendar', 'teal'], ['classify', 'tag', 'gold'], ['inbox', 'message', 'sky'], ['home', 'home', 'teal'], ['bills', 'money', 'gold'], ['syncC', 'refresh', 'slate'], ['routines', 'zap', 'amber'], ['smsTools', 'message', 'green'], ['places', 'pin', 'rose'], ['perms', 'lock', 'slate'], ['family', 'users', 'teal'], ['alerts', 'bell', 'rose'], ['conns', 'globe', 'sky'], ['shortcuts', 'grid', 'slate'], ['reports', 'chart', 'amber'], ['emergency', 'alert', 'rose'], ['widgets', 'grid', 'slate'], ['search', 'search', 'slate'], ['backup', 'archive', 'stone'], ['audit', 'doc', 'slate'], ['undo', 'refresh', 'amber'], ['sync', 'refresh', 'teal'], ['market', 'bag', 'gold']];
    const CARD_ICON = {}, CARD_TINT = {};
    CARD_META.forEach(([k, ic, tn]) => { CARD_ICON[L.bn[k]] = ic; CARD_ICON[L.en[k]] = ic; CARD_TINT[L.bn[k]] = tn; CARD_TINT[L.en[k]] = tn; });
    CARD_ICON[L.bn.outputs + ' / ' + L.bn.runs] = 'list'; CARD_ICON[L.en.outputs + ' / ' + L.en.runs] = 'list';
    CARD_TINT[L.bn.outputs + ' / ' + L.bn.runs] = 'slate'; CARD_TINT[L.en.outputs + ' / ' + L.en.runs] = 'slate';
    const card = (title, inner, ic, tint) => '<div class="crd">' + ckHead(ic || CARD_ICON[title] || 'info', title, null, null, tint || CARD_TINT[title] || 'slate') + '<div class="crd-body">' + inner + '</div></div>';
    const emptyIco = (ico, msg, cta, focus) => {
      const map = { '🗂️': 'folder', '⏰': 'clock', '✅': 'checkCircle', '📋': 'list', '✉️': 'mail', '🏠': 'home', '🧾': 'doc', '🔁': 'refresh', '📍': 'pin', '🔐': 'lock', '👨‍👩‍👧': 'users', '🔔': 'bell', '🔗': 'globe', '⌨️': 'grid', '📊': 'chart', '📜': 'doc', '↩️': 'refresh', '🔄': 'refresh', '📱': 'phone', '🔍': 'search' };
      return ckEmpty(map[ico] || 'info', msg, cta ? '<button type="button" class="btn btn-sm btn-outline" data-empty-focus="' + focus + '">' + cta + '</button>' : '', 'slate');
    };
    async function load() {
      view.innerHTML = '<h1>' + esc(lt('t')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p><p class="empty">' + esc(t('loading')) + '</p>';
      const [rules, widgets, runs, jobs, approvals, drafts, alerts, family, perms, conns, shortcuts, reports, genReports, bills, places, market, audit, undo, syncLog, homeDevs, inbox, widgetData, routines] = await Promise.all([
        api('/api/v2/automation/rules'), api('/api/v2/automation/widgets'), api('/api/v2/automation/runs'),
        // Scheduler jobs: coordinator's canonical route first, module mirror as fallback.
        api('/api/scheduler/jobs').catch(() => api('/api/v2/automation/jobs').catch(() => ({ jobs: [] }))),
        api('/api/v2/automation/approvals'), api('/api/v2/automation/drafts'),
        api('/api/v2/automation/alerts'), api('/api/v2/automation/family'),
        api('/api/v2/automation/permissions'), api('/api/v2/automation/connections'),
        api('/api/v2/automation/shortcuts'), api('/api/v2/automation/reports'),
        api('/api/v2/automation/generated-reports'), api('/api/v2/automation/bills'),
        api('/api/v2/automation/places'), api('/api/v2/automation/marketplace'),
        api('/api/v2/automation/audit?limit=10'), api('/api/v2/automation/undo'),
        api('/api/v2/automation/sync-log'), api('/api/v2/automation/home-devices'),
        api('/api/v2/automation/social-inbox'), api('/api/v2/automation/widget-data'),
        api('/api/v2/automation/home-routines')
      ]);
      let html = '<h1>' + esc(lt('t')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>';
      html += crdOpen('sun', lt('runMorning'), null, null, 'amber') + '<button class="btn btn-primary" id="btn-morning">' + esc(lt('runMorning')) + '</button> <span id="morning-out" class="muted"></span>' + crdClose;
      // Rules
      html += card(lt('rules'), '<form id="rule-form"><div class="field-row">'
        + '<div class="field"><label>' + esc(lt('name')) + '</label><input name="name" required maxlength="100"></div>'
        + '<div class="field"><label>' + esc(lt('trigger')) + '</label><select name="trigger">' + trigOpts.map((o) => '<option value="' + o[0] + '">' + esc(lt(o[1])) + '</option>').join('') + '</select></div>'
        + '<div class="field"><label>' + esc(lt('time')) + '</label><input name="time_of_day" type="time" value="07:00"></div>'
        + '<div class="field"><label>' + esc(lt('action')) + '</label><select name="action">' + actOpts.map((o) => '<option value="' + o[0] + '">' + esc(lt(o[1])) + '</option>').join('') + '</select></div></div>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form>'
        + (rules.rules.length ? rules.rules.map((r) => row('<div class="crd-row-t">' + esc(r.name) + '</div><div class="crd-row-s">' + esc(String(r.trigger_type || '').replace(/_/g, ' ')) + ' · ' + esc(r.time_of_day) + ' · ' + esc(String(r.action || '').replace(/_/g, ' ')) + (r.last_run ? ' · ' + esc(r.last_run) : '') + '</div><div class="crd-chips">' + ckChip(r.enabled ? lt('enabled') : lt('disable'), r.enabled ? 'ok' : 'neutral') + '</div>', '<button class="btn btn-sm btn-outline" data-run-rule="' + r.id + '">' + esc(lt('run')) + '</button> <button class="btn btn-sm btn-outline" data-sched-rule="' + r.id + '">' + esc(lt('jobAdd')) + '</button> <button class="btn btn-sm btn-danger" data-del-rule="' + r.id + '">' + esc(lt('del')) + '</button>', 'zap', 'amber')).join('')
          : emptyIco('🗂️', lt('noRules'), esc(lt('newRule')), '#rule-form input[name="name"]')) + '</div>');
      // Jobs
      html += card(lt('jobs'), '<form id="job-form"><div class="field-row">'
        + '<div class="field"><label>' + esc(lt('jobKind')) + '</label><select name="kind"><option value="automation_rule_run">automation_rule_run</option><option value="automation_scheduled_report">automation_scheduled_report</option><option value="automation_bill_reminder">automation_bill_reminder</option><option value="automation_security_scan">automation_security_scan</option><option value="voice_evening_briefing">voice_evening_briefing</option><option value="voice_morning_briefing">voice_morning_briefing</option></select></div>'
        + '<div class="field"><label>' + esc(lt('jobRunAt')) + '</label><input name="run_at" placeholder="2030-01-01 07:00:00" required></div>'
        + '<div class="field"><label>' + esc(lt('jobRepeat')) + '</label><select name="repeat"><option value="once">once</option><option value="daily">daily</option><option value="weekly">weekly</option></select></div></div>'
        + '<div class="field"><label>' + esc(lt('jobPayload')) + '</label><textarea name="payload" rows="2"></textarea><p class="muted">' + esc(LANG === 'bn' ? 'অতিরিক্ত তথ্য — যেমন কোন রুল চালাবে। খালি রাখলে চলবে।' : 'Extra details — e.g. which rule to run. Leave blank if not needed.') + '</p></div>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('jobAdd')) + '</button></form>'
        + '<div id="jobs-out">' + (jobs.jobs && jobs.jobs.length ? jobs.jobs.map((j) => row('<div class="crd-row-t">' + esc(j.kind.replace(/_/g, ' ')) + '</div><div class="crd-row-s">' + esc(j.run_at) + ' · ' + esc(j.repeat) + '</div>' + (j.last_result ? '<div class="crd-row-s">' + esc(j.last_result) + '</div>' : '') + '<div class="crd-chips">' + ckChip(j.status, j.status === 'done' ? 'ok' : j.status === 'failed' ? 'danger' : 'info') + '</div>', '<button class="btn btn-sm btn-danger" data-del-job="' + j.id + '">' + esc(lt('del')) + '</button>', 'clock', 'sky')).join('') : emptyIco('⏰', lt('empty'))) + '</div>'
        + '<p class="muted">' + esc(jobs.note_en || jobs.note_bn || '') + '</p></div>');
      // Approvals
      html += card(lt('approvals'), (approvals.approvals.length ? approvals.approvals.map((a) => row('<div class="crd-row-t">' + esc(a.kind.replace(/_/g, ' ')) + '</div><div class="crd-row-s">' + esc(a.summary) + '</div>', '<button class="btn btn-sm btn-primary" data-approve="' + a.id + '">' + esc(lt('approve')) + '</button> <button class="btn btn-sm btn-danger" data-reject="' + a.id + '">' + esc(lt('reject')) + '</button>', 'checkCircle', 'green')).join('') : emptyIco('✅', lt('empty'))) + '</div>');
      // Outputs / runs
      html += card(lt('outputs') + ' / ' + lt('runs'), '<div id="run-out"></div>'
        + (runs.runs.length ? runs.runs.slice(0, 10).map((r) => row('<div class="crd-row-t">' + esc(r.rule_name || '') + '</div><div class="crd-row-s">' + esc(r.output) + '</div><div class="crd-row-s">' + esc(fmtDate(r.created_at)) + '</div>', '', 'list', 'slate')).join('') : emptyIco('📋', lt('empty'))) + '</div>');
      // Gmail draft + calendar check + classify
      html += card(lt('gmailDraft'), '<form id="gmail-form"><div class="field-row"><div class="field"><label>' + esc(lt('mailId')) + '</label><input name="mail_id" type="number"></div><div class="field"><label>' + esc(lt('name')) + '</label><input name="to_name" maxlength="200"></div></div><div class="field"><textarea name="text" placeholder="…"></textarea></div><button class="btn btn-primary btn-sm" type="submit">' + esc(lt('makeDraft')) + '</button></form><div id="gmail-out"></div>'
        + '<div class="crd-band"><h2>' + esc(lt('drafts')) + '</h2><span class="badge">' + esc(String(drafts.drafts.length)) + '</span></div>' + (drafts.drafts.length ? drafts.drafts.slice(0, 5).map((d) => row('<div class="crd-row-t">' + esc(d.subject) + '</div><div class="crd-row-s">' + esc(d.body.slice(0, 100)) + '</div><div class="crd-chips">' + ckChip(d.status, d.status === 'sent' ? 'ok' : 'info') + '</div>', '', 'mail', 'sky')).join('') : emptyIco('✉️', lt('empty'), esc(lt('makeDraft')), '#gmail-form input[name="mail_id"]')) + '</div>');
      html += card(lt('calCheck'), '<form id="cal-form"><div class="field-row"><div class="field"><label>' + esc(lt('calDate')) + '</label><input name="event_date" type="date" required></div><div class="field"><label>' + esc(lt('calStart')) + '</label><input name="start_time" type="time" value="10:00"></div><div class="field"><label>' + esc(lt('calEnd')) + '</label><input name="end_time" type="time" value="11:00"></div></div><button class="btn btn-primary btn-sm" type="submit">' + esc(lt('check')) + '</button></form><div id="cal-out"></div></div>');
      html += card(lt('classify'), '<button class="btn btn-sm btn-primary" id="btn-classify">' + esc(lt('check')) + '</button> <button class="btn btn-sm btn-outline" id="btn-classify-apply">' + esc(lt('applyClassify')) + '</button><div id="classify-out"></div></div>');
      html += card(lt('inbox'), '<div class="crd-stats">' + ckStat(inbox.unread_mail, LANG === 'bn' ? 'অপঠিত মেইল' : 'Unread mail', 'en') + ckStat(inbox.pending_friend_requests, LANG === 'bn' ? 'বন্ধুত্বের অনুরোধ' : 'Friend requests', 'en') + '</div>'
        + inbox.posts.map((p) => row('<div class="crd-row-t">' + esc(p.body.slice(0, 100)) + '</div>', '', 'message', 'sky')).join('')
        + inbox.mails.map((m) => row('<div class="crd-row-t">' + esc(m.subject) + '</div><div class="crd-row-s">' + esc(m.sender_name) + '</div>', '', 'mail', 'sky')).join('') + '</div>');
      // Home devices
      html += card(lt('home'), '<form id="home-form"><div class="field-row"><div class="field"><label>' + esc(lt('name')) + '</label><input name="name" required maxlength="100"></div><div class="field"><label>' + esc(lt('action')) + '</label><select name="kind"><option value="light">light</option><option value="fan">fan</option><option value="ac">ac</option><option value="tv">tv</option><option value="door">door</option><option value="other">other</option></select></div><div class="field"><label>' + esc(lt('room')) + '</label><input name="room" maxlength="100"></div></div><button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form>'
        + (homeDevs.devices.length ? homeDevs.devices.map((d) => row('<div class="crd-row-t">' + esc(d.name) + '</div><div class="crd-row-s">' + esc(d.kind) + (d.room ? ' · ' + esc(d.room) : '') + '</div><div class="crd-chips">' + ckChip(d.state, d.state === 'on' ? 'ok' : 'neutral') + '</div>', '<button class="btn btn-sm btn-outline" data-home-on="' + d.id + '">on</button> <button class="btn btn-sm btn-outline" data-home-off="' + d.id + '">off</button> <button class="btn btn-sm btn-danger" data-del-home="' + d.id + '">' + esc(lt('del')) + '</button>', 'home', 'teal')).join('') : emptyIco('🏠', lt('empty'))) + '</div>');
      // Bills
      html += card(lt('bills'), '<form id="bill-form"><div class="field-row"><div class="field"><label>' + esc(lt('name')) + '</label><input name="name" required maxlength="100"></div><div class="field"><label>' + esc(lt('amount')) + '</label><input name="amount" type="number" step="0.01" required></div><div class="field"><label>' + esc(lt('dueDay')) + '</label><input name="due_day" type="number" min="1" max="31" value="1"></div><div class="field"><label>' + esc(lt('method')) + '</label><select name="method"><option value="bkash">bKash</option><option value="nagad">Nagad</option><option value="bank">bank</option><option value="card">card</option><option value="cash">cash</option><option value="other">other</option></select></div></div><button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form> <button class="btn btn-sm btn-outline" id="btn-bills-due">' + esc(lt('dueSoon')) + '</button><div id="bills-due-out"></div>'
        + (bills.bills.length ? bills.bills.map((b) => row('<div class="crd-row-t">' + esc(b.name) + ' — ' + esc(fmtMoney(b.amount)) + '</div><div class="crd-row-s">' + esc(LANG === 'bn' ? 'মাসের ' + b.due_day + ' তারিখ' : 'day ' + b.due_day) + ' · ' + esc(b.method) + '</div><div class="crd-chips">' + ckChip(b.paid ? lt('paid') : lt('dueSoon'), b.paid ? 'ok' : 'warn') + '</div>', '<button class="btn btn-sm btn-outline" data-sched-bill="' + b.id + '">' + esc(lt('schedRemind')) + '</button> <button class="btn btn-sm btn-danger" data-del-bill="' + b.id + '">' + esc(lt('del')) + '</button>', 'money', 'gold')).join('') : emptyIco('🧾', lt('empty'))) + '</div>');
      // Sync centre (466/482) + notifications inbox
      html += card(lt('syncC'), '<div class="field-row"><div class="field"><label>' + esc(lt('device')) + '</label><input id="sync-device" value="Laptop" maxlength="100"></div><div class="field"><label>since</label><input id="sync-since" type="date" value="2026-01-01"></div></div>'
        + '<button class="btn btn-sm btn-outline" id="btn-sync-status">' + esc(lt('syncStatus')) + '</button> <button class="btn btn-sm btn-outline" id="btn-sync-preview">' + esc(lt('syncPreview')) + '</button> <button class="btn btn-sm btn-primary" id="btn-sync-refresh">' + esc(lt('syncRefresh')) + '</button> <button class="btn btn-sm btn-outline" id="btn-notif">' + esc(lt('notif')) + '</button>'
        + '<div id="sync-out"></div></div>');
      // Home routines (481) — plan + schedule-reminder, preview before applying
      html += card(lt('routines'), '<form id="routine-form"><div class="field-row"><div class="field"><label>' + esc(lt('name')) + '</label><input name="name" required maxlength="100" placeholder="Bedtime"></div><div class="field"><label>' + esc(lt('trigger')) + '</label><select name="trigger"><option value="arrive">arrive</option><option value="bedtime">bedtime</option><option value="leaving">leaving</option></select></div><div class="field"><label>' + esc(lt('time')) + '</label><input name="remind_time" type="time" value="22:30"></div><div class="field"><label>' + esc(lt('devId')) + '</label><select name="device_id">' + (homeDevs.devices && homeDevs.devices.length ? homeDevs.devices.map((d) => '<option value="' + d.id + '">' + esc(d.name) + (d.room ? ' (' + esc(d.room) + ')' : '') + '</option>').join('') : '<option value="">' + esc(LANG === 'bn' ? 'আগে উপরে একটি ডিভাইস যোগ করুন' : 'Register a device above first') + '</option>') + '</select></div><div class="field"><label>' + esc(lt('devState')) + '</label><select name="state"><option value="off">off</option><option value="on">on</option></select></div></div><button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form>'
        + (routines.routines && routines.routines.length ? routines.routines.map((r) => row('<div class="crd-row-t">' + esc(r.name) + '</div><div class="crd-row-s">' + esc(r.trigger || '') + ' · ' + esc(r.remind_time || '') + '</div>', '<button class="btn btn-sm btn-outline" data-routine-plan="' + r.id + '">' + esc(lt('plan')) + '</button> <button class="btn btn-sm btn-outline" data-routine-sched="' + r.id + '">' + esc(lt('schedRemind')) + '</button> <button class="btn btn-sm btn-danger" data-del-routine="' + r.id + '">' + esc(lt('del')) + '</button>', 'zap', 'amber') + '<div id="routine-plan-' + r.id + '"></div>').join('') : emptyIco('🔁', lt('empty'))) + '</div>');
      // SMS parse & apply (from the partial-completion round) — saves a DRAFT / expense / income only after approval; nothing is paid
      html += card(lt('smsTools'), '<div class="field"><label>' + esc(lt('smsText')) + '</label><textarea id="auto-sms" placeholder="DESCO electricity bill Tk 1,200 due on 20 Dec 2030. Pay via bKash."></textarea></div>'
        + '<button class="btn btn-sm btn-outline" id="btn-auto-sms-parse">' + esc(lt('parse')) + '</button> <button class="btn btn-sm btn-primary" id="btn-auto-sms-apply">' + esc(lt('apply')) + '</button><div id="auto-sms-out"></div></div>');
      // Places
      html += card(lt('places'), '<form id="place-form"><div class="field-row"><div class="field"><label>' + esc(lt('name')) + '</label><input name="name" required maxlength="100"></div><div class="field"><label>' + esc(lt('lat')) + '</label><input name="lat" type="number" step="0.000001" required></div><div class="field"><label>' + esc(lt('lon')) + '</label><input name="lon" type="number" step="0.000001" required></div><div class="field"><label>' + esc(lt('radius')) + '</label><input name="radius_m" type="number" value="200"></div></div><div class="field"><label>' + esc(lt('actionText')) + '</label><input name="action_text" required maxlength="500"></div><button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form> <button class="btn btn-sm btn-outline" id="btn-loc">' + esc(lt('checkLoc')) + '</button><div id="loc-out"></div>'
        + (places.places.length ? places.places.map((p) => row('<div class="crd-row-t">' + esc(p.name) + '</div><div class="crd-row-s">' + esc(p.action_text) + '</div><div class="crd-chips">' + ckChip(String(p.lat) + ', ' + String(p.lon), 'neutral') + '</div>', '<button class="btn btn-sm btn-danger" data-del-place="' + p.id + '">' + esc(lt('del')) + '</button>', 'pin', 'rose')).join('') : emptyIco('📍', lt('empty'))) + '</div>');
      // Permissions / family / alerts / connections
      html += card(lt('perms'), '<form id="perm-form"><div class="field-row"><div class="field"><label>' + esc(lt('scope')) + '</label><input name="scope" required maxlength="100" placeholder="photos / location / contacts"></div><div class="field"><label>' + esc(lt('level')) + '</label><select name="level"><option value="read">read</option><option value="write">write</option></select></div></div><label class="switch"><input type="checkbox" name="granted"><span class="switch-track" aria-hidden="true"></span><span class="switch-label">granted</span></label> <button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form>'
        + (perms.permissions.length ? perms.permissions.map((p) => row('<div class="crd-row-t">' + esc(p.scope) + '</div><div class="crd-chips">' + ckChip(p.level, 'info') + ckChip(p.granted ? 'granted' : '—', p.granted ? 'ok' : 'neutral') + '</div>', '<button class="btn btn-sm btn-danger" data-del-perm="' + p.id + '">' + esc(lt('del')) + '</button>', 'lock', 'slate')).join('') : emptyIco('🔐', lt('empty'))) + '</div>');
      html += card(lt('family'), '<form id="fam-form"><div class="field-row"><div class="field"><label>' + esc(lt('name')) + '</label><input name="member_name" required maxlength="100"></div><div class="field"><label>' + esc(lt('role')) + '</label><select name="role"><option value="viewer">viewer</option><option value="editor">editor</option><option value="child">child</option><option value="admin">admin</option></select></div></div><button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form>'
        + (family.family.length ? family.family.map((f) => row('<div class="crd-row-t">' + esc(f.member_name) + '</div><div class="crd-chips">' + ckChip(f.role, 'info') + '</div>', '<button class="btn btn-sm btn-danger" data-del-fam="' + f.id + '">' + esc(lt('del')) + '</button>', 'users', 'teal')).join('') : emptyIco('👨‍👩‍👧', lt('empty'))) + '</div>');
      html += card(lt('alerts'), '<button class="btn btn-sm btn-primary" id="btn-scan">' + esc(lt('scan')) + '</button><div id="scan-out"></div>'
        + (alerts.alerts.length ? alerts.alerts.map((a) => row('<div class="crd-row-t">' + esc(String(a.kind || '').replace(/_/g, ' ')) + '</div><div class="crd-row-s">' + esc(a.detail) + '</div><div class="crd-chips">' + ckChip(a.status, a.status === 'open' ? 'danger' : 'ok') + '</div>', a.status === 'open' ? '<button class="btn btn-sm btn-outline" data-ack="' + a.id + '">' + esc(lt('ack')) + '</button>' : '', 'bell', 'rose')).join('') : emptyIco('🔔', lt('empty'))) + '</div>');
      html += card(lt('conns'), '<form id="conn-form"><div class="field-row"><div class="field"><label>' + esc(lt('name')) + '</label><input name="name" required maxlength="100"></div><div class="field"><label>' + esc(lt('url')) + '</label><input name="url" required maxlength="500" placeholder="https://…"></div></div><button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form>'
        + (conns.connections.length ? conns.connections.map((c) => row('<div class="crd-row-t">' + esc(c.name) + '</div><div class="crd-row-s">' + esc(c.url) + '</div>', '<button class="btn btn-sm btn-outline" data-test-conn="' + c.id + '">' + esc(lt('test')) + '</button> <button class="btn btn-sm btn-danger" data-del-conn="' + c.id + '">' + esc(lt('del')) + '</button>', 'globe', 'sky')).join('') : emptyIco('🔗', lt('empty'))) + '</div>');
      // Shortcuts + widget data + reports + emergency
      html += card(lt('shortcuts'), '<form id="sc-form"><div class="field-row"><div class="field"><label>' + esc(lt('name')) + '</label><input name="label" required maxlength="100"></div><div class="field"><label>' + esc(lt('action')) + '</label><select name="action"><option value="briefing">briefing</option><option value="reminder">reminder</option><option value="search">search</option><option value="note">note</option><option value="rule">rule</option></select></div><div class="field"><label>target</label><input name="target" maxlength="200"></div></div><button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form>'
        + (shortcuts.shortcuts.length ? shortcuts.shortcuts.map((x) => row('<div class="crd-row-t">' + esc(x.label) + '</div><div class="crd-chips">' + ckChip(x.action, 'info') + '</div>', '<button class="btn btn-sm btn-danger" data-del-sc="' + x.id + '">' + esc(lt('del')) + '</button>', 'grid', 'slate')).join('') : emptyIco('⌨️', lt('empty')))
        + '<button class="btn btn-sm btn-outline" id="btn-widget">' + esc(lt('widgetData')) + '</button><pre id="widget-out" style="white-space:pre-wrap"></pre></div>');
      html += card(lt('reports'), '<form id="rep-form"><div class="field-row"><div class="field"><label>type</label><select name="type"><option value="weekly">weekly</option><option value="expenses">expenses</option><option value="tasks">tasks</option><option value="health">health</option></select></div><div class="field"><label>' + esc(lt('jobRepeat')) + '</label><select name="repeat"><option value="weekly">weekly</option><option value="daily">daily</option><option value="once">once</option></select></div><div class="field"><label>' + esc(lt('jobRunAt')) + '</label><input name="next_run" placeholder="2030-01-05 20:00:00"></div></div><button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form>'
        + (reports.reports.length ? reports.reports.map((r) => row('<div class="crd-row-t">' + esc(r.type.replace(/_/g, ' ')) + '</div><div class="crd-row-s">' + esc(r.repeat) + ' · ' + esc(r.next_run || '') + '</div>', '<button class="btn btn-sm btn-outline" data-gen-rep="' + r.id + '">' + esc(lt('gen')) + '</button> <button class="btn btn-sm btn-danger" data-del-rep="' + r.id + '">' + esc(lt('del')) + '</button>', 'chart', 'amber')).join('') : emptyIco('📊', lt('empty')))
        + '<div class="crd-band"><h2>' + esc(lt('genReports')) + '</h2><span class="badge">' + esc(String(genReports.reports.length)) + '</span></div>' + (genReports.reports.length ? genReports.reports.slice(0, 5).map((r) => row('<div class="crd-row-t">' + esc(r.text.slice(0, 140)) + '</div><div class="crd-row-s">' + esc(fmtDate(r.created_at)) + '</div>', '', 'chart', 'amber')).join('') : emptyIco('📊', lt('empty'))) + '</div>');
      html += card(lt('emergency'), '<form id="em-form"><div class="field"><label>' + esc(lt('trusted')) + '</label><input name="trusted_names" maxlength="500"></div><div class="field"><label>' + esc(lt('locNote')) + '</label><input name="location_note" maxlength="500"></div><div class="field"><label>' + esc(lt('healthNote')) + '</label><input name="health_note" maxlength="500"></div><label class="switch"><input type="checkbox" name="active"><span class="switch-track" aria-hidden="true"></span><span class="switch-label">active</span></label> <button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form> <button class="btn btn-sm btn-danger" id="btn-em-activate">' + esc(lt('activate')) + '</button><div id="em-out"></div></div>');
      // Widgets / search / backup / audit / undo / sync / marketplace (v2 kept + new)
      html += card(lt('widgets'), '<form id="widget-form">'
        + widgets.available.map((w) => '<label class="switch"><input type="checkbox" name="w" value="' + esc(w) + '"' + (widgets.widgets.includes(w) ? ' checked' : '') + '><span class="switch-track" aria-hidden="true"></span><span class="switch-label">' + esc(w) + '</span></label>').join('')
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form></div>');
      html += card(lt('search'), '<div class="field" style="display:flex;align-items:center;gap:8px;border:1px solid var(--border);border-radius:999px;padding:4px 8px 4px 14px;background:var(--surface)">' + (K ? K.icon('search', 18) : '') + '<input type="search" id="q" placeholder="' + esc(lt('searchPh')) + '" style="border:0;flex:1;min-width:0;box-shadow:none"></div>'
        + '<button class="btn btn-primary" id="btn-search">' + esc(lt('search')) + '</button><div id="search-out"></div></div>');
      html += card(lt('backup'), '<button class="btn btn-sm btn-outline" id="btn-backup">' + esc(lt('dlBackup')) + '</button>'
        + '<p class="muted">' + esc(lt('restoreHint')) + '</p>'
        + '<div class="file-picker"><input type="file" id="restore-file" accept="application/json,.json"><label class="btn btn-outline" for="restore-file">📎 ' + esc(lt('restore')) + '</label><span class="file-picker-name">' + esc(LANG === 'bn' ? 'কোনো ফাইল বেছে নেওয়া হয়নি' : 'No file chosen') + '</span></div> '
        + '<button class="btn btn-sm btn-primary" id="btn-restore">' + esc(lt('restore')) + '</button> <span id="restore-msg" class="muted"></span></div>');
      html += card(lt('audit'), (audit.audit.length ? audit.audit.map((a) => row('<div class="crd-row-t">' + esc((a.detail && !/^id=\d+$/.test(String(a.detail))) ? a.detail : a.action.replace(/_/g, ' ')) + '</div><div class="crd-row-s">' + esc(fmtDate(a.created_at)) + '</div><div class="crd-chips">' + ckChip(a.action.replace(/_/g, ' '), 'neutral') + '</div>', '', 'doc', 'slate')).join('') : emptyIco('📜', lt('empty'))) + '</div>');
      html += card(lt('undo'), (undo.undo.length ? undo.undo.map((u) => row('<div class="crd-row-t">' + esc(u.kind.replace(/_/g, ' ')) + '</div><div class="crd-row-s">' + esc(fmtDate(u.created_at)) + '</div>', '<button class="btn btn-sm btn-outline" data-undo="' + u.id + '">' + esc(lt('undoBtn')) + '</button>', 'refresh', 'amber')).join('') : emptyIco('↩️', lt('empty'))) + '</div>');
      html += card(lt('sync'), (syncLog.sync_log.length ? syncLog.sync_log.slice(0, 10).map((x) => row('<div class="crd-row-t">' + esc(x.device) + '</div><div class="crd-row-s">' + esc(x.items) + ' · ' + esc(fmtDate(x.created_at)) + '</div>', '', 'refresh', 'teal')).join('') : emptyIco('🔄', lt('empty'))) + '</div>');
      html += card(lt('market'), market.integrations.map((m) => row('<div class="crd-row-t">' + esc(m.name_en) + '</div><div class="crd-row-s">' + esc(m.desc_en) + '</div><div class="crd-chips">' + ckChip(m.enabled ? lt('enable') : lt('disable'), m.enabled ? 'ok' : 'neutral') + '</div>', '<button class="btn btn-sm btn-outline" data-market="' + esc(m.key) + '" data-on="' + (m.enabled ? '0' : '1') + '">' + esc(m.enabled ? lt('disable') : lt('enable')) + '</button>', 'bag', 'gold')).join('') + '</div>');
      view.innerHTML = html;
      if (!view.dataset.emptyFocusBound) {
        view.dataset.emptyFocusBound = '1';
        view.addEventListener('click', (e) => {
          const b = e.target.closest('[data-empty-focus]');
          if (!b) return;
          const t = document.querySelector(b.getAttribute('data-empty-focus'));
          if (t) { t.scrollIntoView({ block: 'center' }); t.focus(); }
        });
      }
      document.getElementById('restore-file').addEventListener('change', (e) => {
        const f = e.target.files[0];
        const nm = document.querySelector('.file-picker-name');
        if (nm) { nm.textContent = f ? f.name : (LANG === 'bn' ? 'কোনো ফাইল বেছে নেওয়া হয়নি' : 'No file chosen'); nm.classList.toggle('has-file', !!f); }
      });
      // --- handlers ---
      document.getElementById('btn-morning').onclick = async () => {
        try {
          const d = await api('/api/v2/automation/run-morning', { method: 'POST', body: '{}' });
          document.getElementById('morning-out').textContent = d.outputs.map((o) => o.name + ': ' + o.output).join(' | ') || '—';
          document.getElementById('run-out').innerHTML = d.outputs.map((o) => row('<div class="crd-row-t">' + esc(o.name) + '</div><div class="crd-row-s">' + esc(o.output) + '</div>', '', 'zap', 'amber')).join('');
        } catch (e) { toast(e.message); }
      };
      const bindForm = (id, path, method, build, after) => {
        const f = document.getElementById(id);
        if (!f) return;
        f.addEventListener('submit', async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try { const d = await api(path, { method: method || 'POST', body: JSON.stringify(build(fd)) }); if (after) after(d); else { toast(lt('save')); load(); } }
          catch (err) { toast(err.message); }
        });
      };
      bindForm('rule-form', '/api/v2/automation/rules', 'POST', (fd) => ({ name: fd.get('name'), trigger: fd.get('trigger'), time_of_day: fd.get('time_of_day') || '07:00', action: fd.get('action') }));
      // Job form: try the coordinator's /api/scheduler/jobs first, fall back to the module mirror.
      const jobForm = document.getElementById('job-form');
      jobForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(jobForm);
        let payload = {};
        try { payload = JSON.parse(fd.get('payload') || '{}'); } catch (err) { payload = {}; }
        const body = JSON.stringify({ kind: fd.get('kind'), run_at: fd.get('run_at'), repeat: fd.get('repeat'), payload: payload });
        try { await api('/api/scheduler/jobs', { method: 'POST', body: body }); }
        catch (err) { await api('/api/v2/automation/jobs', { method: 'POST', body: body }); }
        toast(lt('save')); load();
      });
      bindForm('gmail-form', '/api/v2/automation/gmail-draft', 'POST', (fd) => ({ mail_id: fd.get('mail_id') ? parseInt(fd.get('mail_id')) : null, to_name: fd.get('to_name'), text: fd.get('text') }),
        (d) => { document.getElementById('gmail-out').innerHTML = '<p>' + esc(d.draft).replace(/\n/g, '<br>') + '</p><p class="muted">' + esc(d.preview.summary) + '</p>'; });
      bindForm('cal-form', '/api/v2/automation/calendar-check', 'POST', (fd) => ({ event_date: fd.get('event_date'), start_time: fd.get('start_time'), end_time: fd.get('end_time') }),
        (d) => { document.getElementById('cal-out').innerHTML = '<p>' + (d.conflict ? '⚠ conflict: ' + esc(d.clashing.map((c) => c.title).join(', ')) + (d.suggested_start ? ' → try ' + esc(d.suggested_start) : '') : '✓ free') + '</p>'; });
      bindForm('home-form', '/api/v2/automation/home-devices', 'POST', (fd) => ({ name: fd.get('name'), kind: fd.get('kind'), room: fd.get('room') }));
      bindForm('bill-form', '/api/v2/automation/bills', 'POST', (fd) => ({ name: fd.get('name'), amount: parseFloat(fd.get('amount')), due_day: parseInt(fd.get('due_day')), method: fd.get('method') }));
      bindForm('place-form', '/api/v2/automation/places', 'POST', (fd) => ({ name: fd.get('name'), lat: parseFloat(fd.get('lat')), lon: parseFloat(fd.get('lon')), radius_m: parseInt(fd.get('radius_m')), action_text: fd.get('action_text') }));
      bindForm('perm-form', '/api/v2/automation/permissions', 'POST', (fd) => ({ scope: fd.get('scope'), level: fd.get('level'), granted: !!fd.get('granted') }));
      bindForm('fam-form', '/api/v2/automation/family', 'POST', (fd) => ({ member_name: fd.get('member_name'), role: fd.get('role') }));
      bindForm('conn-form', '/api/v2/automation/connections', 'POST', (fd) => ({ name: fd.get('name'), url: fd.get('url'), events: [] }));
      bindForm('sc-form', '/api/v2/automation/shortcuts', 'POST', (fd) => ({ label: fd.get('label'), action: fd.get('action'), target: fd.get('target') }));
      bindForm('rep-form', '/api/v2/automation/reports', 'POST', (fd) => ({ type: fd.get('type'), repeat: fd.get('repeat'), next_run: fd.get('next_run') || null }));
      bindForm('em-form', '/api/v2/automation/emergency', 'PUT', (fd) => ({ trusted_names: fd.get('trusted_names'), location_note: fd.get('location_note'), health_note: fd.get('health_note'), active: !!fd.get('active') }));
      bindForm('widget-form', '/api/v2/automation/widgets', 'PUT', (fd) => ({ widgets: Array.from(document.querySelectorAll('#widget-form input[name=w]:checked')).map((i) => i.value) }));
      const delBind = (attr, path) => {
        view.querySelectorAll('[' + attr + ']').forEach((b) => { b.onclick = async () => {
          if (!confirm(lt('del') + '?')) return;
          await api(path + b.getAttribute(attr), { method: 'DELETE' }); load();
        }; });
      };
      delBind('data-del-rule', '/api/v2/automation/rules/');
      view.querySelectorAll('[data-del-job]').forEach((b) => { b.onclick = async () => {
        if (!confirm(lt('del') + '?')) return;
        try { await api('/api/scheduler/jobs/' + b.dataset.delJob, { method: 'DELETE' }); }
        catch (err) { await api('/api/v2/automation/jobs/' + b.dataset.delJob, { method: 'DELETE' }); }
        load();
      }; });
      delBind('data-del-bill', '/api/v2/automation/bills/');
      delBind('data-del-place', '/api/v2/automation/places/');
      delBind('data-del-perm', '/api/v2/automation/permissions/');
      delBind('data-del-fam', '/api/v2/automation/family/');
      delBind('data-del-conn', '/api/v2/automation/connections/');
      delBind('data-del-sc', '/api/v2/automation/shortcuts/');
      delBind('data-del-rep', '/api/v2/automation/reports/');
      delBind('data-del-home', '/api/v2/automation/home-devices/');
      view.querySelectorAll('[data-run-rule]').forEach((b) => { b.onclick = async () => {
        const d = await api('/api/v2/automation/rules/' + b.dataset.runRule + '/run', { method: 'POST', body: '{}' });
        document.getElementById('run-out').innerHTML = row('<div class="crd-row-t">' + esc(d.output) + '</div>', '', 'zap', 'amber');
      }; });
      view.querySelectorAll('[data-sched-rule]').forEach((b) => { b.onclick = async () => {
        const runAt = prompt(lt('jobRunAt'), '2030-01-01 07:00:00');
        if (!runAt) return;
        await api('/api/v2/automation/rules/' + b.dataset.schedRule + '/schedule', { method: 'POST', body: JSON.stringify({ run_at: runAt, repeat: 'once' }) });
        toast(lt('save')); load();
      }; });
      view.querySelectorAll('[data-approve]').forEach((b) => { b.onclick = async () => {
        await api('/api/v2/automation/approvals/' + b.dataset.approve + '/approve', { method: 'POST', body: '{}' });
        toast(lt('approve')); load();
      }; });
      view.querySelectorAll('[data-reject]').forEach((b) => { b.onclick = async () => {
        await api('/api/v2/automation/approvals/' + b.dataset.reject + '/reject', { method: 'POST', body: '{}' });
        toast(lt('reject')); load();
      }; });
      view.querySelectorAll('[data-ack]').forEach((b) => { b.onclick = async () => {
        await api('/api/v2/automation/alerts/' + b.dataset.ack + '/ack', { method: 'POST', body: '{}' }); load();
      }; });
      view.querySelectorAll('[data-undo]').forEach((b) => { b.onclick = async () => {
        await api('/api/v2/automation/undo/' + b.dataset.undo, { method: 'POST', body: '{}' }); toast(lt('save')); load();
      }; });
      view.querySelectorAll('[data-gen-rep]').forEach((b) => { b.onclick = async () => {
        const d = await api('/api/v2/automation/reports/' + b.dataset.genRep + '/generate', { method: 'POST', body: '{}' });
        toast(d.text.slice(0, 80)); load();
      }; });
      view.querySelectorAll('[data-test-conn]').forEach((b) => { b.onclick = async () => {
        const d = await api('/api/v2/automation/connections/' + b.dataset.testConn + '/test', { method: 'POST', body: '{}' });
        toast(d.status + ': ' + d.detail);
      }; });
      view.querySelectorAll('[data-home-on],[data-home-off]').forEach((b) => { b.onclick = async () => {
        const id = b.dataset.homeOn || b.dataset.homeOff;
        const state = b.dataset.homeOn ? 'on' : 'off';
        const d = await api('/api/v2/automation/home-devices/' + id + '/set', { method: 'POST', body: JSON.stringify({ state: state }) });
        toast(d.preview.summary);
      }; });
      view.querySelectorAll('[data-market]').forEach((b) => { b.onclick = async () => {
        await api('/api/v2/automation/marketplace/' + b.dataset.market + '/toggle', { method: 'POST', body: JSON.stringify({ enabled: b.dataset.on === '1' }) });
        load();
      }; });
      document.getElementById('btn-classify').onclick = async () => {
        const d = await api('/api/v2/automation/transactions/classify', { method: 'POST', body: JSON.stringify({}) });
        document.getElementById('classify-out').innerHTML = d.classified.map((c) => row('<div class="crd-row-t">' + esc(c.title) + '</div><div class="crd-row-s">' + esc(c.old_category) + ' → ' + esc(c.suggested_category) + '</div><div class="crd-chips">' + ckChip(c.suggested_category, 'info') + '</div>', '', 'tag', 'gold')).join('') + d.anomalies.map((a) => '<p class="error-box">' + esc(a.reason) + '</p>').join('');
      };
      document.getElementById('btn-classify-apply').onclick = async () => {
        await api('/api/v2/automation/transactions/classify', { method: 'POST', body: JSON.stringify({ apply: true }) });
        toast(lt('save')); load();
      };
      document.getElementById('btn-bills-due').onclick = async () => {
        const d = await api('/api/v2/automation/bills/due');
        document.getElementById('bills-due-out').innerHTML = d.due.map((b) => row('<div class="crd-row-t">' + esc(b.name) + ' — ' + esc(fmtMoney(b.amount)) + '</div><div class="crd-chips">' + ckChip(String(b.days_left) + 'd', Number(b.days_left) <= 3 ? 'danger' : 'warn') + '</div>', '', 'money', 'gold')).join('') + d.previews.map((p) => '<p class="muted">' + esc(p.summary) + '</p>').join('');
      };
      view.querySelectorAll('[data-sched-bill]').forEach((b) => { b.onclick = async () => {
        const runAt = prompt(lt('jobRunAt') + ' (blank = next 09:00)', '');
        const body = runAt ? { run_at: runAt } : {};
        const d = await api('/api/v2/automation/bills/' + b.dataset.schedBill + '/schedule-reminder', { method: 'POST', body: JSON.stringify(body) });
        toast(lt('save') + ' — ' + (d.job_id ? 'job #' + d.job_id + ' · ' + (d.run_at || '') : ''));
      }; });
      // Sync centre handlers
      const syncOut = () => document.getElementById('sync-out');
      document.getElementById('btn-sync-status').onclick = async () => {
        const d = await api('/api/v2/automation/sync/status');
        syncOut().innerHTML = (d.devices || []).map((x) => row('<div class="crd-row-t">' + esc(x.device) + '</div><div class="crd-row-s">' + esc(x.last_sync || '') + '</div><div class="crd-chips">' + ckChip(x.status || '', x.status === 'ok' ? 'ok' : 'neutral') + '</div>', '', 'phone', 'slate')).join('') || emptyIco('📱', lt('empty'));
      };
      document.getElementById('btn-sync-preview').onclick = async () => {
        const since = document.getElementById('sync-since').value || '2026-01-01';
        const d = await api('/api/v2/automation/sync/preview?since=' + encodeURIComponent(since));
        syncOut().innerHTML = '<p class="muted">' + esc(d.note_en || d.note_bn || '') + '</p>' + (d.changes || []).map((c) => row('<div class="crd-row-t">' + esc(c.summary || c.title || '') + '</div><div class="crd-chips">' + ckChip((c.kind || c.type || '').replace(/_/g, ' '), 'info') + '</div>', '', 'refresh', 'teal')).join('');
      };
      document.getElementById('btn-sync-refresh').onclick = async () => {
        const dev = document.getElementById('sync-device').value.trim() || 'Laptop';
        const d = await api('/api/v2/automation/sync/refresh', { method: 'POST', body: JSON.stringify({ device: dev }) });
        toast(lt('syncRefresh') + ' — ' + dev + ' #' + (d.sync_entry_id || ''));
        load();
      };
      document.getElementById('btn-notif').onclick = async () => {
        const d = await api('/api/v2/automation/notifications');
        syncOut().innerHTML = '<div class="crd-band"><h2>reminders</h2><span class="badge">' + esc(String((d.reminders || []).length)) + '</span></div>' + (d.reminders || []).map((r) => row('<div class="crd-row-t">' + esc(r.title || r.text || '') + '</div>', '', 'bell', 'amber')).join('') + '<div class="crd-band"><h2>alerts</h2><span class="badge">' + esc(String((d.alerts || []).length)) + '</span></div>' + (d.alerts || []).map((a) => row('<div class="crd-row-t">' + esc(a.detail || a.kind || '') + '</div>', '', 'alert', 'rose')).join('');
      };
      // Home routines handlers
      bindForm('routine-form', '/api/v2/automation/home-routines', 'POST', (fd) => ({ name: fd.get('name'), trigger: fd.get('trigger'), remind_time: fd.get('remind_time'), devices: fd.get('device_id') ? [{ device_id: parseInt(fd.get('device_id')), state: fd.get('state') }] : [] }));
      delBind('data-del-routine', '/api/v2/automation/home-routines/');
      view.querySelectorAll('[data-routine-plan]').forEach((b) => { b.onclick = async () => {
        const d = await api('/api/v2/automation/home-routines/' + b.dataset.routinePlan + '/plan', { method: 'POST', body: '{}' });
        document.getElementById('routine-plan-' + b.dataset.routinePlan).innerHTML = (d.plan || []).map((p) => row('<div class="crd-row-t">' + esc(p.device_name || p.device || '') + '</div><div class="crd-row-s">' + esc(p.current || '') + ' → ' + esc(p.desired || '') + '</div><div class="crd-chips">' + (p.would_change ? ckChip('✓', 'ok') : '') + '</div>', '', 'home', 'teal')).join('') + '<p class="muted">' + esc(d.note_en || d.note_bn || '') + '</p>';
      }; });
      view.querySelectorAll('[data-routine-sched]').forEach((b) => { b.onclick = async () => {
        const runAt = prompt(lt('jobRunAt'), '2026-12-01 22:30:00');
        if (!runAt) return;
        const d = await api('/api/v2/automation/home-routines/' + b.dataset.routineSched + '/schedule-reminder', { method: 'POST', body: JSON.stringify({ run_at: runAt, repeat: 'daily' }) });
        toast(lt('save') + ' — job #' + (d.job_id || ''));
      }; });
      // SMS parse & apply handlers
      document.getElementById('btn-auto-sms-parse').onclick = async () => {
        const text = document.getElementById('auto-sms').value.trim();
        if (!text) return;
        const d = await api('/api/v2/automation/sms/parse', { method: 'POST', body: JSON.stringify({ text: text }) });
        document.getElementById('auto-sms-out').innerHTML = '<div class="crd-chips">' + (d.suggested_category ? ckChip(d.suggested_category, 'info') : '') + (d.suggested_action ? ckChip(d.suggested_action.replace(/_/g, ' '), 'ok') : '') + (d.due_date ? ckChip(d.due_date, 'neutral') : '') + (d.limit_alert ? ckChip(d.limit_alert, 'warn') : '') + '</div><p class="muted">' + esc(d.preview ? d.preview.summary : (d.note_en || '')) + '</p>';
      };
      document.getElementById('btn-auto-sms-apply').onclick = async () => {
        const text = document.getElementById('auto-sms').value.trim();
        if (!text) return;
        const d = await api('/api/v2/automation/sms/apply', { method: 'POST', body: JSON.stringify({ text: text }) });
        toast(lt('save') + ' — ' + (d.saved || d.kind || ''));
        load();
      };
      document.getElementById('btn-loc').onclick = async () => {
        if (!navigator.geolocation) { toast('no geolocation'); return; }
        navigator.geolocation.getCurrentPosition(async (pos) => {
          const d = await api('/api/v2/automation/location-check', { method: 'POST', body: JSON.stringify({ lat: pos.coords.latitude, lon: pos.coords.longitude }) });
          document.getElementById('loc-out').innerHTML = d.matches.map((m) => row('<div class="crd-row-t">' + esc(m.name) + '</div><div class="crd-row-s">' + esc(m.action_text) + '</div><div class="crd-chips">' + ckChip(String(m.distance_m) + 'm', 'info') + '</div>', '', 'pin', 'rose')).join('') || emptyIco('📍', lt('empty'));
        }, () => toast('location denied'));
      };
      document.getElementById('btn-scan').onclick = async () => {
        const d = await api('/api/v2/automation/security-scan', { method: 'POST', body: '{}' });
        document.getElementById('scan-out').textContent = 'new alerts: ' + d.new_alerts;
        load();
      };
      document.getElementById('btn-widget').onclick = async () => {
        const d = await api('/api/v2/automation/widget-data');
        document.getElementById('widget-out').innerHTML = '<div class="crd-stats">' + ckStat(d.pending_approvals || 0, lt('approvals'), 'en') + ckStat((d.today_tasks || []).length, lt('actTasks'), 'en') + '</div>'
          + (d.next_event ? row('<div class="crd-row-t">' + esc(d.next_event.title) + '</div><div class="crd-row-s">' + esc(d.next_event.event_date) + ' ' + esc(d.next_event.start_time || '') + '</div>', '', 'calendar', 'teal') : '')
          + (d.today_tasks || []).map((x) => row('<div class="crd-row-t">' + esc(x.title) + '</div><div class="crd-row-s">' + esc(x.due_at || '') + '</div>', '', 'checkCircle', 'green')).join('')
          + '<div class="crd-chips">' + (d.shortcuts || []).map((x) => ckChip(x.label, 'info')).join('') + '</div>';
      };
      document.getElementById('btn-em-activate').onclick = async () => {
        const d = await api('/api/v2/automation/emergency/activate', { method: 'POST', body: '{}' });
        document.getElementById('em-out').innerHTML = '<p>' + esc(d.message) + '</p><p class="muted">' + esc(d.preview.summary) + '</p>';
      };
      document.getElementById('btn-search').onclick = async () => {
        const q = document.getElementById('q').value.trim();
        if (!q) return;
        const d = await api('/api/v2/automation/search?q=' + encodeURIComponent(q));
        const r = d.results;
        let out = '';
        Object.keys(r).forEach((k) => {
          if (k === 'note_en') return;
          out += '<div class="crd-band"><h2>' + esc(k.replace(/_/g, ' ')) + '</h2><span class="badge">' + esc(String(r[k].length)) + '</span></div>' + (r[k].length ? r[k].map((x) => row('<div class="crd-row-t">' + esc(x.title || x.name || x.body || x.doc_type || '') + '</div>', '', 'search', 'slate')).join('') : '<p class="muted">—</p>');
        });
        document.getElementById('search-out').innerHTML = out || emptyIco('🔍', lt('empty'));
      };
      document.getElementById('btn-backup').onclick = async () => {
        const d = await api('/api/v2/automation/backup');
        const blob = new Blob([JSON.stringify(d.backup, null, 2)], { type: 'application/json' });
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob); a.download = 'personal-ai-backup.json'; a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      };
      document.getElementById('btn-restore').onclick = async () => {
        const f = document.getElementById('restore-file').files[0];
        if (!f) { toast(lt('restoreHint')); return; }
        try {
          const data = JSON.parse(await f.text());
          const d = await api('/api/v2/automation/restore', { method: 'POST', body: JSON.stringify({ backup: data }) });
          document.getElementById('restore-msg').textContent = Object.keys(d.restored || {}).map((k) => k.replace(/_/g, ' ') + ': ' + d.restored[k]).join(' · ');
          load();
        } catch (e) { document.getElementById('restore-msg').textContent = e.message; }
      };
    }
    await load();
  }
};
