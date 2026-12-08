'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["safety"] = {
  group_bn: "নিরাপত্তা", group_en: "Safety",
  title_bn: "নিরাপত্তা ও গোপনীয়তা", title_en: "Safety & Privacy", icon: "🛡",
  render: async function () {
    const L = {
      bn: { t: "নিরাপত্তা ও গোপনীয়তা", sub: "পিন, লগইন ইতিহাস, ব্লক তালিকা, জরুরি যোগাযোগ — সব এক জায়গায়।",
        audit: "গোপনীয়তা যাচাই", pin: "সংবেদনশীল কাজের পিন", pinSet: "পিন সেট করুন (৪–৮ সংখ্যা)", pinVerify: "পিন যাচাই করুন",
        pinOk: "পিন যাচাই হয়েছে — সংবেদনশীল কাজের জন্য প্রস্তুত।", pinBad: "ভুল পিন।",
        logins: "লগইন ইতিহাস", loginsNote: "শুধু এই মডিউল চালুর পরের আসল লগইনই এখানে দেখাবে।",
        blocked: "ব্লক করা আছে", unblock: "আনব্লক", noBlocked: "কেউ ব্লক করা নেই।",
        contacts: "জরুরি যোগাযোগ", add: "যোগ করুন", name: "নাম", phone: "ফোন নম্বর", relation: "সম্পর্ক",
        del: "মুছুন", call: "কল করুন", numbers: "যাচাইকৃত জরুরি নম্বর", save: "সংরক্ষণ করুন",
        locOn: "অবস্থান চালু", locOff: "অবস্থান বন্ধ", pinYes: "পিন সেট আছে", pinNo: "পিন সেট নেই",
        aiGroups: "AI যেসব গ্রুপে কাজ করবে", postsByAud: "পোস্টের দর্শক", change: "পিন বদলান",
        oldPin: "পুরনো পিন", newPin: "নতুন পিন", empty: "কোনো তথ্য নেই।", rec: "এই লগইনটি রেকর্ড করুন" },
      en: { t: "Safety & Privacy", sub: "PIN, login history, blocked list and emergency contacts — in one place.",
        audit: "Privacy audit", pin: "PIN for sensitive actions", pinSet: "Set a PIN (4–8 digits)", pinVerify: "Verify PIN",
        pinOk: "PIN verified — sensitive actions unlocked for this page.", pinBad: "Wrong PIN.",
        logins: "Login history", loginsNote: "Only real logins recorded since this module was activated appear here.",
        blocked: "Blocked", unblock: "Unblock", noBlocked: "Nobody is blocked.",
        contacts: "Emergency contacts", add: "Add", name: "Name", phone: "Phone number", relation: "Relation",
        del: "Delete", call: "Call", numbers: "Verified emergency numbers", save: "Save",
        locOn: "Location on", locOff: "Location off", pinYes: "PIN is set", pinNo: "No PIN set",
        aiGroups: "Groups the AI may work in", postsByAud: "Posts by audience", change: "Change PIN",
        oldPin: "Old PIN", newPin: "New PIN", empty: "No data yet.", rec: "Record this login" }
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
    const view = document.getElementById('view');
    let verified = false;
    async function load() {
      // load() replaces #view's HTML; preserve the #v3 subtree built by
      // loadV3() so its in-flight refresh() never hits a null element.
      const v3El = document.getElementById('v3');
      view.innerHTML = '<h1>' + esc(lt('t')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p><p class="empty">' + esc(t('loading')) + '</p>';
      const [ov, logins, blocked, contacts, numbers] = await Promise.all([
        api('/api/v2/safety/overview'), api('/api/v2/safety/logins'),
        api('/api/v2/safety/blocked'), api('/api/v2/safety/contacts'),
        api('/api/v2/safety/numbers')
      ]);
      const o = ov.overview;
      let html = '<h1>' + esc(lt('t')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>';
      // posts_by_audience is {public: n, friends: n, only_me: n} — render human labels, never raw JSON.
      const audLabel = { public: LANG === 'bn' ? 'সবার জন্য' : 'Public', friends: LANG === 'bn' ? 'শুধু বন্ধুরা' : 'Friends only', only_me: LANG === 'bn' ? 'শুধু আমি' : 'Only me' };
      const audParts = Object.keys(o.posts_by_audience || {}).map((a) => esc(audLabel[a] || a) + ' ' + esc(String(o.posts_by_audience[a])) + (LANG === 'bn' ? 'টি' : ''));
      html += crdOpen('shield', lt('audit'), o.note_bn && LANG === 'bn' ? o.note_bn : o.note_en, null, 'rose')
        + '<div class="crd-stats">' + ckStat(o.blocked_count, lt('blocked')) + ckStat(o.login_count, lt('logins')) + '</div>'
        + '<div class="crd-chips">' + ckChip(o.pin_set ? lt('pinYes') : lt('pinNo'), o.pin_set ? 'ok' : 'warn') + ckChip(o.location_enabled ? lt('locOn') : lt('locOff'), 'info') + '</div>'
        + '<p class="muted">' + esc(lt('aiGroups')) + ': ' + esc(o.ai_groups.map((g) => g.name).join(', ') || '—') + '</p>'
        + '<p class="muted">' + esc(lt('postsByAud')) + ': ' + (audParts.length ? audParts.join(', ') : esc(lt('empty'))) + '</p>' + crdClose;
      // PIN
      html += crdOpen('lock', lt('pin'), null, null, 'rose')
        + '<div class="field-row"><div class="field"><label>' + esc(lt('pinSet')) + '</label>'
        + '<input id="pin-set" type="password" inputmode="numeric" maxlength="8" placeholder="1234"></div>'
        + '<div class="field"><label>' + esc(lt('pinVerify')) + '</label>'
        + '<input id="pin-verify" type="password" inputmode="numeric" maxlength="8" placeholder="1234"></div></div>'
        + '<button class="btn btn-primary btn-sm" id="btn-pin-set">' + esc(lt('save')) + '</button> '
        + '<button class="btn btn-sm btn-outline" id="btn-pin-verify">' + esc(lt('pinVerify')) + '</button> '
        + '<span id="pin-msg" class="muted"></span>'
        + '<div class="field-row" style="margin-top:12px"><div class="field"><label>' + esc(lt('oldPin')) + '</label><input id="pin-old" type="password" inputmode="numeric" maxlength="8"></div>'
        + '<div class="field"><label>' + esc(lt('newPin')) + '</label><input id="pin-new" type="password" inputmode="numeric" maxlength="8"></div></div>'
        + '<button class="btn btn-sm btn-outline" id="btn-pin-change">' + esc(lt('change')) + '</button>'
        + '<p class="muted" id="pin-gate"></p>' + crdClose;
      // Logins
      html += crdOpen('clock', lt('logins'), lt('loginsNote'), logins.logins.length, 'rose')
        + '<button class="btn btn-sm btn-outline" id="btn-rec-login">' + esc(lt('rec')) + '</button>'
        + (logins.logins.length ? logins.logins.map((r) => ckRow('<div class="crd-row-t">' + esc(fmtDate(r.created_at)) + '</div><div class="crd-row-s">' + esc(r.ip || '?') + '</div>', '', 'clock', 'rose')).join('')
          : ckEmpty('clock', lt('empty'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'btn-rec-login\').click()">' + esc(lt('rec')) + '</button>', 'rose')) + crdClose;
      // Blocked
      html += crdOpen('lock', lt('blocked'), null, blocked.blocked.length, 'rose')
        + (blocked.blocked.length ? blocked.blocked.map((b) => ckRow('<div class="crd-row-t">' + esc(b.name) + '</div>', '<button class="btn btn-sm btn-outline" data-unblock="' + b.id + '">' + esc(lt('unblock')) + '</button>', 'user', 'rose')).join('')
          : ckEmpty('checkCircle', lt('noBlocked'), '', 'rose')) + crdClose;
      // Contacts
      html += crdOpen('users', lt('contacts'), null, contacts.contacts.length, 'rose')
        + '<form id="contact-form"><div class="field-row">'
        + '<div class="field"><label>' + esc(lt('name')) + '</label><input name="name" required maxlength="100"></div>'
        + '<div class="field"><label>' + esc(lt('phone')) + '</label><input name="phone" required maxlength="20" placeholder="+8801XXXXXXXXX"></div>'
        + '<div class="field"><label>' + esc(lt('relation')) + '</label><input name="relation" maxlength="50"></div></div>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('add')) + '</button></form>'
        + (contacts.contacts.length ? contacts.contacts.map((c) => ckRow('<div class="crd-row-t">' + esc(c.name) + ' <span class="muted">(' + esc(c.relation || '—') + ')</span></div><div class="crd-row-s"><a href="tel:' + esc(c.phone.replace(/[\s()]/g, '')) + '">' + esc(c.phone) + '</a></div>', '<button class="btn btn-sm btn-danger" data-del-contact="' + c.id + '">' + esc(lt('del')) + '</button>', 'phone', 'rose')).join('')
          : ckEmpty('users', lt('empty'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.querySelector(\'#contact-form input\').focus()">' + esc(lt('add')) + '</button>', 'rose')) + crdClose;
      // Verified numbers, grouped into cards by category with tap-to-call links.
      const CAT_ORDER = ['emergency', 'govt_helpline', 'health', 'hospital', 'medical_college', 'police', 'fire', 'university', 'govt', 'telecom', 'utility'];
      const CAT_LABEL = {
        emergency: LANG === 'bn' ? 'জরুরি সেবা' : 'Emergency services',
        govt_helpline: LANG === 'bn' ? 'সরকারি হেল্পলাইন' : 'Government helplines',
        health: LANG === 'bn' ? 'স্বাস্থ্য' : 'Health',
        hospital: LANG === 'bn' ? 'হাসপাতাল' : 'Hospitals',
        medical_college: LANG === 'bn' ? 'মেডিকেল কলেজ' : 'Medical colleges',
        police: LANG === 'bn' ? 'পুলিশ' : 'Police',
        fire: LANG === 'bn' ? 'ফায়ার সার্ভিস' : 'Fire service',
        university: LANG === 'bn' ? 'বিশ্ববিদ্যালয়' : 'Universities',
        govt: LANG === 'bn' ? 'সরকারি দপ্তর' : 'Government offices',
        telecom: LANG === 'bn' ? 'টেলিকম' : 'Telecom',
        utility: LANG === 'bn' ? 'ইউটিলিটি' : 'Utilities'
      };
      const byCat = {};
      (numbers.numbers || []).forEach((n) => { const c = n.category || 'other'; (byCat[c] = byCat[c] || []).push(n); });
      const catKeys = Object.keys(byCat).sort((a, b) => {
        const ia = CAT_ORDER.indexOf(a), ib = CAT_ORDER.indexOf(b);
        return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
      });
      html += crdOpen('phone', lt('numbers'), LANG === 'bn' ? numbers.note_bn : numbers.note_en, (numbers.numbers || []).length, 'rose')
        + catKeys.map((c) => crdOpen('phone', CAT_LABEL[c] || c, null, byCat[c].length, 'rose')
          + byCat[c].map((n) => ckRow('<div class="crd-row-t">' + esc(LANG === 'bn' ? (n.name_bn || n.name_en) : (n.name_en || n.name_bn)) + '</div>', '<a class="btn btn-sm btn-outline" href="tel:' + esc(String(n.number).replace(/[\s()]/g, '')) + '">' + esc(n.number) + '</a>', 'phone', 'rose')).join('') + crdClose).join('')
        + crdClose;
      view.innerHTML = html;
      if (v3El) view.appendChild(v3El);
      const msg = (m) => { document.getElementById('pin-msg').textContent = m; };
      document.getElementById('btn-pin-set').onclick = async () => {
        try { await api('/api/v2/safety/pin/set', { method: 'POST', body: JSON.stringify({ pin: document.getElementById('pin-set').value }) }); toast(lt('save')); load(); }
        catch (e) { msg(e.message); }
      };
      document.getElementById('btn-pin-verify').onclick = async () => {
        try {
          const d = await api('/api/v2/safety/pin/verify', { method: 'POST', body: JSON.stringify({ pin: document.getElementById('pin-verify').value }) });
          verified = !!d.verified;
          msg(verified ? lt('pinOk') : lt('pinBad'));
          document.getElementById('pin-gate').textContent = verified ? (LANG === 'bn' ? 'যাচাই হয়েছে — এখন নিরাপদ কাজ (এক্সপোর্ট/অ্যাকাউন্ট মুছা) সেটিংস পাতায় গিয়ে করা যাবে।' : 'Verified — sensitive actions (export / delete account) can now be done from the Settings page.') : '';
        } catch (e) { msg(e.message); }
      };
      document.getElementById('btn-pin-change').onclick = async () => {
        try { await api('/api/v2/safety/pin/change', { method: 'POST', body: JSON.stringify({ old_pin: document.getElementById('pin-old').value, new_pin: document.getElementById('pin-new').value }) }); toast(lt('save')); }
        catch (e) { msg(e.message); }
      };
      document.getElementById('btn-rec-login').onclick = async () => {
        try { await api('/api/v2/safety/logins/record', { method: 'POST', body: '{}' }); toast(lt('save')); load(); }
        catch (e) { toast(e.message); }
      };
      document.getElementById('contact-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try { await api('/api/v2/safety/contacts', { method: 'POST', body: JSON.stringify({ name: fd.get('name'), phone: fd.get('phone'), relation: fd.get('relation') }) }); toast(lt('save')); load(); }
        catch (err) { toast(err.message); }
      });
      view.querySelectorAll('[data-unblock]').forEach((b) => { b.onclick = async () => { if (!confirm(lt('unblock') + '?')) return; await api('/api/v2/safety/blocked/' + b.dataset.unblock, { method: 'DELETE' }); load(); }; });
      view.querySelectorAll('[data-del-contact]').forEach((b) => { b.onclick = async () => { if (!confirm(lt('del') + '?')) return; await api('/api/v2/safety/contacts/' + b.dataset.delContact, { method: 'DELETE' }); load(); }; });
    }
    async function loadV3() {
      const L3 = {
        bn: { v3: "আরও নিরাপত্তা", scan: "প্রতারণা / ফিশিং / ভাইরাস যাচাই (স্থানীয় তালিকা)", content: "বার্তা/লিংক লিখুন", sender: "প্রেরক", check: "যাচাই করুন", leaks: "তথ্য ফাঁসের রিপোর্ট", where: "কোথায় দেখেছেন", privacy: "গোপনীয়তা যাচাই", lost: "হারানো ফোন", model: "ফোনের মডেল", lastLoc: "শেষ অবস্থান", home: "বাড়ির নিরাপত্তা ঘটনা", event: "ঘটনা", child: "শিশুর অনলাইন নিরাপত্তা", childName: "শিশুর নাম", rule: "নিয়ম", travel: "ভ্রমণ নিরাপত্তা গাইড", dest: "গন্তব্য", identity: "ভুয়া অ্যাকাউন্ট", platform: "প্ল্যাটফর্ম", account: "অ্যাকাউন্টের নাম", files: "ব্যক্তিগত ফাইল শেয়ার যাচাই", filename: "ফাইলের নাম", sharedWith: "কার সঙ্গে শেয়ার", bullying: "সাইবার বুলিং", who: "কে", detail: "বিস্তারিত", driving: "গাড়ি চালানোর নিরাপত্তা", route: "পথ", health: "স্বাস্থ্য তথ্য শেয়ার (সম্মতি সহ)", docType: "কাগজের ধরন", shopping: "অনলাইন কেনাকাটা যাচাই", shop: "দোকানের নাম", url: "দোকানের লিংক", price: "দাম", alone: "বাড়িতে একা থাকা", aloneWho: "কে একা থাকবে", docs: "জরুরি নথির ব্যাকআপ", expiry: "মেয়াদের তারিখ (YYYY-MM-DD)", support: "চাপে নিরাপদ সহায়তা (৯৯৯ / ১০৯৮)", feeling: "কেমন লাগছে", wifi: "ওয়াই-ফাই নিরাপত্তা", network: "নেটওয়ার্কের নাম", place: "স্থান", report: "সাপ্তাহিক নিরাপত্তা রিপোর্ট", save: "সংরক্ষণ করুন", del: "মুছুন", empty: "এখনো কিছু নেই।", saved: "সংরক্ষণ হয়েছে",
          note: "⚠️ যাচাইগুলো স্থানীয় শব্দ-তালিকার সতর্কতা — লাইভ ব্লকলিস্ট, অ্যান্টিভাইরাস বা ব্যাংক যাচাই নয়। হারানো ফোন দূর থেকে লক/মোছা এই অ্যাপ পারে না — Google/Apple অ্যাকাউন্টে করতে হবে।" },
        en: { v3: "More safety", scan: "Scam / phishing / virus check (local list)", content: "Paste the message/link", sender: "Sender", check: "Check", leaks: "Data leak reports", where: "Where you saw it", privacy: "Privacy check", lost: "Lost phone", model: "Phone model", lastLoc: "Last location", home: "Home security events", event: "Event", child: "Child online safety", childName: "Child's name", rule: "Rule", travel: "Travel safety guide", dest: "Destination", identity: "Fake account", platform: "Platform", account: "Account name", files: "Private file share check", filename: "File name", sharedWith: "Shared with", bullying: "Cyberbullying", who: "Who", detail: "Details", driving: "Driving safety", route: "Route", health: "Health data share (with consent)", docType: "Document type", shopping: "Online shopping check", shop: "Shop name", url: "Shop link", price: "Price", alone: "Home alone", aloneWho: "Who is alone", docs: "Emergency documents backup", expiry: "Expiry date (YYYY-MM-DD)", support: "Safe support in stress (999 / 1098)", feeling: "How do you feel", wifi: "Wi-Fi safety", network: "Network name", place: "Place", report: "Weekly safety report", save: "Save", del: "Delete", empty: "Nothing here yet.", saved: "Saved",
          note: "⚠️ Checks are local keyword cautions — not a live blocklist, antivirus or bank check. This app cannot lock/wipe a lost phone remotely — do it in your Google/Apple account." }
      };
      const t3 = (k) => (L3[LANG] || L3.en)[k] || k;
      const v3 = document.createElement('div');
      v3.id = 'v3';
      view.appendChild(v3);
      const SEC_IC = {};
      const sec = (title, inner) => crdOpen(SEC_IC[title] || 'shield', title, null, null, 'rose') + inner + crdClose;
      const fld = (label, inner) => '<div class="field"><label>' + esc(label) + '</label>' + inner + '</div>';
      const inp = (id, ph) => '<input id="' + id + '" placeholder="' + esc(ph || '') + '">';
      const ta = (id) => '<textarea id="' + id + '"></textarea>';
      const btn = (id, label) => '<button class="btn btn-primary btn-sm" id="' + id + '">' + esc(label) + '</button>';
      SEC_IC[t3('scan')] = 'search'; SEC_IC[t3('leaks')] = 'alert'; SEC_IC[t3('lost')] = 'phone'; SEC_IC[t3('home')] = 'home';
      SEC_IC[t3('child')] = 'users'; SEC_IC[t3('travel')] = 'map'; SEC_IC[t3('identity')] = 'user'; SEC_IC[t3('files')] = 'folder';
      SEC_IC[t3('bullying')] = 'shield'; SEC_IC[t3('driving')] = 'truck'; SEC_IC[t3('health')] = 'heart'; SEC_IC[t3('shopping')] = 'cart';
      SEC_IC[t3('alone')] = 'home'; SEC_IC[t3('docs')] = 'doc'; SEC_IC[t3('support')] = 'heart'; SEC_IC[t3('wifi')] = 'globe'; SEC_IC[t3('report')] = 'chart';
      let html = '<div class="crd-band"><h2>' + esc(t3('v3')) + '</h2></div><p class="muted">' + esc(t3('note')) + '</p>';
      html += sec(t3('scan'), fld(t3('content'), ta('v3-sc-text')) + '<div class="field-row">' + fld(t3('sender'), inp('v3-sc-sender')) + fld('Kind', '<select id="v3-sc-kind"><option value="scam">Scam</option><option value="fraud">Fraud</option><option value="file">File</option><option value="spam_call">Spam call</option><option value="virus">Virus</option></select>') + '</div>' + btn('v3-sc-add', t3('check')) + '<div id="v3-sc-out" style="margin-top:12px"></div><div id="v3-sc-list"></div>');
      html += sec(t3('leaks'), '<div class="field-row">' + fld(t3('where'), inp('v3-lk-where')) + fld(t3('detail'), inp('v3-lk-detail')) + '</div>' + btn('v3-lk-add', t3('save')) + ' ' + btn('v3-pr-check', t3('privacy')) + '<div id="v3-lk-out" style="margin-top:12px"></div><div id="v3-lk-list"></div>');
      html += sec(t3('lost'), '<div class="field-row">' + fld(t3('model'), inp('v3-lp-model')) + fld(t3('lastLoc'), inp('v3-lp-loc')) + '</div>' + btn('v3-lp-add', t3('save')) + '<div id="v3-lp-list" style="margin-top:12px"></div>');
      html += sec(t3('home'), fld(t3('event'), inp('v3-hm-event')) + btn('v3-hm-add', t3('save')) + '<div id="v3-hm-list" style="margin-top:12px"></div>');
      html += sec(t3('child'), '<div class="field-row">' + fld(t3('childName'), inp('v3-cr-name')) + fld(t3('rule'), inp('v3-cr-rule')) + '</div>' + btn('v3-cr-add', t3('save')) + '<div id="v3-cr-list" style="margin-top:12px"></div>');
      html += sec(t3('travel'), fld(t3('dest'), inp('v3-tv-dest')) + btn('v3-tv-add', t3('save')) + '<div id="v3-tv-list" style="margin-top:12px"></div>');
      html += sec(t3('identity'), '<div class="field-row">' + fld(t3('platform'), inp('v3-id-plat')) + fld(t3('account'), inp('v3-id-acc')) + '</div>' + btn('v3-id-add', t3('save')) + '<div id="v3-id-list" style="margin-top:12px"></div>');
      html += sec(t3('files'), '<div class="field-row">' + fld(t3('filename'), inp('v3-fl-name')) + fld(t3('sharedWith'), inp('v3-fl-with')) + '</div><label class="switch"><input type="checkbox" id="v3-fl-pers"><span class="switch-track" aria-hidden="true"></span><span class="switch-label">personal info</span></label> <label class="switch"><input type="checkbox" id="v3-fl-child"><span class="switch-track" aria-hidden="true"></span><span class="switch-label">child photo</span></label><br>' + btn('v3-fl-add', t3('save')) + '<div id="v3-fl-list" style="margin-top:12px"></div>');
      html += sec(t3('bullying'), '<div class="field-row">' + fld(t3('who'), inp('v3-bu-who')) + fld(t3('platform'), inp('v3-bu-plat')) + fld(t3('detail'), inp('v3-bu-detail')) + '</div>' + btn('v3-bu-add', t3('save')) + '<div id="v3-bu-list" style="margin-top:12px"></div>');
      html += sec(t3('driving'), '<div class="field-row">' + fld(t3('route'), inp('v3-dr-route')) + fld(t3('expiry'), inp('v3-dr-date', '2026-12-10')) + '</div>' + btn('v3-dr-add', t3('save')) + '<div id="v3-dr-list" style="margin-top:12px"></div>');
      html += sec(t3('health'), '<div class="field-row">' + fld(t3('docType'), inp('v3-hs-doc')) + fld(t3('sharedWith'), inp('v3-hs-with')) + '</div><label class="switch"><input type="checkbox" id="v3-hs-consent"><span class="switch-track" aria-hidden="true"></span><span class="switch-label">I consent to logging this share</span></label><br>' + btn('v3-hs-add', t3('save')) + '<div id="v3-hs-list" style="margin-top:12px"></div>');
      html += sec(t3('shopping'), '<div class="field-row">' + fld(t3('shop'), inp('v3-sh-shop')) + fld(t3('url'), inp('v3-sh-url')) + fld(t3('price'), inp('v3-sh-price')) + '</div>' + btn('v3-sh-add', t3('check')) + '<div id="v3-sh-list" style="margin-top:12px"></div>');
      html += sec(t3('alone'), '<div class="field-row">' + fld(t3('aloneWho'), inp('v3-al-who')) + fld(t3('expiry'), inp('v3-al-date', '2026-12-05')) + '</div>' + btn('v3-al-add', t3('save')) + '<div id="v3-al-list" style="margin-top:12px"></div>');
      html += sec(t3('docs'), '<div class="field-row">' + fld(t3('docType'), inp('v3-dc-doc')) + fld(t3('expiry'), inp('v3-dc-exp', '2027-01-01')) + '</div>' + btn('v3-dc-add', t3('save')) + '<div id="v3-dc-list" style="margin-top:12px"></div>');
      html += sec(t3('support'), fld(t3('feeling'), inp('v3-sp-feel')) + btn('v3-sp-add', t3('save')) + ' ' + btn('v3-sp-res', t3('support')) + '<div id="v3-sp-out" style="margin-top:12px"></div>');
      html += sec(t3('wifi'), '<div class="field-row">' + fld(t3('network'), inp('v3-wf-name')) + fld(t3('place'), inp('v3-wf-place')) + '</div>' + btn('v3-wf-add', t3('save')) + '<div id="v3-wf-list" style="margin-top:12px"></div>');
      html += sec(t3('report'), btn('v3-rp-go', t3('report')) + '<div id="v3-rp-out" style="margin-top:12px"></div>');
      v3.innerHTML = html;
      const val = (id) => document.querySelector('#' + id).value;
      const listHtml = (items, fmt) => items.length ? items.map(fmt).join('') : ckEmpty('shield', t3('empty'), '', 'rose');
      const li = (x) => '<div class="crd-row"><div class="crd-row-main">' + x + '</div></div>';
      // Null-safe setter: if the #v3 subtree is gone (page re-rendered),
      // silently skip instead of throwing "Cannot set properties of null".
      const setList = (id, html2) => { const el = document.querySelector('#' + id); if (el) el.innerHTML = html2; };
      const refresh = async () => {
        if (!document.getElementById('v3')) return;
        try {
          const sc = await api('/api/v2/safety/scans');
          setList('v3-sc-list', listHtml(sc.items || [], (s) => li('<div><b>' + esc(s.verdict) + '</b> (' + s.risk_score + ') — ' + esc(s.content.slice(0, 120)) + '</div><small class="muted">' + esc(s.reasons || '') + ' · ' + esc(s.status) + '</small> <button class="btn btn-sm btn-danger" data-v3del="scans/' + s.id + '">✕</button>')));
          const lk = await api('/api/v2/safety/leaks');
          setList('v3-lk-list', listHtml(lk.items || [], (s) => li('<div>' + esc(s.info_type) + ' — ' + esc(s.where_seen) + '</div><small class="muted">' + esc(s.status) + '</small> <button class="btn btn-sm btn-danger" data-v3del="leaks/' + s.id + '">✕</button>')));
          const lp = await api('/api/v2/safety/lost-phones');
          setList('v3-lp-list', listHtml(lp.items || [], (s) => li('<div>' + esc(s.phone_model) + ' — ' + esc(s.last_location || '') + '</div><small class="muted">' + esc(s.status) + '</small> <button class="btn btn-sm btn-danger" data-v3del="lost-phones/' + s.id + '">✕</button>')));
          const hm = await api('/api/v2/safety/home-events');
          setList('v3-hm-list', listHtml(hm.items || [], (s) => li('<div>' + esc(s.event) + '</div><small class="muted">' + esc(s.severity) + ' · ' + esc(s.status) + '</small> <button class="btn btn-sm btn-danger" data-v3del="home-events/' + s.id + '">✕</button>')));
          const cr = await api('/api/v2/safety/child-rules');
          setList('v3-cr-list', listHtml(cr.items || [], (s) => li('<div>' + esc(s.child_name) + ' — ' + esc(s.rule) + '</div> <button class="btn btn-sm btn-danger" data-v3del="child-rules/' + s.id + '">✕</button>')));
          const tv = await api('/api/v2/safety/travel-guides');
          setList('v3-tv-list', listHtml(tv.items || [], (s) => li('<div>' + esc(s.destination) + '</div> <button class="btn btn-sm btn-danger" data-v3del="travel-guides/' + s.id + '">✕</button>')));
          const idn = await api('/api/v2/safety/identity');
          setList('v3-id-list', listHtml(idn.items || [], (s) => li('<div>' + esc(s.platform) + ' — ' + esc(s.account_name) + '</div><small class="muted">' + esc(s.report_draft || '') + '</small> <button class="btn btn-sm btn-danger" data-v3del="identity/' + s.id + '">✕</button>')));
          const fl = await api('/api/v2/safety/file-shares');
          setList('v3-fl-list', listHtml(fl.items || [], (s) => li('<div>' + esc(s.filename) + ' → ' + esc(s.shared_with) + ' — ' + esc(s.status) + '</div> <button class="btn btn-sm btn-danger" data-v3del="file-shares/' + s.id + '">✕</button>')));
          const bu = await api('/api/v2/safety/bullying');
          setList('v3-bu-list', listHtml(bu.items || [], (s) => li('<div>' + esc(s.who) + ' (' + esc(s.platform || '') + ') — ' + esc(s.detail.slice(0, 100)) + '</div><small class="muted">' + esc(s.status) + '</small> <button class="btn btn-sm btn-danger" data-v3del="bullying/' + s.id + '">✕</button>')));
          const dr = await api('/api/v2/safety/driving');
          setList('v3-dr-list', listHtml(dr.items || [], (s) => li('<div>' + esc(s.route) + ' — ' + esc(s.trip_date) + '</div> <button class="btn btn-sm btn-danger" data-v3del="driving/' + s.id + '">✕</button>')));
          const hs = await api('/api/v2/safety/health-shares');
          setList('v3-hs-list', listHtml(hs.items || [], (s) => li('<div>' + esc(s.doc_type) + ' → ' + esc(s.shared_with) + '</div> <button class="btn btn-sm btn-danger" data-v3del="health-shares/' + s.id + '">✕</button>')));
          const sh = await api('/api/v2/safety/shopping-checks');
          setList('v3-sh-list', listHtml(sh.items || [], (s) => li('<div>' + esc(s.shop_name) + ' — <b>' + esc(s.verdict) + '</b></div><small class="muted">' + esc(s.reasons || '') + '</small> <button class="btn btn-sm btn-danger" data-v3del="shopping-checks/' + s.id + '">✕</button>')));
          const al = await api('/api/v2/safety/alone');
          setList('v3-al-list', listHtml(al.items || [], (s) => li('<div>' + esc(s.who) + ' — ' + esc(s.alone_date) + '</div> <button class="btn btn-sm btn-danger" data-v3del="alone/' + s.id + '">✕</button>')));
          const dc = await api('/api/v2/safety/docs');
          setList('v3-dc-list', listHtml(dc.items || [], (s) => li('<div>' + esc(s.doc_type) + ' — ' + esc(s.expiry_date || '') + (s.expiring_soon ? ' ⚠️' : '') + '</div> <button class="btn btn-sm btn-danger" data-v3del="docs/' + s.id + '">✕</button>')));
          const wf = await api('/api/v2/safety/wifi');
          setList('v3-wf-list', listHtml(wf.items || [], (s) => li('<div>' + esc(s.network_name) + ' — <b>' + esc(s.verdict) + '</b></div><small class="muted">' + esc(s.notes || '') + '</small> <button class="btn btn-sm btn-danger" data-v3del="wifi/' + s.id + '">✕</button>')));
        } catch (e) { if (document.getElementById('v3')) toast(e.message); }
      };
      const post = async (path, body) => { await api(path, { method: 'POST', body: JSON.stringify(body || {}) }); toast(t3('saved')); refresh(); };
      document.querySelector('#v3-sc-add').onclick = async () => { try { const d = await api('/api/v2/safety/scan', { method: 'POST', body: JSON.stringify({ kind: val('v3-sc-kind'), content: val('v3-sc-text'), sender: val('v3-sc-sender') }) }); document.querySelector('#v3-sc-out').innerHTML = '<p><b>' + esc(d.item.verdict) + '</b> (' + d.item.risk_score + ') — ' + esc(d.item.reasons) + '</p><p class="muted">' + esc(d.note_en) + '</p>'; refresh(); } catch (e) { toast(e.message); } };
      document.querySelector('#v3-lk-add').onclick = () => post('/api/v2/safety/leaks', { where_seen: val('v3-lk-where'), detail: val('v3-lk-detail') }).catch((e) => toast(e.message));
      document.querySelector('#v3-pr-check').onclick = async () => { try { const d = await api('/api/v2/safety/privacy-check'); document.querySelector('#v3-lk-out').innerHTML = '<p>Score: ' + d.score + '/' + d.total + '</p>' + d.findings.map((f) => '<p>' + (f.ok ? '✅' : '⚠️') + ' ' + esc(f.text) + '</p>').join(''); } catch (e) { toast(e.message); } };
      document.querySelector('#v3-lp-add').onclick = () => post('/api/v2/safety/lost-phones', { phone_model: val('v3-lp-model'), last_location: val('v3-lp-loc') }).catch((e) => toast(e.message));
      document.querySelector('#v3-hm-add').onclick = () => post('/api/v2/safety/home-events', { event: val('v3-hm-event') }).catch((e) => toast(e.message));
      document.querySelector('#v3-cr-add').onclick = () => post('/api/v2/safety/child-rules', { child_name: val('v3-cr-name'), rule: val('v3-cr-rule') }).catch((e) => toast(e.message));
      document.querySelector('#v3-tv-add').onclick = () => post('/api/v2/safety/travel-guides', { destination: val('v3-tv-dest') }).catch((e) => toast(e.message));
      document.querySelector('#v3-id-add').onclick = () => post('/api/v2/safety/identity', { platform: val('v3-id-plat'), account_name: val('v3-id-acc') }).catch((e) => toast(e.message));
      document.querySelector('#v3-fl-add').onclick = () => post('/api/v2/safety/file-shares', { filename: val('v3-fl-name'), shared_with: val('v3-fl-with'), has_personal_info: document.querySelector('#v3-fl-pers').checked, has_child_photo: document.querySelector('#v3-fl-child').checked }).catch((e) => toast(e.message));
      document.querySelector('#v3-bu-add').onclick = () => post('/api/v2/safety/bullying', { who: val('v3-bu-who'), platform: val('v3-bu-plat'), detail: val('v3-bu-detail') }).catch((e) => toast(e.message));
      document.querySelector('#v3-dr-add').onclick = () => post('/api/v2/safety/driving', { trip_date: val('v3-dr-date'), route: val('v3-dr-route') }).catch((e) => toast(e.message));
      document.querySelector('#v3-hs-add').onclick = () => post('/api/v2/safety/health-shares', { doc_type: val('v3-hs-doc'), shared_with: val('v3-hs-with'), consent: document.querySelector('#v3-hs-consent').checked }).catch((e) => toast(e.message));
      document.querySelector('#v3-sh-add').onclick = () => post('/api/v2/safety/shopping-check', { shop_name: val('v3-sh-shop'), shop_url: val('v3-sh-url'), price: val('v3-sh-price') ? Number(val('v3-sh-price')) : null }).catch((e) => toast(e.message));
      document.querySelector('#v3-al-add').onclick = () => post('/api/v2/safety/alone', { who: val('v3-al-who'), alone_date: val('v3-al-date') }).catch((e) => toast(e.message));
      document.querySelector('#v3-dc-add').onclick = () => post('/api/v2/safety/docs', { doc_type: val('v3-dc-doc'), expiry_date: val('v3-dc-exp') }).catch((e) => toast(e.message));
      document.querySelector('#v3-sp-add').onclick = () => post('/api/v2/safety/support/log', { feeling: val('v3-sp-feel') }).catch((e) => toast(e.message));
      document.querySelector('#v3-sp-res').onclick = async () => { try { const d = await api('/api/v2/safety/support'); document.querySelector('#v3-sp-out').innerHTML = d.steps.map((s) => '<p>• ' + esc(s) + '</p>').join('') + d.emergency.map((n) => '<p><b>' + esc(n.number) + '</b> — ' + esc(n.name_en) + '</p>').join(''); } catch (e) { toast(e.message); } };
      document.querySelector('#v3-wf-add').onclick = () => post('/api/v2/safety/wifi', { network_name: val('v3-wf-name'), place: val('v3-wf-place') }).catch((e) => toast(e.message));
      document.querySelector('#v3-rp-go').onclick = async () => { try { const d = await api('/api/v2/safety/weekly-report'); document.querySelector('#v3-rp-out').innerHTML = '<p>Score: <b>' + d.score + '/' + d.total + '</b> · Logins (7d): ' + d.logins_7d + '</p>' + d.findings.map((f) => '<p>• ' + esc(f) + '</p>').join(''); } catch (e) { toast(e.message); } };
      v3.addEventListener('click', async (e) => {
        const del = e.target.closest('[data-v3del]');
        if (del) { if (!confirm(t3('del') + '?')) return; try { await api('/api/v2/safety/' + del.dataset.v3del, { method: 'DELETE' }); toast(t3('saved')); refresh(); } catch (err) { toast(err.message); } }
      });
      refresh();
    }
    // Main content FIRST, then the v3 sections: load() replaces #view's
    // HTML, so building v3 before it would destroy the v3 subtree.
    await load();
    await loadV3();
  }
};
