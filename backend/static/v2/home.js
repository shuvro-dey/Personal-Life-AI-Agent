'use strict';
/* Home — v2 page. Category 9 (features 201-205,209,212-215,217-225).
   Local-only home management. No smart-home hardware control (Phase 3). */
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["home"] = {
  group_bn: "বাড়ি", group_en: "Home",
  title_bn: "বাড়ি", title_en: "Home", icon: "🏠",
  render: async function () {
    const L = {
      bn: { title: "বাড়ি", sub: "ঘরের জিনিসপত্র, মেরামত, মিটার রিডিং, কাজের রুটিন, পরিবারের সদস্য ও মাসিক খরচ — সব তথ্য আপনার দেওয়া।",
        inv: "ঘরের জিনিসপত্র ও ওয়ারেন্টি", item: "জিনিস", room: "ঘর", qty: "পরিমাণ", bought: "কেনার তারিখ", add: "যোগ করুন",
        warranty: "ওয়ারেন্টি শেষ", cat: "ধরন", save: "সংরক্ষণ করুন", del: "মুছুন", noData: "এখনো কিছু নেই।",
        maint: "মেরামত ও রক্ষণাবেক্ষণের রিমাইন্ডার", task: "কাজ", appliance: "যন্ত্রপাতি", lastDone: "সবশেষ করা", nextDue: "পরবর্তী তারিখ",
        freq: "কতদিন পর পর", remind: "রিমাইন্ডার দিন", overdue: "মেয়াদ পেরিয়ে গেছে!", daysLeft: "দিন বাকি",
        meters: "মিটার রিডিং (বিদ্যুৎ / পানি / গ্যাস)", utility: "সেবা", reading: "রিডিং", date: "তারিখ",
        rate: "প্রতি ইউনিট রেট (৳)", usage: "ব্যবহার", billEst: "বিলের অনুমান", estNote: "অনুমান মাত্র — আসল বিল যাচাই করুন।",
        chores: "ঘরের কাজের রুটিন (এই সপ্তাহ)", chore: "কাজ", assigned: "দায়িত্বে", day: "দিন",
        members: "পরিবারের সদস্য ও ভূমিকা", name: "নাম", role: "ভূমিকা", age: "বয়সের ধাপ",
        sched: "লোডশেডিং ও সময়সূচি (আপনার দেওয়া)", schedTitle: "শিরোনাম", days: "দিন", from: "থেকে", to: "পর্যন্ত",
        issues: "সমস্যার লগ (শব্দ / প্রতিবেশী)", issueTitle: "সমস্যা", detail: "বিস্তারিত", resolved: "সমাধান হয়েছে",
        rent: "ভাড়া ও বাড়িওয়ালা", landlord: "বাড়িওয়ালার নাম", amount: "ভাড়া (৳)", dueDay: "মাসের কত তারিখে",
        checklists: "চেকলিস্ট (বাসা বদল / অতিথি / গোছানো)", checkTitle: "শিরোনাম",
        report: "মাসিক বাড়ির খরচের রিপোর্ট", month: "মাস (YYYY-MM)", total: "মোট", prevMonth: "গত মাস", change: "পরিবর্তন", note: "নোট" },
      en: { title: "Home", sub: "Household inventory, maintenance, meter readings, chore rota, family members and monthly costs — all data is entered by you.",
        inv: "Household inventory & warranty", item: "Item", room: "Room", qty: "Quantity", bought: "Purchase date", add: "Add",
        warranty: "Warranty until", cat: "Category", save: "Save", del: "Delete", noData: "Nothing yet.",
        maint: "Maintenance reminders", task: "Task", appliance: "Appliance", lastDone: "Last done", nextDue: "Next due",
        freq: "Every (days)", remind: "Set reminder", overdue: "Overdue!", daysLeft: "days left",
        meters: "Meter readings (electricity / water / gas)", utility: "Utility", reading: "Reading", date: "Date",
        rate: "Rate per unit (৳)", usage: "Usage", billEst: "Bill estimate", estNote: "Estimate only — check your actual bill.",
        chores: "Chore rota (this week)", chore: "Chore", assigned: "Assigned to", day: "Day",
        members: "Family members & roles", name: "Name", role: "Role", age: "Age group",
        sched: "Load-shedding & schedules (entered by you)", schedTitle: "Title", days: "Days", from: "From", to: "To",
        issues: "Issue log (noise / neighbours)", issueTitle: "Issue", detail: "Details", resolved: "Resolved",
        rent: "Rent & landlord", landlord: "Landlord name", amount: "Rent (৳)", dueDay: "Due day of month",
        checklists: "Checklists (moving / guests / declutter)", checkTitle: "Title",
        report: "Monthly home expense report", month: "Month (YYYY-MM)", total: "Total", prevMonth: "Previous month", change: "Change", note: "Note" }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    const K = window.__CARDKIT__ || null;
    const head = (icon, title, sub, count, tint) => K ? K.cardHead(icon, title, sub, count, tint) : '<h3>' + esc(title) + '</h3>';
    const setCount = (listSel, n) => { const el = document.querySelector(listSel); const c = el && el.closest('.crd'); if (!c) return; const b = c.querySelector('.crd-head-side .badge'); if (b) b.textContent = String(n); };
    const EMOJI_ICON = { '📦': ['bag', 'amber'], '🔧': ['settings', 'slate'], '⚡': ['zap', 'gold'], '🧹': ['home', 'stone'], '👨‍👩‍👧': ['users', 'sky'], '⏰': ['clock', 'slate'], '⚠️': ['alert', 'rose'], '🏠': ['home', 'amber'], '✅': ['checkCircle', 'green'], '📊': ['chart', 'teal'] };
    const view = document.querySelector('#view');
    const emptyIco = (ico, msg, cta, focus) => {
      const ic = EMOJI_ICON[ico] || ['info', 'slate'];
      return K ? K.empty(ic[0], lt('noData'), cta ? '<button type="button" class="btn btn-sm btn-outline" data-empty-focus="' + focus + '">' + cta + '</button>' : '', ic[1])
        : '<div class="empty has-ico"><span class="empty-ico">' + ico + '</span><p>' + msg + '</p>' + (cta ? '<button type="button" class="btn btn-sm btn-outline" data-empty-focus="' + focus + '">' + cta + '</button>' : '') + '</div>';
    };
    if (!view.dataset.emptyFocusBound) {
      view.dataset.emptyFocusBound = '1';
      view.addEventListener('click', (e) => {
        const b = e.target.closest('[data-empty-focus]');
        if (!b) return;
        const t = document.querySelector(b.getAttribute('data-empty-focus'));
        if (t) { t.scrollIntoView({ block: 'center' }); t.focus(); }
      });
    }
    const sel = (opts, v) => opts.map((o) => '<option value="' + o[0] + '"' + (String(o[0]) === String(v) ? ' selected' : '') + '>' + esc(o[1]) + '</option>').join('');
    view.innerHTML = '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>'
      + '<div class="crd">' + head('bag', lt('inv'), null, 0, 'amber') + '<div class="crd-body">'
      + '<form id="hm-inv-form"><div class="form-grid form-grid-3">'
      + '<div class="field"><label>' + esc(lt('item')) + '</label><input id="hm-iitem" required placeholder="' + esc(lt('item')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('room')) + '</label><input id="hm-iroom" placeholder="' + esc(lt('room')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('qty')) + '</label><input id="hm-iqty" type="number" min="0" value="1" placeholder="' + esc(lt('qty')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('cat')) + '</label><select id="hm-icat">' + sel([['appliance','Appliance / যন্ত্র'],['furniture','Furniture / আসবাব'],['gas','Gas cylinder / গ্যাস সিলিন্ডার'],['electronics','Electronics / ইলেকট্রনিক্স'],['solar_ips','Solar / IPS / সোলার'],['other','Other / অন্যান্য']], 'other') + '</select></div>'
      + '<div class="field"><label>' + esc(lt('bought')) + '</label><input id="hm-ibought" type="date"></div>'
      + '<div class="field"><label>' + esc(lt('warranty')) + '</label><input id="hm-iwarr" type="date" placeholder="' + esc(lt('warranty')) + '"></div></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="hm-inv"></div></div></div>'
      + '<div class="crd">' + head('settings', lt('maint'), null, 0, 'slate') + '<div class="crd-body">'
      + '<form id="hm-m-form"><div class="form-grid form-grid-3">'
      + '<div class="field"><label>' + esc(lt('task')) + '</label><input id="hm-mtask" required placeholder="' + esc(lt('task')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('appliance')) + '</label><input id="hm-mapp" placeholder="' + esc(lt('appliance')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('cat')) + '</label><select id="hm-mkind">' + sel([['maintenance','Maintenance / রক্ষণাবেক্ষণ'],['pest','Pest control / পোকা দমন'],['garden','Garden / বাগান'],['repair','Repair / মেরামত'],['cleaning','Cleaning / পরিষ্কার'],['other','Other / অন্যান্য']], 'maintenance') + '</select></div>'
      + '<div class="field"><label>' + esc(lt('lastDone')) + '</label><input id="hm-mlast" type="date"></div>'
      + '<div class="field"><label>' + esc(lt('nextDue')) + '</label><input id="hm-mnext" type="date"></div>'
      + '<div class="field"><label>' + esc(lt('freq')) + '</label><input id="hm-mfreq" type="number" min="1" placeholder="' + esc(lt('freq')) + '"></div></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="hm-maint"></div></div></div>'
      + '<div class="crd">' + head('zap', lt('meters'), lt('estNote'), 0, 'gold') + '<div class="crd-body">'
      + '<form id="hm-meter-form"><div class="form-grid form-grid-4">'
      + '<div class="field"><label>' + esc(lt('utility')) + '</label><select id="hm-mutil">' + sel([['electricity','Electricity / বিদ্যুৎ'],['water','Water / পানি'],['gas','Gas / গ্যাস']], 'electricity') + '</select></div>'
      + '<div class="field"><label>' + esc(lt('reading')) + '</label><input id="hm-mread" required type="number" min="0" step="0.01" placeholder="' + esc(lt('reading')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('date')) + '</label><input id="hm-mdate" type="date"></div>'
      + '<div class="field"><label>' + esc(lt('rate')) + '</label><input id="hm-mrate" type="number" min="0" step="0.01" placeholder="' + esc(lt('rate')) + '"></div></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="hm-meters"></div></div></div>'
      + '<div class="crd">' + head('home', lt('chores'), null, 0, 'stone') + '<div class="crd-body">'
      + '<form id="hm-chore-form"><div class="form-grid form-grid-3">'
      + '<div class="field"><label>' + esc(lt('chore')) + '</label><input id="hm-cchore" required placeholder="' + esc(lt('chore')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('assigned')) + '</label><input id="hm-cassign" placeholder="' + esc(lt('assigned')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('day')) + '</label><select id="hm-cday">' + sel([['all','Every day / প্রতিদিন'],['sat','Sat / শনি'],['sun','Sun / রবি'],['mon','Mon / সোম'],['tue','Tue / মঙ্গল'],['wed','Wed / বুধ'],['thu','Thu / বৃহ'],['fri','Fri / শুক্র']], 'all') + '</select></div></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="hm-chores"></div></div></div>'
      + '<div class="crd">' + head('users', lt('members'), null, 0, 'sky') + '<div class="crd-body">'
      + '<form id="hm-member-form"><div class="form-grid form-grid-3">'
      + '<div class="field"><label>' + esc(lt('name')) + '</label><input id="hm-mname" required placeholder="' + esc(lt('name')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('role')) + '</label><input id="hm-mrole" placeholder="' + esc(lt('role')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('age')) + '</label><select id="hm-mage">' + sel([['adult','Adult / প্রাপ্তবয়স্ক'],['child','Child / শিশু'],['elderly','Elderly / বয়স্ক']], 'adult') + '</select></div></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="hm-members"></div></div></div>'
      + '<div class="crd">' + head('clock', lt('sched'), null, 0, 'slate') + '<div class="crd-body">'
      + '<form id="hm-sched-form"><div class="form-grid form-grid-4">'
      + '<div class="field"><label>' + esc(lt('schedTitle')) + '</label><input id="hm-stitle" required placeholder="' + esc(lt('schedTitle')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('days')) + '</label><input id="hm-sdays" placeholder="' + esc(lt('days')) + ' (Sat, Sun)"></div>'
      + '<div class="field"><label>' + esc(lt('from')) + '</label><input id="hm-sfrom" type="time"></div>'
      + '<div class="field"><label>' + esc(lt('to')) + '</label><input id="hm-sto" type="time"></div></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="hm-sched"></div></div></div>'
      + '<div class="crd">' + head('alert', lt('issues'), null, 0, 'rose') + '<div class="crd-body">'
      + '<form id="hm-issue-form"><div class="form-grid form-grid-2">'
      + '<div class="field"><label>' + esc(lt('issueTitle')) + '</label><input id="hm-ititle" required placeholder="' + esc(lt('issueTitle')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('detail')) + '</label><input id="hm-idetail" placeholder="' + esc(lt('detail')) + '"></div></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="hm-issues"></div></div></div>'
      + '<div class="crd">' + head('home', lt('rent'), null, 0, 'amber') + '<div class="crd-body">'
      + '<form id="hm-rent-form"><div class="form-grid form-grid-3">'
      + '<div class="field"><label>' + esc(lt('landlord')) + '</label><input id="hm-rland" placeholder="' + esc(lt('landlord')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('amount')) + '</label><input id="hm-ramt" type="number" min="0" step="0.01" placeholder="' + esc(lt('amount')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('dueDay')) + '</label><input id="hm-rdue" type="number" min="1" max="31" value="1" placeholder="' + esc(lt('dueDay')) + '"></div></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="hm-rent"></div></div></div>'
      + '<div class="crd">' + head('checkCircle', lt('checklists'), null, 0, 'green') + '<div class="crd-body">'
      + '<form id="hm-check-form"><div class="form-grid form-grid-2">'
      + '<div class="field"><label>' + esc(lt('cat')) + '</label><select id="hm-ckind">' + sel([['moving','Moving / বাসা বদল'],['guest','Guest / অতিথি'],['declutter','Declutter / গোছানো'],['other','Other / অন্যান্য']], 'other') + '</select></div>'
      + '<div class="field"><label>' + esc(lt('checkTitle')) + '</label><input id="hm-ctitle" required placeholder="' + esc(lt('checkTitle')) + '"></div></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="hm-check"></div></div></div>'
      + '<div class="crd">' + head('chart', lt('report'), null, 0, 'teal') + '<div class="crd-body">'
      + '<div class="form-row"><input id="hm-rmonth" value="' + esc(new Date().toISOString().slice(0, 7)) + '" placeholder="YYYY-MM">'
      + '<button class="btn btn-primary" id="hm-rload">' + esc(lt('report')) + '</button></div><div id="hm-report"></div></div></div>';

    const q = (s) => view.querySelector(s);
    const delBtn = (id, cls) => '<button class="btn btn-sm btn-danger" data-' + cls + '="' + esc(id) + '">' + esc(lt('del')) + '</button>';
    const bindDel = (root, attr, path, reload) => {
      root.querySelectorAll('[data-' + attr + ']').forEach((b) => b.addEventListener('click', async () => {
        if (!confirm(lt('del') + '?')) return;
        await api(path + b.getAttribute('data-' + attr), { method: 'DELETE' }); reload();
      }));
    };

    const loadInv = async () => {
      try {
        const d = await api('/api/v2/home/inventory');
        setCount('#hm-inv', (d.items || []).length);
        q('#hm-inv').innerHTML = (d.items || []).length ? (d.items || []).map((x) =>
          '<div class="crd-row">' + K.tile('bag', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.item) + ' ×' + esc(String(x.quantity)) + ' · ' + esc(x.room || '—') + '</div>'
          + '<div class="crd-row-s">' + esc(x.category)
          + (x.warranty_until ? ' · ' + esc(lt('warranty')) + ': ' + esc(x.warranty_until) : '') + '</div>'
          + (x.warranty_days_left != null ? '<div class="crd-chips">' + K.chip(x.warranty_days_left < 0 ? lt('overdue') : (String(x.warranty_days_left) + ' ' + lt('daysLeft')), x.warranty_days_left < 0 ? 'danger' : (x.warranty_days_left < 30 ? 'warn' : 'ok')) + '</div>' : '')
          + '</div><div class="crd-row-side">' + delBtn(x.id, 'inv') + '</div></div>').join('') : emptyIco('📦', esc(lt('noData')), esc(lt('add')), '#hm-iitem');
        bindDel(q('#hm-inv'), 'inv', '/api/v2/home/inventory/', loadInv);
      } catch (e) { q('#hm-inv').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadMaint = async () => {
      try {
        const d = await api('/api/v2/home/maintenance');
        setCount('#hm-maint', (d.items || []).length);
        q('#hm-maint').innerHTML = (d.items || []).length ? (d.items || []).map((x) =>
          '<div class="crd-row">' + K.tile('settings', 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.task) + (x.appliance ? ' · ' + esc(x.appliance) : '') + '</div>'
          + '<div class="crd-row-s">' + esc(x.kind) + ' · ' + esc(lt('nextDue')) + ': ' + esc(x.next_due || '—') + '</div>'
          + (x.days_to_due != null ? '<div class="crd-chips">' + K.chip(x.overdue ? lt('overdue') : String(x.days_to_due) + ' ' + lt('daysLeft'), x.overdue ? 'danger' : (x.days_to_due < 14 ? 'warn' : 'ok')) + '</div>' : '') + '</div>'
          + '<div class="crd-row-side"><button class="btn btn-sm btn-outline" data-remind="' + esc(x.id) + '">' + esc(lt('remind')) + '</button>' + delBtn(x.id, 'maint') + '</div></div>').join('')
          : emptyIco('🔧', esc(lt('noData')), esc(lt('add')), '#hm-mtask');
        bindDel(q('#hm-maint'), 'maint', '/api/v2/home/maintenance/', loadMaint);
        q('#hm-maint').querySelectorAll('[data-remind]').forEach((b) => b.addEventListener('click', async () => {
          await api('/api/v2/home/maintenance/' + b.getAttribute('data-remind') + '/remind', { method: 'POST', body: JSON.stringify({}) });
          toast('OK');
        }));
      } catch (e) { q('#hm-maint').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadMeters = async () => {
      try {
        const d = await api('/api/v2/home/meters?limit=100');
        setCount('#hm-meters', (d.items || []).length);
        q('#hm-meters').innerHTML = (d.items || []).length ? (d.items || []).map((x) =>
          '<div class="crd-row">' + K.tile('zap', 'gold') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.utility) + ' — ' + esc(String(x.reading)) + '</div>'
          + '<div class="crd-row-s">' + esc(x.reading_date || x.created_at || '')
          + (x.usage != null ? ' · ' + esc(lt('usage')) + ': ' + esc(String(x.usage)) + (x.bill_estimate != null ? ' · ' + esc(lt('billEst')) + ': ' + esc(fmtMoney(x.bill_estimate)) : '') : '') + '</div></div>'
          + '<div class="crd-row-side">' + delBtn(x.id, 'meter') + '</div></div>').join('') : emptyIco('⚡', esc(lt('noData')), esc(lt('add')), '#hm-mread');
        bindDel(q('#hm-meters'), 'meter', '/api/v2/home/meters/', loadMeters);
      } catch (e) { q('#hm-meters').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadChores = async () => {
      try {
        const d = await api('/api/v2/home/chores');
        setCount('#hm-chores', (d.items || []).length);
        q('#hm-chores').innerHTML = (d.items || []).length ? (d.items || []).map((x) =>
          '<div class="crd-row"><label class="check-row crd-row-main"><input type="checkbox" data-ch="' + esc(x.id) + '"' + (x.done ? ' checked' : '') + '>'
          + '<span><span class="crd-row-t">' + esc(x.chore) + '</span><br><span class="crd-row-s">' + esc(x.assigned_to || '—') + ' · ' + esc(x.day_of_week) + '</span></span></label>'
          + '<div class="crd-row-side">' + delBtn(x.id, 'chore') + '</div></div>').join('') : emptyIco('🧹', esc(lt('noData')), esc(lt('add')), '#hm-cchore');
        bindDel(q('#hm-chores'), 'chore', '/api/v2/home/chores/', loadChores);
        q('#hm-chores').querySelectorAll('[data-ch]').forEach((cb) => cb.addEventListener('change', async () => {
          await api('/api/v2/home/chores/' + cb.getAttribute('data-ch'), { method: 'PUT', body: JSON.stringify({ done: cb.checked }) }); loadChores();
        }));
      } catch (e) { q('#hm-chores').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadMembers = async () => {
      try {
        const d = await api('/api/v2/home/members');
        setCount('#hm-members', (d.items || []).length);
        q('#hm-members').innerHTML = (d.items || []).length ? (d.items || []).map((x) =>
          '<div class="crd-row">' + K.tile('users', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.name) + ' — ' + esc(x.role || '—') + '</div>'
          + '<div class="crd-row-s">' + esc(x.age_group) + '</div></div>'
          + '<div class="crd-row-side">' + delBtn(x.id, 'member') + '</div></div>').join('')
          : emptyIco('👨‍👩‍👧', esc(lt('noData')), esc(lt('add')), '#hm-mname');
        bindDel(q('#hm-members'), 'member', '/api/v2/home/members/', loadMembers);
      } catch (e) { q('#hm-members').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadSched = async () => {
      try {
        const d = await api('/api/v2/home/schedules');
        setCount('#hm-sched', (d.items || []).length);
        q('#hm-sched').innerHTML = (d.items || []).length ? (d.items || []).map((x) =>
          '<div class="crd-row">' + K.tile('clock', 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.title) + '</div>'
          + '<div class="crd-row-s">' + esc(x.kind) + ' · ' + esc(x.days || '') + ' ' + esc(x.time_from || '') + (x.time_to ? '–' + esc(x.time_to) : '') + ' ' + esc(x.note || '') + '</div></div>'
          + '<div class="crd-row-side">' + delBtn(x.id, 'sched') + '</div></div>').join('')
          : emptyIco('⏰', esc(lt('noData')), esc(lt('add')), '#hm-stitle');
        bindDel(q('#hm-sched'), 'sched', '/api/v2/home/schedules/', loadSched);
      } catch (e) { q('#hm-sched').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadIssues = async () => {
      try {
        const d = await api('/api/v2/home/issues');
        setCount('#hm-issues', (d.items || []).length);
        q('#hm-issues').innerHTML = (d.items || []).length ? (d.items || []).map((x) =>
          '<div class="crd-row">' + K.tile('alert', 'rose') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.title) + '</div>'
          + '<div class="crd-row-s">' + esc(x.detail || '') + '</div>'
          + '<div class="crd-chips">' + K.chip(x.status, x.status === 'resolved' ? 'ok' : 'warn') + '</div></div>'
          + '<div class="crd-row-side"><button class="btn btn-sm btn-outline" data-res="' + esc(x.id) + '">' + esc(lt('resolved')) + '</button>' + delBtn(x.id, 'issue') + '</div></div>').join('')
          : emptyIco('⚠️', esc(lt('noData')), esc(lt('add')), '#hm-ititle');
        bindDel(q('#hm-issues'), 'issue', '/api/v2/home/issues/', loadIssues);
        q('#hm-issues').querySelectorAll('[data-res]').forEach((b) => b.addEventListener('click', async () => {
          await api('/api/v2/home/issues/' + b.getAttribute('data-res'), { method: 'PUT', body: JSON.stringify({ status: 'resolved' }) }); loadIssues();
        }));
      } catch (e) { q('#hm-issues').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadRent = async () => {
      try {
        const d = await api('/api/v2/home/rent');
        setCount('#hm-rent', (d.items || []).length);
        q('#hm-rent').innerHTML = (d.items || []).length ? (d.items || []).map((x) =>
          '<div class="crd-row">' + K.tile('home', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.landlord || '—') + ' — ' + esc(fmtMoney(x.amount)) + '</div>'
          + '<div class="crd-row-s">' + esc(lt('dueDay')) + ': ' + esc(String(x.due_day)) + '</div></div>'
          + '<div class="crd-row-side">' + delBtn(x.id, 'rent') + '</div></div>').join('')
          : emptyIco('🏠', esc(lt('noData')), esc(lt('add')), '#hm-rland');
        bindDel(q('#hm-rent'), 'rent', '/api/v2/home/rent/', loadRent);
      } catch (e) { q('#hm-rent').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadCheck = async () => {
      try {
        const d = await api('/api/v2/home/checklists');
        setCount('#hm-check', (d.items || []).length);
        q('#hm-check').innerHTML = (d.items || []).length ? (d.items || []).map((x) =>
          '<div class="crd-row"><label class="check-row crd-row-main"><input type="checkbox" data-ck="' + esc(x.id) + '"' + (x.done ? ' checked' : '') + '>'
          + '<span><span class="crd-row-t">' + esc(x.title) + '</span><br><span class="crd-row-s">' + esc(x.kind) + '</span></span></label>'
          + '<div class="crd-row-side">' + delBtn(x.id, 'check') + '</div></div>').join('')
          : emptyIco('✅', esc(lt('noData')), esc(lt('add')), '#hm-ctitle');
        bindDel(q('#hm-check'), 'check', '/api/v2/home/checklists/', loadCheck);
        q('#hm-check').querySelectorAll('[data-ck]').forEach((cb) => cb.addEventListener('change', async () => {
          await api('/api/v2/home/checklists/' + cb.getAttribute('data-ck'), { method: 'PUT', body: JSON.stringify({ done: cb.checked }) }); loadCheck();
        }));
      } catch (e) { q('#hm-check').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadReport = async () => {
      try {
        const m = q('#hm-rmonth').value.trim() || new Date().toISOString().slice(0, 7);
        const d = await api('/api/v2/home/monthly-report?month=' + encodeURIComponent(m));
        setCount('#hm-report', (d.by_category || []).length);
        q('#hm-report').innerHTML = '<div class="crd-stats" style="margin:10px 0 4px">'
          + K.stat(d.total || 0, lt('total'), 'en', '৳') + K.stat(d.prev_month_total || 0, lt('prevMonth'), 'en', '৳') + K.stat(d.change || 0, lt('change'), 'en', '৳') + '</div>'
          + ((d.by_category || []).length ? (d.by_category || []).map((c) =>
            '<div class="crd-row">' + K.tile('chart', 'teal') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(c.category) + '</div><div class="crd-row-s">(' + esc(String(c.n)) + ')</div></div><div class="crd-row-side"><b>' + esc(fmtMoney(c.total)) + '</b></div></div>').join('')
            : emptyIco('📊', esc(lt('noData'))));
      } catch (e) { q('#hm-report').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };

    const submit = (id, fn) => q(id).addEventListener('submit', async (e) => { e.preventDefault(); try { await fn(); e.target.reset(); toast('OK'); } catch (err) { toast(err.message); } });
    submit('#hm-inv-form', async () => { await api('/api/v2/home/inventory', { method: 'POST', body: JSON.stringify({ item: q('#hm-iitem').value.trim(), room: q('#hm-iroom').value.trim(), quantity: Number(q('#hm-iqty').value) || 1, category: q('#hm-icat').value, purchase_date: q('#hm-ibought').value || undefined, warranty_until: q('#hm-iwarr').value || undefined }) }); loadInv(); });
    submit('#hm-m-form', async () => { await api('/api/v2/home/maintenance', { method: 'POST', body: JSON.stringify({ task: q('#hm-mtask').value.trim(), appliance: q('#hm-mapp').value.trim(), kind: q('#hm-mkind').value, last_done: q('#hm-mlast').value || undefined, next_due: q('#hm-mnext').value || undefined, frequency_days: q('#hm-mfreq').value ? Number(q('#hm-mfreq').value) : undefined }) }); loadMaint(); });
    submit('#hm-meter-form', async () => { await api('/api/v2/home/meters', { method: 'POST', body: JSON.stringify({ utility: q('#hm-mutil').value, reading: Number(q('#hm-mread').value), reading_date: q('#hm-mdate').value || undefined, rate_per_unit: q('#hm-mrate').value ? Number(q('#hm-mrate').value) : undefined }) }); loadMeters(); });
    submit('#hm-chore-form', async () => { await api('/api/v2/home/chores', { method: 'POST', body: JSON.stringify({ chore: q('#hm-cchore').value.trim(), assigned_to: q('#hm-cassign').value.trim(), day_of_week: q('#hm-cday').value }) }); loadChores(); });
    submit('#hm-member-form', async () => { await api('/api/v2/home/members', { method: 'POST', body: JSON.stringify({ name: q('#hm-mname').value.trim(), role: q('#hm-mrole').value.trim(), age_group: q('#hm-mage').value }) }); loadMembers(); });
    submit('#hm-sched-form', async () => { await api('/api/v2/home/schedules', { method: 'POST', body: JSON.stringify({ title: q('#hm-stitle').value.trim(), days: q('#hm-sdays').value.trim(), time_from: q('#hm-sfrom').value || undefined, time_to: q('#hm-sto').value || undefined }) }); loadSched(); });
    submit('#hm-issue-form', async () => { await api('/api/v2/home/issues', { method: 'POST', body: JSON.stringify({ title: q('#hm-ititle').value.trim(), detail: q('#hm-idetail').value.trim() }) }); loadIssues(); });
    submit('#hm-rent-form', async () => { await api('/api/v2/home/rent', { method: 'POST', body: JSON.stringify({ landlord: q('#hm-rland').value.trim(), amount: q('#hm-ramt').value ? Number(q('#hm-ramt').value) : 0, due_day: Number(q('#hm-rdue').value) || 1 }) }); loadRent(); });
    submit('#hm-check-form', async () => { await api('/api/v2/home/checklists', { method: 'POST', body: JSON.stringify({ kind: q('#hm-ckind').value, title: q('#hm-ctitle').value.trim() }) }); loadCheck(); });
    q('#hm-rload').addEventListener('click', loadReport);
    await Promise.all([loadInv(), loadMaint(), loadMeters(), loadChores(), loadMembers(), loadSched(), loadIssues(), loadRent(), loadCheck(), loadReport()]);
  }
};

/* ---- v3 additions (see module docstring for live-service limits) ---- */
(function () {
  const orig = window.V2PAGES["home"].render;
  window.V2PAGES["home"].render = async function () {
    await orig.apply(this, arguments);
    const view = document.querySelector('#view');
    const L2 = { bn: { save: "সংরক্ষণ করুন", del: "মুছুন", noData: "এখনো কিছু নেই।", parentId: "প্যারেন্ট আইডি", add: "যোগ করুন" },
                 en: { save: "Save", del: "Delete", noData: "Nothing yet.", parentId: "Parent ID", add: "Add" } };
    const K = window.__CARDKIT__ || null;
    const head = (icon, title, sub, count, tint) => K ? K.cardHead(icon, title, sub, count, tint) : '<h3>' + esc(title) + '</h3>';
    const setCount = (cardEl, n) => { if (!cardEl) return; const b = cardEl.querySelector('.crd-head-side .badge'); if (b) b.textContent = String(n); };
    const EMOJI_ICON2 = { '📦': ['bag', 'amber'], '📅': ['calendar', 'slate'], '🧾': ['doc', 'slate'] };
    const emptyIco2 = (ico, msg, cta, focus) => {
      const ic = EMOJI_ICON2[ico] || ['info', 'slate'];
      return K ? K.empty(ic[0], lt('noData'), cta ? '<button type="button" class="btn btn-sm btn-outline" data-empty-focus="' + focus + '">' + cta + '</button>' : '', ic[1])
        : '<div class="empty has-ico"><span class="empty-ico">' + ico + '</span><p>' + msg + '</p>' + (cta ? '<button type="button" class="btn btn-sm btn-outline" data-empty-focus="' + focus + '">' + cta + '</button>' : '') + '</div>';
    };
    const ICON = { '/api/v2/home/bill-drafts': ['money', 'gold'], '/api/v2/home/lights': ['zap', 'amber'], '/api/v2/home/cameras': ['camera', 'slate'], '/api/v2/home/camera-events': ['camera', 'slate'], '/api/v2/home/guest-access': ['lock', 'teal'], '/api/v2/home/access-logs': ['list', 'slate'], '/api/v2/home/pump-logs': ['activity', 'teal'], '/api/v2/home/pump-schedules': ['clock', 'teal'], '/api/v2/home/wifi-logs': ['globe', 'sky'], '/api/v2/home/wifi-steps': ['check', 'green'], '/api/v2/home/wifi-complaints': ['doc', 'rose'], '/api/v2/home/layouts': ['home', 'amber'], '/api/v2/home/layout-items': ['home', 'amber'] };
    const secIcon = (sec) => (ICON[sec.base] || ['doc', 'slate']);
    const lt = (k) => (L2[LANG] || L2.en)[k] || k;
    const slug = (s) => s.replace(/[^a-z0-9]+/gi, '-');
    function addCrud(sec) {
      const id = slug(sec.base);
      const card = document.createElement('div'); card.className = 'crd';
      const ic = secIcon(sec);
      card.innerHTML = head(ic[0], sec.t[LANG] || sec.t.en, sec.note ? (sec.note[LANG] || sec.note.en) : null, 0, ic[1])
        + '<div class="crd-body">'
        + '<form id="f-' + id + '"><div class="form-grid form-grid-3"></div><button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form>'
        + '<div id="l-' + id + '"></div></div>';
      view.appendChild(card);
      const row = card.querySelector('.form-grid');
      if (sec.parent) row.insertAdjacentHTML('beforeend', '<div class="field"><label>' + esc(lt('parentId')) + '</label><input name="__parent" type="number" min="1" placeholder="' + esc(lt('parentId')) + '"></div>');
      sec.fields.forEach((f) => {
        const lab = (f.l && (f.l[LANG] || f.l.en)) || f.k;
        if (f.type === 'select') row.insertAdjacentHTML('beforeend', '<div class="field"><label>' + esc(lab) + '</label><select name="' + esc(f.k) + '">' + f.opts.map((o) => '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>').join('') + '</select></div>');
        else if (f.type === 'textarea') row.insertAdjacentHTML('beforeend', '<div class="field"><label>' + esc(lab) + '</label><textarea name="' + esc(f.k) + '" placeholder="' + esc(lab) + '"></textarea></div>');
        else row.insertAdjacentHTML('beforeend', '<div class="field"><label>' + esc(lab) + '</label><input name="' + esc(f.k) + '" type="' + (f.type || 'text') + '" placeholder="' + esc(lab) + '"' + (f.req ? ' required' : '') + '></div>');
      });
      const load = async () => {
        try {
          let url = sec.base;
          const pid = card.querySelector('[name="__parent"]');
          if (sec.parent && pid && pid.value) url = sec.parentBase.replace('{id}', pid.value);
          else if (sec.parent) { card.querySelector('#l-' + id).innerHTML = '<p class="empty empty-inline">' + esc(lt('parentId')) + '</p>'; return; }
          const d = await api(url);
          const items = d.items || [];
          setCount(card, items.length);
          card.querySelector('#l-' + id).innerHTML = items.length ? items.map((it) =>
            '<div class="crd-row">' + K.tile(secIcon(sec)[0], secIcon(sec)[1]) + '<div class="crd-row-main">' + sec.fmt(it) + '</div>'
            + (sec.noDelete ? '' : '<div class="crd-row-side"><button class="btn btn-sm btn-danger" data-del="' + esc(it.id) + '">' + esc(lt('del')) + '</button></div>') + '</div>').join('')
            : emptyIco2('📦', esc(lt('noData')), esc(lt('add')), '#f-' + id + ' input, #f-' + id + ' select, #f-' + id + ' textarea');
          card.querySelectorAll('[data-del]').forEach((b) => b.addEventListener('click', async () => {
            if (!confirm(lt('del') + '?')) return;
            await api(sec.singleBase.replace('{id}', b.getAttribute('data-del')), { method: 'DELETE' });
            toast('OK'); load();
          }));
        } catch (e) { card.querySelector('#l-' + id).innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
      };
      card.querySelector('form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const body = {};
        new FormData(e.target).forEach((v, k) => { if (k !== '__parent' && v !== '') body[k] = isNaN(Number(v)) || v === '' ? v : Number(v); });
        try {
          let url = sec.base;
          const pid = card.querySelector('[name="__parent"]');
          if (sec.parent && pid && pid.value) url = sec.parentBase.replace('{id}', pid.value);
          await api(url, { method: 'POST', body: JSON.stringify(body) });
          e.target.reset(); toast('OK'); load();
        } catch (err) { toast(err.message); }
      });
      if (sec.parent) card.querySelector('[name="__parent"]').addEventListener('change', load);
      load();
    }
    const S = (t, base, fields, fmt, extra) => Object.assign({ t, base, fields, fmt }, extra || {});
    const F = (k, bn, en, type, req, opts) => ({ k, l: { bn, en }, type: type || 'text', req: !!req, opts });
    addCrud(S({ bn: 'বিলের খসড়া (অনুমোদন ছাড়া কিছু দেওয়া হয় না)', en: 'Bill drafts (nothing is paid without approval)' }, '/api/v2/home/bill-drafts',
      [F('provider', 'প্রদানকারী (desco/dpdc)', 'Provider (desco/dpdc)', 'text', 1), F('account_no', 'অ্যাকাউন্ট নম্বর', 'Account no.', 'text', 1), F('bill_month', 'বিলের মাস (YYYY-MM)', 'Bill month (YYYY-MM)', 'text', 1), F('amount', 'টাকা', 'Amount', 'number', 1), F('due_date', 'শেষ তারিখ', 'Due date', 'date', 0)],
      (it) => '<strong>' + esc(it.provider || '') + ' — ' + esc(it.account_no || '') + '</strong> <small class="muted">(' + esc(it.bill_month || '') + ' · ' + esc(fmtMoney(it.amount || 0)) + ' · ' + esc(it.status || 'draft') + ' · ' + esc(it.due_date || '') + ')</small>', { note: { bn: 'খসড়া মাত্র — অনুমোদন না দিলে টাকা কাটে না।', en: 'Draft only — no money moves until you approve.' }, singleBase: '/api/v2/home/bill-drafts/{id}', noDelete: true }));
    addCrud(S({ bn: 'স্মার্ট লাইটের সময়সূচি (খসড়া — লাইট চালানো হয় না)', en: 'Smart light schedules (draft — no light is switched)' }, '/api/v2/home/lights',
      [F('room', 'ঘর', 'Room', 'text', 1), F('device_name', 'লাইটের নাম', 'Light name', 'text', 0), F('action', 'কাজ', 'Action', 'select', 0, [['on', 'On'], ['off', 'Off'], ['dim', 'Dim']]), F('trigger_time', 'সময়', 'Time', 'text', 0), F('trigger', 'কখন', 'Trigger', 'select', 0, [['evening', 'Evening'], ['bedtime', 'Bedtime'], ['away', 'Away'], ['reading', 'Reading'], ['other', 'Other']]), F('brightness', 'উজ্জ্বলতা %', 'Brightness %', 'number', 0)],
      (it) => '<strong>' + esc(it.room || '') + ' — ' + esc(it.device_name || '') + '</strong> <small class="muted">(' + esc(it.action || '') + ' · ' + esc(it.trigger || '') + ' · ' + esc(it.trigger_time || '') + ')</small>', { note: { bn: 'কোনো স্মার্ট লাইট সংযুক্ত নেই — এটি শুধু সময়সূচির খসড়া।', en: 'No smart light is connected — schedule draft only.' }, singleBase: '/api/v2/home/lights/{id}' }));
    addCrud(S({ bn: 'নিরাপত্তা ক্যামেরা (শুধু তালিকা)', en: 'Security cameras (list only)' }, '/api/v2/home/cameras',
      [F('camera_name', 'ক্যামেরার নাম', 'Camera name', 'text', 1), F('location', 'জায়গা', 'Location', 'text', 0)],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.camera_name || '') + '</strong> <small class="muted">' + esc(it.location || '') + '</small>', { singleBase: '/api/v2/home/cameras/{id}' }));
    addCrud(S({ bn: 'ক্যামেরার ঘটনার লগ (আপনার লেখা)', en: 'Camera event log (logged by you)' }, '/api/v2/home/camera-events',
      [F('event_type', 'ঘটনা', 'Event', 'select', 0, [['visitor', 'Visitor'], ['delivery', 'Delivery'], ['unknown_person', 'Unknown person'], ['motion', 'Motion'], ['other', 'Other']]), F('event_time', 'সময় — YYYY-MM-DD HH:MM', 'Time', 'text', 1), F('note', 'নোট', 'Note', 'text', 0)],
      (it) => '<strong>' + esc(it.event_type || '') + '</strong> <small class="muted">' + esc(it.event_time || '') + ' · ' + esc(it.note || '') + '</small>', { note: { bn: 'অ্যাপ ক্যামেরার ফুটেজ পড়ে না — ঘটনা আপনিই লেখেন।', en: 'The app never reads camera footage — you log events.' }, parent: true, parentBase: '/api/v2/home/cameras/{id}/events', singleBase: '/api/v2/home/camera-events/{id}' }));
    addCrud(S({ bn: 'ডোর লক ও অতিথির প্রবেশ (কোড পাঠানো হয় না)', en: 'Door lock & guest access (no code is sent)' }, '/api/v2/home/guest-access',
      [F('guest_name', 'অতিথির নাম', 'Guest name', 'text', 1), F('purpose', 'উদ্দেশ্য', 'Purpose', 'select', 0, [['guest', 'Guest'], ['delivery', 'Delivery'], ['worker', 'Worker'], ['other', 'Other']]), F('valid_from', 'কখন থেকে', 'Valid from', 'text', 0), F('valid_to', 'কখন পর্যন্ত', 'Valid to', 'text', 0), F('status', 'অবস্থা', 'Status', 'select', 0, [['active', 'Active'], ['revoked', 'Revoked'], ['expired', 'Expired']])],
      (it) => '<strong>' + esc(it.guest_name || '') + '</strong> <small class="muted">(' + esc(it.purpose || '') + ' · ' + esc(it.status || '') + ' · ' + esc(it.valid_from || '') + ' → ' + esc(it.valid_to || '') + ')' + (it.expired ? ' · <b>EXPIRED</b>' : '') + '</small>', { singleBase: '/api/v2/home/guest-access/{id}' }));
    addCrud(S({ bn: 'প্রবেশের লগ', en: 'Access log' }, '/api/v2/home/access-logs',
      [F('event', 'ঘটনা', 'Event', 'select', 0, [['entered', 'Entered'], ['left', 'Left'], ['denied', 'Denied']]), F('event_time', 'সময়', 'Time', 'text', 1), F('note', 'নোট', 'Note', 'text', 0)],
      (it) => '<strong>' + esc(it.event || '') + '</strong> <small class="muted">' + esc(it.event_time || '') + '</small>', { parent: true, parentBase: '/api/v2/home/guest-access/{id}/logs', singleBase: '/api/v2/home/access-logs/{id}' }));
    addCrud(S({ bn: 'পানির ট্যাংক ও পাম্পের লগ', en: 'Water tank & pump log' }, '/api/v2/home/pump-logs',
      [F('tank_level', 'ট্যাংকের পানি %', 'Tank level %', 'number', 0), F('event', 'ঘটনা', 'Event', 'select', 0, [['pump_on', 'Pump on'], ['pump_off', 'Pump off'], ['tank_empty', 'Tank empty'], ['tank_full', 'Tank full'], ['fault', 'Fault']]), F('event_time', 'সময়', 'Time', 'text', 1), F('duration_min', 'কত মিনিট চলল', 'Duration (min)', 'number', 0)],
      (it) => '<strong>' + esc(it.event || '') + '</strong> <small class="muted">' + esc(it.event_time || '') + ' · ' + esc(String(it.tank_level || '')) + '% · ' + esc(String(it.duration_min || '')) + ' min</small>', { note: { bn: 'পাম্প কখনো নিজে থেকে চালানো হয় না।', en: 'The pump is never switched on by the app.' }, singleBase: '/api/v2/home/pump-logs/{id}' }));
    addCrud(S({ bn: 'পাম্পের সময়সূচি (খসড়া)', en: 'Pump schedules (draft)' }, '/api/v2/home/pump-schedules',
      [F('title', 'শিরোনাম', 'Title', 'text', 1), F('time_from', 'কখন থেকে', 'From', 'text', 0), F('time_to', 'কখন পর্যন্ত', 'To', 'text', 0), F('days', 'দিন', 'Days', 'text', 0)],
      (it) => '<strong>' + esc(it.title || '') + '</strong> <small class="muted">' + esc(it.time_from || '') + ' → ' + esc(it.time_to || '') + ' · ' + esc(it.days || '') + '</small>', { singleBase: '/api/v2/home/pump-schedules/{id}' }));
    addCrud(S({ bn: 'ইন্টারনেট ও ওয়াইফাই লগ', en: 'Internet & WiFi log' }, '/api/v2/home/wifi-logs',
      [F('isp', 'আইএসপি', 'ISP', 'text', 0), F('download_mbps', 'ডাউনলোড (Mbps)', 'Download (Mbps)', 'number', 0), F('upload_mbps', 'আপলোড (Mbps)', 'Upload (Mbps)', 'number', 0), F('issue', 'সমস্যা', 'Issue', 'select', 0, [['slow', 'Slow'], ['disconnects', 'Disconnects'], ['no_internet', 'No internet'], ['other', 'Other']]), F('log_date', 'তারিখ', 'Date', 'date', 0)],
      (it) => '<strong>' + esc(it.isp || '') + '</strong> — ' + esc(String(it.download_mbps || '')) + ' Mbps <small class="muted">(' + esc(it.issue || '') + ' · ' + esc(it.log_date || '') + ')</small>', { singleBase: '/api/v2/home/wifi-logs/{id}' }));
    addCrud(S({ bn: 'ওয়াইফাই সমস্যার ধাপ', en: 'WiFi troubleshooting steps' }, '/api/v2/home/wifi-steps',
      [F('step', 'ধাপ — রাউটার রিস্টার্ট করুন', 'Step', 'text', 1), F('done', 'হয়েছে?', 'Done', 'select', 0, [['1', 'Yes'], ['0', 'No']])],
      (it) => (it.done ? '✅ ' : '⬜ ') + esc(it.step || ''), { parent: true, parentBase: '/api/v2/home/wifi-logs/{id}/steps', singleBase: '/api/v2/home/wifi-steps/{id}' }));
    addCrud(S({ bn: 'আইএসপিকে অভিযোগের খসড়া (পাঠানো হয় না)', en: 'ISP complaint drafts (never sent)' }, '/api/v2/home/wifi-complaints',
      [F('isp', 'আইএসপি', 'ISP', 'text', 1), F('issue', 'সমস্যা', 'Issue', 'text', 1), F('status', 'অবস্থা', 'Status', 'select', 0, [['draft', 'Draft'], ['sent_manually', 'Sent manually']])],
      (it) => '<strong>' + esc(it.isp || '') + '</strong> <small class="muted">(' + esc(it.status || 'draft') + ')</small><br>' + esc(it.draft_text || ''), { singleBase: '/api/v2/home/wifi-complaints/{id}' }));
    addCrud(S({ bn: 'ঘরের সাজানো ও ইন্টেরিয়র পরিকল্পনা', en: 'Interior layout planning' }, '/api/v2/home/layouts',
      [F('room', 'ঘর', 'Room', 'text', 1), F('length_cm', 'দৈর্ঘ্য (সেমি)', 'Length (cm)', 'number', 0), F('width_cm', 'প্রস্থ (সেমি)', 'Width (cm)', 'number', 0), F('style', 'ধরন', 'Style', 'text', 0)],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.room || '') + '</strong> <small class="muted">(' + esc(String(it.length_cm || '')) + ' × ' + esc(String(it.width_cm || '')) + ' cm)</small>', { singleBase: '/api/v2/home/layouts/{id}' }));
    addCrud(S({ bn: 'লেআউটের আসবাব', en: 'Layout furniture' }, '/api/v2/home/layout-items',
      [F('item', 'আসবাব', 'Item', 'text', 1), F('length_cm', 'দৈর্ঘ্য (সেমি)', 'Length (cm)', 'number', 0), F('width_cm', 'প্রস্থ (সেমি)', 'Width (cm)', 'number', 0), F('pos_x_cm', 'X (সেমি)', 'X (cm)', 'number', 0), F('pos_y_cm', 'Y (সেমি)', 'Y (cm)', 'number', 0)],
      (it) => '<strong>' + esc(it.item || '') + '</strong> <small class="muted">(' + esc(String(it.length_cm || '')) + ' × ' + esc(String(it.width_cm || '')) + ' cm @ ' + esc(String(it.pos_x_cm || '')) + ',' + esc(String(it.pos_y_cm || '')) + ' · ' + (it.fits_in_room === false ? (LANG==='bn' ? 'ঘরে আঁটবে না!' : 'does NOT fit!') : (LANG==='bn' ? 'আঁটবে' : 'fits')) + ')</small>', { parent: true, parentBase: '/api/v2/home/layouts/{id}/items', singleBase: '/api/v2/home/layout-items/{id}' }));


    const extra = document.createElement('div'); extra.className = 'crd';
    extra.innerHTML = head('camera', LANG === 'bn' ? 'ক্যামেরার দিনের সারাংশ (আপনার লগ থেকে)' : 'Camera daily summary (from your log)', null, null, 'slate') + '<div class="crd-body">'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'ক্যামেরার দিনের সারাংশ (আপনার লগ থেকে)' : 'Camera daily summary (from your log)') + '</h2></div>'
      + '<div class="form-row"><input id="hm-date" type="date"><button class="btn btn-primary" id="hm-go">OK</button></div><div id="hm-res"></div>'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'নির্ধারিত রিমাইন্ডার' : 'Scheduled reminders') + '</h2></div><div id="hm-jobs"></div></div>';
    view.appendChild(extra);
    extra.querySelector('#hm-go').addEventListener('click', async () => {
      try {
        const d = await api('/api/v2/home/camera-summary?date=' + encodeURIComponent(extra.querySelector('#hm-date').value));
        extra.querySelector('#hm-res').innerHTML = '<p>' + esc(JSON.stringify(d.by_type || [])) + '</p><p class="muted">' + esc(d.note_en || '') + '</p>';
      } catch (e) { extra.querySelector('#hm-res').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    try {
      const j = await api('/api/v2/home/scheduled-jobs');
      extra.querySelector('#hm-jobs').innerHTML = (j.items || []).length ? (j.items || []).map((x) => '<div class="crd-row">' + K.tile('clock', 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.kind) + '</div><div class="crd-row-s">' + esc(x.run_at) + ' · ' + esc(x.repeat || '') + ' · ' + esc(x.status || '') + '</div></div></div>').join('') : emptyIco2('📅', esc(lt('noData')));
    } catch (e) { extra.querySelector('#hm-jobs').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }

    // --- newly wired tools: bill-draft actions, lights draft-plan, pump summary & draft ---
    const extra2 = document.createElement('div'); extra2.className = 'crd';
    extra2.innerHTML = head('money', LANG === 'bn' ? 'বিলের খসড়ার কাজ' : 'Bill draft actions', LANG === 'bn' ? 'অনুমোদন → পরিশোধ চিহ্ন → রিমাইন্ডার। মিটার থেকে খসড়া বানাতে মিটারের ID দিন।' : 'Approve → mark paid → reminder. To draft from a meter, enter the meter ID.', null, 'gold') + '<div class="crd-body">'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'বিলের খসড়ার কাজ' : 'Bill draft actions') + '</h2></div>'
      + '<div class="form-row"><input id="hm2-meter" type="number" placeholder="' + esc(LANG === 'bn' ? 'মিটারের ID' : 'Meter ID') + '"><button class="btn btn-outline" id="hm2-from-meter">' + esc(LANG === 'bn' ? 'মিটার থেকে খসড়া' : 'Draft from meter') + '</button> <button class="btn btn-outline" id="hm2-bills">' + esc(LANG === 'bn' ? 'খসড়া দেখুন' : 'Show drafts') + '</button></div><div id="hm2-bills-out"></div>'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'লাইটের পরিকল্পনা (খসড়া)' : 'Lights plan (draft)') + '</h2></div>'
      + '<div class="form-row"><input id="hm2-eve" type="time" value="18:00"><input id="hm2-bed" type="time" value="22:30"><input id="hm2-wake" type="time" value="06:00"><input id="hm2-rooms" placeholder="Living room"><button class="btn btn-outline" id="hm2-lp">' + esc(LANG === 'bn' ? 'পরিকল্পনা দেখুন' : 'Show plan') + '</button> <button class="btn btn-primary" id="hm2-la">' + esc(LANG === 'bn' ? 'প্রয়োগ করুন' : 'Apply') + '</button></div><div id="hm2-lp-out"></div>'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'পাম্পের সারাংশ ও খসড়া' : 'Pump summary & draft') + '</h2></div>'
      + '<div class="form-row"><input id="hm2-days" type="number" value="7" placeholder="7"><button class="btn btn-outline" id="hm2-ps">' + esc(LANG === 'bn' ? 'সারাংশ' : 'Summary') + '</button> <button class="btn btn-outline" id="hm2-pd">' + esc(LANG === 'bn' ? 'খসড়া বানান' : 'Draft schedule') + '</button> <button class="btn btn-primary" id="hm2-pa">' + esc(LANG === 'bn' ? 'খসড়া প্রয়োগ করুন' : 'Apply draft') + '</button></div><div id="hm2-p-out"></div></div>';
    view.appendChild(extra2);
    const q2 = (id) => extra2.querySelector(id);
    const loadBillDrafts = async () => {
      try {
        const d = await api('/api/v2/home/bill-drafts');
        const items = d.items || [];
        q2('#hm2-bills-out').innerHTML = items.length ? items.map((x) => '<div class="crd-row">' + K.tile('money', 'gold') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.provider || '') + ' — ' + esc(x.account_no || '') + '</div><div class="crd-row-s">' + esc(x.bill_month || '') + ' · ' + esc(fmtMoney(x.amount || 0)) + ' · ' + esc(x.status || 'draft') + '</div></div><div class="crd-row-side">'
          + (x.status === 'draft' ? '<button class="btn btn-sm btn-primary" data-bill-appr="' + x.id + '">' + esc(LANG === 'bn' ? 'অনুমোদন' : 'Approve') + '</button> ' : '')
          + (x.status === 'approved' ? '<button class="btn btn-sm" data-bill-paid="' + x.id + '">' + esc(LANG === 'bn' ? 'পরিশোধ চিহ্ন' : 'Mark paid') + '</button> ' : '')
          + '<button class="btn btn-sm" data-bill-rem="' + x.id + '">' + esc(LANG === 'bn' ? 'রিমাইন্ডার' : 'Reminder') + '</button></div></div>').join('') : emptyIco2('🧾', esc(lt('noData')));
        q2('#hm2-bills-out').querySelectorAll('[data-bill-appr]').forEach((b) => b.addEventListener('click', async () => { try { await api('/api/v2/home/bill-drafts/' + b.getAttribute('data-bill-appr') + '/approve', { method: 'POST', body: '{}' }); toast('OK'); loadBillDrafts(); } catch (e) { toast(e.message); } }));
        q2('#hm2-bills-out').querySelectorAll('[data-bill-paid]').forEach((b) => b.addEventListener('click', async () => { try { await api('/api/v2/home/bill-drafts/' + b.getAttribute('data-bill-paid') + '/mark-paid', { method: 'POST', body: '{}' }); toast('OK'); loadBillDrafts(); } catch (e) { toast(e.message); } }));
        q2('#hm2-bills-out').querySelectorAll('[data-bill-rem]').forEach((b) => b.addEventListener('click', async () => {
          const runAt = prompt(LANG === 'bn' ? 'কখন রিমাইন্ডার দেবো? (YYYY-MM-DD HH:MM:SS)' : 'Remind at? (YYYY-MM-DD HH:MM:SS)', '2026-12-10 09:00:00');
          if (!runAt) return;
          try { const d = await api('/api/v2/home/bill-drafts/' + b.getAttribute('data-bill-rem') + '/schedule-reminder', { method: 'POST', body: JSON.stringify({ run_at: runAt, repeat: 'once' }) }); toast('OK — job #' + (d.job_id || '')); } catch (e) { toast(e.message); }
        }));
      } catch (e) { q2('#hm2-bills-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    q2('#hm2-bills').addEventListener('click', loadBillDrafts);
    q2('#hm2-from-meter').addEventListener('click', async () => {
      const mid = q2('#hm2-meter').value.trim();
      if (!mid) { toast(LANG === 'bn' ? 'মিটারের ID দিন' : 'Enter meter ID'); return; }
      try { const d = await api('/api/v2/home/bill-drafts/from-meter/' + mid, { method: 'POST', body: '{}' }); toast('OK — draft #' + (d.draft ? d.draft.id : d.id || '')); loadBillDrafts(); } catch (e) { toast(e.message); }
    });
    const lightsBody = () => ({ evening_time: q2('#hm2-eve').value, bedtime: q2('#hm2-bed').value, wake_time: q2('#hm2-wake').value, rooms: q2('#hm2-rooms').value.split(',').map((s) => s.trim()).filter(Boolean) });
    q2('#hm2-lp').addEventListener('click', async () => {
      try { const d = await api('/api/v2/home/lights/draft-plan', { method: 'POST', body: JSON.stringify(lightsBody()) }); q2('#hm2-lp-out').innerHTML = '<pre style="white-space:pre-wrap">' + esc(JSON.stringify(d.plan || d, null, 2)) + '</pre><p class="muted">' + esc(d.note_en || '') + '</p>'; } catch (e) { q2('#hm2-lp-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    q2('#hm2-la').addEventListener('click', async () => {
      try { const d = await api('/api/v2/home/lights/draft-plan/apply', { method: 'POST', body: JSON.stringify(lightsBody()) }); toast('OK — ' + (d.applied != null ? d.applied : (d.count || ''))); } catch (e) { toast(e.message); }
    });
    q2('#hm2-ps').addEventListener('click', async () => {
      try { const d = await api('/api/v2/home/pump-logs/summary?days=' + encodeURIComponent(q2('#hm2-days').value || 7)); q2('#hm2-p-out').innerHTML = '<pre style="white-space:pre-wrap">' + esc(JSON.stringify(d, null, 2)) + '</pre>'; } catch (e) { q2('#hm2-p-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    q2('#hm2-pd').addEventListener('click', async () => {
      try { const d = await api('/api/v2/home/pump-schedules/draft', { method: 'POST', body: '{}' }); q2('#hm2-p-out').innerHTML = '<pre style="white-space:pre-wrap">' + esc(JSON.stringify(d.draft || d, null, 2)) + '</pre>'; } catch (e) { q2('#hm2-p-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    q2('#hm2-pa').addEventListener('click', async () => {
      try { const d = await api('/api/v2/home/pump-schedules/draft/apply', { method: 'POST', body: '{}' }); toast('OK — ' + (d.applied != null ? d.applied : '')); } catch (e) { toast(e.message); }
    });

  };
})();
