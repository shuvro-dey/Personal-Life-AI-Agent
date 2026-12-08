'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["finance"] = {
  group_bn: "অর্থ", group_en: "Money",
  title_bn: "অর্থ ও বাজেট", title_en: "Finance & Budget", icon: "💰",
  render: async function (parts) {
    const L = {
      bn: { title: "অর্থ ও বাজেট", sub: "বাজেট, বিল, আয়, সঞ্চয় ও খরচ ভাগ — সব হিসাব আপনার নিজের দেওয়া তথ্য থেকে।",
        overview: "সারাংশ", more: "আরও", v3note: "এই বিভাগের সব হিসাব আপনার নিজের লেখা — ব্যাংক/বিকাশের লাইভ ফিড নেই, আসল টাকা এই অ্যাপে পাঠানো যায় না।",
        section: "বিভাগ", payEmi: "কিস্তি দিন", ordersSummary: "অর্ডারের সারাংশ", liveNote: "শুধু আপনার লেখা অর্ডার — দারাজ/চালডালের লাইভ ট্র্যাকিং নেই।",
        lendDraft: "মনে করানোর মেসেজের খসড়া", taxEstimate: "করযোগ্য আয়ের খসড়া", deductions: "বাদ (৳)", marketWeekly: "সাপ্তাহিক বাজারের হিসাব",
        prevWeek: "গত সপ্তাহ", subTotal: "মাসিক মোট সাবস্ক্রিপশন", unused: "ব্যবহার হচ্ছে না", emergPlan: "জরুরি তহবিলের পরিকল্পনা",
        months: "মাস", savePerMonth: "মাসে জমাতে হবে", alertScan: "সন্দেহজনক লেনদেন", cancel: "বাতিল",  budgets: "বাজেট", bills: "বিল", income: "আয়", payments: "পেমেন্ট রেকর্ড",
        savings: "সঞ্চয়", split: "খরচ ভাগ", month: "মাস", incomeTotal: "মোট আয়", expenseTotal: "মোট খরচ",
        balance: "উদ্বৃত্ত", byCategory: "বিভাগ অনুযায়ী খরচ", noData: "এখনো কোনো তথ্য নেই।",
        addBudget: "বাজেট যোগ করুন", category: "বিভাগ", limit: "মাসিক সীমা (৳)", add: "যোগ করুন",
        spent: "খরচ", remaining: "বাকি", over: "সীমা ছাড়িয়েছে", del: "মুছুন", save: "সংরক্ষণ",
        addBill: "বিল যোগ করুন", billTitle: "বিলের নাম (যেমন: বিদ্যুৎ বিল)", amount: "পরিমাণ (৳)",
        addExpense: "খরচ যোগ করুন",
        dueDate: "শেষ তারিখ", method: "মাধ্যম", note: "নোট", paid: "পরিশোধিত", markPaid: "পরিশোধ করেছি",
        unpaid: "বাকি", upcoming: "আসন্ন বিল", addIncome: "আয় যোগ করুন", incomeTitle: "আয়ের বিবরণ (যেমন: বেতন)",
        source: "উৎস", receivedDate: "পাওয়ার তারিখ",
        payTitle: "পেমেন্টের বিবরণ", payDate: "পেমেন্টের তারিখ", reference: "রেফারেন্স / ট্রানজাকশন আইডি (যদি থাকে)",
        recordOnly: "⚠️ এটি শুধু রেকর্ড — এই অ্যাপ থেকে আসল টাকা পাঠানো যায় না। বিকাশ/নগদে টাকা আপনি নিজে পাঠিয়ে এখানে শুধু হিসাব রাখুন।",
        addSavings: "সঞ্চয় লক্ষ্য যোগ করুন", goal: "লক্ষ্যের নাম", target: "লক্ষ্য (৳)", saved: "জমা (৳)",
        deadline: "লক্ষ্যের তারিখ", addAmount: "টাকা যোগ করুন", progress: "অগ্রগতি",
        addSplit: "খরচ ভাগ করুন", splitTitle: "কীসের খরচ (যেমন: রাতের খাবার)", total: "মোট (৳)",
        people: "যাদের মধ্যে ভাগ হবে — নাম কমা দিয়ে লিখুন (যেমন: রানা, মিম, সাকিব)",
        perPerson: "জনপ্রতি", addPerson: "আরেকজন যোগ করুন", personName: "নামের নাম",
        report: "মাসিক রিপোর্ট", reportNote: "এই রিপোর্ট আপনার আসল আয় ও খরচের তথ্য থেকে হিসাব করা।",
        salary: "বেতন", business: "ব্যবসা", freelance: "ফ্রিল্যান্স", remittance: "রেমিট্যান্স", other: "অন্যান্য",
        food: "খাবার", transport: "যাতায়াত", billsCat: "বিল", shopping: "কেনাকাটা", health: "স্বাস্থ্য",
        education: "শিক্ষা", entertainment: "বিনোদন", family: "পরিবার", general: "সাধারণ",
        confirmDel: "মুছে ফেলতে চান?", savedMsg: "সংরক্ষিত হয়েছে।", delMsg: "মুছে ফেলা হয়েছে।",
        billsPaid: "পরিশোধিত বিল", billsUnpaid: "বাকি বিল", chartNote: "চার্ট: আপনার আসল খরচের তথ্য।",
        plan: "পরিকল্পনা", days: "দিন", smsTools: "SMS ও মুদ্রা", smsParse: "SMS পার্স করুন", cardSms: "কার্ড SMS পার্স",
        convert: "মুদ্রা রূপান্তর", smsText: "SMS-এর লেখা", applyBtn: "প্রয়োগ করুন (সংরক্ষণ)",
        smsNote: "আগে প্রিভিউ দেখাবে — প্রয়োগ করলে তবেই খরচ/আয়/বিল সংরক্ষণ হবে, টাকা কাটবে না।",
        convertNote: "BDT-কে ভিত্তি ধরে হিসাব; রেট আপনি নিজে দিন (লাইভ রেট আনা হয় না)।",
        rate: "রেট", fromCur: "থেকে", toCur: "এতে",
        receiptUpload: "ছবিসহ রসিদ আপলোড", receiptPhotoNote: "ছবির লেখা পড়া হয় না (OCR নেই) — ছবিটি শুধু রসিদের প্রমাণ হিসেবে সংরক্ষণ হয়।",
        photo: "ছবি", store: "দোকান", date: "তারিখ", noPhoto: "এই রসিদের ছবি নেই।",
        budgetUsed: "বাজেট ব্যবহার", setBudgetHint: "এই মাসে এখনো কোনো বাজেট ঠিক করা হয়নি — বাজেট ঠিক করলে এখানে ব্যবহারের রিং দেখা যাবে।",
        setBudgetBtn: "বাজেট ঠিক করুন", noExpenseMonth: "এই মাসে এখনো কোনো খরচ লেখা হয়নি।",
        byCategoryAmounts: "বিভাগ অনুযায়ী খরচ — পরিমাণ", dailyTrend: "গত ১৪ দিনের খরচ", singleDayNote: "গত ১৪ দিনের সব খরচ একদিনেই হয়েছে।" },
      en: { title: "Finance & Budget", sub: "Budgets, bills, income, savings and split expenses — all from your own records.",
        overview: "Overview", more: "More", v3note: "Everything here is from your own records — no live bank/bKash feed, and no real money moves in this app.",
        section: "Section", payEmi: "Pay EMI", ordersSummary: "Orders summary", liveNote: "Only orders you entered — no live Daraz/Chaldal tracking.",
        lendDraft: "Follow-up message draft", taxEstimate: "Taxable income draft", deductions: "Deductions (৳)", marketWeekly: "Weekly market total",
        prevWeek: "Last week", subTotal: "Monthly subscription total", unused: "Unused", emergPlan: "Emergency fund plan",
        months: "Months", savePerMonth: "Save per month", alertScan: "Suspicious transactions", cancel: "Cancel",  budgets: "Budgets", bills: "Bills", income: "Income", payments: "Payment records",
        savings: "Savings", split: "Split", month: "Month", incomeTotal: "Total income", expenseTotal: "Total expense",
        balance: "Balance", byCategory: "Spending by category", noData: "No data yet.",
        addBudget: "Add a budget", category: "Category", limit: "Monthly limit (৳)", add: "Add",
        spent: "Spent", remaining: "Remaining", over: "Over budget", del: "Delete", save: "Save",
        addBill: "Add a bill", billTitle: "Bill name (e.g. Electricity bill)", amount: "Amount (৳)",
        addExpense: "Add expense",
        dueDate: "Due date", method: "Method", note: "Note", paid: "Paid", markPaid: "Mark as paid",
        unpaid: "Unpaid", upcoming: "Upcoming bills", addIncome: "Add income", incomeTitle: "Income description (e.g. Salary)",
        source: "Source", receivedDate: "Received date",
        payTitle: "Payment description", payDate: "Payment date", reference: "Reference / transaction ID (if any)",
        recordOnly: "⚠️ Record only — no real money moves in this app. Send money in bKash/Nagad yourself, and keep the record here.",
        addSavings: "Add a savings goal", goal: "Goal name", target: "Target (৳)", saved: "Saved (৳)",
        deadline: "Target date", addAmount: "Add money", progress: "Progress",
        addSplit: "Split an expense", splitTitle: "What for (e.g. Dinner)", total: "Total (৳)",
        people: "Split among — names separated by commas (e.g. Rana, Mim, Sakib)",
        perPerson: "Per person", addPerson: "Add a person", personName: "Person's name",
        report: "Monthly report", reportNote: "This report is computed from your real income and expense records.",
        salary: "Salary", business: "Business", freelance: "Freelance", remittance: "Remittance", other: "Other",
        food: "Food", transport: "Transport", billsCat: "Bills", shopping: "Shopping", health: "Health",
        education: "Education", entertainment: "Entertainment", family: "Family", general: "General",
        confirmDel: "Delete this?", savedMsg: "Saved.", delMsg: "Deleted.",
        billsPaid: "Paid bills", billsUnpaid: "Unpaid bills", chartNote: "Chart: from your real expense data.",
        plan: "Plan", days: "days", smsTools: "SMS & currency", smsParse: "Parse SMS", cardSms: "Parse card SMS",
        convert: "Convert currency", smsText: "SMS text", applyBtn: "Apply (save)",
        smsNote: "Shows a preview first — only applied on your tap; nothing is paid.",
        convertNote: "Computed with BDT as the pivot; enter the rate yourself (no live rate is fetched).",
        rate: "Rate", fromCur: "From", toCur: "To",
        receiptUpload: "Upload receipt with photo", receiptPhotoNote: "The photo text is not read (no OCR) — the photo is stored only as proof of the receipt.",
        photo: "Photo", store: "Store", date: "Date", noPhoto: "No photo for this receipt.",
        budgetUsed: "Budget used", setBudgetHint: "No budget set for this month yet — set one and the usage ring will appear here.",
        setBudgetBtn: "Set a budget", noExpenseMonth: "No expenses logged this month yet.",
        byCategoryAmounts: "Spending by category — amounts", dailyTrend: "Spending — last 14 days", singleDayNote: "All spending in the last 14 days happened on one day." }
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
    const cats = ["food", "transport", "bills", "shopping", "health", "education", "entertainment", "family", "general", "other"];
    const catLabel = (c) => lt({ food: "food", transport: "transport", bills: "billsCat", shopping: "shopping", health: "health", education: "education", entertainment: "entertainment", family: "family", general: "general", other: "other" }[c] || "other");
    const methods = ["bkash", "nagad", "rocket", "bank", "cash", "other"];
    const sources = ["salary", "business", "freelance", "remittance", "other"];
    let tab = "overview";
    let v3sec = 'loans';  // v3.1.3: persists across re-renders like `tab`, so
    // after an upload/add the user stays on the same section (receipts)
    // instead of being bounced back to the default (loans).
    let month = new Date().toISOString().slice(0, 7);
    const csrf = async () => { if (typeof ensureCsrf === "function") await ensureCsrf(); };
    const post = async (path, body, method) => { await csrf(); return api(path, { method: method || "POST", body: JSON.stringify(body || {}) }); };
    const del = async (path) => { await csrf(); return api(path, { method: "DELETE" }); };
    const put = async (path, body) => { await csrf(); return api(path, { method: "PUT", body: JSON.stringify(body || {}) }); };

    /* ---- Daily-spend trend, last 14 days (replaces the old
       category-amount bar chart, which duplicated the donut's split).
       Computed in the browser from the real /api/expenses list — the
       same source the dashboard area chart uses. Slate bars, one blue
       highlight on the biggest day. Spending on one day only -> a
       single-bar callout, never a flat line; nothing in the window ->
       an honest empty state, never a fake trend. */
    function trendChart(expList) {
      if (!expList.length) return ckEmpty('trend', lt("noData"), '', 'gold');
      const dayMs = 86400000;
      const amtOf = (x) => Number(x && x.amount) || 0;
      const whenOf = (x) => { const d = new Date(x && x.created_at); return isNaN(d.getTime()) ? null : d; };
      const startOfToday = new Date(); startOfToday.setHours(0, 0, 0, 0);
      const days14 = []; for (let i = 13; i >= 0; i--) days14.push(new Date(startOfToday.getTime() - i * dayMs));
      const daily14 = days14.map((d0) => {
        const d1 = new Date(d0.getTime() + dayMs); let s = 0;
        expList.forEach((x) => { const d = whenOf(x); if (d && d >= d0 && d < d1) s += amtOf(x); });
        return s;
      });
      const total14 = daily14.reduce((a, v) => a + v, 0);
      if (total14 <= 0) return ckEmpty('trend', lt("noData"), '', 'gold');
      const maxDay = Math.max.apply(null, daily14);
      const peakIdx = daily14.indexOf(maxDay);
      const nonZero = daily14.filter((v) => v > 0).length;
      const shortDate = (d) => d.toLocaleDateString(LANG === 'bn' ? 'bn-BD' : 'en-GB', { day: 'numeric', month: 'short' });
      const head = '<div class="muted" style="display:flex;justify-content:space-between;font-size:12px"><span>৳0</span><span>' + esc(lt("total")) + ': ' + esc(fmtMoney(total14)) + '</span></div>';
      if (nonZero === 1) {
        const d = days14[peakIdx];
        return head + '<div style="text-align:center;padding:18px 8px 6px">'
          + '<div style="font-weight:800;font-size:26px;font-variant-numeric:tabular-nums">' + esc(fmtMoney(maxDay)) + '</div>'
          + '<div style="margin:12px auto 0;width:64px;height:110px;border-radius:8px 8px 0 0;background:#2563EB"></div>'
          + '<div style="height:2px;background:var(--border)"></div>'
          + '<div style="margin-top:10px"><span style="display:inline-block;background:var(--surface-muted);border-radius:999px;padding:4px 12px;font-weight:700;font-size:13px">' + esc(shortDate(d)) + '</span></div>'
          + '<p class="muted" style="margin-top:10px">' + esc(lt("singleDayNote")) + '</p></div>'
          + '<p class="muted">' + esc(lt("chartNote")) + '</p>';
      }
      const W = 640, H = 208, L = 8, R = 8, T = 26, B = 26;
      const iw = W - L - R, ih = H - T - B;
      const bw = Math.floor(iw / 14 * 0.58);
      const step = iw / 14;
      let svg = '<svg width="100%" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(lt("dailyTrend")) + '">';
      svg += '<line x1="' + L + '" y1="' + (T + ih) + '" x2="' + (W - R) + '" y2="' + (T + ih) + '" stroke="var(--border)" stroke-width="1"/>';
      daily14.forEach((v, i) => {
        const h = maxDay ? Math.round((v / maxDay) * ih) : 0;
        const x = L + i * step + (step - bw) / 2;
        const y = T + ih - h;
        const color = (i === peakIdx) ? '#2563EB' : '#64748B';
        if (h > 0) svg += '<rect x="' + x.toFixed(1) + '" y="' + y + '" width="' + bw + '" height="' + h + '" rx="4" fill="' + color + '"/>';
        if (i === peakIdx) svg += '<text x="' + (L + i * step + step / 2).toFixed(1) + '" y="' + Math.max(y - 6, 12) + '" text-anchor="middle" font-size="12" font-weight="700" fill="currentColor">' + esc(fmtMoney(v)) + '</text>';
        if (i % 2 === 0) svg += '<text x="' + (L + i * step + step / 2).toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle" font-size="11" fill="currentColor" opacity="0.7">' + esc(shortDate(days14[i])) + '</text>';
      });
      svg += '</svg>';
      return head + svg + '<p class="muted">' + esc(lt("chartNote")) + '</p>';
    }

    /* Monthly report as a designed summary card: three big totals, the
       top spending category with its share, paid/unpaid bill chips,
       and the one honest note line. All numbers from real records. */
    function reportCardHtml(rep, catRows) {
      if (!rep) return crdOpen('chart', lt("report"), null, null, 'gold') + ckEmpty('chart', lt("noData"), '', 'gold') + crdClose;
      const top = catRows && catRows.length ? catRows[0] : null;
      const topPct = top && rep.expense_total > 0 ? Math.round((top.total / rep.expense_total) * 100) : 0;
      const chips = (rep.bills || []).map((b) => ckChip((b.paid ? lt("billsPaid") : lt("billsUnpaid")) + ': ' + fmtMoney(b.total) + ' (' + b.count + ')', b.paid ? 'ok' : 'warn')).join('');
      return crdOpen('chart', lt("report"), lt("reportNote"), null, 'gold')
        + '<div class="crd-stats">' + ckStat(rep.income_total, lt("incomeTotal"), 'en', '৳') + ckStat(rep.expense_total, lt("expenseTotal"), 'en', '৳') + ckStat(rep.balance, lt("balance"), 'en', '৳') + '</div>'
        + (top ? '<div style="margin-top:14px;padding-top:12px;border-top:1px solid var(--border)"><div style="display:flex;justify-content:space-between;gap:8px;font-size:14px"><span>' + esc(lt("byCategory")) + ': <b>' + esc(top.label) + '</b></span><b style="font-variant-numeric:tabular-nums">' + esc(fmtMoney(top.total)) + ' · ' + topPct + '%</b></div></div>' : '')
        + (chips ? '<div class="crd-chips">' + chips + '</div>' : '')
        + '<p class="muted" style="margin-top:10px">' + esc(lt("reportNote")) + '</p>' + crdClose;
    }

    /* Designed bill row, shared by the overview Upcoming bills and the
       Bills tab: title + method, a due-date chip (red text when the
       real due date is past), amount, and a paid/pending state chip. */
    function dueChip(b) {
      if (!b.due_date) return '';
      const today = new Date().toISOString().slice(0, 10);
      const over = b.due_date < today;
      return ckChip(b.due_date, over ? 'danger' : 'neutral');
    }
    function stateChip(paid) {
      return paid ? ckChip(lt("paid"), 'ok') : ckChip(lt("unpaid"), 'warn');
    }
    function billRowHtml(b, actions) {
      return '<div class="crd-row">' + ckTile('doc', 'gold') + '<div class="crd-row-main"><strong>' + esc(b.title) + '</strong>'
        + '<div class="crd-chips">' + dueChip(b) + (b.method ? '<small>' + esc(b.method) + '</small>' : '') + (b.note ? '<small>· ' + esc(b.note) + '</small>' : '') + '</div></div>'
        + '<div style="display:flex;flex-direction:column;align-items:flex-end;gap:6px"><b style="font-variant-numeric:tabular-nums">' + esc(fmtMoney(b.amount)) + '</b>' + stateChip(!!b.paid) + '</div>'
        + (actions || '') + '</div>';
    }

    /* ---- Premium hero visuals (real data only) ---- */
    /* Progress ring: r=36, C=226.2 (see .ring in styles.css). pct is
       clamped 0–100; the centre text is the caller's own string. */
    function ringHtml(pct, center) {
      const p = Math.max(0, Math.min(100, pct));
      const off = (226.2 * (1 - p / 100)).toFixed(1);
      return '<div class="ring"><svg viewBox="0 0 84 84" aria-hidden="true"><circle class="ring-bg" cx="42" cy="42" r="36"/><circle class="ring-fg" cx="42" cy="42" r="36" stroke-dasharray="226.2" stroke-dashoffset="' + off + '"/></svg><span class="ring-val">' + esc(center) + '</span></div>';
    }
    const DONUT_COLORS = ['#2563EB', '#22C55E', '#F59E0B', '#8B5CF6', '#64748B'];
    /* Donut: top 4 categories + Other, same pattern as the dashboard.
       rows: [{label, total}] already sorted desc. Under 2 slices there
       is no donut, just the legend; empty input returns ''. */
    function donutHtml(rows) {
      const total = rows.reduce((a, r) => a + r.total, 0);
      if (!rows.length || total <= 0) return '';
      const shown = rows.slice(0, 4);
      const rest = rows.slice(4).reduce((a, r) => a + r.total, 0);
      if (rest > 0) shown.push({ label: lt("other"), total: rest });
      const legend = '<div class="legend">' + shown.map((c, i) =>
        '<div class="legend-row"><span class="dot" style="background:' + DONUT_COLORS[i] + '"></span><span>' + esc(c.label) + '</span><b>' + Math.round((c.total / total) * 100) + '%</b></div>').join('') + '</div>';
      if (shown.length < 2) return legend;
      let acc = 0;
      const stops = shown.map((c, i) => {
        const p = (c.total / total) * 100;
        const s = DONUT_COLORS[i] + ' ' + acc.toFixed(1) + '% ' + (acc + p).toFixed(1) + '%'; acc += p; return s;
      }).join(', ');
      return '<div class="donut-flex"><div class="donut" style="background:conic-gradient(' + stops + ')" role="img" aria-label="' + esc(lt("byCategory")) + '"></div>' + legend + '</div>';
    }
    /* Overall budget usage for the selected month, from the real
       per-category budgets (spent/limit come from the server). */
    function budgetTotals(list) {
      const lim = list.reduce((a, b) => a + (Number(b.limit_amount) || 0), 0);
      const sp = list.reduce((a, b) => a + (Number(b.spent) || 0), 0);
      return { limit: lim, spent: sp, remaining: list.reduce((a, b) => a + (Number(b.remaining) || 0), 0) };
    }

    async function render() {
      let sum = null, rep = null;
      try { sum = await api('/api/v2/finance/summary?month=' + encodeURIComponent(month)); } catch (e) { sum = null; }
      try { rep = await api('/api/v2/finance/report?month=' + encodeURIComponent(month)); } catch (e) { rep = null; }
      let budgets = [], bills = [], incomes = [], payments = [], savings = [], splits = [];
      try { budgets = (await api('/api/v2/finance/budgets?month=' + encodeURIComponent(month))).items || []; } catch (e) {}
      try { bills = (await api('/api/v2/finance/bills')).items || []; } catch (e) {}
      try { incomes = (await api('/api/v2/finance/incomes')).items || []; } catch (e) {}
      try { payments = (await api('/api/v2/finance/payments')).items || []; } catch (e) {}
      try { savings = (await api('/api/v2/finance/savings')).items || []; } catch (e) {}
      try { splits = (await api('/api/v2/finance/splits')).items || []; } catch (e) {}
      /* Real expense list for the 14-day trend (same source as the
         dashboard area chart); created_at carries the real date. */
      let expList = [];
      try { const d = await api('/api/expenses'); expList = Array.isArray(d) ? d : (d.expenses || []); } catch (e) {}

      const tabs = ["overview", "budgets", "bills", "income", "payments", "savings", "split", "more"];
      let html = '<h1>' + esc(lt("title")) + '</h1><p class="muted">' + esc(lt("sub")) + '</p>'
        + '<div class="field" style="max-width:220px"><label>' + esc(lt("month")) + '</label><input id="fin-month" type="month" value="' + esc(month) + '"></div>'
        + '<div class="tabs">' + tabs.map((tb) => '<button class="tab' + (tab === tb ? ' active' : '') + '" data-tab="' + tb + '">' + esc(lt(tb)) + '</button>').join('') + '</div>'
        + '<div id="fin-body"></div>';
      view.innerHTML = html;
      document.querySelector('#fin-month').addEventListener('change', (e) => { month = e.target.value || month; render(); });
      view.querySelectorAll('[data-tab]').forEach((b) => b.addEventListener('click', () => { tab = b.getAttribute('data-tab'); render(); }));
      const body = document.querySelector('#fin-body');


      // ---- v3 sections (generic renderer) ----
      const V3 = [
        { key: 'loans', bn: 'ঋণ ও কিস্তি', en: 'Loans & EMI', ep: '/api/v2/finance/loans', fields: [
          { n: 'title', t: 'text', req: 1 }, { n: 'lender', t: 'text' }, { n: 'total_amount', t: 'number', req: 1 },
          { n: 'monthly_emi', t: 'number' }, { n: 'next_due', t: 'date' },
          { n: 'status', t: 'select', opts: ['active', 'paid', 'late'] }, { n: 'note', t: 'text' }],
          itemSpecials: [{ k: 'pay', bn: 'কিস্তি দিন', en: 'Pay EMI', run: async (it) => {
            openModal('<h2>' + esc(lt('payEmi')) + ' — ' + esc(it.title) + '</h2><div class="field"><label>' + esc(lt('amount')) + ' (৳)</label><input id="v3-amt" type="number" min="0.01" step="0.01"></div><button class="btn btn-primary" id="v3-go">' + esc(lt('save')) + '</button> <button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
            document.querySelector('#v3-go').onclick = async () => { try { await post('/api/v2/finance/loans/' + it.id + '/pay', { amount: Number(document.querySelector('#v3-amt').value) }); closeModal(); toast(lt('savedMsg')); render(); } catch (e) { toast(e.message); } };
          } }] },
        { key: 'cards', bn: 'কার্ড', en: 'Cards', ep: '/api/v2/finance/cards', fields: [
          { n: 'name', t: 'text', req: 1 }, { n: 'last4', t: 'text' }, { n: 'credit_limit', t: 'number' },
          { n: 'bill_amount', t: 'number' }, { n: 'due_date', t: 'date' }, { n: 'alert_threshold', t: 'number' }, { n: 'note', t: 'text' }] },
        { key: 'orders', bn: 'অর্ডার', en: 'Orders', ep: '/api/v2/finance/orders', fields: [
          { n: 'store', t: 'text', req: 1 }, { n: 'item', t: 'text', req: 1 }, { n: 'amount', t: 'number', req: 1 },
          { n: 'status', t: 'select', opts: ['ordered', 'shipped', 'delivered', 'cancelled'] }, { n: 'order_date', t: 'date' }, { n: 'note', t: 'text' }],
          specials: [{ k: 'summary', bn: 'মাসের সারাংশ', en: 'Monthly summary', run: async () => {
            const d = await api('/api/v2/finance/orders-summary?month=' + encodeURIComponent(month));
            openModal('<h2>' + esc(lt('ordersSummary')) + '</h2><p>' + esc(lt('total')) + ': ' + esc(fmtMoney(d.total)) + '</p>' + (d.by_status || []).map((x) => '<p>' + esc(x.status) + ': ' + esc(String(x.count)) + ' — ' + esc(fmtMoney(x.total)) + '</p>').join('') + '<p class="muted">' + esc(lt('liveNote')) + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
          } }] },
        { key: 'lend', bn: 'ধার-পাওনা', en: 'Lend & Borrow', ep: '/api/v2/finance/lend', fields: [
          { n: 'person', t: 'text', req: 1 }, { n: 'direction', t: 'select', opts: ['lent', 'borrowed'], req: 1 },
          { n: 'amount', t: 'number', req: 1 }, { n: 'due_date', t: 'date' }, { n: 'note', t: 'text' }],
          itemSpecials: [
            { k: 'settle', bn: 'ফেরত দিন', en: 'Settle', run: async (it) => { try { await post('/api/v2/finance/lend/' + it.id + '/settle', {}); toast(lt('savedMsg')); render(); } catch (e) { toast(e.message); } } },
            { k: 'draft', bn: 'মেসেজের খসড়া', en: 'Message draft', run: async (it) => {
              const d = await post('/api/v2/finance/lend/' + it.id + '/draft', {});
              openModal('<h2>' + esc(lt('lendDraft')) + '</h2><p>' + esc(d.draft_en || '') + '</p><p>' + esc(d.draft_bn || '') + '</p><p class="muted">' + esc(d.note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button>');
              document.querySelector('#v3-cancel').onclick = closeModal;
            } }] },
        { key: 'tax', bn: 'ট্যাক্স', en: 'Tax', ep: '/api/v2/finance/tax', fields: [
          { n: 'title', t: 'text', req: 1 }, { n: 'tax_year', t: 'number' }, { n: 'due_date', t: 'date' }, { n: 'note', t: 'text' }],
          specials: [{ k: 'estimate', bn: 'করযোগ্য আয়ের খসড়া', en: 'Taxable income draft', run: async () => {
            openModal('<h2>' + esc(lt('taxEstimate')) + '</h2><div class="field"><label>' + esc(lt('incomeTotal')) + ' (৳)</label><input id="v3-inc" type="number" min="0"></div><div class="field"><label>' + esc(lt('deductions')) + ' (৳)</label><input id="v3-ded" type="number" min="0" value="0"></div><button class="btn btn-primary" id="v3-go">' + esc(lt('add')) + '</button> <button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button><div id="v3-out"></div>');
            document.querySelector('#v3-cancel').onclick = closeModal;
            document.querySelector('#v3-go').onclick = async () => { try { const d = await post('/api/v2/finance/tax-estimate', { income: Number(document.querySelector('#v3-inc').value), deductions: Number(document.querySelector('#v3-ded').value) }); document.querySelector('#v3-out').innerHTML = '<p><b>' + esc(fmtMoney(d.taxable_income_draft)) + '</b></p><p class="muted">' + esc(d.label_en || '') + '</p>'; } catch (e) { toast(e.message); } };
          } }] },
        { key: 'investments', bn: 'বিনিয়োগ', en: 'Investments', ep: '/api/v2/finance/investments', fields: [
          { n: 'name', t: 'text', req: 1 }, { n: 'kind', t: 'select', opts: ['dps', 'sanchayapatra', 'fdr', 'share', 'other'] },
          { n: 'monthly_amount', t: 'number' }, { n: 'maturity_date', t: 'date' }, { n: 'expected_profit', t: 'number' }, { n: 'note', t: 'text' }] },
        { key: 'remittance', bn: 'রেমিট্যান্স', en: 'Remittance', ep: '/api/v2/finance/remittance', fields: [
          { n: 'sender', t: 'text', req: 1 }, { n: 'channel', t: 'select', opts: ['bank', 'mobile', 'other'] },
          { n: 'amount', t: 'number', req: 1 }, { n: 'received_date', t: 'date', req: 1 },
          { n: 'alloc_bills', t: 'number' }, { n: 'alloc_savings', t: 'number' }, { n: 'alloc_market', t: 'number' }, { n: 'note', t: 'text' }] },
        { key: 'trips', bn: 'ভ্রমণ বাজেট', en: 'Travel budget', ep: '/api/v2/finance/trips', fields: [
          { n: 'name', t: 'text', req: 1 }, { n: 'currency', t: 'text', req: 1 }, { n: 'rate', t: 'number' },
          { n: 'budget', t: 'number', req: 1 }, { n: 'start_date', t: 'date' }, { n: 'end_date', t: 'date' }, { n: 'note', t: 'text' }],
          itemSpecials: [{ k: 'report', bn: 'রিপোর্ট', en: 'Report', run: async (it) => {
            const d = await api('/api/v2/finance/trips/' + it.id + '/report');
            openModal('<h2>' + esc(it.name) + '</h2><p>' + esc(lt('spent')) + ': ' + esc(fmtMoney(d.spent)) + ' (' + esc(String(d.pct_used)) + '%)</p><p>' + esc(lt('remaining')) + ': ' + esc(fmtMoney(d.remaining)) + '</p>' + (d.over_80 ? '<p>⚠️ 80%+</p>' : '') + '<p class="muted">' + esc(d.note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
          } },
          { k: 'plan', bn: 'ভ্রমণ পরিকল্পনা', en: 'Trip plan', run: async (it) => {
            const days = prompt(LANG === 'bn' ? 'কত দিন?' : 'How many days?', '5') || '5';
            const d = await api('/api/v2/finance/trips/' + it.id + '/plan?days=' + encodeURIComponent(days));
            openModal('<h2>' + esc(it.name) + ' — ' + esc(lt('plan') || 'Plan') + '</h2><p>' + esc(lt('total')) + ': ' + esc(fmtMoney(d.total || d.budget || 0)) + ' · ' + esc(String(d.days || days)) + ' ' + esc(lt('days') || 'days') + '</p><pre style="white-space:pre-wrap">' + esc(JSON.stringify(d.plan || d, null, 2)) + '</pre><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
          } },
          { k: 'track', bn: 'ট্র্যাকিং শুরু করুন', en: 'Start tracking', run: async (it) => {
            const d = await post('/api/v2/finance/trips/' + it.id + '/start-tracking', {});
            toast(lt('savedMsg') + ' — ' + (LANG === 'bn' ? 'ভ্রমণ বাজেট তৈরি হয়েছে' : 'travel budget created') + (d.travel_budget_id ? ' #' + d.travel_budget_id : ''));
            render();
          } }] },
        { key: 'market', bn: 'বাজারের হিসাব', en: 'Market log', ep: '/api/v2/finance/market', fields: [
          { n: 'item', t: 'text', req: 1 }, { n: 'price', t: 'number', req: 1 }, { n: 'log_date', t: 'date', req: 1 }, { n: 'shop', t: 'text' }, { n: 'note', t: 'text' }],
          specials: [{ k: 'weekly', bn: 'সাপ্তাহিক হিসাব', en: 'Weekly total', run: async () => {
            const d = await api('/api/v2/finance/market-weekly?week_start=' + encodeURIComponent(new Date().toISOString().slice(0, 10)));
            openModal('<h2>' + esc(lt('marketWeekly')) + '</h2><p>' + esc(lt('total')) + ': ' + esc(fmtMoney(d.total)) + ' · ' + esc(lt('prevWeek')) + ': ' + esc(fmtMoney(d.prev_week_total)) + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
          } }] },
        { key: 'insurance', bn: 'বীমা', en: 'Insurance', ep: '/api/v2/finance/insurance', fields: [
          { n: 'provider', t: 'text', req: 1 }, { n: 'policy_type', t: 'select', opts: ['health', 'life', 'vehicle', 'other'] },
          { n: 'holder', t: 'text' }, { n: 'premium', t: 'number' }, { n: 'premium_due', t: 'date' }, { n: 'coverage', t: 'text' }, { n: 'maturity_date', t: 'date' }, { n: 'note', t: 'text' }] },
        { key: 'subscriptions', bn: 'সাবস্ক্রিপশন', en: 'Subscriptions', ep: '/api/v2/finance/subscriptions', fields: [
          { n: 'name', t: 'text', req: 1 }, { n: 'cost', t: 'number', req: 1 },
          { n: 'cycle', t: 'select', opts: ['monthly', 'yearly'] }, { n: 'renewal_date', t: 'date' }, { n: 'last_used_date', t: 'date' }, { n: 'note', t: 'text' }],
          specials: [{ k: 'total', bn: 'মাসিক মোট', en: 'Monthly total', run: async () => {
            const d = await api('/api/v2/finance/subscription-total');
            openModal('<h2>' + esc(lt('subTotal')) + '</h2><p>' + esc(lt('total')) + ': ' + esc(fmtMoney(d.monthly_total)) + ' / ' + esc(lt('month')) + '</p><p>' + esc(lt('unused')) + ': ' + esc(String((d.unused || []).length)) + '</p><p class="muted">' + esc(d.note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
          } }] },
        { key: 'emergency-plans', bn: 'জরুরি তহবিল', en: 'Emergency fund', ep: '/api/v2/finance/emergency-plans', fields: [
          { n: 'title', t: 'text', req: 1 }, { n: 'amount_needed', t: 'number', req: 1 }, { n: 'saved_amount', t: 'number' }, { n: 'deadline', t: 'date' }, { n: 'note', t: 'text' }],
          specials: [{ k: 'plan', bn: 'পরিকল্পনার খসড়া', en: 'Plan draft', run: async () => {
            openModal('<h2>' + esc(lt('emergPlan')) + '</h2><div class="field"><label>' + esc(lt('amount')) + ' (৳)</label><input id="v3-amt" type="number" min="0.01"></div><div class="field"><label>' + esc(lt('months')) + '</label><input id="v3-mo" type="number" min="1" value="6"></div><button class="btn btn-primary" id="v3-go">' + esc(lt('add')) + '</button> <button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button><div id="v3-out"></div>');
            document.querySelector('#v3-cancel').onclick = closeModal;
            document.querySelector('#v3-go').onclick = async () => { try { const d = await post('/api/v2/finance/emergency-plan-draft', { amount_needed: Number(document.querySelector('#v3-amt').value), months: Number(document.querySelector('#v3-mo').value) }); document.querySelector('#v3-out').innerHTML = '<p>' + esc(lt('savePerMonth')) + ': <b>' + esc(fmtMoney(d.save_per_month)) + '</b></p><p class="muted">' + esc(d.label_en || '') + '</p>'; } catch (e) { toast(e.message); } };
          } }] },
        { key: 'offers', bn: 'অফার', en: 'Offers', ep: '/api/v2/finance/offers', fields: [
          { n: 'store', t: 'text', req: 1 }, { n: 'item', t: 'text', req: 1 }, { n: 'old_price', t: 'number' },
          { n: 'offer_price', t: 'number', req: 1 }, { n: 'expiry', t: 'date' }, { n: 'coupon', t: 'text' }, { n: 'note', t: 'text' }] },
        { key: 'receipts', bn: 'রসিদ', en: 'Receipts', ep: '/api/v2/finance/receipts', fields: [
          { n: 'store', t: 'text', req: 1 }, { n: 'total', t: 'number', req: 1 }, { n: 'receipt_date', t: 'date', req: 1 },
          { n: 'category', t: 'select', opts: cats }, { n: 'warranty', t: 'select', opts: ['0', '1'] }, { n: 'note', t: 'text' }],
          // v3.1.3 (sweep, ID 95): the photo-upload API existed but the UI had
          // no upload control — add it as a special, plus a view-photo action.
          specials: [{ k: 'upload', bn: 'ছবিসহ রসিদ আপলোড', en: 'Upload receipt with photo', run: async () => {
            openModal('<h2>' + esc(lt('receiptUpload')) + '</h2><form id="v3-rcup"><div class="field"><label>' + esc(lt('store')) + ' *</label><input name="store" required></div><div class="field"><label>' + esc(lt('total')) + ' *</label><input name="total" type="number" min="0.01" step="0.01" required></div><div class="field"><label>' + esc(lt('date')) + ' *</label><input name="receipt_date" type="date" required></div><div class="field"><label>' + esc(lt('category')) + '</label><input name="category" placeholder="food / transport / bills / shopping / health / education / entertainment / family / general"></div><div class="field"><label>' + esc(lt('photo')) + ' (PNG/JPEG, ≤ 5 MB) *</label><input name="photo" type="file" accept="image/png,image/jpeg" required></div><p class="muted">' + esc(lt('receiptPhotoNote')) + '</p><button class="btn btn-primary" type="submit">' + esc(lt('add')) + '</button> <button class="btn btn-outline" type="button" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button></form>');
            document.querySelector('#v3-cancel').onclick = closeModal;
            document.querySelector('#v3-rcup').addEventListener('submit', async (e) => {
              e.preventDefault();
              try { await csrf(); await apiForm('/api/v2/finance/receipts-upload', new FormData(e.target)); closeModal(); toast(lt('savedMsg')); render(); }
              catch (err) { toast(err.message); }
            });
          } }],
          itemSpecials: [{ k: 'photo', bn: 'ছবি দেখুন', en: 'View photo', run: async (it) => { if (it.image_url) window.open(it.image_url, '_blank'); else toast(lt('noPhoto')); } }] },
        { key: 'family-budgets', bn: 'পরিবারের বাজেট', en: 'Family budget', ep: '/api/v2/finance/family-budgets', fields: [
          { n: 'month', t: 'text', req: 1 }, { n: 'category', t: 'select', opts: cats, req: 1 }, { n: 'limit_amount', t: 'number', req: 1 }, { n: 'note', t: 'text' }],
          specials: [{ k: 'report', bn: 'রিপোর্ট', en: 'Report', run: async () => {
            const d = await api('/api/v2/finance/family-budget-report?month=' + encodeURIComponent(month));
            openModal('<h2>' + esc(lt('report')) + ' — ' + esc(d.month) + '</h2>' + (d.budgets || []).map((x) => '<p>' + esc(x.category) + ': ' + esc(lt('spent')) + ' ' + esc(fmtMoney(x.spent)) + ' / ' + esc(fmtMoney(x.limit_amount)) + (x.over ? ' ⚠️' : '') + '</p>').join('') + '<button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
          } }] },
        { key: 'alerts', bn: 'সতর্কতা', en: 'Alerts', ep: '/api/v2/finance/alerts', fields: [
          { n: 'description', t: 'text', req: 1 }, { n: 'amount', t: 'number' }, { n: 'status', t: 'select', opts: ['new', 'checked', 'false_alarm'] }, { n: 'note', t: 'text' }],
          specials: [{ k: 'scan', bn: 'সন্দেহজনক লেনদেন দেখুন', en: 'Scan suspicious transactions', run: async () => {
            const d = await api('/api/v2/finance/alerts-scan');
            openModal('<h2>' + esc(lt('alertScan')) + '</h2>' + ((d.flagged_transactions || []).map((x) => '<p>⚠️ ' + esc(x.merchant) + ' — ' + esc(fmtMoney(x.amount)) + ' (' + esc(x.reason || '') + ')</p>').join('') || '<p class="muted">' + esc(lt('noData')) + '</p>') + '<p class="muted">' + esc(d.note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
          } }] },
        { key: 'events', bn: 'অনুষ্ঠান', en: 'Events', ep: '/api/v2/finance/events', fields: [
          { n: 'name', t: 'text', req: 1 }, { n: 'event_date', t: 'date' }, { n: 'guests', t: 'number' }, { n: 'note', t: 'text' }],
          itemSpecials: [{ k: 'report', bn: 'রিপোর্ট', en: 'Report', run: async (it) => {
            const d = await api('/api/v2/finance/events/' + it.id + '/report');
            openModal('<h2>' + esc(it.name) + '</h2><p>' + esc(lt('spent')) + ': ' + esc(fmtMoney(d.spent_total)) + ' / ' + esc(lt('total')) + ' ' + esc(fmtMoney(d.budgeted_total)) + '</p>' + (d.items || []).map((x) => '<p>' + esc(x.category) + ': ' + esc(fmtMoney(x.spent || 0)) + ' / ' + esc(fmtMoney(x.budgeted)) + '</p>').join('') + '<button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
          } }] },
        { key: 'education', bn: 'শিক্ষা-খরচ', en: 'Education', ep: '/api/v2/finance/education', fields: [
          { n: 'student', t: 'text', req: 1 }, { n: 'category', t: 'select', opts: ['fee', 'books', 'coaching', 'exam', 'other'] },
          { n: 'amount', t: 'number', req: 1 }, { n: 'due_date', t: 'date' }, { n: 'paid', t: 'select', opts: ['0', '1'] }, { n: 'note', t: 'text' }] },
        { key: 'scheduled', bn: 'রিমাইন্ডার', en: 'Reminders', ep: '/api/v2/finance/scheduled', readonly: true, fields: [] },
        { key: 'sms-tools', bn: 'SMS ও মুদ্রা', en: 'SMS & currency', ep: '', readonly: true, toolsOnly: true, fields: [],
          specials: [
            { k: 'smsparse', bn: 'SMS পার্স করুন', en: 'Parse SMS', run: async () => {
              openModal('<h2>' + esc(lt('smsTools')) + '</h2><p class="muted">' + esc(lt('smsNote')) + '</p><div class="field"><label>' + esc(lt('smsText')) + '</label><textarea id="v3-sms" rows="4" placeholder="bKash Cash Out Tk 500.00 to 01712345678 successful. TrxID 9AB1234567. Balance Tk 1,250.00"></textarea></div><button class="btn btn-primary" id="v3-parse">' + esc(lt('smsParse')) + '</button> <button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button><div id="v3-out"></div>');
              document.querySelector('#v3-cancel').onclick = closeModal;
              document.querySelector('#v3-parse').onclick = async () => {
                const text = document.querySelector('#v3-sms').value.trim();
                if (!text) return;
                try {
                  const d = await post('/api/v2/finance/sms/parse', { text: text });
                  document.querySelector('#v3-out').innerHTML = '<pre style="white-space:pre-wrap">' + esc(JSON.stringify(d, null, 2)) + '</pre><button class="btn btn-primary" id="v3-apply">' + esc(lt('applyBtn')) + '</button>';
                  document.querySelector('#v3-apply').onclick = async () => { try { await post('/api/v2/finance/sms/apply', { text: text }); closeModal(); toast(lt('savedMsg')); render(); } catch (e) { toast(e.message); } };
                } catch (e) { toast(e.message); }
              };
            } },
            { k: 'cardsms', bn: 'কার্ড SMS পার্স', en: 'Parse card SMS', run: async () => {
              openModal('<h2>' + esc(lt('cardSms')) + '</h2><p class="muted">' + esc(lt('smsNote')) + '</p><div class="field"><label>' + esc(lt('smsText')) + '</label><textarea id="v3-sms" rows="4" placeholder="Your Visa card ending 1234: bill Tk 7,500 due on 20 Dec 2030. Minimum due Tk 1,000."></textarea></div><button class="btn btn-primary" id="v3-parse">' + esc(lt('smsParse')) + '</button> <button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button><div id="v3-out"></div>');
              document.querySelector('#v3-cancel').onclick = closeModal;
              document.querySelector('#v3-parse').onclick = async () => {
                const text = document.querySelector('#v3-sms').value.trim();
                if (!text) return;
                try {
                  const d = await post('/api/v2/finance/cards/sms-parse', { text: text });
                  document.querySelector('#v3-out').innerHTML = '<pre style="white-space:pre-wrap">' + esc(JSON.stringify(d, null, 2)) + '</pre><button class="btn btn-primary" id="v3-apply">' + esc(lt('applyBtn')) + '</button>';
                  document.querySelector('#v3-apply').onclick = async () => { try { await post('/api/v2/finance/cards/sms-apply', { text: text }); closeModal(); toast(lt('savedMsg')); render(); } catch (e) { toast(e.message); } };
                } catch (e) { toast(e.message); }
              };
            } },
            { k: 'convert', bn: 'মুদ্রা রূপান্তর', en: 'Convert currency', run: async () => {
              openModal('<h2>' + esc(lt('convert')) + '</h2><p class="muted">' + esc(lt('convertNote')) + '</p><div class="field-row"><div class="field"><label>' + esc(lt('amount')) + '</label><input id="v3-amt" type="number" value="100"></div><div class="field"><label>' + esc(lt('fromCur')) + '</label><select id="v3-from"><option>USD</option><option>BDT</option><option>EUR</option><option>GBP</option></select></div><div class="field"><label>' + esc(lt('toCur')) + '</label><select id="v3-to"><option>BDT</option><option>USD</option><option>EUR</option><option>GBP</option></select></div><div class="field"><label>' + esc(lt('rate')) + ' (BDT per unit)</label><input id="v3-rate" type="number" step="0.01" value="122.5"></div></div><button class="btn btn-primary" id="v3-go">' + esc(lt('convert')) + '</button> <button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel') || 'Cancel') + '</button><div id="v3-out"></div>');
              document.querySelector('#v3-cancel').onclick = closeModal;
              document.querySelector('#v3-go').onclick = async () => {
                try {
                  const d = await api('/api/v2/finance/currency/convert?amount=' + encodeURIComponent(document.querySelector('#v3-amt').value) + '&from=' + encodeURIComponent(document.querySelector('#v3-from').value) + '&to=' + encodeURIComponent(document.querySelector('#v3-to').value) + '&rate=' + encodeURIComponent(document.querySelector('#v3-rate').value));
                  document.querySelector('#v3-out').innerHTML = '<p><b>' + esc(String(d.converted ?? d.amount ?? '')) + ' ' + esc(document.querySelector('#v3-to').value) + '</b></p><p class="muted">' + esc(d.note_en || d.note || '') + '</p>';
                } catch (e) { toast(e.message); }
              };
            } }] },
      ];
      const v3label = (s) => (LANG === 'bn' ? s.bn : s.en);
      function v3input(f) {
        if (f.t === 'select') return '<select name="' + f.n + '">' + (f.opts || []).map((o) => '<option value="' + esc(String(o)) + '">' + esc(String(o)) + '</option>').join('') + '</select>';
        if (f.t === 'date') return '<input name="' + f.n + '" type="date"' + (f.req ? ' required' : '') + '>';
        if (f.t === 'number') return '<input name="' + f.n + '" type="number" min="0" step="0.01"' + (f.req ? ' required' : '') + '>';
        return '<input name="' + f.n + '"' + (f.req ? ' required' : '') + '>';
      }
      function v3parse(fd, sec) {
        const o = {};
        sec.fields.forEach((f) => {
          const v = (fd.get(f.n) || '').toString().trim();
          if (v === '') return;
          if (f.t === 'number') o[f.n] = Number(v);
          else o[f.n] = v;
        });
        return o;
      }
      async function renderV3() {
        const sec = V3.find((s) => s.key === v3sec) || V3[0];
        let items = [];
        try { if (!sec.toolsOnly) items = (await api(sec.ep)).items || []; } catch (e) { items = []; }
        body.innerHTML = crdOpen('grid', v3label(sec), lt('v3note'), items.length, 'gold')
          + '<div class="field"><label>' + esc(lt('section')) + '</label><select id="v3-sec">' + V3.map((s) => '<option value="' + s.key + '"' + (s.key === sec.key ? ' selected' : '') + '>' + esc(v3label(s)) + '</option>').join('') + '</select></div>'
          + ((sec.specials || []).map((sp, i) => '<button class="btn btn-outline" data-v3sp="' + i + '">' + esc(v3label(sp)) + '</button> ').join(''))
          + crdClose
          + (!sec.readonly ? crdOpen('plus', lt('add') + ' — ' + v3label(sec), null, null, 'gold') + '<form id="v3-add">' + sec.fields.map((f) => '<div class="field"><label>' + esc(f.n) + (f.req ? ' *' : '') + '</label>' + v3input(f) + '</div>').join('') + '<button class="btn btn-primary" type="submit">' + esc(lt('add')) + '</button></form>' + crdClose : '')
          + (sec.toolsOnly ? '' : crdOpen('list', v3label(sec), null, items.length, 'gold')
          + (items.length ? items.map((it) => ckRow('<div class="crd-row-t"><strong>' + esc(it.title || it.name || it.person || it.item || it.store || ('#' + it.id)) + '</strong></div>'
            + sec.fields.filter((f) => !['title', 'name', 'person', 'item', 'store'].includes(f.n)).map((f) => { const v = it[f.n]; if (v === null || v === undefined || v === '') return ''; return '<div class="crd-row-s">' + esc(f.n) + ': ' + esc(Array.isArray(v) ? v.join(', ') : String(v)) + '</div>'; }).join(''),
            ((sec.itemSpecials || []).map((sp, i) => '<button class="btn btn-sm btn-outline" data-v3is="' + it.id + ':' + i + '">' + esc(v3label(sp)) + '</button> ').join(''))
            + (!sec.readonly ? '<button class="btn btn-sm btn-danger" data-v3del="' + it.id + '">' + esc(lt('del')) + '</button>' : ''), 'doc', 'gold')).join('') : ckEmpty('doc', lt('noData'), '', 'gold')) + crdClose);
        document.querySelector('#v3-sec').addEventListener('change', (e) => { v3sec = e.target.value; renderV3(); });
        const form = document.querySelector('#v3-add');
        if (form) form.addEventListener('submit', async (e) => {
          e.preventDefault();
          try { await post(sec.ep, v3parse(new FormData(form), sec)); toast(lt('savedMsg')); render(); }
          catch (err) { toast(err.message); }
        });
        body.querySelectorAll('[data-v3del]').forEach((b) => b.addEventListener('click', async () => {
          if (!confirm(lt('confirmDel'))) return;
          try { await del(sec.ep + '/' + b.getAttribute('data-v3del')); toast(lt('delMsg')); render(); } catch (err) { toast(err.message); }
        }));
        body.querySelectorAll('[data-v3sp]').forEach((b) => b.addEventListener('click', async () => {
          try { await (sec.specials[Number(b.getAttribute('data-v3sp'))].run)(); } catch (err) { toast(err.message); }
        }));
        body.querySelectorAll('[data-v3is]').forEach((b) => b.addEventListener('click', async () => {
          const p = b.getAttribute('data-v3is').split(':');
          const it = items.find((x) => String(x.id) === p[0]);
          if (!it) return;
          try { await (sec.itemSpecials[Number(p[1])].run)(it); } catch (err) { toast(err.message); }
        }));
      }

      if (tab === "overview") {
        const s = sum || { income_total: 0, expense_total: 0, balance: 0, by_category: [], upcoming_bills: [] };
        /* Budget ring: real spent vs real limits across this month's
           budgets. No budget at all -> friendly empty state, never a
           fake 0% ring. Over 100% caps the ring at 100% and says so. */
        const bt = budgetTotals(budgets);
        const bPct = bt.limit > 0 ? Math.round((bt.spent / bt.limit) * 100) : 0;
        /* Per-budget mini rows under the ring (real spent/limit each),
           so the card earns its height instead of sitting half-empty. */
        const budgetMini = budgets.slice().sort((a, b) => (Number(b.spent) || 0) - (Number(a.spent) || 0)).slice(0, 4).map((b) => {
          const p = b.limit_amount ? Math.min(100, Math.round((b.spent / b.limit_amount) * 100)) : 0;
          return '<div style="margin-top:10px"><div style="display:flex;justify-content:space-between;font-size:13px"><span>' + esc(catLabel(b.category)) + '</span><b style="font-variant-numeric:tabular-nums">' + esc(fmtMoney(b.spent)) + ' / ' + esc(fmtMoney(b.limit_amount)) + '</b></div>'
            + ckBar(p, b.over ? 'danger' : '') + '</div>';
        }).join('');
        const budgetCard = bt.limit > 0
          ? crdOpen('target', lt("budgetUsed"), null, budgets.length, 'gold') + '<div class="ring-wrap">' + ringHtml(Math.min(100, bPct), Math.min(100, bPct) + '%')
            + '<div><div style="font-weight:800;font-size:17px;font-variant-numeric:tabular-nums">' + esc(fmtMoney(bt.spent)) + ' / ' + esc(fmtMoney(bt.limit)) + '</div>'
            + '<div class="ring-label">' + (bt.spent > bt.limit ? '<span style="color:var(--danger)">' + esc(lt("over")) + '</span> · ' : '') + esc(lt("remaining")) + ': ' + esc(fmtMoney(Math.max(0, bt.remaining))) + '</div>'
            + '<p class="muted" style="margin:6px 0 0">' + esc(lt("budgets")) + ': ' + budgets.length + '</p></div></div>' + budgetMini + crdClose
          : crdOpen('target', lt("budgetUsed"), null, null, 'gold') + ckEmpty('target', lt("setBudgetHint"), '<button type="button" class="btn btn-primary" data-fin-goto="budgets">' + esc(lt("setBudgetBtn")) + '</button>', 'gold') + crdClose;
        /* Donut: this month's real expenses by category (top 4 + Other).
           The bar chart below stays as the exact-amount view; the donut
           is the at-a-glance share. No expenses -> honest empty state. */
        const catRows = (s.by_category || []).map((r) => ({ label: catLabel(r.category), total: Number(r.total) || 0 })).filter((r) => r.total > 0).sort((a, b) => b.total - a.total);
        const donutCard = crdOpen('chart', lt("byCategory"), null, catRows.length, 'gold')
          + (catRows.length ? donutHtml(catRows)
            : ckEmpty('chart', lt("noExpenseMonth"), '<button type="button" class="btn btn-primary" data-fin-goto="payments">' + esc(lt("addExpense")) + '</button>', 'gold'))
          + crdClose;
        body.innerHTML = '<div class="crd-stats">'
          + '<div class="stat stat-hero"><b>' + esc(fmtMoney(s.balance)) + '</b><span>' + esc(lt("balance")) + '</span></div>'
          + ckStat(s.income_total, lt("incomeTotal"), 'en', '৳')
          + ckStat(s.expense_total, lt("expenseTotal"), 'en', '৳') + '</div>'
          + '<div class="chart-row">' + budgetCard + donutCard + '</div>'
          + '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px">'
          + '<button type="button" class="btn btn-primary" data-fin-goto="payments">' + esc(lt("addExpense")) + '</button>'
          + '<button type="button" class="btn btn-sm btn-outline" data-fin-goto="income">' + esc(lt("addIncome")) + '</button></div>'
          + crdOpen('trend', lt("dailyTrend"), lt("chartNote"), null, 'gold') + trendChart(expList) + crdClose
          + reportCardHtml(rep, catRows)
          + crdOpen('calendar', lt("upcoming"), null, (s.upcoming_bills || []).length, 'gold')
          + ((s.upcoming_bills || []).length ? (s.upcoming_bills || []).map((b) => billRowHtml(b, '')).join('') : ckEmpty('calendar', lt("noData"), '<button type="button" class="btn btn-primary" data-fin-goto="bills">' + esc(lt("addBill")) + '</button>', 'gold'))
          + crdClose;
        body.querySelectorAll('[data-fin-goto]').forEach((b) => b.addEventListener('click', () => { tab = b.getAttribute('data-fin-goto'); render(); }));
      }

      if (tab === "budgets") {
        const bt2 = budgetTotals(budgets);
        const bPct2 = bt2.limit > 0 ? Math.round((bt2.spent / bt2.limit) * 100) : 0;
        const budgetHero = bt2.limit > 0
          ? crdOpen('target', lt("budgetUsed"), null, budgets.length, 'gold') + '<div class="ring-wrap">' + ringHtml(Math.min(100, bPct2), Math.min(100, bPct2) + '%')
            + '<div><div style="font-weight:800;font-size:17px;font-variant-numeric:tabular-nums">' + esc(fmtMoney(bt2.spent)) + ' / ' + esc(fmtMoney(bt2.limit)) + '</div>'
            + '<div class="ring-label">' + (bt2.spent > bt2.limit ? '<span style="color:var(--danger)">' + esc(lt("over")) + '</span> · ' : '') + esc(lt("remaining")) + ': ' + esc(fmtMoney(Math.max(0, bt2.remaining))) + '</div></div></div>' + crdClose
          : '';
        body.innerHTML = budgetHero + crdOpen('plus', lt("addBudget"), null, null, 'gold') + '<form id="fin-budget-form">'
          + '<div class="field-row"><div class="field"><label>' + esc(lt("category")) + '</label><select id="fb-cat">' + cats.map((c) => '<option value="' + c + '">' + esc(catLabel(c)) + '</option>').join('') + '</select></div>'
          + '<div class="field"><label>' + esc(lt("limit")) + '</label><input id="fb-limit" type="number" min="1" max="1000000000" step="0.01" required></div></div>'
          + '<button class="btn btn-primary" type="submit">' + esc(lt("add")) + '</button></form>' + crdClose
          + crdOpen('wallet', lt("budgets"), null, budgets.length, 'gold')
          + (budgets.length ? budgets.map((b) => {
            const pct = b.limit_amount ? Math.min(100, Math.round((b.spent / b.limit_amount) * 100)) : 0;
            return '<div class="crd-row">' + ckTile('wallet', 'gold') + '<div class="crd-row-main"><strong>' + esc(catLabel(b.category)) + '</strong> ' + (b.over ? '<span style="color:var(--danger,#c62828)">(' + esc(lt("over")) + ')</span>' : '')
              + '<br><small>' + esc(lt("spent")) + ': ' + esc(fmtMoney(b.spent)) + ' / ' + esc(fmtMoney(b.limit_amount)) + ' · ' + esc(lt("remaining")) + ': ' + esc(fmtMoney(b.remaining)) + '</small>'
              + ckBar(pct, b.over ? 'danger' : '') + '</div>'
              + '<button class="btn btn-sm btn-danger" data-budget-del="' + b.id + '">' + esc(lt("del")) + '</button></div>';
          }).join('') : ckEmpty('wallet', lt("noData"), '<button type="button" class="btn btn-sm btn-outline" onclick="document.querySelector(\'#fb-limit\').focus()">' + esc(lt("addBudget")) + '</button>', 'gold')) + crdClose;
        document.querySelector('#fin-budget-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          try { await post('/api/v2/finance/budgets', { category: document.querySelector('#fb-cat').value, month: month, limit_amount: Number(document.querySelector('#fb-limit').value) }); toast(lt("savedMsg")); render(); }
          catch (err) { toast(err.message); }
        });
        body.querySelectorAll('[data-budget-del]').forEach((b) => b.addEventListener('click', async () => {
          if (!confirm(lt("confirmDel"))) return;
          try { await del('/api/v2/finance/budgets/' + b.getAttribute('data-budget-del')); toast(lt("delMsg")); render(); } catch (err) { toast(err.message); }
        }));
      }

      if (tab === "bills") {
        body.innerHTML = crdOpen('doc', lt("addBill"), null, null, 'gold') + '<form id="fin-bill-form">'
          + '<div class="field"><label>' + esc(lt("billTitle")) + '</label><input id="fbi-title" required maxlength="200"></div>'
          + '<div class="field-row"><div class="field"><label>' + esc(lt("amount")) + '</label><input id="fbi-amount" type="number" min="0.01" max="1000000000" step="0.01" required></div>'
          + '<div class="field"><label>' + esc(lt("dueDate")) + '</label><input id="fbi-due" type="date"></div></div>'
          + '<div class="field-row"><div class="field"><label>' + esc(lt("method")) + '</label><select id="fbi-method">' + methods.map((m) => '<option value="' + m + '">' + esc(m) + '</option>').join('') + '</select></div>'
          + '<div class="field"><label>' + esc(lt("note")) + '</label><input id="fbi-note" maxlength="500"></div></div>'
          + '<button class="btn btn-primary" type="submit">' + esc(lt("add")) + '</button></form>' + crdClose
          + crdOpen('doc', lt("bills"), null, bills.length, 'gold')
          + (bills.length ? bills.map((b) => billRowHtml(b, '<div style="display:flex;gap:6px;flex-wrap:wrap">' + (!b.paid ? '<button class="btn btn-sm btn-primary" data-bill-paid="' + b.id + '">' + esc(lt("markPaid")) + '</button> ' : '') + '<button class="btn btn-sm btn-danger" data-bill-del="' + b.id + '">' + esc(lt("del")) + '</button></div>')).join('') : ckEmpty('doc', lt("noData"), '<button type="button" class="btn btn-sm btn-outline" onclick="document.querySelector(\'#fbi-title\').focus()">' + esc(lt("addBill")) + '</button>', 'gold')) + crdClose;
        document.querySelector('#fin-bill-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          try { await post('/api/v2/finance/bills', { title: document.querySelector('#fbi-title').value.trim(), amount: Number(document.querySelector('#fbi-amount').value), due_date: document.querySelector('#fbi-due').value || undefined, method: document.querySelector('#fbi-method').value, note: document.querySelector('#fbi-note').value.trim() || undefined }); toast(lt("savedMsg")); render(); }
          catch (err) { toast(err.message); }
        });
        body.querySelectorAll('[data-bill-paid]').forEach((b) => b.addEventListener('click', async () => { try { await post('/api/v2/finance/bills/' + b.getAttribute('data-bill-paid') + '/paid', {}); toast(lt("savedMsg")); render(); } catch (err) { toast(err.message); } }));
        body.querySelectorAll('[data-bill-del]').forEach((b) => b.addEventListener('click', async () => { if (!confirm(lt("confirmDel"))) return; try { await del('/api/v2/finance/bills/' + b.getAttribute('data-bill-del')); toast(lt("delMsg")); render(); } catch (err) { toast(err.message); } }));
      }

      if (tab === "income") {
        body.innerHTML = crdOpen('money', lt("addIncome"), null, null, 'gold') + '<form id="fin-inc-form">'
          + '<div class="field"><label>' + esc(lt("incomeTitle")) + '</label><input id="fi-title" required maxlength="200"></div>'
          + '<div class="field-row"><div class="field"><label>' + esc(lt("amount")) + '</label><input id="fi-amount" type="number" min="0.01" max="1000000000" step="0.01" required></div>'
          + '<div class="field"><label>' + esc(lt("source")) + '</label><select id="fi-source">' + sources.map((s) => '<option value="' + s + '">' + esc(lt(s)) + '</option>').join('') + '</select></div>'
          + '<div class="field"><label>' + esc(lt("receivedDate")) + '</label><input id="fi-date" type="date" required value="' + esc(new Date().toISOString().slice(0, 10)) + '"></div></div>'
          + '<button class="btn btn-primary" type="submit">' + esc(lt("add")) + '</button></form>' + crdClose
          + crdOpen('money', lt("income"), null, incomes.length, 'gold')
          + (incomes.length ? incomes.map((x) => '<div class="crd-row">' + ckTile('money', 'gold') + '<div class="crd-row-main"><strong>' + esc(x.title) + '</strong><br><small>' + esc(lt(x.source) || x.source) + ' · ' + esc(x.received_date || '') + '</small></div><b>' + esc(fmtMoney(x.amount)) + '</b> <button class="btn btn-sm btn-danger" data-inc-del="' + x.id + '">' + esc(lt("del")) + '</button></div>').join('') : ckEmpty('money', lt("noData"), '<button type="button" class="btn btn-sm btn-outline" onclick="document.querySelector(\'#fi-title\').focus()">' + esc(lt("addIncome")) + '</button>', 'gold')) + crdClose;
        document.querySelector('#fin-inc-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          try { await post('/api/v2/finance/incomes', { title: document.querySelector('#fi-title').value.trim(), amount: Number(document.querySelector('#fi-amount').value), source: document.querySelector('#fi-source').value, received_date: document.querySelector('#fi-date').value }); toast(lt("savedMsg")); render(); }
          catch (err) { toast(err.message); }
        });
        body.querySelectorAll('[data-inc-del]').forEach((b) => b.addEventListener('click', async () => { if (!confirm(lt("confirmDel"))) return; try { await del('/api/v2/finance/incomes/' + b.getAttribute('data-inc-del')); toast(lt("delMsg")); render(); } catch (err) { toast(err.message); } }));
      }

      if (tab === "payments") {
        body.innerHTML = '<div class="error-box">' + esc(lt("recordOnly")) + '</div>'
          + crdOpen('card', lt("payments"), null, null, 'gold') + '<form id="fin-pay-form">'
          + '<div class="field"><label>' + esc(lt("payTitle")) + '</label><input id="fp-title" required maxlength="200"></div>'
          + '<div class="field-row"><div class="field"><label>' + esc(lt("amount")) + '</label><input id="fp-amount" type="number" min="0.01" max="1000000000" step="0.01" required></div>'
          + '<div class="field"><label>' + esc(lt("method")) + '</label><select id="fp-method">' + methods.map((m) => '<option value="' + m + '">' + esc(m) + '</option>').join('') + '</select></div>'
          + '<div class="field"><label>' + esc(lt("payDate")) + '</label><input id="fp-date" type="date" required value="' + esc(new Date().toISOString().slice(0, 10)) + '"></div></div>'
          + '<div class="field"><label>' + esc(lt("reference")) + '</label><input id="fp-ref" maxlength="100"></div>'
          + '<div class="field"><label>' + esc(lt("note")) + '</label><input id="fp-note" maxlength="500"></div>'
          + '<button class="btn btn-primary" type="submit">' + esc(lt("add")) + '</button></form>' + crdClose
          + crdOpen('card', lt("payments"), null, payments.length, 'gold')
          + (payments.length ? payments.map((x) => '<div class="crd-row">' + ckTile('card', 'gold') + '<div class="crd-row-main"><strong>' + esc(x.title) + '</strong><br><small>' + esc(x.method || '') + ' · ' + esc(x.paid_date || '') + (x.reference ? ' · ' + esc(x.reference) : '') + '</small></div><b>' + esc(fmtMoney(x.amount)) + '</b> <button class="btn btn-sm btn-danger" data-pay-del="' + x.id + '">' + esc(lt("del")) + '</button></div>').join('') : ckEmpty('card', lt("noData"), '<button type="button" class="btn btn-sm btn-outline" onclick="document.querySelector(\'#fp-title\').focus()">' + esc(lt("add")) + '</button>', 'gold')) + crdClose;
        document.querySelector('#fin-pay-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          try { await post('/api/v2/finance/payments', { title: document.querySelector('#fp-title').value.trim(), amount: Number(document.querySelector('#fp-amount').value), method: document.querySelector('#fp-method').value, paid_date: document.querySelector('#fp-date').value, reference: document.querySelector('#fp-ref').value.trim() || undefined, note: document.querySelector('#fp-note').value.trim() || undefined }); toast(lt("savedMsg")); render(); }
          catch (err) { toast(err.message); }
        });
        body.querySelectorAll('[data-pay-del]').forEach((b) => b.addEventListener('click', async () => { if (!confirm(lt("confirmDel"))) return; try { await del('/api/v2/finance/payments/' + b.getAttribute('data-pay-del')); toast(lt("delMsg")); render(); } catch (err) { toast(err.message); } }));
      }

      if (tab === "savings") {
        body.innerHTML = crdOpen('target', lt("addSavings"), null, null, 'gold') + '<form id="fin-sav-form">'
          + '<div class="field"><label>' + esc(lt("goal")) + '</label><input id="fs-title" required maxlength="200"></div>'
          + '<div class="field-row"><div class="field"><label>' + esc(lt("target")) + '</label><input id="fs-target" type="number" min="0.01" max="1000000000" step="0.01" required></div>'
          + '<div class="field"><label>' + esc(lt("saved")) + '</label><input id="fs-saved" type="number" min="0" max="1000000000" step="0.01" value="0"></div>'
          + '<div class="field"><label>' + esc(lt("deadline")) + '</label><input id="fs-deadline" type="date"></div></div>'
          + '<button class="btn btn-primary" type="submit">' + esc(lt("add")) + '</button></form>' + crdClose
          + crdOpen('target', lt("savings"), null, savings.length, 'gold')
          + (savings.length ? (() => {
            const totSaved = savings.reduce((a, s) => a + (Number(s.saved_amount) || 0), 0);
            const totTarget = savings.reduce((a, s) => a + (Number(s.target_amount) || 0), 0);
            const totPct = totTarget > 0 ? Math.min(100, Math.round((totSaved / totTarget) * 100)) : 0;
            const summary = '<div class="ring-wrap" style="margin-bottom:14px">' + ringHtml(totPct, totPct + '%')
              + '<div><div style="font-weight:800;font-size:19px;font-variant-numeric:tabular-nums">' + esc(fmtMoney(totSaved)) + '</div>'
              + '<div class="ring-label">' + esc(lt("target")) + ': ' + esc(fmtMoney(totTarget)) + ' · ' + savings.length + ' ' + esc(lt("savings")) + '</div></div></div>';
            const cards = '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:12px">' + savings.map((s) => {
              const pct = s.target_amount ? Math.min(100, Math.round((s.saved_amount / s.target_amount) * 100)) : 0;
              const left = Math.max(0, (Number(s.target_amount) || 0) - (Number(s.saved_amount) || 0));
              return '<div class="crd" style="margin:0"><div style="display:flex;gap:12px;align-items:center">' + ringHtml(pct, pct + '%')
                + '<div style="min-width:0"><strong>' + esc(s.title) + '</strong><br><small>' + esc(fmtMoney(s.saved_amount)) + ' / ' + esc(fmtMoney(s.target_amount)) + '</small>'
                + '<br><small>' + esc(lt("remaining")) + ': ' + esc(fmtMoney(left)) + (s.deadline ? ' · <span style="white-space:nowrap">' + esc(s.deadline) + '</span>' : '') + '</small></div></div>'
                + ckBar(pct, pct >= 100 ? 'ok' : '')
                + '<div style="display:flex;gap:6px;flex-wrap:wrap"><button class="btn btn-sm btn-outline" data-sav-add="' + s.id + '">' + esc(lt("addAmount")) + '</button> '
                + '<button class="btn btn-sm btn-danger" data-sav-del="' + s.id + '">' + esc(lt("del")) + '</button></div></div>';
            }).join('') + '</div>';
            return summary + cards;
          })() : ckEmpty('target', lt("noData"), '<button type="button" class="btn btn-sm btn-outline" onclick="document.querySelector(\'#fs-title\').focus()">' + esc(lt("addSavings")) + '</button>', 'gold')) + crdClose;
        document.querySelector('#fin-sav-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          try { await post('/api/v2/finance/savings', { title: document.querySelector('#fs-title').value.trim(), target_amount: Number(document.querySelector('#fs-target').value), saved_amount: Number(document.querySelector('#fs-saved').value || 0), deadline: document.querySelector('#fs-deadline').value || undefined }); toast(lt("savedMsg")); render(); }
          catch (err) { toast(err.message); }
        });
        body.querySelectorAll('[data-sav-add]').forEach((b) => b.addEventListener('click', () => {
          openModal('<h2>' + esc(lt("addAmount")) + '</h2><div class="field"><label>' + esc(lt("amount")) + '</label><input id="sav-add-amt" type="number" min="0.01" step="0.01"></div><button class="btn btn-primary" id="sav-add-go">' + esc(lt("add")) + '</button> <button class="btn btn-outline" id="sav-add-cancel">' + esc(lt("del") === "Delete" ? "Cancel" : "বাতিল") + '</button>');
          document.querySelector('#sav-add-cancel').addEventListener('click', closeModal);
          document.querySelector('#sav-add-go').addEventListener('click', async () => {
            try { await post('/api/v2/finance/savings/' + b.getAttribute('data-sav-add') + '/add', { amount: Number(document.querySelector('#sav-add-amt').value) }); closeModal(); toast(lt("savedMsg")); render(); }
            catch (err) { toast(err.message); }
          });
        }));
        body.querySelectorAll('[data-sav-del]').forEach((b) => b.addEventListener('click', async () => { if (!confirm(lt("confirmDel"))) return; try { await del('/api/v2/finance/savings/' + b.getAttribute('data-sav-del')); toast(lt("delMsg")); render(); } catch (err) { toast(err.message); } }));
      }

      if (tab === "split") {
        body.innerHTML = crdOpen('users', lt("addSplit"), null, null, 'gold') + '<form id="fin-split-form">'
          + '<div class="field"><label>' + esc(lt("splitTitle")) + '</label><input id="fsp-title" required maxlength="200"></div>'
          + '<div class="field"><label>' + esc(lt("total")) + '</label><input id="fsp-total" type="number" min="0.01" max="1000000000" step="0.01" required></div>'
          + '<div class="field"><label>' + esc(lt("people")) + '</label><input id="fsp-people" required placeholder="Rana, Mim, Sakib"></div>'
          + '<button class="btn btn-primary" type="submit">' + esc(lt("add")) + '</button></form>' + crdClose
          + crdOpen('users', lt("split"), null, splits.length, 'gold')
          + (splits.length ? splits.map((s) => {
            const members = s.members || [];
            const paidN = members.filter((m) => m.paid).length;
            const per = members.length ? members[0].share_amount : 0;
            return '<div class="crd" style="margin-bottom:12px"><div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;align-items:baseline"><strong style="font-size:16px">' + esc(s.title) + '</strong><b style="font-variant-numeric:tabular-nums">' + esc(fmtMoney(s.total_amount)) + '</b></div>'
              + '<div class="muted" style="font-size:13px;margin-top:2px">' + esc(lt("perPerson")) + ': ' + esc(fmtMoney(per)) + ' · ' + paidN + ' / ' + members.length + ' ' + esc(lt("paid")) + '</div>'
              + members.map((m, i) => {
                const initials = esc(String(m.name || '?').trim().split(/\s+/).map((w) => w.charAt(0)).slice(0, 2).join('').toUpperCase() || '?');
                const avColor = ['#64748B', '#475569', '#94A3B8', '#334155'][i % 4];
                return '<div class="crd-row"><span style="width:38px;height:38px;border-radius:50%;background:' + avColor + ';color:#fff;display:inline-flex;align-items:center;justify-content:center;font-weight:800;font-size:14px;flex-shrink:0">' + initials + '</span>'
                  + '<div class="crd-row-main"><strong>' + esc(m.name) + '</strong><br><small>' + (m.paid ? esc(lt("paid")) : esc(lt("unpaid"))) + '</small></div>'
                  + '<b style="font-variant-numeric:tabular-nums">' + esc(fmtMoney(m.share_amount)) + '</b> '
                  + (!m.paid ? '<button class="btn btn-sm btn-primary" data-mem-paid="' + s.id + ':' + m.id + '">' + esc(lt("markPaid")) + '</button> ' : '')
                  + '<button class="btn btn-sm btn-danger" data-mem-del="' + s.id + ':' + m.id + '">✕</button></div>';
              }).join('')
              + '<div class="field-row" style="margin-top:8px"><div class="field"><input data-mem-name="' + s.id + '" placeholder="' + esc(lt("personName")) + '"></div><button class="btn btn-sm btn-outline" data-mem-add="' + s.id + '">' + esc(lt("addPerson")) + '</button></div>'
              + ' <button class="btn btn-sm btn-danger" data-split-del="' + s.id + '">' + esc(lt("del")) + '</button></div>';
          }).join('') : ckEmpty('users', lt("noData"), '<button type="button" class="btn btn-sm btn-outline" onclick="document.querySelector(\'#fsp-title\').focus()">' + esc(lt("addSplit")) + '</button>', 'gold')) + crdClose;
        document.querySelector('#fin-split-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          const people = document.querySelector('#fsp-people').value.split(',').map((x) => x.trim()).filter(Boolean);
          try { await post('/api/v2/finance/splits', { title: document.querySelector('#fsp-title').value.trim(), total_amount: Number(document.querySelector('#fsp-total').value), people: people }); toast(lt("savedMsg")); render(); }
          catch (err) { toast(err.message); }
        });
        body.querySelectorAll('[data-split-del]').forEach((b) => b.addEventListener('click', async () => { if (!confirm(lt("confirmDel"))) return; try { await del('/api/v2/finance/splits/' + b.getAttribute('data-split-del')); toast(lt("delMsg")); render(); } catch (err) { toast(err.message); } }));
        body.querySelectorAll('[data-mem-add]').forEach((b) => b.addEventListener('click', async () => {
          const sid = b.getAttribute('data-mem-add');
          const name = (body.querySelector('[data-mem-name="' + sid + '"]') || {}).value || '';
          if (!name.trim()) { toast(lt("personName")); return; }
          try { await post('/api/v2/finance/splits/' + sid + '/members', { name: name.trim() }); toast(lt("savedMsg")); render(); } catch (err) { toast(err.message); }
        }));
        body.querySelectorAll('[data-mem-paid]').forEach((b) => b.addEventListener('click', async () => { const p = b.getAttribute('data-mem-paid').split(':'); try { await post('/api/v2/finance/splits/' + p[0] + '/members/' + p[1] + '/paid', {}); toast(lt("savedMsg")); render(); } catch (err) { toast(err.message); } }));
        body.querySelectorAll('[data-mem-del]').forEach((b) => b.addEventListener('click', async () => { if (!confirm(lt("confirmDel"))) return; const p = b.getAttribute('data-mem-del').split(':'); try { await del('/api/v2/finance/splits/' + p[0] + '/members/' + p[1]); toast(lt("delMsg")); render(); } catch (err) { toast(err.message); } }));
      }
      if (tab === "more") { await renderV3(); }
    }
    await render();
  }
};
