'use strict';
/* Zero-touch — Feature 1: Morning briefing (UI only).
   Feature 2 (deadline watcher, UI only) is appended at the end of
   this file: a "deadlines" section registered with registerSection,
   rendering from GET /api/v2/zerotouch-daily/deadlines, with a
   "Rescan mail" button posting to .../deadlines/scan.
   Feature 3 (auto study plan, UI only) is appended after Feature 2:
   a "plan" section registered with registerSection, rendering
   day-by-day from GET /api/v2/zerotouch-daily/plan, with a
   "Rebuild plan" button posting to .../plan/rebuild and checkboxes
   posting to .../plan/done.
   Feature 4 (bill tracker, UI only) is appended after Feature 3:
   a "bills" section registered with registerSection, rendering
   unpaid-then-paid from GET /api/v2/zerotouch-mail/bills, with a
   "Scan mail for bills" button posting to .../bills/scan and a
   "Mark as paid" button per unpaid row posting to
   .../bills/{id}/paid. The app never pays: marking paid only
   records that the user paid it himself, outside the app.
   Feature 5 (auto expense log, UI only) is appended after
   Feature 4: an "expenses" section registered with registerSection,
   rendering a hand-built SVG bar chart from
   GET /api/v2/zerotouch-mail/expenses/summary?months=6 and the
   selected month's breakdown from
   GET /api/v2/zerotouch-mail/expenses?month=YYYY-MM, with
   previous/next month navigation.
   Feature 6 (inbox auto-organize, UI only) is appended after
   Feature 5: an "organize" section registered with registerSection,
   rendering category tabs (All, Assignment, Bill, Interview, Offer,
   General) with counts from
   GET /api/v2/zerotouch-mail/organize?category=...&limit=50&offset=0
   and the mail list (sender, subject, received date, category chip,
   snippet), with a "Scan inbox" button posting to
   .../organize/scan and a "Load more" button paging with offset.
   Feature 7 (opportunity watcher, UI only) is appended after
   Feature 6: an "opportunities" section registered with
   registerSection, rendering type tabs (All, Interview,
   Scholarship, Job) with counts from
   GET /api/v2/zerotouch-mail/opportunities?type=...&limit=50&offset=0
   and the opportunity list (subject, sender, received date, type
   chip, snippet), with a "Scan for opportunities" button posting
   to .../opportunities/scan and a "Load more" button paging with
   offset. The scan result note survives the post-scan reload via
   the keepNote pattern introduced by the Feature 6 fix.
   Feature 8 (weather alert, UI only) is appended after Feature 7:
   a "weather-alert" section registered with registerSection,
   rendering tomorrow's rain alert from
   GET /api/v2/zerotouch-daily/weather-alert (weather_alert: {date,
   will_rain, probability, expected_mm, summary, checked_at}), with
   a "Check now" button posting to
   .../weather-alert/check and a result note that survives the
   post-check reload via the keepNote pattern from Features 6/7.
   Feature 9 (news digest + birthdays, UI only) is appended after
   Feature 8: a "news-digest" section registered with
   registerSection, rendering today's headlines from
   GET /api/v2/zerotouch-daily/news?date=YYYY-MM-DD with a
   "Refresh" button, and a "birthdays" section registered with
   registerSection, rendering upcoming + all birthdays from
   GET /api/v2/zerotouch-daily/birthdays, with an add form posting
   to POST .../birthdays and a delete (×) button per birthday
   deleting via DELETE .../birthdays/{id}. The add/delete result
   notes survive the post-action reload via the keepNote pattern
   from Features 6–8. Birthdays come only from Shuvro's own input
   — the app has no other source for them.
   Renders the daily briefing from GET /api/v2/zerotouch-daily/briefing
   (POST .../briefing/refresh for the Refresh button). Every number,
   title and line on screen comes from that API response; when the API
   says a block is empty or unavailable, an honest empty state is shown
   — never filler, never invented data. No action here sends, pays,
   posts or deletes anything.
   Conventions follow app/static/v2/weather.js exactly: a window.V2PAGES
   entry with bn/en group + title, a local L dictionary with lt(k) using
   the global LANG, the global esc() for every value rendered, and the
   global api() client for fetches. The CSS lives in
   app/static/ui-redesign/zerotouch.css (scoped .zt-* classes).
   SECTION REGISTRY (features 2–9): extra sections append themselves
   with ZEROTOUCH.registerSection(id, renderFn). renderFn(briefing, ctx)
   returns an already-escaped HTML string (or '' to render nothing) and
   is appended after the core briefing cards, in registration order.
   ctx exposes {esc, lt, LANG, fmtDue, isOverdue}. */
window.V2PAGES = window.V2PAGES || {};
window.ZEROTOUCH = window.ZEROTOUCH || {};
window.ZEROTOUCH.sections = window.ZEROTOUCH.sections || {};
/* Registry as an ordered list, keyed by id so a double registration
   (e.g. the script loading twice) never duplicates a section. */
window.ZEROTOUCH._sectionList = window.ZEROTOUCH._sectionList || [];
window.ZEROTOUCH.registerSection = function (id, renderFn) {
  if (!id || typeof renderFn !== 'function') return;
  if (window.ZEROTOUCH._sectionList.some(function (s) { return s.id === id; })) return;
  window.ZEROTOUCH._sectionList.push({ id: id, render: renderFn });
};

window.V2PAGES['zerotouch'] = {
  group_bn: 'জিরো-টাচ', group_en: 'Zero-touch',
  title_bn: 'সকালের ব্রিফিং', title_en: 'Morning briefing', icon: '☀',
  render: async function (parts) {
    const view = document.getElementById('view');
    const opts = {};
    /* Optional date deep-link: #/v2/zerotouch/2026-12-06 */
    if (parts && parts[0] && /^\d{4}-\d{2}-\d{2}$/.test(parts[0])) opts.date = parts[0];
    await window.ZEROTOUCH.renderBriefing(view, opts);
  }
};

/* ================= language (local dict, weather.js pattern) ================= */
const ZT_L = {
  bn: {
    title: 'সকালের ব্রিফিং',
    sub: 'আজকের ডেডলাইন, জরুরি মেইল, আবহাওয়া আর খবর — সব এক জায়গায়।',
    refresh: 'আবার আনুন', loading: 'ব্রিফিং আনা হচ্ছে…',
    deadlinesToday: 'আজকের ডেডলাইন', comingUp: 'পরের ৭ দিন',
    urgentMail: 'জরুরি মেইল', weather: 'আবহাওয়া', news: 'খবর',
    noDeadlines: 'আজ কোনো ডেডলাইন নেই',
    noComingUp: 'পরের ৭ দিনে কিছু নেই',
    noMail: 'কোনো জরুরি মেইল নেই',
    noWeather: 'আবহাওয়ার তথ্য এখন পাওয়া যাচ্ছে না',
    noNews: 'এই মুহূর্তে কোনো খবর নেই',
    overdue: 'সময় পার', loadError: 'ব্রিফিং আনা যায়নি। আবার চেষ্টা করুন।',
    retry: 'আবার চেষ্টা করুন', source: 'উৎস',
    /* Feature 2: deadline watcher */
    deadlines: 'ডেডলাইন', rescanMail: 'মেইল আবার স্ক্যান করুন',
    scanning: 'স্ক্যান করা হচ্ছে…', loadingDeadlines: 'ডেডলাইন আনা হচ্ছে…',
    noDeadlinesAll: 'কোনো ডেডলাইন নেই',
    today: 'আজ', next7: 'পরের ৭ দিন', later: 'পরে',
    deadlinesLoadError: 'ডেডলাইন আনা যায়নি। আবার চেষ্টা করুন।',
    scanError: 'মেইল স্ক্যান করা যায়নি। আবার চেষ্টা করুন।',
    sourceReminder: 'রিমাইন্ডার', sourceExam: 'পরীক্ষা',
    sourceMail: 'মেইল', sourceBill: 'বিল',
    /* Feature 3: auto study plan */
    plan: 'পড়ার পরিকল্পনা', rebuildPlan: 'পরিকল্পনা আবার তৈরি করুন',
    rebuilding: 'তৈরি করা হচ্ছে…', loadingPlan: 'পরিকল্পনা আনা হচ্ছে…',
    noPlan: 'এখনো কোনো পড়ার পরিকল্পনা নেই — একটি ডেডলাইন যোগ করলে এখানে আসবে',
    planRebuilt: 'পরিকল্পনা আবার তৈরি হয়েছে', planUnchanged: 'পরিকল্পনা অপরিবর্তিত আছে',
    planLoadError: 'পরিকল্পনা আনা যায়নি। আবার চেষ্টা করুন।',
    planDoneError: 'অবস্থা বদলানো যায়নি। আবার চেষ্টা করুন।',
    rebuildError: 'পরিকল্পনা আবার তৈরি করা যায়নি। আবার চেষ্টা করুন।',
    dailyTarget: 'দৈনিক লক্ষ্য', minUnit: 'মিনিট', overTarget: 'লক্ষ্যের বেশি',
    /* Feature 4: bill tracker */
    bills: 'বিল', scanBills: 'মেইলে বিল খুঁজুন',
    loadingBills: 'বিল আনা হচ্ছে…',
    noBills: 'কোনো বিল পাওয়া যায়নি — বিলের মেইল এলে এখানে আসবে',
    billsLoadError: 'বিল আনা যায়নি। আবার চেষ্টা করুন।',
    scanBillsError: 'মেইল স্ক্যান করা যায়নি। আবার চেষ্টা করুন।',
    markPaidError: 'পরিশোধিত হিসেবে চিহ্নিত করা যায়নি। আবার চেষ্টা করুন।',
    markPaid: 'পরিশোধিত হিসেবে চিহ্নিত করুন',
    unpaid: 'বাকি', paid: 'পরিশোধিত',
    noDueDate: 'কোনো শেষ তারিখ নেই', amountNotStated: 'পরিমাণ উল্লেখ নেই',
    billsNote: 'পেমেন্ট আপনি নিজে করেন — এখানে শুধু রেকর্ড থাকে',
    /* Feature 5: auto expense log */
    expenses: 'খরচের হিসাব',
    loadingExpenses: 'খরচ আনা হচ্ছে…',
    noExpensesMonth: 'এই মাসে কোনো খরচ নেই',
    noExpenses6m: 'গত ৬ মাসে কোনো খরচ নেই',
    expensesLoadError: 'খরচ আনা যায়নি। আবার চেষ্টা করুন।',
    expBills: 'বিল মোট', expExpenses: 'খরচ মোট',
    expReceipts: 'রসিদ মোট', expGrand: 'সর্বমোট',
    byCategory: 'ধরন অনুযায়ী',
    prevMonth: 'আগের মাস', nextMonth: 'পরের মাস',
    /* Feature 6: inbox auto-organize */
    organize: 'ইনবক্স', scanInbox: 'ইনবক্স স্ক্যান করুন',
    loadingOrganize: 'মেইল আনা হচ্ছে…',
    noMailsAll: 'এখনো কোনো মেইল নেই — ইনবক্স সাজাতে Gmail সংযুক্ত করুন',
    noOrgAssignment: 'এখনো কোনো অ্যাসাইনমেন্ট মেইল নেই',
    noOrgBill: 'এখনো কোনো বিল মেইল নেই',
    noOrgInterview: 'এখনো কোনো ইন্টারভিউ মেইল নেই',
    noOrgOffer: 'এখনো কোনো অফার মেইল নেই',
    noOrgGeneral: 'এখনো কোনো সাধারণ মেইল নেই',
    organizeLoadError: 'মেইল আনা যায়নি। আবার চেষ্টা করুন।',
    scanOrganizeError: 'ইনবক্স স্ক্যান করা যায়নি। আবার চেষ্টা করুন।',
    organizeNote: 'মেইল এই ডিভাইসেই স্বয়ংক্রিয়ভাবে সাজানো হয়; কিছু পাঠানো বা মোছা হয় না',
    catAll: 'সব', catAssignment: 'অ্যাসাইনমেন্ট', catBill: 'বিল',
    catInterview: 'ইন্টারভিউ', catOffer: 'অফার', catGeneral: 'সাধারণ',
    loadMore: 'আরও দেখুন', loadingMore: 'আনা হচ্ছে…',
    /* Feature 7: opportunity watcher */
    opportunities: 'সুযোগ', scanOpps: 'সুযোগ খুঁজুন',
    loadingOpps: 'সুযোগ আনা হচ্ছে…',
    noOppsAll: 'এখনো কোনো সুযোগ নেই — Gmail সংযুক্ত করুন; নতুন ইন্টারভিউ, বৃত্তি বা চাকরির মেইল এখানে আসবে',
    noOppInterview: 'এখনো কোনো ইন্টারভিউ কল নেই',
    noOppScholarship: 'এখনো কোনো বৃত্তির সুযোগ নেই',
    noOppJob: 'এখনো কোনো চাকরির সুযোগ নেই',
    oppsLoadError: 'সুযোগ আনা যায়নি। আবার চেষ্টা করুন।',
    scanOppsError: 'মেইল স্ক্যান করা যায়নি। আবার চেষ্টা করুন।',
    oppsNote: 'নতুন সুযোগগুলো এখানে স্বয়ংক্রিয়ভাবে আসে; প্রতিটি নতুন সুযোগের জন্য আপনি নোটিফিকেশনও পাবেন',
    typeAll: 'সব', typeInterview: 'ইন্টারভিউ',
    typeScholarship: 'বৃত্তি', typeJob: 'চাকরি',
    /* Feature 8: weather alert */
    weatherAlert: 'আবহাওয়ার সতর্কতা', checkWeather: 'এখনই দেখুন',
    checkingWeather: 'দেখা হচ্ছে…', loadingWeatherAlert: 'আবহাওয়ার সতর্কতা আনা হচ্ছে…',
    weatherUnavailable: 'আবহাওয়ার তথ্য এখন পাওয়া যাচ্ছে না — পরে আবার চেষ্টা করুন',
    checkWeatherError: 'আবহাওয়া দেখা যায়নি। আবার চেষ্টা করুন।',
    weatherAlertNote: 'প্রতি সন্ধ্যায় Open-Meteo থেকে ঢাকার জন্য দেখা হয়; বৃষ্টির আগের সন্ধ্যায় আপনি নোটিফিকেশন পাবেন',
    rainExpected: 'বৃষ্টি হবে', noRain: 'বৃষ্টি হবে না',
    tomorrow: 'আগামীকাল', rainChance: 'বৃষ্টির সম্ভাবনা', expectedRain: 'প্রত্যাশিত বৃষ্টি',
    checkedAt: 'শেষ দেখা',
    checkRainNotified: 'দেখা হয়েছে — আগামীকাল বৃষ্টি হবে, নোটিফিকেশন পাঠানো হয়েছে',
    checkRain: 'দেখা হয়েছে — আগামীকাল বৃষ্টি হবে',
    checkNoRain: 'দেখা হয়েছে — আগামীকাল বৃষ্টি হবে না',
    checkAlreadyNotified: 'দেখা হয়েছে — আগামীকালের জন্য ইতিমধ্যে নোটিফিকেশন দেওয়া হয়েছে',
    /* Feature 9: news digest + birthdays */
    newsDigest: 'খবরের সারাংশ', loadingNews: 'খবর আনা হচ্ছে…',
    newsUnavailable: 'খবর এখন পাওয়া যাচ্ছে না — পরে আবার চেষ্টা করুন',
    noNewsToday: 'আজকের কোনো খবর এখনো নেই',
    newsSources: 'প্রথম আলো ও বিবিসি বাংলা থেকে',
    birthdays: 'জন্মদিন', loadingBirthdays: 'জন্মদিন আনা হচ্ছে…',
    birthdaysLoadError: 'জন্মদিন আনা যায়নি। আবার চেষ্টা করুন।',
    noBirthdays: 'এখনো কোনো জন্মদিন যোগ করা হয়নি — ৭ দিন ও ১ দিন আগে রিমাইন্ডার পেতে একটি যোগ করুন',
    birthdaysNote: 'প্রতিটি জন্মদিনের ৭ দিন ও ১ দিন আগে এবং সেদিন রিমাইন্ডার আসে',
    upcoming: 'আসন্ন', allBirthdays: 'সব জন্মদিন',
    addBirthday: 'জন্মদিন যোগ করুন',
    bdayName: 'নাম', bdayMonth: 'মাস', bdayDay: 'দিন', bdayYear: 'বছর (ঐচ্ছিক)',
    bdayNameRequired: 'নাম দিন',
    bdayInvalidDay: 'এই মাসের জন্য দিনটি সঠিক নয়',
    bdayInvalidYear: 'বছর ১৯০০ থেকে এই বছরের মধ্যে হতে হবে',
    birthdayDeleted: 'জন্মদিন মুছে ফেলা হয়েছে',
    deleteBirthday: 'মুছুন'
  },
  en: {
    title: 'Morning briefing',
    sub: 'Today\u2019s deadlines, urgent mail, weather and news — all in one place.',
    refresh: 'Refresh', loading: 'Loading briefing…',
    deadlinesToday: 'Deadlines today', comingUp: 'Coming up',
    urgentMail: 'Urgent mail', weather: 'Weather', news: 'News',
    noDeadlines: 'No deadlines today',
    noComingUp: 'Nothing coming up in the next 7 days',
    noMail: 'No urgent mail',
    noWeather: 'Weather unavailable right now',
    noNews: 'No news right now',
    overdue: 'Overdue', loadError: 'Could not load the briefing. Please try again.',
    retry: 'Try again', source: 'Source',
    /* Feature 2: deadline watcher */
    deadlines: 'Deadlines', rescanMail: 'Rescan mail',
    scanning: 'Scanning…', loadingDeadlines: 'Loading deadlines…',
    noDeadlinesAll: 'No deadlines',
    today: 'Today', next7: 'Next 7 days', later: 'Later',
    deadlinesLoadError: 'Could not load deadlines. Please try again.',
    scanError: 'Could not scan mail. Please try again.',
    sourceReminder: 'Reminder', sourceExam: 'Exam',
    sourceMail: 'Mail', sourceBill: 'Bill',
    /* Feature 3: auto study plan */
    plan: 'Study plan', rebuildPlan: 'Rebuild plan',
    rebuilding: 'Rebuilding…', loadingPlan: 'Loading plan…',
    noPlan: 'No study plan yet — add a deadline and it will appear here',
    planRebuilt: 'Plan rebuilt', planUnchanged: 'Plan unchanged',
    planLoadError: 'Could not load the study plan. Please try again.',
    planDoneError: 'Could not update the session. Please try again.',
    rebuildError: 'Could not rebuild the plan. Please try again.',
    dailyTarget: 'Daily target', minUnit: 'min', overTarget: 'Over target',
    /* Feature 4: bill tracker */
    bills: 'Bills', scanBills: 'Scan mail for bills',
    loadingBills: 'Loading bills…',
    noBills: 'No bills found — bill mails will appear here',
    billsLoadError: 'Could not load bills. Please try again.',
    scanBillsError: 'Could not scan mail. Please try again.',
    markPaidError: 'Could not mark the bill as paid. Please try again.',
    markPaid: 'Mark as paid',
    unpaid: 'Unpaid', paid: 'Paid',
    noDueDate: 'No due date', amountNotStated: 'Amount not stated',
    billsNote: 'Payment itself is done by you, outside the app',
    /* Feature 5: auto expense log */
    expenses: 'Expense log',
    loadingExpenses: 'Loading expenses…',
    noExpensesMonth: 'No expenses this month',
    noExpenses6m: 'No expenses in the last 6 months',
    expensesLoadError: 'Could not load expenses. Please try again.',
    expBills: 'Bills total', expExpenses: 'Expenses total',
    expReceipts: 'Receipts total', expGrand: 'Grand total',
    byCategory: 'By category',
    prevMonth: 'Previous month', nextMonth: 'Next month',
    /* Feature 6: inbox auto-organize */
    organize: 'Inbox', scanInbox: 'Scan inbox',
    loadingOrganize: 'Loading mails…',
    noMailsAll: 'No mails yet — connect Gmail to organise your inbox',
    noOrgAssignment: 'No assignment mails yet',
    noOrgBill: 'No bill mails yet',
    noOrgInterview: 'No interview mails yet',
    noOrgOffer: 'No offer mails yet',
    noOrgGeneral: 'No general mails yet',
    organizeLoadError: 'Could not load mails. Please try again.',
    scanOrganizeError: 'Could not scan the inbox. Please try again.',
    organizeNote: 'Mails are sorted automatically on this device; nothing is sent or deleted',
    catAll: 'All', catAssignment: 'Assignment', catBill: 'Bill',
    catInterview: 'Interview', catOffer: 'Offer', catGeneral: 'General',
    loadMore: 'Load more', loadingMore: 'Loading…',
    /* Feature 7: opportunity watcher */
    opportunities: 'Opportunities', scanOpps: 'Scan for opportunities',
    loadingOpps: 'Loading opportunities…',
    noOppsAll: 'No opportunities yet — connect Gmail and new interview, scholarship or job mails will appear here',
    noOppInterview: 'No interview calls yet',
    noOppScholarship: 'No scholarship offers yet',
    noOppJob: 'No job offers yet',
    oppsLoadError: 'Could not load opportunities. Please try again.',
    scanOppsError: 'Could not scan mail. Please try again.',
    oppsNote: 'New opportunities are listed here automatically; you will also get a notification for each new one',
    typeAll: 'All', typeInterview: 'Interview',
    typeScholarship: 'Scholarship', typeJob: 'Job',
    /* Feature 8: weather alert */
    weatherAlert: 'Weather alert', checkWeather: 'Check now',
    checkingWeather: 'Checking…', loadingWeatherAlert: 'Loading weather alert…',
    weatherUnavailable: 'Weather unavailable right now — try again later',
    checkWeatherError: 'Could not check the weather. Please try again.',
    weatherAlertNote: 'Checked every evening from Open-Meteo for Dhaka; you\u2019ll get a notification the evening before rain',
    rainExpected: 'Rain expected', noRain: 'No rain',
    tomorrow: 'Tomorrow', rainChance: 'Chance of rain', expectedRain: 'Expected rain',
    checkedAt: 'Checked at',
    checkRainNotified: 'Checked — rain expected tomorrow, notification sent',
    checkRain: 'Checked — rain expected tomorrow',
    checkNoRain: 'Checked — no rain tomorrow',
    checkAlreadyNotified: 'Checked — already notified for tomorrow',
    /* Feature 9: news digest + birthdays */
    newsDigest: 'News digest', loadingNews: 'Loading news…',
    newsUnavailable: 'News unavailable right now — try again later',
    noNewsToday: 'No news items for today yet',
    newsSources: 'From Prothom Alo and BBC Bangla',
    birthdays: 'Birthdays', loadingBirthdays: 'Loading birthdays…',
    birthdaysLoadError: 'Could not load birthdays. Please try again.',
    noBirthdays: 'No birthdays added yet — add one to get a reminder 7 days and 1 day before',
    birthdaysNote: 'Reminders come 7 days and 1 day before each birthday, and on the day',
    upcoming: 'Upcoming', allBirthdays: 'All birthdays',
    addBirthday: 'Add birthday',
    bdayName: 'Name', bdayMonth: 'Month', bdayDay: 'Day', bdayYear: 'Year (optional)',
    bdayNameRequired: 'Please enter a name',
    bdayInvalidDay: 'That day is not valid for this month',
    bdayInvalidYear: 'Year must be between 1900 and this year',
    birthdayDeleted: 'Birthday removed',
    deleteBirthday: 'Delete'
  }
};
const ztLt = (k) => (ZT_L[LANG] || ZT_L.en)[k] || k;
/* Locale is read per render (not captured at load): the user can switch
   language after this script first loads, exactly as weather.js does. */
const ztLoc = () => (LANG === 'bn' ? 'bn-BD' : 'en-GB');

/* ================= helpers ================= */
/* A due value is either a date (YYYY-MM-DD) or a datetime. Date-only
   values render as a date; datetimes render with the time as well.
   Unparseable values are returned as-is (escaped by the caller). */
function ztFmtDue(raw) {
  if (raw === null || raw === undefined || raw === '') return '';
  const s = String(raw);
  const d = new Date(s.length <= 10 ? s + 'T00:00:00' : s);
  if (isNaN(d.getTime())) return s;
  if (s.length <= 10) return d.toLocaleDateString(ztLoc(), { weekday: 'short', day: 'numeric', month: 'short' });
  return d.toLocaleString(ztLoc(), { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
}
/* Overdue only when the due moment has actually passed: a date-only
   value is overdue only once its whole day is over. */
function ztIsOverdue(raw) {
  if (raw === null || raw === undefined || raw === '') return false;
  const s = String(raw);
  const d = new Date(s.length <= 10 ? s + 'T00:00:00' : s);
  if (isNaN(d.getTime())) return false;
  if (s.length <= 10) {
    const today = new Date(); today.setHours(0, 0, 0, 0);
    return d.getTime() < today.getTime();
  }
  return d.getTime() < Date.now();
}
function ztFmtDateLong(isoDate) {
  if (!isoDate) return '';
  const d = new Date(String(isoDate) + 'T00:00:00');
  if (isNaN(d.getTime())) return String(isoDate);
  return d.toLocaleDateString(ztLoc(), { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
}
const ztCtx = { esc: esc, lt: ztLt, fmtDue: ztFmtDue, isOverdue: ztIsOverdue };
/* LANG is read live (getter), not snapshotted at load, for the same
   language-switch reason as ztLoc() above. */
Object.defineProperty(ztCtx, 'LANG', { get: function () { return LANG; }, enumerable: true });

/* ================= fetch ================= */
async function ztFetchBriefing(opts, useRefresh) {
  if (useRefresh) {
    return api('/api/v2/zerotouch-daily/briefing/refresh', { method: 'POST', body: '{}' });
  }
  const q = opts && opts.date ? '?date=' + encodeURIComponent(opts.date) : '';
  return api('/api/v2/zerotouch-daily/briefing' + q);
}

/* ================= section renderers (core briefing cards) ================= */
function ztDeadlineRows(list) {
  if (!list || !list.length) return '<p class="zt-empty">' + esc(ztLt('noDeadlines')) + '</p>';
  return '<ul class="zt-list">' + list.map(function (x) {
    const overdue = ztIsOverdue(x.due);
    return '<li class="zt-row' + (overdue ? ' zt-overdue' : '') + '">'
      + '<div class="zt-row-main"><div class="zt-row-t">' + esc(x.title || '') + '</div>'
      + '<div class="zt-row-s">' + esc(ztFmtDue(x.due))
      + (x.source ? ' · ' + esc(ztLt('source')) + ': ' + esc(x.source) : '') + '</div></div>'
      + (overdue ? '<span class="zt-chip zt-chip-overdue">' + esc(ztLt('overdue')) + '</span>' : '')
      + '</li>';
  }).join('') + '</ul>';
}
function ztComingUpRows(list) {
  if (!list || !list.length) return '<p class="zt-empty">' + esc(ztLt('noComingUp')) + '</p>';
  return '<ul class="zt-list">' + list.map(function (x) {
    return '<li class="zt-row">'
      + '<div class="zt-row-main"><div class="zt-row-t">' + esc(x.title || '') + '</div>'
      + '<div class="zt-row-s">' + esc(ztFmtDue(x.due))
      + (x.source ? ' · ' + esc(ztLt('source')) + ': ' + esc(x.source) : '') + '</div></div>'
      + '</li>';
  }).join('') + '</ul>';
}
function ztMailRows(list) {
  if (!list || !list.length) return '<p class="zt-empty">' + esc(ztLt('noMail')) + '</p>';
  return '<ul class="zt-list">' + list.map(function (m) {
    return '<li class="zt-row"><div class="zt-row-main">'
      + '<div class="zt-row-t">' + esc(m.sender || '') + ' — ' + esc(m.subject || '') + '</div>'
      + '<div class="zt-row-s">' + esc(ztFmtDue(m.date))
      + (m.category ? ' · ' + esc(m.category) : '') + '</div></div></li>';
  }).join('') + '</ul>';
}
function ztWeatherBlock(w) {
  if (!w) return '<p class="zt-empty">' + esc(ztLt('noWeather')) + '</p>';
  const temp = (w.temp === null || w.temp === undefined || w.temp === '') ? '—' : String(w.temp);
  return '<div class="zt-weather"><span class="zt-temp">' + esc(temp) + '°C</span>'
    + '<span class="zt-cond">' + esc(w.condition || '') + '</span></div>';
}
function ztNewsBlock(list) {
  if (!list || !list.length) return '<p class="zt-empty">' + esc(ztLt('noNews')) + '</p>';
  return '<ul class="zt-list zt-news">' + list.map(function (n) {
    const title = esc(n.title || '');
    if (n.link) return '<li class="zt-row"><a class="zt-news-link" href="' + esc(n.link) + '" target="_blank" rel="noopener">' + title + '</a></li>';
    return '<li class="zt-row"><span>' + title + '</span></li>';
  }).join('') + '</ul>';
}

/* ================= main render ================= */
/* renderBriefing(container, opts): fetches the briefing and renders it
   into container. opts: {date?: 'YYYY-MM-DD', compact?: boolean}.
   compact (dashboard card) omits the page head — the card head is
   supplied by the dashboard mount instead. */
async function ztRenderBriefing(container, opts, useRefresh) {
  opts = opts || {};
  const compact = !!opts.compact;
  const wrapCls = 'zt-wrap' + (compact ? ' zt-compact' : '');
  container.innerHTML = '<div class="' + wrapCls + '"><p class="empty">' + esc(ztLt('loading')) + '</p></div>';
  let data;
  try {
    data = await ztFetchBriefing(opts, !!useRefresh);
  } catch (e) {
    container.innerHTML = '<div class="' + wrapCls + '">'
      + '<div class="zt-error"><p>' + esc(ztLt('loadError')) + '</p>'
      + '<button type="button" class="btn btn-primary zt-retry" id="zt-retry">' + esc(ztLt('retry')) + '</button></div></div>';
    const rb = document.getElementById('zt-retry');
    if (rb) rb.addEventListener('click', function () { ztRenderBriefing(container, opts); });
    return;
  }
  const b = (data && data.briefing) || {};
  const head = compact ? ''
    : '<div class="page-head"><h1>' + esc(ztLt('title')) + '</h1><p>' + esc(window.__brandFull ? window.__brandFull() + ' · ' : '') + esc(ztLt('sub')) + '</p></div>';
  const dateLine = b.date
    ? '<div class="zt-date"><span class="zt-date-text">' + esc(ztFmtDateLong(b.date)) + '</span>'
      + '<button type="button" class="btn btn-outline zt-refresh" id="zt-refresh">↻ ' + esc(ztLt('refresh')) + '</button></div>'
    : '';
  let html = '<div class="' + wrapCls + '">' + head + dateLine
    + '<div class="zt-grid">'
    + '<section class="zt-card"><h3>' + esc(ztLt('deadlinesToday')) + '</h3>' + ztDeadlineRows(b.deadlines_today) + '</section>'
    + '<section class="zt-card"><h3>' + esc(ztLt('comingUp')) + '</h3>' + ztComingUpRows(b.deadlines_soon) + '</section>'
    + '<section class="zt-card"><h3>' + esc(ztLt('urgentMail')) + '</h3>' + ztMailRows(b.urgent_mails) + '</section>'
    + '<section class="zt-card"><h3>' + esc(ztLt('weather')) + '</h3>' + ztWeatherBlock(b.weather) + '</section>'
    + '<section class="zt-card zt-card-wide"><h3>' + esc(ztLt('news')) + '</h3>' + ztNewsBlock(b.news) + '</section>'
    + '</div>';
  /* Extra sections (features 2–9) append here, in registration order.
     Compact guard (2026-12-06): the dashboard card is briefing-only —
     when opts.compact is true, registered sections (e.g. deadlines)
     are skipped so they never leak into #zt-dash-briefing. The full
     #/zerotouch page (compact false/absent) still renders them. */
  if (!compact) window.ZEROTOUCH._sectionList.forEach(function (s) {
    try {
      const extra = s.render(b, ztCtx);
      if (extra) html += extra;
    } catch (e) { /* one section's failure never breaks the briefing */ }
  });
  html += '</div>';
  container.innerHTML = html;
  if (useRefresh && window.__onBriefingReady) { try { window.__onBriefingReady(data); } catch (e) {} }
  const rf = document.getElementById('zt-refresh');
  if (rf) rf.addEventListener('click', function () { ztRenderBriefing(container, opts, true); });
}
window.ZEROTOUCH.renderBriefing = ztRenderBriefing;

/* ================= Feature 2: Deadline watcher (UI only) ================= */
/* Renders grouped deadlines from GET /api/v2/zerotouch-daily/deadlines
   (buckets: overdue / today / soon / later; due is YYYY-MM-DD; source
   is one of reminder/exam/mail/bill). "Rescan mail" posts to
   POST /api/v2/zerotouch-daily/deadlines/scan and re-renders from the
   returned deadlines. Every title, date and count on screen comes
   from those responses; when the API says there are none, the honest
   "No deadlines" empty state is shown — never filler. Nothing here
   sends, pays, posts or deletes anything (the scan only reads mail
   and lists deadlines found).
   The registry is synchronous, so the section returns a shell
   immediately and fills it once the fetch resolves. A fetch failure
   leaves an honest error inside this section only — the briefing
   above is untouched. A token guards against a stale fetch
   overwriting a newer one (e.g. after a briefing refresh).
   ztDeadlinesLast caches the last API response so a re-render (e.g.
   briefing refresh) shows real data at once while the fresh fetch
   runs in the background. */
const ZT_DEADLINE_BUCKETS = [
  { key: 'overdue', label: 'overdue' },
  { key: 'today', label: 'today' },
  { key: 'soon', label: 'next7' },
  { key: 'later', label: 'later' }
];
function ztSourceLabel(src) {
  switch (src) {
    case 'reminder': return ztLt('sourceReminder');
    case 'exam': return ztLt('sourceExam');
    case 'mail': return ztLt('sourceMail');
    case 'bill': return ztLt('sourceBill');
    default: return src ? String(src) : '';
  }
}
function ztDeadlineRow(x, inOverdueBucket) {
  const overdue = inOverdueBucket || ztIsOverdue(x.due);
  const src = ztSourceLabel(x.source);
  const chips = (src ? '<span class="zt-chip zt-chip-source">' + esc(src) + '</span>' : '')
    + (overdue ? '<span class="zt-chip zt-chip-overdue">' + esc(ztLt('overdue')) + '</span>' : '');
  return '<li class="zt-row' + (overdue ? ' zt-overdue' : '') + '">'
    + '<div class="zt-row-main"><div class="zt-row-t">' + esc(x.title || '') + '</div>'
    + '<div class="zt-row-s">' + esc(ztFmtDateLong(x.due)) + '</div></div>'
    + (chips ? '<div class="zt-row-chips">' + chips + '</div>' : '')
    + '</li>';
}
function ztDeadlinesHtml(d) {
  d = d || {};
  const any = ZT_DEADLINE_BUCKETS.some(function (b) { return d[b.key] && d[b.key].length; });
  if (!any) return '<p class="zt-empty">' + esc(ztLt('noDeadlinesAll')) + '</p>';
  return ZT_DEADLINE_BUCKETS.map(function (b) {
    const list = d[b.key];
    if (!list || !list.length) return ''; /* empty buckets are skipped silently */
    return '<h4 class="zt-bucket' + (b.key === 'overdue' ? ' zt-bucket-overdue' : '') + '">'
      + esc(ztLt(b.label)) + '</h4>'
      + '<ul class="zt-list">'
      + list.map(function (x) { return ztDeadlineRow(x, b.key === 'overdue'); }).join('')
      + '</ul>';
  }).join('');
}
/* Counts come from the scan response; the sentence is built per
   language because Bengali puts the count before the noun. */
function ztScanResultText(scanned, added) {
  const s = (scanned === null || scanned === undefined) ? 0 : scanned;
  const a = (added === null || added === undefined) ? 0 : added;
  if (LANG === 'bn') return s + 'টি মেইল স্ক্যান হয়েছে, ' + a + 'টি নতুন ডেডলাইন';
  return 'Scanned ' + s + ' mails, ' + a + ' new deadlines';
}
let ztDeadlinesToken = 0;
let ztDeadlinesLast = null;
async function ztLoadDeadlines() {
  const token = ++ztDeadlinesToken;
  const body = document.getElementById('zt-deadlines-body');
  if (body && !ztDeadlinesLast) body.innerHTML = '<p class="zt-empty">' + esc(ztLt('loadingDeadlines')) + '</p>';
  let data;
  try {
    data = await api('/api/v2/zerotouch-daily/deadlines');
  } catch (e) {
    if (token !== ztDeadlinesToken) return;
    if (ztDeadlinesLast) {
      /* Keep the last good list on screen; the failure is reported
         in the status line under the section instead. */
      const note = document.getElementById('zt-scan-note');
      if (note) { note.textContent = ztLt('deadlinesLoadError'); note.hidden = false; note.classList.add('zt-scan-error'); }
      return;
    }
    const b2 = document.getElementById('zt-deadlines-body');
    if (b2) b2.innerHTML = '<p class="zt-empty">' + esc(ztLt('deadlinesLoadError')) + '</p>'
      + '<button type="button" class="btn btn-outline" data-zt-deadlines-retry>' + esc(ztLt('retry')) + '</button>';
    return;
  }
  if (token !== ztDeadlinesToken) return;
  ztDeadlinesLast = (data && data.deadlines) || {};
  const b3 = document.getElementById('zt-deadlines-body');
  if (b3) b3.innerHTML = ztDeadlinesHtml(ztDeadlinesLast);
}
async function ztRescanDeadlines(btn) {
  if (!btn || btn.disabled) return;
  btn.disabled = true;
  const orig = btn.textContent;
  btn.textContent = '↻ ' + ztLt('scanning');
  const note = document.getElementById('zt-scan-note');
  if (note) { note.hidden = true; note.textContent = ''; note.classList.remove('zt-scan-error'); }
  let data;
  try {
    data = await api('/api/v2/zerotouch-daily/deadlines/scan', { method: 'POST', body: '{}' });
  } catch (e) {
    if (note) { note.textContent = ztLt('scanError'); note.hidden = false; note.classList.add('zt-scan-error'); }
    btn.disabled = false;
    btn.textContent = orig;
    return;
  }
  btn.disabled = false;
  btn.textContent = orig;
  ztDeadlinesLast = (data && data.deadlines) || {};
  const body = document.getElementById('zt-deadlines-body');
  if (body) body.innerHTML = ztDeadlinesHtml(ztDeadlinesLast);
  if (note) { note.textContent = ztScanResultText(data && data.scanned, data && data.added); note.hidden = false; }
}
/* One delegated click handler for the section's buttons (installed
   once — the guard survives the script loading twice). Delegation is
   needed because the buttons only enter the DOM when renderBriefing
   assigns container.innerHTML, after the section string is built. */
if (!window.ZEROTOUCH._deadlinesClickBound) {
  window.ZEROTOUCH._deadlinesClickBound = true;
  document.addEventListener('click', function (ev) {
    const t = ev.target && ev.target.closest ? ev.target.closest('#zt-rescan, [data-zt-deadlines-retry]') : null;
    if (!t) return;
    if (t.id === 'zt-rescan') ztRescanDeadlines(t);
    else ztLoadDeadlines();
  });
}
window.ZEROTOUCH.registerSection('deadlines', function (briefing, ctx) {
  ztLoadDeadlines();
  /* Show the last API response at once when we have one; the fresh
     fetch above replaces it when it lands. */
  const cached = ztDeadlinesLast ? ztDeadlinesHtml(ztDeadlinesLast)
    : '<p class="zt-empty">' + esc(ztLt('loadingDeadlines')) + '</p>';
  return '<section class="zt-card zt-card-wide zt-deadlines" id="zt-deadlines">'
    + '<div class="zt-deadlines-head"><h3>' + esc(ztLt('deadlines')) + '</h3>'
    + '<button type="button" class="btn btn-outline zt-rescan" id="zt-rescan">↻ ' + esc(ztLt('rescanMail')) + '</button></div>'
    + '<div id="zt-deadlines-body">' + cached + '</div>'
    + '<p class="zt-scan-note" id="zt-scan-note" hidden></p>'
    + '</section>';
});

/* ================= Feature 3: Auto study plan (UI only) ================= */
/* Renders the study plan day-by-day from GET
   /api/v2/zerotouch-daily/plan
   (plan.days: [{date: 'YYYY-MM-DD', sessions: [{id, topic, minutes,
   deadline_key, source, done}], total_minutes}]).
   "Rebuild plan" posts POST /api/v2/zerotouch-daily/plan/rebuild
   (body '{}') and shows "Plan rebuilt" / "Plan unchanged" from the
   returned changed flag. Each session's checkbox posts
   POST /api/v2/zerotouch-daily/plan/done (body {id, done}) and
   updates that row in place — no full reload. Every topic, minute
   count and source chip on screen comes from those responses; when
   the plan is empty the honest "No study plan yet" empty state is
   shown — never filler. Marking a session done is an ordinary
   in-app interaction; nothing here sends, pays, posts or deletes.
   Same shell-and-fill pattern as Feature 2 (the registry is
   synchronous, so the section returns a shell immediately and fills
   it once the fetch resolves; a token guards against a stale fetch
   overwriting a newer one; ztPlanLast caches the last API response
   so a re-render shows real data at once while the fresh fetch
   runs). */
/* DAILY CAP (display default, not an API value): the API does not
   flag overloaded days, so the UI compares each day's total_minutes
   against this 120-minute default and shows a soft amber "Over
   target" note on days above it. The cap is shown in the section
   header as "Daily target: 120 min" so the note is never unexplained. */
const ZT_PLAN_DAILY_CAP_MIN = 120;
function ztPlanMinutes(n) {
  const m = (n === null || n === undefined || n === '') ? 0 : Number(n);
  return (isNaN(m) ? 0 : m) + ' ' + ztLt('minUnit');
}
function ztPlanSessionRow(s) {
  const done = !!s.done;
  const src = s.source ? String(s.source) : '';
  return '<li class="zt-row zt-plan-row' + (done ? ' zt-done' : '') + '" data-zt-plan-row="' + esc(String(s.id)) + '">'
    + '<input type="checkbox" class="zt-plan-check" data-zt-plan-id="' + esc(String(s.id)) + '"'
    + (done ? ' checked' : '') + ' aria-label="' + esc(s.topic || '') + '">'
    + '<div class="zt-row-main"><div class="zt-row-t">' + esc(s.topic || '') + '</div>'
    + '<div class="zt-row-s">' + esc(ztPlanMinutes(s.minutes)) + '</div></div>'
    + (src ? '<span class="zt-chip zt-chip-source">' + esc(src) + '</span>' : '')
    + '</li>';
}
function ztPlanHtml(plan) {
  const days = (plan && plan.days) || [];
  const any = days.some(function (d) { return d.sessions && d.sessions.length; });
  if (!any) return '<p class="zt-empty">' + esc(ztLt('noPlan')) + '</p>';
  return days.map(function (d) {
    const sessions = d.sessions || [];
    if (!sessions.length) return ''; /* empty days are skipped silently */
    const total = (d.total_minutes === null || d.total_minutes === undefined)
      ? sessions.reduce(function (a, s) { return a + (Number(s.minutes) || 0); }, 0)
      : Number(d.total_minutes) || 0;
    const over = total > ZT_PLAN_DAILY_CAP_MIN;
    return '<h4 class="zt-plan-day">' + esc(ztFmtDateLong(d.date))
      + ' <span class="zt-plan-day-total">' + esc(ztPlanMinutes(total)) + '</span>'
      + (over ? ' <span class="zt-chip zt-chip-over">' + esc(ztLt('overTarget')) + '</span>' : '')
      + '</h4>'
      + '<ul class="zt-list">'
      + sessions.map(ztPlanSessionRow).join('')
      + '</ul>';
  }).join('');
}
let ztPlanToken = 0;
let ztPlanLast = null;
async function ztLoadPlan() {
  const token = ++ztPlanToken;
  const body = document.getElementById('zt-plan-body');
  if (body && !ztPlanLast) body.innerHTML = '<p class="zt-empty">' + esc(ztLt('loadingPlan')) + '</p>';
  let data;
  try {
    data = await api('/api/v2/zerotouch-daily/plan');
  } catch (e) {
    if (token !== ztPlanToken) return;
    if (ztPlanLast) {
      const note = document.getElementById('zt-plan-note');
      if (note) { note.textContent = ztLt('planLoadError'); note.hidden = false; note.classList.add('zt-plan-error'); }
      return;
    }
    const b2 = document.getElementById('zt-plan-body');
    if (b2) b2.innerHTML = '<p class="zt-empty">' + esc(ztLt('planLoadError')) + '</p>'
      + '<button type="button" class="btn btn-outline" data-zt-plan-retry>' + esc(ztLt('retry')) + '</button>';
    return;
  }
  if (token !== ztPlanToken) return;
  ztPlanLast = (data && data.plan) || { days: [] };
  const b3 = document.getElementById('zt-plan-body');
  if (b3) b3.innerHTML = ztPlanHtml(ztPlanLast);
}
async function ztRebuildPlan(btn) {
  if (!btn || btn.disabled) return;
  btn.disabled = true;
  const orig = btn.textContent;
  btn.textContent = '↻ ' + ztLt('rebuilding');
  const note = document.getElementById('zt-plan-note');
  if (note) { note.hidden = true; note.textContent = ''; note.classList.remove('zt-plan-error'); }
  let data;
  try {
    data = await api('/api/v2/zerotouch-daily/plan/rebuild', { method: 'POST', body: '{}' });
  } catch (e) {
    if (note) { note.textContent = ztLt('rebuildError'); note.hidden = false; note.classList.add('zt-plan-error'); }
    btn.disabled = false;
    btn.textContent = orig;
    return;
  }
  btn.disabled = false;
  btn.textContent = orig;
  ztPlanLast = (data && data.plan) || { days: [] };
  const body = document.getElementById('zt-plan-body');
  if (body) body.innerHTML = ztPlanHtml(ztPlanLast);
  if (note) { note.textContent = ztLt(data && data.changed ? 'planRebuilt' : 'planUnchanged'); note.hidden = false; }
}
/* One delegated click handler for the section's buttons and one
   delegated change handler for the checkboxes (each installed once
   — the guards survive the script loading twice). Delegation is
   needed because the buttons/checkboxes only enter the DOM when
   renderBriefing assigns container.innerHTML, after the section
   string is built. */
if (!window.ZEROTOUCH._planClickBound) {
  window.ZEROTOUCH._planClickBound = true;
  document.addEventListener('click', function (ev) {
    const t = ev.target && ev.target.closest ? ev.target.closest('#zt-rebuild, [data-zt-plan-retry]') : null;
    if (!t) return;
    if (t.id === 'zt-rebuild') ztRebuildPlan(t);
    else ztLoadPlan();
  });
}
if (!window.ZEROTOUCH._planChangeBound) {
  window.ZEROTOUCH._planChangeBound = true;
  document.addEventListener('change', function (ev) {
    const cb = ev.target && ev.target.closest ? ev.target.closest('.zt-plan-check') : null;
    if (!cb) return;
    const id = Number(cb.getAttribute('data-zt-plan-id'));
    if (!isFinite(id)) { cb.checked = !cb.checked; return; }
    const done = !!cb.checked;
    const row = cb.closest('.zt-plan-row');
    const note = document.getElementById('zt-plan-note');
    api('/api/v2/zerotouch-daily/plan/done', { method: 'POST', body: JSON.stringify({ id: id, done: done }) })
      .then(function (res) {
        /* Trust the returned done value over the optimistic state. */
        const finalDone = res && typeof res.done === 'boolean' ? res.done : done;
        cb.checked = finalDone;
        if (row) row.classList.toggle('zt-done', finalDone);
        if (note) { note.hidden = true; note.textContent = ''; note.classList.remove('zt-plan-error'); }
      })
      .catch(function () {
        /* Revert the checkbox in place; the row is untouched. */
        cb.checked = !done;
        if (note) { note.textContent = ztLt('planDoneError'); note.hidden = false; note.classList.add('zt-plan-error'); }
      });
  });
}
window.ZEROTOUCH.registerSection('plan', function (briefing, ctx) {
  ztLoadPlan();
  /* Show the last API response at once when we have one; the fresh
     fetch above replaces it when it lands. */
  const cached = ztPlanLast ? ztPlanHtml(ztPlanLast)
    : '<p class="zt-empty">' + esc(ztLt('loadingPlan')) + '</p>';
  return '<section class="zt-card zt-card-wide zt-plan" id="zt-plan">'
    + '<div class="zt-plan-head"><h3>' + esc(ztLt('plan')) + '</h3>'
    + '<div class="zt-plan-head-right"><span class="zt-plan-target">'
    + esc(ztLt('dailyTarget')) + ': ' + esc(ztPlanMinutes(ZT_PLAN_DAILY_CAP_MIN))
    + '</span>'
    + '<button type="button" class="btn btn-outline zt-rebuild" id="zt-rebuild">↻ ' + esc(ztLt('rebuildPlan')) + '</button></div></div>'
    + '<div id="zt-plan-body">' + cached + '</div>'
    + '<p class="zt-plan-note" id="zt-plan-note" hidden></p>'
    + '</section>';
});

/* ================= Feature 4: Bill tracker (UI only) ================= */
/* Renders bills from GET /api/v2/zerotouch-mail/bills
   (bills: [{id, provider, category, amount, due_date, status,
   source_message_id}]; unpaid first by due_date, NULLs last, then
   paid). Unpaid bills render first (provider + category chip +
   amount + long due date, overdue in a soft amber chip), then paid
   bills, muted. "Scan mail for bills" posts
   POST /api/v2/zerotouch-mail/bills/scan (body '{}') and shows
   "Scanned N mails, N new bills" from the returned counts.
   Each unpaid row has a "Mark as paid" button posting
   POST /api/v2/zerotouch-mail/bills/{id}/paid (body '{}'); on
   success the row moves to the paid group without a full reload.
   THE APP NEVER PAYS: marking paid only records that the user paid
   it himself, outside the app — the one-line note under the heading
   says so in both languages.
   Amounts use the global fmtMoney() from app.js (already used by
   finance.js): '৳' + Number(n).toLocaleString('bn-BD' | 'en-GB'),
   so Bengali digits appear when LANG is bn. A null amount shows
   "Amount not stated" / "পরিমাণ উল্লেখ নেই"; a null due_date shows
   "No due date" / "কোনো শেষ তারিখ নেই". Every bill, amount and
   date on screen comes from those responses; with no bills the
   honest "No bills found" empty state is shown — never filler.
   Same shell-and-fill pattern as Features 2–3 (the registry is
   synchronous, so the section returns a shell immediately and fills
   it once the fetch resolves; a token guards against a stale fetch
   overwriting a newer one; ztBillsLast caches the last API response
   so a re-render shows real data at once while the fresh fetch
   runs). */
function ztBillsAmount(a) {
  if (a === null || a === undefined || a === '') return esc(ztLt('amountNotStated'));
  return esc(fmtMoney(a));
}
function ztBillRow(b) {
  const paid = b.status === 'paid';
  const overdue = !paid && ztIsOverdue(b.due_date);
  const due = b.due_date ? esc(ztFmtDateLong(b.due_date)) : esc(ztLt('noDueDate'));
  const chips = (b.category ? '<span class="zt-chip zt-chip-source">' + esc(b.category) + '</span>' : '')
    + (overdue ? '<span class="zt-chip zt-chip-overdue">' + esc(ztLt('overdue')) + '</span>' : '')
    + (paid ? '<span class="zt-chip zt-chip-paid">' + esc(ztLt('paid')) + '</span>' : '');
  return '<li class="zt-row zt-bill-row' + (paid ? ' zt-bill-paid' : '') + (overdue ? ' zt-overdue' : '') + '" data-zt-bill-row="' + esc(String(b.id)) + '">'
    + '<div class="zt-row-main"><div class="zt-row-t">' + esc(b.provider || '') + '</div>'
    + '<div class="zt-row-s">' + due + '</div></div>'
    + '<div class="zt-bill-right"><div class="zt-bill-amount">' + ztBillsAmount(b.amount) + '</div>'
    + (chips ? '<div class="zt-row-chips">' + chips + '</div>' : '')
    + (paid ? '' : '<button type="button" class="btn btn-outline zt-mark-paid" data-zt-bill-paid="' + esc(String(b.id)) + '">' + esc(ztLt('markPaid')) + '</button>')
    + '</div></li>';
}
function ztBillsHtml(bills) {
  const list = bills || [];
  if (!list.length) return '<p class="zt-empty">' + esc(ztLt('noBills')) + '</p>';
  const unpaid = list.filter(function (b) { return b.status !== 'paid'; });
  const paid = list.filter(function (b) { return b.status === 'paid'; });
  let html = '';
  if (unpaid.length) {
    html += '<h4 class="zt-bill-group">' + esc(ztLt('unpaid')) + '</h4>'
      + '<ul class="zt-list">' + unpaid.map(ztBillRow).join('') + '</ul>';
  }
  if (paid.length) {
    html += '<h4 class="zt-bill-group">' + esc(ztLt('paid')) + '</h4>'
      + '<ul class="zt-list">' + paid.map(ztBillRow).join('') + '</ul>';
  }
  return html;
}
/* Counts come from the scan response; the sentence is built per
   language because Bengali puts the count before the noun — same
   pattern as Feature 2's ztScanResultText. */
function ztBillsScanResultText(scanned, added) {
  const s = (scanned === null || scanned === undefined) ? 0 : scanned;
  const a = (added === null || added === undefined) ? 0 : added;
  if (LANG === 'bn') return s + 'টি মেইল স্ক্যান হয়েছে, ' + a + 'টি নতুন বিল';
  return 'Scanned ' + s + ' mails, ' + a + ' new bills';
}
let ztBillsToken = 0;
let ztBillsLast = null;
async function ztLoadBills() {
  const token = ++ztBillsToken;
  const body = document.getElementById('zt-bills-body');
  if (body && !ztBillsLast) body.innerHTML = '<p class="zt-empty">' + esc(ztLt('loadingBills')) + '</p>';
  let data;
  try {
    data = await api('/api/v2/zerotouch-mail/bills');
  } catch (e) {
    if (token !== ztBillsToken) return;
    if (ztBillsLast) {
      const note = document.getElementById('zt-bills-note');
      if (note) { note.textContent = ztLt('billsLoadError'); note.hidden = false; note.classList.add('zt-bills-error'); }
      return;
    }
    const b2 = document.getElementById('zt-bills-body');
    if (b2) b2.innerHTML = '<p class="zt-empty">' + esc(ztLt('billsLoadError')) + '</p>'
      + '<button type="button" class="btn btn-outline" data-zt-bills-retry>' + esc(ztLt('retry')) + '</button>';
    return;
  }
  if (token !== ztBillsToken) return;
  ztBillsLast = (data && data.bills) || [];
  const b3 = document.getElementById('zt-bills-body');
  if (b3) b3.innerHTML = ztBillsHtml(ztBillsLast);
}
async function ztScanBills(btn) {
  if (!btn || btn.disabled) return;
  btn.disabled = true;
  const orig = btn.textContent;
  btn.textContent = '↻ ' + ztLt('scanning');
  const note = document.getElementById('zt-bills-note');
  if (note) { note.hidden = true; note.textContent = ''; note.classList.remove('zt-bills-error'); }
  let data;
  try {
    data = await api('/api/v2/zerotouch-mail/bills/scan', { method: 'POST', body: '{}' });
  } catch (e) {
    if (note) { note.textContent = ztLt('scanBillsError'); note.hidden = false; note.classList.add('zt-bills-error'); }
    btn.disabled = false;
    btn.textContent = orig;
    return;
  }
  btn.disabled = false;
  btn.textContent = orig;
  ztBillsLast = (data && data.bills) || [];
  const body = document.getElementById('zt-bills-body');
  if (body) body.innerHTML = ztBillsHtml(ztBillsLast);
  if (note) { note.textContent = ztBillsScanResultText(data && data.scanned, data && data.added); note.hidden = false; }
}
async function ztMarkBillPaid(btn) {
  if (!btn || btn.disabled) return;
  const id = Number(btn.getAttribute('data-zt-bill-paid'));
  if (!isFinite(id)) return;
  btn.disabled = true;
  const note = document.getElementById('zt-bills-note');
  if (note) { note.hidden = true; note.textContent = ''; note.classList.remove('zt-bills-error'); }
  let data;
  try {
    data = await api('/api/v2/zerotouch-mail/bills/' + id + '/paid', { method: 'POST', body: '{}' });
  } catch (e) {
    /* Failure leaves the row exactly as it was; only the note
       reports the error. */
    if (note) { note.textContent = ztLt('markPaidError'); note.hidden = false; note.classList.add('zt-bills-error'); }
    btn.disabled = false;
    return;
  }
  /* Move the row to the paid group in place: update the cached list
     from the returned status and re-render this section's body only
     — no full reload, no extra fetch. */
  const finalStatus = (data && data.status) || 'paid';
  ztBillsLast = (ztBillsLast || []).map(function (b) {
    return (Number(b.id) === id) ? Object.assign({}, b, { status: finalStatus }) : b;
  });
  const body = document.getElementById('zt-bills-body');
  if (body) body.innerHTML = ztBillsHtml(ztBillsLast);
}
/* One delegated click handler for the section's buttons (installed
   once — the guard survives the script loading twice). Delegation is
   needed because the buttons only enter the DOM when renderBriefing
   assigns container.innerHTML, after the section string is built. */
if (!window.ZEROTOUCH._billsClickBound) {
  window.ZEROTOUCH._billsClickBound = true;
  document.addEventListener('click', function (ev) {
    const t = ev.target && ev.target.closest ? ev.target.closest('#zt-scan-bills, [data-zt-bills-retry], [data-zt-bill-paid]') : null;
    if (!t) return;
    if (t.id === 'zt-scan-bills') ztScanBills(t);
    else if (t.hasAttribute('data-zt-bill-paid')) ztMarkBillPaid(t);
    else ztLoadBills();
  });
}
window.ZEROTOUCH.registerSection('bills', function (briefing, ctx) {
  ztLoadBills();
  /* Show the last API response at once when we have one; the fresh
     fetch above replaces it when it lands. */
  const cached = ztBillsLast ? ztBillsHtml(ztBillsLast)
    : '<p class="zt-empty">' + esc(ztLt('loadingBills')) + '</p>';
  return '<section class="zt-card zt-card-wide zt-bills" id="zt-bills">'
    + '<div class="zt-bills-head"><h3>' + esc(ztLt('bills')) + '</h3>'
    + '<button type="button" class="btn btn-outline zt-scan-bills" id="zt-scan-bills">↻ ' + esc(ztLt('scanBills')) + '</button></div>'
    + '<p class="zt-bills-note-line">' + esc(ztLt('billsNote')) + '</p>'
    + '<div id="zt-bills-body">' + cached + '</div>'
    + '<p class="zt-bills-note" id="zt-bills-note" hidden></p>'
    + '</section>';
});

/* ================= Feature 5: Auto expense log (UI only) ================= */
/* Renders the last 6 months from GET
   /api/v2/zerotouch-mail/expenses/summary?months=6
   (summary.months: [{month: 'YYYY-MM', bills_total, expenses_total,
   receipts_total, total, bill_count, expense_count, receipt_count}],
   oldest first; grand_total) and the selected month's breakdown from
   GET /api/v2/zerotouch-mail/expenses?month=YYYY-MM
   (expenses: {month, bills_total, expenses_total, receipts_total,
   total, bill_count, expense_count, receipt_count,
   excluded_dateless_bills, excluded_amountless,
   by_category: [{category, total, count}]}).
   The chart is a hand-built SVG: one bar per month, value labels on
   top (fmtMoney), short month labels below, the tallest bar full
   height, bars in the app's accent blue. No chart library, no CDN,
   no external assets. Every bar height and value comes from the
   summary response; when every total is 0 the empty chart frame
   renders with the honest "No expenses in the last 6 months" line
   instead of bars. Month navigation (previous/next + long month
   label) selects the month whose breakdown is shown; the next
   button is disabled on the current month, so no future month can
   be selected, and selecting a future month is refused in code too.
   Clicking a chart bar selects that month as well.
   Amounts use the global fmtMoney() from app.js, as Feature 4 does.
   A month with no expenses shows the honest "No expenses this
   month" line with all four totals at zero. When the response
   reports excluded items, an excluded-items note says so with the counts from
   the response. Nothing here sends, pays, posts or deletes.
   Same shell-and-fill pattern as Features 2–4 (the registry is
   synchronous, so the section returns a shell immediately and fills
   it once the fetches resolve; a token guards against a stale fetch
   overwriting a newer one; ztExpSummaryLast / ztExpMonthLast cache
   the last API responses so a re-render shows real data at once
   while the fresh fetch runs). */
function ztExpCurrentMonth() {
  const n = new Date();
  return n.getFullYear() + '-' + String(n.getMonth() + 1).padStart(2, '0');
}
function ztExpShiftMonth(ym, delta) {
  const p = String(ym || '').split('-');
  const y = Number(p[0]);
  const m = Number(p[1]);
  if (!isFinite(y) || !isFinite(m) || m < 1 || m > 12) return ztExpCurrentMonth();
  const d = new Date(y, m - 1 + delta, 1);
  return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0');
}
/* Long label ("December 2026" / "ডিসেম্বর ২০২৬") for the nav, short
   label for the chart — both from the locale, never hardcoded. */
function ztExpMonthLabel(ym, style) {
  const p = String(ym || '').split('-');
  const d = new Date(Number(p[0]), Number(p[1]) - 1, 1);
  if (isNaN(d.getTime())) return String(ym || '');
  return d.toLocaleDateString(ztLoc(), style === 'short' ? { month: 'short' } : { month: 'long', year: 'numeric' });
}
function ztExpCount(n) {
  const c = (n === null || n === undefined) ? 0 : Number(n) || 0;
  if (LANG === 'bn') return c + 'টি';
  return c + (c === 1 ? ' item' : ' items');
}
/* SVG geometry (display only — every bar height comes from the
   response, scaled against the tallest month's total). */
const ZT_EXP_CHART_W = 600;
const ZT_EXP_CHART_H = 230;
const ZT_EXP_BASE_Y = 190;
const ZT_EXP_TOP_Y = 20;
function ztExpChartHtml(months) {
  const list = months || [];
  if (!list.length) return '<p class="zt-empty">' + esc(ztLt('noExpenses6m')) + '</p>';
  const max = list.reduce(function (a, m) { return Math.max(a, Number(m.total) || 0); }, 0);
  let inner = '<line class="zt-exp-axis" x1="8" y1="' + ZT_EXP_BASE_Y + '" x2="' + (ZT_EXP_CHART_W - 8) + '" y2="' + ZT_EXP_BASE_Y + '" />';
  if (max <= 0) {
    inner += '<text class="zt-exp-empty" x="' + (ZT_EXP_CHART_W / 2) + '" y="110" text-anchor="middle">' + esc(ztLt('noExpenses6m')) + '</text>';
  } else {
    const span = ZT_EXP_BASE_Y - ZT_EXP_TOP_Y;
    inner += list.map(function (m, i) {
      const total = Number(m.total) || 0;
      const h = Math.max(total > 0 ? 2 : 0, Math.round(total / max * span));
      const x = 22 + i * 100;
      const y = ZT_EXP_BASE_Y - h;
      const sel = m.month === ztExpSelectedMonth;
      return '<rect class="zt-exp-bar' + (sel ? ' zt-exp-bar-sel' : '') + '" data-zt-exp-month="' + esc(m.month || '') + '" x="' + x + '" y="' + y + '" width="56" height="' + h + '">'
        + '<title>' + esc(ztExpMonthLabel(m.month)) + ': ' + esc(fmtMoney(total)) + '</title></rect>'
        + '<text class="zt-exp-val" x="' + (x + 28) + '" y="' + Math.max(12, y - 6) + '" text-anchor="middle">' + esc(fmtMoney(total)) + '</text>'
        + '<text class="zt-exp-mlabel" x="' + (x + 28) + '" y="212" text-anchor="middle">' + esc(ztExpMonthLabel(m.month, 'short')) + '</text>';
    }).join('');
  }
  return '<div class="zt-exp-chart"><svg class="zt-exp-svg" viewBox="0 0 ' + ZT_EXP_CHART_W + ' ' + ZT_EXP_CHART_H + '" role="img" aria-label="' + esc(ztLt('expenses')) + '">' + inner + '</svg></div>';
}
function ztExpTotalRow(labelKey, amount, count) {
  return '<li class="zt-row"><div class="zt-row-main"><div class="zt-row-t">' + esc(ztLt(labelKey)) + '</div>'
    + '<div class="zt-row-s">' + esc(ztExpCount(count)) + '</div></div>'
    + '<div class="zt-exp-amount">' + esc(fmtMoney(amount)) + '</div></li>';
}
/* Counts come from the response; the sentence is built per language
   because Bengali puts the count before the noun — same pattern as
   Feature 2's ztScanResultText. Only the sides with a count above 0
   are mentioned. */
function ztExpExcludedText(dateless, amountless) {
  const d = (dateless === null || dateless === undefined) ? 0 : Number(dateless) || 0;
  const a = (amountless === null || amountless === undefined) ? 0 : Number(amountless) || 0;
  if (d <= 0 && a <= 0) return '';
  if (LANG === 'bn') {
    if (d > 0 && a > 0) return d + 'টি বিলের শেষ তারিখ ছিল না এবং ' + a + 'টি আইটেমের পরিমাণ ছিল না, তাই এগুলো মোটে ধরা হয়নি';
    if (d > 0) return d + 'টি বিলের শেষ তারিখ ছিল না, তাই এগুলো মোটে ধরা হয়নি';
    return a + 'টি আইটেমের পরিমাণ ছিল না, তাই এগুলো মোটে ধরা হয়নি';
  }
  if (d > 0 && a > 0) return d + (d === 1 ? ' bill had' : ' bills had') + ' no due date and ' + a + (a === 1 ? ' item had' : ' items had') + ' no amount, so they are not in these totals';
  if (d > 0) return d + (d === 1 ? ' bill had' : ' bills had') + ' no due date, so they are not in these totals';
  return a + (a === 1 ? ' item had' : ' items had') + ' no amount, so they are not in these totals';
}
function ztExpBreakdownHtml(e) {
  if (!e) return '<p class="zt-empty">' + esc(ztLt('loadingExpenses')) + '</p>';
  const total = Number(e.total) || 0;
  const allCounts = (Number(e.bill_count) || 0) + (Number(e.expense_count) || 0) + (Number(e.receipt_count) || 0);
  let html = '';
  /* Empty month: the honest line, then all four totals at zero. */
  if (total === 0 && allCounts === 0) html += '<p class="zt-empty">' + esc(ztLt('noExpensesMonth')) + '</p>';
  html += '<ul class="zt-list">'
    + ztExpTotalRow('expBills', e.bills_total, e.bill_count)
    + ztExpTotalRow('expExpenses', e.expenses_total, e.expense_count)
    + ztExpTotalRow('expReceipts', e.receipts_total, e.receipt_count)
    + '<li class="zt-row zt-exp-grand"><div class="zt-row-main"><div class="zt-row-t">' + esc(ztLt('expGrand')) + '</div>'
    + '<div class="zt-row-s">' + esc(ztExpCount(allCounts)) + '</div></div>'
    + '<div class="zt-exp-amount">' + esc(fmtMoney(e.total)) + '</div></li>'
    + '</ul>';
  const cats = (e.by_category || []).filter(function (c) { return c; });
  if (cats.length) {
    html += '<h4 class="zt-exp-cat">' + esc(ztLt('byCategory')) + '</h4><ul class="zt-list">'
      + cats.map(function (c) {
        return '<li class="zt-row"><div class="zt-row-main"><div class="zt-row-t">' + esc(c.category || '') + '</div>'
          + '<div class="zt-row-s">' + esc(ztExpCount(c.count)) + '</div></div>'
          + '<div class="zt-exp-amount">' + esc(fmtMoney(c.total)) + '</div></li>';
      }).join('') + '</ul>';
  }
  const excl = ztExpExcludedText(e.excluded_dateless_bills, e.excluded_amountless);
  if (excl) html += '<p class="zt-exp-excl">' + esc(excl) + '</p>';
  return html;
}
function ztExpBodyHtml() {
  /* Both fetches failed with nothing cached: whole-section error. */
  if (ztExpFailed && !ztExpSummaryLast && !ztExpMonthLast) {
    return '<p class="zt-empty">' + esc(ztLt('expensesLoadError')) + '</p>'
      + '<button type="button" class="btn btn-outline" data-zt-exp-retry>' + esc(ztLt('retry')) + '</button>';
  }
  const sel = ztExpSelectedMonth || ztExpCurrentMonth();
  /* String comparison works on YYYY-MM. */
  const atCurrent = sel >= ztExpCurrentMonth();
  const months = ztExpSummaryLast && ztExpSummaryLast.months ? ztExpSummaryLast.months : null;
  let html = '';
  html += months ? ztExpChartHtml(months)
    : '<p class="zt-empty">' + esc(ztExpFailed ? 'expensesLoadError' : 'loadingExpenses') + '</p>';
  html += '<div class="zt-exp-nav">'
    + '<button type="button" class="btn btn-outline zt-exp-nav-btn" id="zt-exp-prev" aria-label="' + esc(ztLt('prevMonth')) + '">‹</button>'
    + '<span class="zt-exp-nav-label">' + esc(ztExpMonthLabel(sel)) + '</span>'
    + '<button type="button" class="btn btn-outline zt-exp-nav-btn" id="zt-exp-next" aria-label="' + esc(ztLt('nextMonth')) + '"' + (atCurrent ? ' disabled' : '') + '>›</button>'
    + '</div>';
  html += '<div id="zt-exp-breakdown">'
    + (ztExpMonthLast ? ztExpBreakdownHtml(ztExpMonthLast)
      : '<p class="zt-empty">' + esc(ztLt(ztExpFailed ? 'expensesLoadError' : 'loadingExpenses')) + '</p>'
      + (ztExpFailed ? '<button type="button" class="btn btn-outline" data-zt-exp-retry>' + esc(ztLt('retry')) + '</button>' : ''))
    + '</div>';
  return html;
}
let ztExpToken = 0;
let ztExpSummaryLast = null;
let ztExpMonthLast = null;
let ztExpSelectedMonth = null;
let ztExpFailed = false;
function ztExpNote(msg, isError) {
  const note = document.getElementById('zt-exp-note');
  if (!note) return;
  if (!msg) { note.hidden = true; note.textContent = ''; note.classList.remove('zt-exp-error'); return; }
  note.textContent = msg;
  note.hidden = false;
  note.classList.toggle('zt-exp-error', !!isError);
}
async function ztLoadExpenses() {
  const token = ++ztExpToken;
  if (!ztExpSelectedMonth) ztExpSelectedMonth = ztExpCurrentMonth();
  const body = document.getElementById('zt-exp-body');
  if (body && !ztExpSummaryLast && !ztExpMonthLast) body.innerHTML = '<p class="zt-empty">' + esc(ztLt('loadingExpenses')) + '</p>';
  let summaryData = null;
  let monthData = null;
  let failed = false;
  try {
    summaryData = await api('/api/v2/zerotouch-mail/expenses/summary?months=6');
  } catch (e) { failed = true; }
  try {
    monthData = await api('/api/v2/zerotouch-mail/expenses?month=' + encodeURIComponent(ztExpSelectedMonth));
  } catch (e) { failed = true; }
  if (token !== ztExpToken) return;
  if (summaryData && summaryData.summary) ztExpSummaryLast = summaryData.summary;
  if (monthData && monthData.expenses) ztExpMonthLast = monthData.expenses;
  ztExpFailed = failed;
  const b2 = document.getElementById('zt-exp-body');
  if (b2) b2.innerHTML = ztExpBodyHtml();
  /* A failure with good data still on screen is reported in the
     note under the section, as Features 2–4 do. */
  if (failed && (ztExpSummaryLast || ztExpMonthLast)) ztExpNote(ztLt('expensesLoadError'), true);
  else ztExpNote('', false);
}
async function ztLoadExpMonth() {
  const token = ++ztExpToken;
  const month = ztExpSelectedMonth || ztExpCurrentMonth();
  let data = null;
  let failed = false;
  try {
    data = await api('/api/v2/zerotouch-mail/expenses?month=' + encodeURIComponent(month));
  } catch (e) { failed = true; }
  if (token !== ztExpToken) return;
  if (data && data.expenses) ztExpMonthLast = data.expenses;
  ztExpFailed = failed;
  const body = document.getElementById('zt-exp-body');
  if (body) body.innerHTML = ztExpBodyHtml();
  if (failed && ztExpMonthLast) ztExpNote(ztLt('expensesLoadError'), true);
  else ztExpNote('', false);
}
function ztExpSelectMonth(ym) {
  if (!ym || !/^\d{4}-\d{2}$/.test(ym)) return;
  if (ym > ztExpCurrentMonth()) return; /* never select a future month */
  if (ym === ztExpSelectedMonth && ztExpMonthLast) return;
  ztExpSelectedMonth = ym;
  ztExpMonthLast = null;
  ztExpFailed = false;
  ztExpNote('', false);
  const body = document.getElementById('zt-exp-body');
  if (body) body.innerHTML = ztExpBodyHtml();
  ztLoadExpMonth();
}
/* One delegated click handler for the section's buttons and chart
   bars (installed once — the guard survives the script loading
   twice). Delegation is needed because the buttons and bars only
   enter the DOM when renderBriefing assigns container.innerHTML,
   after the section string is built. */
if (!window.ZEROTOUCH._expClickBound) {
  window.ZEROTOUCH._expClickBound = true;
  document.addEventListener('click', function (ev) {
    const t = ev.target && ev.target.closest ? ev.target.closest('#zt-exp-prev, #zt-exp-next, [data-zt-exp-retry], [data-zt-exp-month]') : null;
    if (!t) return;
    if (t.id === 'zt-exp-prev') ztExpSelectMonth(ztExpShiftMonth(ztExpSelectedMonth || ztExpCurrentMonth(), -1));
    else if (t.id === 'zt-exp-next') ztExpSelectMonth(ztExpShiftMonth(ztExpSelectedMonth || ztExpCurrentMonth(), 1));
    else if (t.hasAttribute('data-zt-exp-month')) ztExpSelectMonth(t.getAttribute('data-zt-exp-month'));
    else ztLoadExpenses();
  });
}
window.ZEROTOUCH.registerSection('expenses', function (briefing, ctx) {
  ztLoadExpenses();
  /* Show the last API responses at once when we have them; the fresh
     fetches above replace them when they land. */
  const cached = (ztExpSummaryLast || ztExpMonthLast) ? ztExpBodyHtml()
    : '<p class="zt-empty">' + esc(ztLt('loadingExpenses')) + '</p>';
  return '<section class="zt-card zt-card-wide zt-expenses" id="zt-expenses">'
    + '<div class="zt-exp-head"><h3>' + esc(ztLt('expenses')) + '</h3></div>'
    + '<div id="zt-exp-body">' + cached + '</div>'
    + '<p class="zt-exp-note" id="zt-exp-note" hidden></p>'
    + '</section>';
});

/* ================= Feature 6: Inbox auto-organize (UI only) ================= */
/* Renders category tabs (All, Assignment, Bill, Interview, Offer,
   General) with counts from GET
   /api/v2/zerotouch-mail/organize?category=<...>&limit=50&offset=0
   (organize: {categories: {assignment, bill, interview, offer,
   general}, total, mails: [{message_id, subject, sender,
   received_at, category, snippet}]}, newest first) and the mail
   list for the selected tab: sender, subject, received date,
   category chip and snippet. "Scan inbox" posts
   POST /api/v2/zerotouch-mail/organize/scan (body '{}') and shows
   "Scanned N mails, N newly labelled, N updated" from the returned
   counts, then reloads the current tab. "Load more" fetches the
   next page with offset and appends it; it only appears when the
   last page was full (50 mails returned), so it never promises more
   mails than the API has. Every count, sender, subject, date and
   snippet on screen comes from those responses; with no mails at
   all the honest "No mails yet — connect Gmail to organise your
   inbox" empty state is shown, and an empty category shows its own
   "No assignment mails yet" style line — never filler. Labelling is
   automatic and local — the one-line note under the heading says
   so, and nothing here sends, pays, posts or deletes.
   Same shell-and-fill pattern as Features 2–5 (the registry is
   synchronous, so the section returns a shell immediately and fills
   it once the fetch resolves; a token guards against a stale fetch
   overwriting a newer one; ztOrgLast caches the last API response
   so a re-render shows real data at once while the fresh fetch
   runs). The organize section renders on the #/v2/zerotouch page
   through the existing V2PAGES['zerotouch'] entry and the existing
   compact guard — like Features 2–5 it never leaks into the
   dashboard compact briefing card. */
const ZT_ORG_CATS = ['all', 'assignment', 'bill', 'interview', 'offer', 'general'];
const ZT_ORG_LIMIT = 50;
function ztOrgCatLabel(cat) {
  switch (cat) {
    case 'all': return ztLt('catAll');
    case 'assignment': return ztLt('catAssignment');
    case 'bill': return ztLt('catBill');
    case 'interview': return ztLt('catInterview');
    case 'offer': return ztLt('catOffer');
    case 'general': return ztLt('catGeneral');
    default: return cat ? String(cat) : '';
  }
}
/* Tab counts are cached separately from the mail list, so switching
   tabs never flashes the counts to zero while the new list loads. */
let ztOrgCatsLast = null;
let ztOrgTotalLast = 0;
function ztOrgCatCount(cat) {
  if (cat === 'all') return ztOrgTotalLast || 0;
  if (!ztOrgCatsLast) return 0;
  return Number(ztOrgCatsLast[cat]) || 0;
}
function ztOrgEmptyKey(cat) {
  switch (cat) {
    case 'assignment': return 'noOrgAssignment';
    case 'bill': return 'noOrgBill';
    case 'interview': return 'noOrgInterview';
    case 'offer': return 'noOrgOffer';
    case 'general': return 'noOrgGeneral';
    default: return 'noMailsAll';
  }
}
function ztOrgTabsHtml() {
  return '<div class="zt-org-tabs" role="tablist">'
    + ZT_ORG_CATS.map(function (c) {
      const active = c === ztOrgCategory;
      return '<button type="button" class="zt-org-tab' + (active ? ' zt-org-tab-active' : '') + '" data-zt-org-cat="' + c + '" role="tab" aria-selected="' + (active ? 'true' : 'false') + '">'
        + esc(ztOrgCatLabel(c)) + ' <span class="zt-org-count">' + esc(String(ztOrgCatCount(c))) + '</span></button>';
    }).join('')
    + '</div>';
}
function ztOrgMailRow(m) {
  const cat = m.category ? String(m.category) : 'general';
  return '<li class="zt-row zt-org-row">'
    + '<div class="zt-row-main"><div class="zt-row-t">' + esc(m.subject || '') + '</div>'
    + '<div class="zt-row-s">' + esc(m.sender || '') + ' · ' + esc(ztFmtDue(m.received_at)) + '</div>'
    + (m.snippet ? '<div class="zt-org-snippet">' + esc(m.snippet) + '</div>' : '')
    + '</div>'
    + '<span class="zt-chip zt-chip-source">' + esc(ztOrgCatLabel(cat)) + '</span>'
    + '</li>';
}
function ztOrgBodyHtml() {
  /* Whole-section error, only when nothing is cached. */
  if (ztOrgFailed && !ztOrgLast) {
    return '<p class="zt-empty">' + esc(ztLt('organizeLoadError')) + '</p>'
      + '<button type="button" class="btn btn-outline" data-zt-org-retry>' + esc(ztLt('retry')) + '</button>';
  }
  const org = ztOrgLast;
  let html = ztOrgTabsHtml();
  if (!org) {
    html += '<p class="zt-empty">' + esc(ztLt('loadingOrganize')) + '</p>';
    return html;
  }
  const mails = org.mails || [];
  if (!mails.length) {
    html += '<p class="zt-empty">' + esc(ztLt(ztOrgEmptyKey(ztOrgCategory))) + '</p>';
    return html;
  }
  html += '<ul class="zt-list">' + mails.map(ztOrgMailRow).join('') + '</ul>';
  /* The last page was full, so the API may have more. */
  if (ztOrgHasMore) {
    html += '<button type="button" class="btn btn-outline zt-org-more" id="zt-org-more">' + esc(ztLt('loadMore')) + '</button>';
  }
  return html;
}
function ztOrgNote(msg, isError) {
  const note = document.getElementById('zt-org-note');
  if (!note) return;
  if (!msg) { note.hidden = true; note.textContent = ''; note.classList.remove('zt-org-error'); return; }
  note.textContent = msg;
  note.hidden = false;
  note.classList.toggle('zt-org-error', !!isError);
}
/* Counts come from the scan response; the sentence is built per
   language because Bengali puts the count before the noun — same
   pattern as Feature 2's ztScanResultText. */
function ztOrgScanResultText(scanned, labelled, updated) {
  const s = (scanned === null || scanned === undefined) ? 0 : scanned;
  const l = (labelled === null || labelled === undefined) ? 0 : labelled;
  const u = (updated === null || updated === undefined) ? 0 : updated;
  if (LANG === 'bn') return s + 'টি মেইল স্ক্যান হয়েছে, ' + l + 'টি নতুন লেবেল পেয়েছে, ' + u + 'টি আপডেট হয়েছে';
  return 'Scanned ' + s + ' mails, ' + l + ' newly labelled, ' + u + ' updated';
}
let ztOrgToken = 0;
let ztOrgLast = null; /* {categories, total, mails[]} — mails accumulate across pages for the current tab */
let ztOrgCategory = 'all';
let ztOrgOffset = 0;
let ztOrgHasMore = false;
let ztOrgFailed = false;
async function ztLoadOrganize(cat, append, keepNote) {
  const token = ++ztOrgToken;
  const nextCat = cat || ztOrgCategory;
  if (!append) {
    /* A tab switch clears the cached list (the new tab's list is
       fetched fresh); a re-render of the same tab keeps it. */
    if (nextCat !== ztOrgCategory) { ztOrgLast = null; ztOrgOffset = 0; ztOrgHasMore = false; }
    ztOrgCategory = nextCat;
  }
  const offset = append ? ztOrgOffset : 0;
  const body = document.getElementById('zt-org-body');
  if (body && !ztOrgLast && !append) body.innerHTML = '<p class="zt-empty">' + esc(ztLt('loadingOrganize')) + '</p>';
  if (append) {
    const more = document.getElementById('zt-org-more');
    if (more) { more.disabled = true; more.textContent = ztLt('loadingMore'); }
  }
  let data;
  try {
    data = await api('/api/v2/zerotouch-mail/organize?category=' + encodeURIComponent(ztOrgCategory) + '&limit=' + ZT_ORG_LIMIT + '&offset=' + offset);
  } catch (e) {
    if (token !== ztOrgToken) return;
    ztOrgFailed = true;
    /* Keep the last good list on screen; the failure is reported in
       the note under the section (or, with nothing cached, as a
       whole-section error with a retry button). */
    if (ztOrgLast) {
      ztOrgNote(ztLt('organizeLoadError'), true);
      const b2 = document.getElementById('zt-org-body');
      if (b2) b2.innerHTML = ztOrgBodyHtml(); /* restores the Load more button */
    } else if (body) {
      body.innerHTML = ztOrgBodyHtml();
    }
    return;
  }
  if (token !== ztOrgToken) return;
  const org = (data && data.organize) || { categories: {}, total: 0, mails: [] };
  const page = org.mails || [];
  const prev = (append && ztOrgLast) ? (ztOrgLast.mails || []) : [];
  ztOrgLast = { categories: org.categories || {}, total: org.total || 0, mails: prev.concat(page) };
  ztOrgCatsLast = ztOrgLast.categories;
  ztOrgTotalLast = ztOrgLast.total;
  ztOrgOffset = ztOrgLast.mails.length;
  ztOrgHasMore = page.length === ZT_ORG_LIMIT;
  ztOrgFailed = false;
  const b3 = document.getElementById('zt-org-body');
  if (b3) b3.innerHTML = ztOrgBodyHtml();
  /* A scan-triggered reload (keepNote) must NOT clear the scan
     result note it just set — that erased "Scanned N mails..."
     within one fetch round-trip. Any other reload clears it. */
  if (!keepNote) ztOrgNote('', false);
}
async function ztScanOrganize(btn) {
  if (!btn || btn.disabled) return;
  btn.disabled = true;
  const orig = btn.textContent;
  btn.textContent = '↻ ' + ztLt('scanning');
  ztOrgNote('', false);
  let data;
  try {
    data = await api('/api/v2/zerotouch-mail/organize/scan', { method: 'POST', body: '{}' });
  } catch (e) {
    ztOrgNote(ztLt('scanOrganizeError'), true);
    btn.disabled = false;
    btn.textContent = orig;
    return;
  }
  btn.disabled = false;
  btn.textContent = orig;
  ztOrgNote(ztOrgScanResultText(data && data.scanned, data && data.newly_labelled, data && data.updated), false);
  /* keepNote: the reload below must not clear this result note. */
  ztLoadOrganize(ztOrgCategory, false, true);
}
/* One delegated click handler for the section's buttons and tabs
   (installed once — the guard survives the script loading twice).
   Delegation is needed because the buttons/tabs only enter the DOM
   when renderBriefing assigns container.innerHTML, after the
   section string is built. */
if (!window.ZEROTOUCH._orgClickBound) {
  window.ZEROTOUCH._orgClickBound = true;
  document.addEventListener('click', function (ev) {
    const t = ev.target && ev.target.closest ? ev.target.closest('#zt-scan-organize, #zt-org-more, [data-zt-org-retry], [data-zt-org-cat]') : null;
    if (!t) return;
    if (t.id === 'zt-scan-organize') ztScanOrganize(t);
    else if (t.id === 'zt-org-more') ztLoadOrganize(ztOrgCategory, true);
    else if (t.hasAttribute('data-zt-org-cat')) ztLoadOrganize(t.getAttribute('data-zt-org-cat'));
    else ztLoadOrganize(ztOrgCategory);
  });
}
window.ZEROTOUCH.registerSection('organize', function (briefing, ctx) {
  ztLoadOrganize(ztOrgCategory);
  /* Show the last API response at once when we have one; the fresh
     fetch above replaces it when it lands. */
  const cached = ztOrgLast ? ztOrgBodyHtml()
    : '<p class="zt-empty">' + esc(ztLt('loadingOrganize')) + '</p>';
  return '<section class="zt-card zt-card-wide zt-organize" id="zt-organize">'
    + '<div class="zt-org-head"><h3>' + esc(ztLt('organize')) + '</h3>'
    + '<button type="button" class="btn btn-outline zt-scan-organize" id="zt-scan-organize">↻ ' + esc(ztLt('scanInbox')) + '</button></div>'
    + '<p class="zt-org-note-line">' + esc(ztLt('organizeNote')) + '</p>'
    + '<div id="zt-org-body">' + cached + '</div>'
    + '<p class="zt-org-note" id="zt-org-note" hidden></p>'
    + '</section>';
});

/* ================= Feature 7: Opportunity watcher (UI only) ================= */
/* Renders type tabs (All, Interview, Scholarship, Job) with counts
   from GET
   /api/v2/zerotouch-mail/opportunities?type=<all|interview|scholarship|job>&limit=50&offset=0
   (opportunities: {counts: {interview, scholarship, job}, total,
   items: [{message_id, subject, sender, received_at, type,
   snippet}]}, newest first) and the opportunity list for the
   selected tab: subject, sender, received date (ztFmtDue, as
   Feature 6 does), type chip and snippet. "Scan for opportunities"
   posts POST /api/v2/zerotouch-mail/opportunities/scan (body '{}')
   and shows "Scanned N mails, N new opportunities, N notified"
   from the returned counts, then reloads the current tab. "Load
   more" fetches the next page with offset and appends it; it only
   appears when the last page was full (50 items returned), so it
   never promises more opportunities than the API has. Every count,
   sender, subject, date and snippet on screen comes from those
   responses; with no opportunities at all the honest "No
   opportunities yet — connect Gmail and new interview, scholarship
   or job mails will appear here" empty state is shown, and an empty
   type shows its own "No interview calls yet" style line — never
   filler. Opportunities are found automatically on this device and
   a notification is sent for each new one — the one-line note under
   the heading says so, and nothing here sends, pays, posts or
   deletes.
   Same shell-and-fill pattern as Features 2–6 (the registry is
   synchronous, so the section returns a shell immediately and fills
   it once the fetch resolves; a token guards against a stale fetch
   overwriting a newer one; ztOppLast caches the last API response
   so a re-render shows real data at once while the fresh fetch
   runs). The opportunities section renders on the #/v2/zerotouch
   page through the existing V2PAGES['zerotouch'] entry and the
   existing compact guard — like Features 2–6 it never leaks into
   the dashboard compact briefing card. Tabs, rows and snippets
   reuse the Feature 6 organize classes (.zt-org-tabs, .zt-org-tab,
   .zt-org-count, .zt-org-row, .zt-org-snippet); only the
   section-specific head, note and "Load more" classes are new. */
const ZT_OPP_TYPES = ['all', 'interview', 'scholarship', 'job'];
const ZT_OPP_LIMIT = 50;
function ztOppTypeLabel(type) {
  switch (type) {
    case 'all': return ztLt('typeAll');
    case 'interview': return ztLt('typeInterview');
    case 'scholarship': return ztLt('typeScholarship');
    case 'job': return ztLt('typeJob');
    default: return type ? String(type) : '';
  }
}
/* Tab counts are cached separately from the item list, so switching
   tabs never flashes the counts to zero while the new list loads —
   same pattern as Feature 6's ztOrgCatsLast / ztOrgTotalLast. */
let ztOppCountsLast = null;
let ztOppTotalLast = 0;
function ztOppTypeCount(type) {
  if (type === 'all') return ztOppTotalLast || 0;
  if (!ztOppCountsLast) return 0;
  return Number(ztOppCountsLast[type]) || 0;
}
function ztOppEmptyKey(type) {
  switch (type) {
    case 'interview': return 'noOppInterview';
    case 'scholarship': return 'noOppScholarship';
    case 'job': return 'noOppJob';
    default: return 'noOppsAll';
  }
}
function ztOppTabsHtml() {
  return '<div class="zt-org-tabs" role="tablist">'
    + ZT_OPP_TYPES.map(function (t) {
      const active = t === ztOppType;
      return '<button type="button" class="zt-org-tab' + (active ? ' zt-org-tab-active' : '') + '" data-zt-opp-type="' + t + '" role="tab" aria-selected="' + (active ? 'true' : 'false') + '">'
        + esc(ztOppTypeLabel(t)) + ' <span class="zt-org-count">' + esc(String(ztOppTypeCount(t))) + '</span></button>';
    }).join('')
    + '</div>';
}
function ztOppItemRow(it) {
  const type = it.type ? String(it.type) : 'job';
  return '<li class="zt-row zt-org-row">'
    + '<div class="zt-row-main"><div class="zt-row-t">' + esc(it.subject || '') + '</div>'
    + '<div class="zt-row-s">' + esc(it.sender || '') + ' · ' + esc(ztFmtDue(it.received_at)) + '</div>'
    + (it.snippet ? '<div class="zt-org-snippet">' + esc(it.snippet) + '</div>' : '')
    + '</div>'
    + '<span class="zt-chip zt-chip-source">' + esc(ztOppTypeLabel(type)) + '</span>'
    + '</li>';
}
function ztOppBodyHtml() {
  /* Whole-section error, only when nothing is cached. */
  if (ztOppFailed && !ztOppLast) {
    return '<p class="zt-empty">' + esc(ztLt('oppsLoadError')) + '</p>'
      + '<button type="button" class="btn btn-outline" data-zt-opp-retry>' + esc(ztLt('retry')) + '</button>';
  }
  const opp = ztOppLast;
  let html = ztOppTabsHtml();
  if (!opp) {
    html += '<p class="zt-empty">' + esc(ztLt('loadingOpps')) + '</p>';
    return html;
  }
  const items = opp.items || [];
  if (!items.length) {
    html += '<p class="zt-empty">' + esc(ztLt(ztOppEmptyKey(ztOppType))) + '</p>';
    return html;
  }
  html += '<ul class="zt-list">' + items.map(ztOppItemRow).join('') + '</ul>';
  /* The last page was full, so the API may have more. */
  if (ztOppHasMore) {
    html += '<button type="button" class="btn btn-outline zt-org-more" id="zt-opp-more">' + esc(ztLt('loadMore')) + '</button>';
  }
  return html;
}
function ztOppNote(msg, isError) {
  const note = document.getElementById('zt-opp-note');
  if (!note) return;
  if (!msg) { note.hidden = true; note.textContent = ''; note.classList.remove('zt-opp-error'); return; }
  note.textContent = msg;
  note.hidden = false;
  note.classList.toggle('zt-opp-error', !!isError);
}
/* Counts come from the scan response; the sentence is built per
   language because Bengali puts the count before the noun — same
   pattern as Feature 2's ztScanResultText. */
function ztOppScanResultText(scanned, newlyFound, notified) {
  const s = (scanned === null || scanned === undefined) ? 0 : scanned;
  const n = (newlyFound === null || newlyFound === undefined) ? 0 : newlyFound;
  const t = (notified === null || notified === undefined) ? 0 : notified;
  if (LANG === 'bn') return s + 'টি মেইল স্ক্যান হয়েছে, ' + n + 'টি নতুন সুযোগ পাওয়া গেছে, ' + t + 'টি বিজ্ঞপ্তি দেওয়া হয়েছে';
  return 'Scanned ' + s + ' mails, ' + n + ' new opportunities, ' + t + ' notified';
}
let ztOppToken = 0;
let ztOppLast = null; /* {counts, total, items[]} — items accumulate across pages for the current tab */
let ztOppType = 'all';
let ztOppOffset = 0;
let ztOppHasMore = false;
let ztOppFailed = false;
async function ztLoadOpportunities(type, append, keepNote) {
  const token = ++ztOppToken;
  const nextType = type || ztOppType;
  if (!append) {
    /* A tab switch clears the cached list (the new tab's list is
       fetched fresh); a re-render of the same tab keeps it. */
    if (nextType !== ztOppType) { ztOppLast = null; ztOppOffset = 0; ztOppHasMore = false; }
    ztOppType = nextType;
  }
  const offset = append ? ztOppOffset : 0;
  const body = document.getElementById('zt-opp-body');
  if (body && !ztOppLast && !append) body.innerHTML = '<p class="zt-empty">' + esc(ztLt('loadingOpps')) + '</p>';
  if (append) {
    const more = document.getElementById('zt-opp-more');
    if (more) { more.disabled = true; more.textContent = ztLt('loadingMore'); }
  }
  let data;
  try {
    data = await api('/api/v2/zerotouch-mail/opportunities?type=' + encodeURIComponent(ztOppType) + '&limit=' + ZT_OPP_LIMIT + '&offset=' + offset);
  } catch (e) {
    if (token !== ztOppToken) return;
    ztOppFailed = true;
    /* Keep the last good list on screen; the failure is reported in
       the note under the section (or, with nothing cached, as a
       whole-section error with a retry button). */
    if (ztOppLast) {
      ztOppNote(ztLt('oppsLoadError'), true);
      const b2 = document.getElementById('zt-opp-body');
      if (b2) b2.innerHTML = ztOppBodyHtml(); /* restores the Load more button */
    } else if (body) {
      body.innerHTML = ztOppBodyHtml();
    }
    return;
  }
  if (token !== ztOppToken) return;
  const opp = (data && data.opportunities) || { counts: {}, total: 0, items: [] };
  const page = opp.items || [];
  const prev = (append && ztOppLast) ? (ztOppLast.items || []) : [];
  ztOppLast = { counts: opp.counts || {}, total: opp.total || 0, items: prev.concat(page) };
  ztOppCountsLast = ztOppLast.counts;
  ztOppTotalLast = ztOppLast.total;
  ztOppOffset = ztOppLast.items.length;
  ztOppHasMore = page.length === ZT_OPP_LIMIT;
  ztOppFailed = false;
  const b3 = document.getElementById('zt-opp-body');
  if (b3) b3.innerHTML = ztOppBodyHtml();
  /* A scan-triggered reload (keepNote) must NOT clear the scan
     result note it just set — that erased "Scanned N mails..."
     within one fetch round-trip (the Feature 6 fix). Any other
     reload clears it. */
  if (!keepNote) ztOppNote('', false);
}
async function ztScanOpportunities(btn) {
  if (!btn || btn.disabled) return;
  btn.disabled = true;
  const orig = btn.textContent;
  btn.textContent = '↻ ' + ztLt('scanning');
  ztOppNote('', false);
  let data;
  try {
    data = await api('/api/v2/zerotouch-mail/opportunities/scan', { method: 'POST', body: '{}' });
  } catch (e) {
    ztOppNote(ztLt('scanOppsError'), true);
    btn.disabled = false;
    btn.textContent = orig;
    return;
  }
  btn.disabled = false;
  btn.textContent = orig;
  ztOppNote(ztOppScanResultText(data && data.scanned, data && data.newly_found, data && data.notified), false);
  /* keepNote: the reload below must not clear this result note. */
  ztLoadOpportunities(ztOppType, false, true);
}
/* One delegated click handler for the section's buttons and tabs
   (installed once — the guard survives the script loading twice).
   Delegation is needed because the buttons/tabs only enter the DOM
   when renderBriefing assigns container.innerHTML, after the
   section string is built. */
if (!window.ZEROTOUCH._oppClickBound) {
  window.ZEROTOUCH._oppClickBound = true;
  document.addEventListener('click', function (ev) {
    const t = ev.target && ev.target.closest ? ev.target.closest('#zt-scan-opps, #zt-opp-more, [data-zt-opp-retry], [data-zt-opp-type]') : null;
    if (!t) return;
    if (t.id === 'zt-scan-opps') ztScanOpportunities(t);
    else if (t.id === 'zt-opp-more') ztLoadOpportunities(ztOppType, true);
    else if (t.hasAttribute('data-zt-opp-type')) ztLoadOpportunities(t.getAttribute('data-zt-opp-type'));
    else ztLoadOpportunities(ztOppType);
  });
}
window.ZEROTOUCH.registerSection('opportunities', function (briefing, ctx) {
  ztLoadOpportunities(ztOppType);
  /* Show the last API response at once when we have one; the fresh
     fetch above replaces it when it lands. */
  const cached = ztOppLast ? ztOppBodyHtml()
    : '<p class="zt-empty">' + esc(ztLt('loadingOpps')) + '</p>';
  return '<section class="zt-card zt-card-wide zt-opportunities" id="zt-opportunities">'
    + '<div class="zt-opp-head"><h3>' + esc(ztLt('opportunities')) + '</h3>'
    + '<button type="button" class="btn btn-outline zt-scan-opps" id="zt-scan-opps">↻ ' + esc(ztLt('scanOpps')) + '</button></div>'
    + '<p class="zt-opp-note-line">' + esc(ztLt('oppsNote')) + '</p>'
    + '<div id="zt-opp-body">' + cached + '</div>'
    + '<p class="zt-opp-note" id="zt-opp-note" hidden></p>'
    + '</section>';
});

/* ================= Feature 8: Weather alert (UI only) ================= */
/* Renders tomorrow's rain alert from GET
   /api/v2/zerotouch-daily/weather-alert
   (weather_alert: {date: 'YYYY-MM-DD' (tomorrow), will_rain,
   probability: 0-100 or null, expected_mm or null, summary,
   checked_at or null}). Tomorrow's long date and a rain / no-rain
   chip lead; the API's summary string is the headline; on rain the
   probability % and expected mm are shown (only when the response
   gives them — a null probability or mm is simply omitted, never
   shown as 0); checked_at renders with ztFmtDue when present.
   "Check now" posts POST /api/v2/zerotouch-daily/weather-alert/check
   (body '{}') and shows a result note from the returned
   will_rain/notified: rain + notified -> "Checked — rain expected
   tomorrow, notification sent" (or "Checked — already notified for
   tomorrow" when an earlier check this session already returned
   notified=true, so the notification predates this check); rain
   without a notification -> "Checked — rain expected tomorrow";
   no rain -> "Checked — no rain tomorrow". The note survives the
   post-check reload via the keepNote pattern from Features 6/7.
   A fetch failure (the contract's 502 {"ok": false, "error":
   "weather unavailable"} — api() throws on it, so it lands in the
   catch) leaves the honest "Weather unavailable right now — try
   again later" state — never a made-up forecast. The one-line note
   under the heading states the alert is checked every evening from
   Open-Meteo for Dhaka and that a notification comes the evening
   before rain. This section is tomorrow's rain alert only — it
   never duplicates the briefing's today-weather card. Same
   shell-and-fill pattern as Features 2–7 (the registry is
   synchronous, so the section returns a shell immediately and fills
   it once the fetch resolves; a token guards against a stale fetch
   overwriting a newer one; ztWeatherAlertLast caches the last API
   response so a re-render shows real data at once while the fresh
   fetch runs). The section renders on the #/v2/zerotouch page
   through the existing V2PAGES['zerotouch'] entry and the existing
   compact guard — like Features 2–7 it never leaks into the
   dashboard compact briefing card. */
let ztWeatherAlertToken = 0;
let ztWeatherAlertLast = null; /* the weather_alert object, or null */
let ztWeatherAlertFailed = false;
let ztWeatherAlertNotified = false; /* a check this session already returned notified=true */
function ztWeatherAlertNote(msg, isError) {
  const note = document.getElementById('zt-wa-note');
  if (!note) return;
  if (!msg) { note.hidden = true; note.textContent = ''; note.classList.remove('zt-wa-error'); return; }
  note.textContent = msg;
  note.hidden = false;
  note.classList.toggle('zt-wa-error', !!isError);
}
/* Result wording is derived only from the check response's
   will_rain/notified values, plus whether an earlier check this
   session already returned notified=true (see the block comment
   above): a second notified=true can only mean the notification
   predates this check. */
function ztCheckWeatherResultText(willRain, notified) {
  if (!willRain) return ztLt('checkNoRain');
  if (notified) {
    if (ztWeatherAlertNotified) return ztLt('checkAlreadyNotified');
    return ztLt('checkRainNotified');
  }
  return ztLt('checkRain');
}
function ztWeatherAlertNum(n) {
  const v = Number(n);
  return isNaN(v) ? String(n) : v.toLocaleString(ztLoc());
}
function ztWeatherAlertHtml(wa) {
  if (!wa) return '<p class="zt-empty">' + esc(ztLt('loadingWeatherAlert')) + '</p>';
  const rain = !!wa.will_rain;
  const dateLine = wa.date ? esc(ztLt('tomorrow')) + ', ' + esc(ztFmtDateLong(wa.date)) : esc(ztLt('tomorrow'));
  let detail = '';
  if (rain) {
    const parts = [];
    if (wa.probability !== null && wa.probability !== undefined && wa.probability !== '') {
      parts.push(esc(ztLt('rainChance')) + ': ' + esc(ztWeatherAlertNum(wa.probability)) + '%');
    }
    if (wa.expected_mm !== null && wa.expected_mm !== undefined && wa.expected_mm !== '') {
      parts.push(esc(ztLt('expectedRain')) + ': ' + esc(ztWeatherAlertNum(wa.expected_mm)) + ' mm');
    }
    if (parts.length) detail = '<p class="zt-wa-detail">' + parts.join(' · ') + '</p>';
  }
  const checked = wa.checked_at
    ? '<p class="zt-wa-checked">' + esc(ztLt('checkedAt')) + ' ' + esc(ztFmtDue(wa.checked_at)) + '</p>'
    : '';
  return '<div class="zt-wa-state">'
    + '<span class="zt-chip ' + (rain ? 'zt-chip-rain' : 'zt-chip-dry') + '">' + esc(ztLt(rain ? 'rainExpected' : 'noRain')) + '</span>'
    + '<span class="zt-wa-date">' + dateLine + '</span></div>'
    + (wa.summary ? '<p class="zt-wa-summary">' + esc(wa.summary) + '</p>' : '')
    + detail + checked;
}
function ztWeatherAlertBodyHtml() {
  /* Whole-section error, only when nothing is cached. */
  if (ztWeatherAlertFailed && !ztWeatherAlertLast) {
    return '<p class="zt-empty">' + esc(ztLt('weatherUnavailable')) + '</p>'
      + '<button type="button" class="btn btn-outline" data-zt-wa-retry>' + esc(ztLt('retry')) + '</button>';
  }
  return ztWeatherAlertHtml(ztWeatherAlertLast);
}
async function ztLoadWeatherAlert(keepNote) {
  const token = ++ztWeatherAlertToken;
  const body = document.getElementById('zt-wa-body');
  if (body && !ztWeatherAlertLast) body.innerHTML = '<p class="zt-empty">' + esc(ztLt('loadingWeatherAlert')) + '</p>';
  let data;
  try {
    data = await api('/api/v2/zerotouch-daily/weather-alert');
  } catch (e) {
    if (token !== ztWeatherAlertToken) return;
    ztWeatherAlertFailed = true;
    /* Keep the last good alert on screen; the failure is reported
       in the note under the section (or, with nothing cached, as a
       whole-section error with a retry button). */
    if (ztWeatherAlertLast) {
      ztWeatherAlertNote(ztLt('weatherUnavailable'), true);
      const b2 = document.getElementById('zt-wa-body');
      if (b2) b2.innerHTML = ztWeatherAlertBodyHtml();
    } else if (body) {
      body.innerHTML = ztWeatherAlertBodyHtml();
    }
    return;
  }
  if (token !== ztWeatherAlertToken) return;
  ztWeatherAlertLast = (data && data.weather_alert) || null;
  /* A successful fetch with no weather_alert object is treated the
     same as unavailable — never render a made-up forecast. */
  ztWeatherAlertFailed = !ztWeatherAlertLast;
  const b3 = document.getElementById('zt-wa-body');
  if (b3) b3.innerHTML = ztWeatherAlertBodyHtml();
  /* A check-triggered reload (keepNote) must NOT clear the check
     result note it just set — that erased "Checked …" within one
     fetch round-trip (the Feature 6 fix). Any other reload clears
     it. */
  if (!keepNote) ztWeatherAlertNote('', false);
}
async function ztCheckWeatherAlert(btn) {
  if (!btn || btn.disabled) return;
  btn.disabled = true;
  const orig = btn.textContent;
  btn.textContent = '↻ ' + ztLt('checkingWeather');
  ztWeatherAlertNote('', false);
  let data;
  try {
    data = await api('/api/v2/zerotouch-daily/weather-alert/check', { method: 'POST', body: '{}' });
  } catch (e) {
    ztWeatherAlertNote(ztLt('checkWeatherError'), true);
    btn.disabled = false;
    btn.textContent = orig;
    return;
  }
  btn.disabled = false;
  btn.textContent = orig;
  const willRain = !!(data && data.will_rain);
  const notified = !!(data && data.notified);
  ztWeatherAlertNote(ztCheckWeatherResultText(willRain, notified), false);
  if (notified) ztWeatherAlertNotified = true;
  /* keepNote: the reload below must not clear this result note. */
  ztLoadWeatherAlert(true);
}
/* One delegated click handler for the section's buttons (installed
   once — the guard survives the script loading twice). Delegation is
   needed because the buttons only enter the DOM when renderBriefing
   assigns container.innerHTML, after the section string is built. */
if (!window.ZEROTOUCH._waClickBound) {
  window.ZEROTOUCH._waClickBound = true;
  document.addEventListener('click', function (ev) {
    const t = ev.target && ev.target.closest ? ev.target.closest('#zt-check-weather, [data-zt-wa-retry]') : null;
    if (!t) return;
    if (t.id === 'zt-check-weather') ztCheckWeatherAlert(t);
    else ztLoadWeatherAlert();
  });
}
window.ZEROTOUCH.registerSection('weather-alert', function (briefing, ctx) {
  ztLoadWeatherAlert();
  /* Show the last API response at once when we have one; the fresh
     fetch above replaces it when it lands. */
  const cached = ztWeatherAlertLast ? ztWeatherAlertBodyHtml()
    : '<p class="zt-empty">' + esc(ztLt('loadingWeatherAlert')) + '</p>';
  return '<section class="zt-card zt-card-wide zt-weather-alert" id="zt-weather-alert">'
    + '<div class="zt-wa-head"><h3>' + esc(ztLt('weatherAlert')) + '</h3>'
    + '<button type="button" class="btn btn-outline zt-check-weather" id="zt-check-weather">↻ ' + esc(ztLt('checkWeather')) + '</button></div>'
    + '<p class="zt-wa-note-line">' + esc(ztLt('weatherAlertNote')) + '</p>'
    + '<div id="zt-wa-body">' + cached + '</div>'
    + '<p class="zt-wa-note" id="zt-wa-note" hidden></p>'
    + '</section>';
});

/* ================= Feature 9: News digest + birthdays (UI only) ================= */
/* TWO sections, registered separately so each fills independently.
   --- News digest ---
   Renders today's headlines from GET
   /api/v2/zerotouch-daily/news?date=YYYY-MM-DD
   (news: {date, items: [{title, link, source, published_at}],
   sources: [...]}). Each item shows its title as a link opening in
   a new tab (rel="noopener"), the source name and the published
   time via the existing ztFmtDue helper. "Refresh" re-fetches the
   digest for the same date. A fetch failure (the contract's 502
   {"ok": false, "error": "news unavailable"} — api() throws on it,
   so it lands in the catch) leaves the honest "News unavailable
   right now — try again later" state — never made-up headlines.
   With no items the honest "No news items for today yet" line
   shows. The note under the heading names the sources from the
   response's sources array ("From Prothom Alo and BBC Bangla");
   when the response carries no sources list it falls back to that
   same static string, so if the engine later adds Daily Star the
   note follows the response (or the fallback string is the only
   change needed).
   --- Birthdays ---
   Renders from GET /api/v2/zerotouch-daily/birthdays
   (birthdays: {upcoming: [{id, name, month, day, year, next_date,
   days_until}], all: [{id, name, month, day, year}]}). The upcoming
   list shows each name, its next date and an "in N days" / "today"
   badge; the birth year is shown only when the response gives one.
   The full list shows every birthday with a delete (×) button per
   row — the delete is the user's own tap, nothing is confirmed
   automatically; after a delete the list reloads and a result note
   ("Birthday removed") is shown. The add form (name, month
   dropdown 1–12, day 1–31, optional year) validates on the client
   first — non-empty name, a day that exists in the chosen month
   (February allows 29), year 1900–current year when given — and
   posts POST /api/v2/zerotouch-daily/birthdays; on success the
   form clears, the list reloads and "Added <name>" shows; on a
   400 the API's own error text is shown verbatim (err.message),
   never a generic message. With no birthdays at all the honest
   "No birthdays added yet — add one to get a reminder 7 days and
   1 day before" empty state shows, and the note under the heading
   states reminders come 7 days and 1 day before each birthday,
   and on the day. Birthdays come only from Shuvro's own input —
   the app has no other source for them.
   Both sections follow the same shell-and-fill pattern as
   Features 2–8 (the registry is synchronous, so each section
   returns a shell immediately and fills it once the fetch
   resolves; a token guards against a stale fetch overwriting a
   newer one; ztNewsLast / ztBdayLast cache the last API responses
   so a re-render shows real data at once while the fresh fetch
   runs). Both render on the #/v2/zerotouch page through the
   existing V2PAGES['zerotouch'] entry and the existing compact
   guard — like Features 2–8 they never leak into the dashboard
   compact briefing card. */

/* ---- News digest ---- */
function ztNewsToday() {
  const n = new Date();
  return n.getFullYear() + '-' + String(n.getMonth() + 1).padStart(2, '0') + '-' + String(n.getDate()).padStart(2, '0');
}
/* The sources note names exactly the sources the response reports
   ("From Prothom Alo and BBC Bangla"); with no sources list in the
   response it falls back to that same static string (the
   newsSources key, bn + en). */
function ztNewsSourcesText(sources) {
  const list = (sources || []).filter(function (s) { return s !== null && s !== undefined && String(s) !== ''; }).map(function (s) { return String(s); });
  if (!list.length) return ztLt('newsSources');
  if (LANG === 'bn') {
    const joined = list.length === 1 ? list[0] : list.slice(0, -1).join(', ') + ' ও ' + list[list.length - 1];
    return joined + ' থেকে';
  }
  const joined = list.length === 1 ? list[0] : list.slice(0, -1).join(', ') + ' and ' + list[list.length - 1];
  return 'From ' + joined;
}
function ztNewsDigestRow(n) {
  const title = esc(n.title || '');
  const titleHtml = n.link
    ? '<a class="zt-news-link" href="' + esc(n.link) + '" target="_blank" rel="noopener">' + title + '</a>'
    : '<span>' + title + '</span>';
  const meta = [];
  if (n.source) meta.push(esc(n.source));
  if (n.published_at) meta.push(esc(ztFmtDue(n.published_at)));
  return '<li class="zt-row"><div class="zt-row-main"><div class="zt-row-t">' + titleHtml + '</div>'
    + (meta.length ? '<div class="zt-row-s">' + meta.join(' · ') + '</div>' : '')
    + '</div></li>';
}
function ztNewsDigestHtml(news) {
  const items = (news && news.items) || [];
  if (!items.length) return '<p class="zt-empty">' + esc(ztLt('noNewsToday')) + '</p>';
  return '<ul class="zt-list zt-news">' + items.map(ztNewsDigestRow).join('') + '</ul>';
}
function ztNewsDigestBodyHtml() {
  /* Whole-section error, only when nothing is cached. */
  if (ztNewsFailed && !ztNewsLast) {
    return '<p class="zt-empty">' + esc(ztLt('newsUnavailable')) + '</p>'
      + '<button type="button" class="btn btn-outline" data-zt-news-retry>' + esc(ztLt('retry')) + '</button>';
  }
  if (!ztNewsLast) return '<p class="zt-empty">' + esc(ztLt('loadingNews')) + '</p>';
  return ztNewsDigestHtml(ztNewsLast);
}
function ztNewsNote(msg, isError) {
  const note = document.getElementById('zt-news-note');
  if (!note) return;
  if (!msg) { note.hidden = true; note.textContent = ''; note.classList.remove('zt-wa-error'); return; }
  note.textContent = msg;
  note.hidden = false;
  note.classList.toggle('zt-wa-error', !!isError);
}
let ztNewsToken = 0;
let ztNewsLast = null; /* the news object {date, items, sources}, or null */
let ztNewsFailed = false;
let ztNewsDate = null; /* YYYY-MM-DD the digest was last fetched for */
async function ztLoadNews(date) {
  const token = ++ztNewsToken;
  const useDate = (date && /^\d{4}-\d{2}-\d{2}$/.test(date)) ? date : ztNewsToday();
  ztNewsDate = useDate;
  const body = document.getElementById('zt-news-body');
  if (body && !ztNewsLast) body.innerHTML = '<p class="zt-empty">' + esc(ztLt('loadingNews')) + '</p>';
  let data;
  try {
    data = await api('/api/v2/zerotouch-daily/news?date=' + encodeURIComponent(useDate));
  } catch (e) {
    if (token !== ztNewsToken) return;
    ztNewsFailed = true;
    /* Keep the last good digest on screen; the failure is reported
       in the note under the section (or, with nothing cached, as a
       whole-section error with a retry button). */
    if (ztNewsLast) {
      ztNewsNote(ztLt('newsUnavailable'), true);
      const b2 = document.getElementById('zt-news-body');
      if (b2) b2.innerHTML = ztNewsDigestBodyHtml();
    } else if (body) {
      body.innerHTML = ztNewsDigestBodyHtml();
    }
    return;
  }
  if (token !== ztNewsToken) return;
  ztNewsLast = (data && data.news) || null;
  /* A successful fetch with no news object is treated the same as
     unavailable — never render made-up headlines. */
  ztNewsFailed = !ztNewsLast;
  const b3 = document.getElementById('zt-news-body');
  if (b3) b3.innerHTML = ztNewsDigestBodyHtml();
  ztNewsNote('', false);
  /* The sources note follows the response's sources list. */
  const src = document.getElementById('zt-news-sources');
  if (src && ztNewsLast) src.textContent = ztNewsSourcesText(ztNewsLast.sources);
}
async function ztRefreshNews(btn) {
  if (!btn || btn.disabled) return;
  btn.disabled = true;
  const orig = btn.textContent;
  btn.textContent = '↻ ' + ztLt('refresh');
  ztNewsNote('', false);
  await ztLoadNews(ztNewsDate);
  btn.disabled = false;
  btn.textContent = orig;
}
/* One delegated click handler for the section's buttons (installed
   once — the guard survives the script loading twice). Delegation is
   needed because the buttons only enter the DOM when renderBriefing
   assigns container.innerHTML, after the section string is built. */
if (!window.ZEROTOUCH._newsClickBound) {
  window.ZEROTOUCH._newsClickBound = true;
  document.addEventListener('click', function (ev) {
    const t = ev.target && ev.target.closest ? ev.target.closest('#zt-refresh-news, [data-zt-news-retry]') : null;
    if (!t) return;
    if (t.id === 'zt-refresh-news') ztRefreshNews(t);
    else ztLoadNews(ztNewsDate);
  });
}
window.ZEROTOUCH.registerSection('news-digest', function (briefing, ctx) {
  ztLoadNews(briefing && briefing.date);
  /* Show the last API response at once when we have one; the fresh
     fetch above replaces it when it lands. */
  const cached = ztNewsLast ? ztNewsDigestBodyHtml()
    : '<p class="zt-empty">' + esc(ztLt('loadingNews')) + '</p>';
  return '<section class="zt-card zt-card-wide zt-news-digest" id="zt-news-digest">'
    + '<div class="zt-wa-head"><h3>' + esc(ztLt('newsDigest')) + '</h3>'
    + '<button type="button" class="btn btn-outline zt-refresh" id="zt-refresh-news">↻ ' + esc(ztLt('refresh')) + '</button></div>'
    + '<p class="zt-news-date">' + esc(ztFmtDateLong(ztNewsDate || ztNewsToday())) + '</p>'
    + '<p class="zt-wa-note-line" id="zt-news-sources">' + esc(ztNewsSourcesText(ztNewsLast ? ztNewsLast.sources : null)) + '</p>'
    + '<div id="zt-news-body">' + cached + '</div>'
    + '<p class="zt-wa-note" id="zt-news-note" hidden></p>'
    + '</section>';
});

/* ---- Birthdays ---- */
function ztBdayMonthName(m) {
  const d = new Date(2000, m - 1, 1);
  if (isNaN(d.getTime())) return String(m);
  return d.toLocaleDateString(ztLoc(), { month: 'long' });
}
/* Client-side validation matching the API rules: non-empty name, a
   day that exists in the chosen month (February allows 29), and a
   year between 1900 and the current year when given. Returns the
   i18n key of the problem, or '' when the values are valid. */
function ztBdayValidate(name, month, day, year) {
  if (!name) return 'bdayNameRequired';
  const m = Number(month);
  const d = Number(day);
  if (!isFinite(m) || m < 1 || m > 12 || !isFinite(d) || d < 1) return 'bdayInvalidDay';
  const maxDay = m === 2 ? 29 : ([4, 6, 9, 11].indexOf(m) !== -1 ? 30 : 31);
  if (d > maxDay) return 'bdayInvalidDay';
  if (year !== '' && year !== null && year !== undefined) {
    const y = Number(year);
    if (!isFinite(y) || y < 1900 || y > new Date().getFullYear()) return 'bdayInvalidYear';
  }
  return '';
}
function ztBdayInDaysText(n) {
  const d = Number(n);
  if (!isFinite(d) || d <= 0) return ztLt('today');
  if (LANG === 'bn') return d + ' দিন পর';
  return 'in ' + d + (d === 1 ? ' day' : ' days');
}
function ztBdayAddedText(name) {
  if (LANG === 'bn') return name + ' যোগ হয়েছে';
  return 'Added ' + name;
}
/* "12 December" — or "12 December 1998" when the birth year is
   given. Built from month/day (+year) so the full list never needs
   a stored date string. */
function ztBdayDateLabel(b) {
  const m = Number(b.month);
  const d = Number(b.day);
  if (!isFinite(m) || m < 1 || m > 12 || !isFinite(d) || d < 1 || d > 31) return '';
  const hasYear = b.year !== null && b.year !== undefined && b.year !== '';
  const y = hasYear ? Number(b.year) : 2000;
  if (!isFinite(y)) return '';
  const dt = new Date(y, m - 1, d);
  if (isNaN(dt.getTime()) || dt.getMonth() !== m - 1 || dt.getDate() !== d) return '';
  const opts = { day: 'numeric', month: 'long' };
  if (hasYear) opts.year = 'numeric';
  return dt.toLocaleDateString(ztLoc(), opts);
}
function ztBdayUpcomingRow(b) {
  const du = Number(b.days_until);
  const sub = (b.next_date ? esc(ztFmtDateLong(b.next_date)) : '')
    + ((b.year !== null && b.year !== undefined && b.year !== '') ? ' · ' + esc(String(b.year)) : '');
  const badge = isFinite(du)
    ? '<span class="zt-chip ' + (du <= 0 ? 'zt-chip-today' : 'zt-chip-source') + '">' + esc(ztBdayInDaysText(du)) + '</span>'
    : '';
  return '<li class="zt-row"><div class="zt-row-main"><div class="zt-row-t">' + esc(b.name || '') + '</div>'
    + (sub ? '<div class="zt-row-s">' + sub + '</div>' : '')
    + '</div>'
    + badge
    + '</li>';
}
function ztBdayAllRow(b) {
  const label = ztBdayDateLabel(b);
  return '<li class="zt-row"><div class="zt-row-main"><div class="zt-row-t">' + esc(b.name || '') + '</div>'
    + (label ? '<div class="zt-row-s">' + esc(label) + '</div>' : '')
    + '</div>'
    + '<button type="button" class="zt-bday-del" data-zt-bday-del="' + esc(String(b.id)) + '" aria-label="' + esc(ztLt('deleteBirthday')) + ': ' + esc(b.name || '') + '">×</button>'
    + '</li>';
}
function ztBdayBodyHtml() {
  /* Whole-section error, only when nothing is cached. */
  if (ztBdayFailed && !ztBdayLast) {
    return '<p class="zt-empty">' + esc(ztLt('birthdaysLoadError')) + '</p>'
      + '<button type="button" class="btn btn-outline" data-zt-bday-retry>' + esc(ztLt('retry')) + '</button>';
  }
  if (!ztBdayLast) return '<p class="zt-empty">' + esc(ztLt('loadingBirthdays')) + '</p>';
  const upcoming = ztBdayLast.upcoming || [];
  const all = ztBdayLast.all || [];
  if (!upcoming.length && !all.length) {
    return '<p class="zt-empty">' + esc(ztLt('noBirthdays')) + '</p>';
  }
  let html = '';
  if (upcoming.length) {
    html += '<h4 class="zt-bill-group">' + esc(ztLt('upcoming')) + '</h4>'
      + '<ul class="zt-list">' + upcoming.map(ztBdayUpcomingRow).join('') + '</ul>';
  }
  if (all.length) {
    html += '<h4 class="zt-bill-group">' + esc(ztLt('allBirthdays')) + '</h4>'
      + '<ul class="zt-list">' + all.map(ztBdayAllRow).join('') + '</ul>';
  }
  return html;
}
function ztBdayNote(msg, isError) {
  const note = document.getElementById('zt-bday-note');
  if (!note) return;
  if (!msg) { note.hidden = true; note.textContent = ''; note.classList.remove('zt-wa-error'); return; }
  note.textContent = msg;
  note.hidden = false;
  note.classList.toggle('zt-wa-error', !!isError);
}
let ztBdayToken = 0;
let ztBdayLast = null; /* the birthdays object {upcoming, all}, or null */
let ztBdayFailed = false;
async function ztLoadBirthdays(keepNote) {
  const token = ++ztBdayToken;
  const body = document.getElementById('zt-bday-body');
  if (body && !ztBdayLast) body.innerHTML = '<p class="zt-empty">' + esc(ztLt('loadingBirthdays')) + '</p>';
  let data;
  try {
    data = await api('/api/v2/zerotouch-daily/birthdays');
  } catch (e) {
    if (token !== ztBdayToken) return;
    ztBdayFailed = true;
    /* Keep the last good list on screen; the failure is reported in
       the note under the section (or, with nothing cached, as a
       whole-section error with a retry button). */
    if (ztBdayLast) {
      ztBdayNote(ztLt('birthdaysLoadError'), true);
      const b2 = document.getElementById('zt-bday-body');
      if (b2) b2.innerHTML = ztBdayBodyHtml();
    } else if (body) {
      body.innerHTML = ztBdayBodyHtml();
    }
    return;
  }
  if (token !== ztBdayToken) return;
  ztBdayLast = (data && data.birthdays) || null;
  /* A successful fetch with no birthdays object is treated the same
     as a failed load — never render a made-up list. */
  ztBdayFailed = !ztBdayLast;
  const b3 = document.getElementById('zt-bday-body');
  if (b3) b3.innerHTML = ztBdayBodyHtml();
  /* An add/delete-triggered reload (keepNote) must NOT clear the
     result note it just set — that erased "Birthday added" within
     one fetch round-trip (the Feature 6 fix). Any other reload
     clears it. */
  if (!keepNote) ztBdayNote('', false);
}
async function ztAddBirthday(form) {
  const nameInput = document.getElementById('zt-bday-name');
  const monthInput = document.getElementById('zt-bday-month');
  const dayInput = document.getElementById('zt-bday-day');
  const yearInput = document.getElementById('zt-bday-year');
  if (!nameInput || !monthInput || !dayInput || !yearInput) return;
  const name = nameInput.value.trim();
  const month = monthInput.value;
  const day = dayInput.value.trim();
  const year = yearInput.value.trim();
  const problem = ztBdayValidate(name, month, day, year);
  if (problem) { ztBdayNote(ztLt(problem), true); return; }
  const btn = form.querySelector('[type="submit"]');
  if (btn) btn.disabled = true;
  const payload = { name: name, month: Number(month), day: Number(day) };
  if (year !== '') payload.year = Number(year);
  let data;
  try {
    data = await api('/api/v2/zerotouch-daily/birthdays', { method: 'POST', body: JSON.stringify(payload) });
  } catch (e) {
    /* The API's own error text, verbatim (e.g. its 400 message) —
       never a generic message. api() throws Error(data.error), so
       e.message IS the API's text. */
    ztBdayNote(e && e.message ? e.message : ztLt('birthdaysLoadError'), true);
    if (btn) btn.disabled = false;
    return;
  }
  if (btn) btn.disabled = false;
  const added = (data && data.birthday) || {};
  nameInput.value = '';
  dayInput.value = '';
  yearInput.value = '';
  monthInput.value = String(new Date().getMonth() + 1);
  ztBdayNote(ztBdayAddedText(added.name || name), false);
  /* keepNote: the reload below must not clear this result note. */
  ztLoadBirthdays(true);
}
async function ztDeleteBirthday(btn) {
  if (!btn || btn.disabled) return;
  const id = btn.getAttribute('data-zt-bday-del');
  if (id === null || id === '') return;
  btn.disabled = true;
  try {
    await api('/api/v2/zerotouch-daily/birthdays/' + encodeURIComponent(id), { method: 'DELETE' });
  } catch (e) {
    /* The API's own error text, verbatim (e.g. its 404 message) —
       the row stays exactly as it was. */
    ztBdayNote(e && e.message ? e.message : ztLt('birthdaysLoadError'), true);
    btn.disabled = false;
    return;
  }
  ztBdayNote(ztLt('birthdayDeleted'), false);
  /* keepNote: the reload below must not clear this result note. */
  ztLoadBirthdays(true);
}
function ztBdayFormHtml() {
  const currentMonth = new Date().getMonth() + 1;
  const currentYear = new Date().getFullYear();
  let opts = '';
  for (let m = 1; m <= 12; m++) {
    opts += '<option value="' + m + '"' + (m === currentMonth ? ' selected' : '') + '>' + esc(ztBdayMonthName(m)) + '</option>';
  }
  return '<form class="zt-bday-form" id="zt-bday-form" novalidate>'
    + '<label class="zt-bday-field zt-bday-field-name">' + esc(ztLt('bdayName'))
    + '<input type="text" id="zt-bday-name" autocomplete="off" maxlength="100"></label>'
    + '<label class="zt-bday-field">' + esc(ztLt('bdayMonth'))
    + '<select id="zt-bday-month">' + opts + '</select></label>'
    + '<label class="zt-bday-field">' + esc(ztLt('bdayDay'))
    + '<input type="number" id="zt-bday-day" min="1" max="31" inputmode="numeric"></label>'
    + '<label class="zt-bday-field">' + esc(ztLt('bdayYear'))
    + '<input type="number" id="zt-bday-year" min="1900" max="' + currentYear + '" inputmode="numeric"></label>'
    + '<button type="submit" class="btn btn-primary zt-bday-add">' + esc(ztLt('addBirthday')) + '</button>'
    + '</form>';
}
/* One delegated click handler for the delete/retry buttons and one
   delegated submit handler for the add form (each installed once —
   the guards survive the script loading twice). Delegation is
   needed because the buttons and the form only enter the DOM when
   renderBriefing assigns container.innerHTML, after the section
   string is built. */
if (!window.ZEROTOUCH._bdayClickBound) {
  window.ZEROTOUCH._bdayClickBound = true;
  document.addEventListener('click', function (ev) {
    const t = ev.target && ev.target.closest ? ev.target.closest('[data-zt-bday-del], [data-zt-bday-retry]') : null;
    if (!t) return;
    if (t.hasAttribute('data-zt-bday-del')) ztDeleteBirthday(t);
    else ztLoadBirthdays();
  });
}
if (!window.ZEROTOUCH._bdaySubmitBound) {
  window.ZEROTOUCH._bdaySubmitBound = true;
  document.addEventListener('submit', function (ev) {
    const form = ev.target && ev.target.closest ? ev.target.closest('#zt-bday-form') : null;
    if (!form) return;
    ev.preventDefault();
    ztAddBirthday(form);
  });
}
window.ZEROTOUCH.registerSection('birthdays', function (briefing, ctx) {
  ztLoadBirthdays();
  /* Show the last API response at once when we have one; the fresh
     fetch above replaces it when it lands. */
  const cached = ztBdayLast ? ztBdayBodyHtml()
    : '<p class="zt-empty">' + esc(ztLt('loadingBirthdays')) + '</p>';
  return '<section class="zt-card zt-card-wide zt-birthdays" id="zt-birthdays">'
    + '<div class="zt-exp-head"><h3>' + esc(ztLt('birthdays')) + '</h3></div>'
    + '<p class="zt-wa-note-line">' + esc(ztLt('birthdaysNote')) + '</p>'
    + '<div id="zt-bday-body">' + cached + '</div>'
    + ztBdayFormHtml()
    + '<p class="zt-wa-note" id="zt-bday-note" hidden></p>'
    + '</section>';
});
