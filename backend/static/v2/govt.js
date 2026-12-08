'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["govt"] = {
  group_bn: "সরকারি সেবা", group_en: "Government",
  title_bn: "সরকারি সেবা ও কাগজপত্র", title_en: "Government & Documents", icon: "🏛",
  render: async function () {
    const L = {
      bn: { t: "সরকারি সেবা ও কাগজপত্র", sub: "কাগজপত্রের চেকলিস্ট, মেয়াদ মনে করিয়ে দেওয়া, আর প্রিন্টের জন্য খসড়া ফরম। কোনো ফরম কোথাও জমা দেওয়া হয় না।",
        checklist: "কাগজপত্রের চেকলিস্ট", verify: "অফিসিয়াল অফিস/ওয়েবসাইটে যাচাই করে নিন — ফি, সময় ও নিয়ম বদলাতে পারে।",
        req: "সাধারণত যা লাগে", expiry: "মেয়াদ", ref: "রেফারেন্স নম্বর", notes: "মন্তব্য", save: "সংরক্ষণ করুন",
        profile: "আমার তথ্য (একবার লিখুন, ফরমে বসবে)", fullName: "পুরো নাম", father: "পিতার নাম", mother: "মাতার নাম",
        dob: "জন্ম তারিখ", address: "ঠিকানা", phone: "ফোন", drafts: "খসড়া ফরম", makeDraft: "খসড়া বানান",
        draftNote: "এটি শুধু খসড়া — জমা দেওয়ার জন্য নয়। প্রিন্ট করে যাচাই করে নিন।", noDrafts: "এখনো কোনো খসড়া ফরম নেই।", view: "দেখুন", del: "মুছুন",
        expSoon: "মেয়াদ শেষ হচ্ছে!", notStarted: "শুরু হয়নি", applied: "আবেদন করা হয়েছে", received: "পেয়েছি", status: "অবস্থা",
        gIdentity: "পরিচয়", gLand: "জমি", gWork: "কাজ ও অর্থ", gLegal: "আইন ও ভ্রমণ", gFamily: "পরিবার ও অভিযোগ" },
      en: { t: "Government & Documents", sub: "Document checklist, expiry reminders, and printable draft forms. No form is ever submitted anywhere.",
        checklist: "Document checklist", verify: "Verify with the official office/website — fees, times and rules can change.",
        req: "Usually needed", expiry: "Expiry", ref: "Reference no.", notes: "Notes", save: "Save",
        profile: "My details (enter once, reused in forms)", fullName: "Full name", father: "Father's name", mother: "Mother's name",
        dob: "Date of birth", address: "Address", phone: "Phone", drafts: "Draft forms", makeDraft: "Make draft",
        draftNote: "This is only a draft — not for submission. Print and check it first.", noDrafts: "No draft forms yet.", view: "View", del: "Delete",
        expSoon: "Expiring soon!", notStarted: "Not started", applied: "Applied", received: "Received", status: "Status",
        gIdentity: "Identity", gLand: "Land", gWork: "Work & Money", gLegal: "Legal & Travel", gFamily: "Family & Complaints" }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    const stLabel = (s) => s === 'applied' ? lt('applied') : s === 'received' ? lt('received') : lt('notStarted');
    /* CARDKIT (shared card system) + defensive fallback if it failed to load. */
    const K = window.__CARDKIT__ || {
      icon: function () { return ''; },
      tile: function () { return ''; },
      cardHead: function (i, t, s, c) { return '<div class="crd-head"><div class="crd-head-text"><h3 class="crd-title">' + esc(t) + '</h3>' + (s ? '<div class="crd-sub">' + esc(s) + '</div>' : '') + '</div>' + (c != null && c !== '' ? '<div class="crd-head-side"><span class="badge">' + esc(c) + '</span></div>' : '') + '</div>'; },
      empty: function (i, tx, cta) { return '<div class="crd-empty"><p>' + esc(tx) + '</p>' + (cta || '') + '</div>'; },
      chip: function (tx, k) { return '<span class="chip chip-' + (k || 'neutral') + '">' + esc(tx) + '</span>'; },
      bar: function (p, k) { return '<div class="crd-bar"><i data-w="' + p + '" class="' + (k || '') + '"></i></div>'; }
    };
    const DOC_ICON = { nid: ['user', 'slate'], passport: ['globe', 'teal'], birth_cert: ['doc', 'stone'], citizenship: ['flag', 'gold'], driving_licence: ['card', 'amber'], khatian: ['home', 'olive'], namjari: ['home', 'olive'], khajna: ['money', 'gold'], holding_tax: ['money', 'amber'], mouza: ['map', 'olive'], tin: ['briefcase', 'slate'], trade_licence: ['briefcase', 'teal'], pension: ['award', 'gold'], allowance: ['gift', 'rose'], govt_job: ['briefcase', 'slate'], cert_correction: ['edit', 'stone'], visa: ['globe', 'sky'], police_clearance: ['shield', 'teal'], court_case: ['briefcase', 'rose'], legal_aid: ['shield', 'slate'], vehicle: ['truck', 'amber'], expatriate: ['globe', 'teal'], marriage: ['heart', 'rose'], death_cert: ['doc', 'stone'], mygov_complaint: ['message', 'amber'] };
    const docIcon = (t) => DOC_ICON[t] || ['doc', 'slate'];
    const statusChip = (s, expSoon) => expSoon ? K.chip(lt('expSoon'), 'danger') : s === 'received' ? K.chip(stLabel(s), 'ok') : s === 'applied' ? K.chip(stLabel(s), 'info') : K.chip(stLabel(s), 'neutral');
    const fmtExp = (d) => { try { return new Date(d).toLocaleDateString(LANG === 'bn' ? 'bn-BD' : 'en-GB', { dateStyle: 'medium' }); } catch (e) { return String(d); } };
    const view = document.getElementById('view');
    async function load() {
      view.innerHTML = '<h1>' + esc(lt('t')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p><p class="empty">' + esc(t('loading')) + '</p>';
      const [cl, prof, drafts] = await Promise.all([
        api('/api/v2/govt/checklist'), api('/api/v2/govt/profile'), api('/api/v2/govt/drafts')
      ]);
      let html = '<style>.govt-stat-num{font-size:26px;font-weight:800;line-height:1.15;font-variant-numeric:tabular-nums}.govt-stat-lbl{font-size:12px;color:var(--muted);margin-top:2px}.govt-ring{flex:0 0 auto}.govt-group{border:1px solid var(--border);border-radius:14px;margin:0 0 12px;background:var(--surface);overflow:hidden}.govt-group:last-child{margin-bottom:0}.govt-group>summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:10px;padding:13px 14px;font-weight:800}.govt-group>summary::-webkit-details-marker{display:none}.govt-group>summary:hover{background:var(--surface-muted)}.govt-group .govt-chev{margin-left:auto;transition:transform .2s;color:var(--muted);font-size:15px}.govt-group[open] .govt-chev{transform:rotate(180deg)}.govt-doc-grid{display:grid;grid-template-columns:1fr 1fr;gap:0 22px;padding:0 14px 6px}.govt-doc-grid>*{min-width:0}.govt-doc-grid .field{min-width:0}.govt-doc-grid .form-grid-3{grid-template-columns:1fr 1fr}.govt-doc-grid .form-grid-3>.field:nth-child(3){grid-column:1/-1}.govt-listwrap{border:1px solid var(--border);border-radius:12px;margin-top:12px;overflow:hidden}.govt-listwrap>summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:8px;padding:10px 12px;font-weight:700}.govt-listwrap>summary::-webkit-details-marker{display:none}.govt-listwrap .govt-chev{margin-left:auto;transition:transform .2s;color:var(--muted)}.govt-listwrap[open] .govt-chev{transform:rotate(180deg)}.govt-list{padding:2px 0}.govt-row{border-top:1px solid var(--border);padding:11px 0;margin:0}.govt-row:first-child{border-top:0}.govt-doc-grid .crd{margin-bottom:14px}.govt-doc-grid .crd-body{padding-top:0}.govt-doc-grid .crd-body .form-grid-3{margin-top:10px}.govt-doc-grid .crd-body .field select,.govt-doc-grid .crd-body .field input[type=date]{font-size:13px;padding:9px 8px}@media (max-width:700px){.govt-doc-grid{grid-template-columns:1fr}.govt-doc-grid .form-grid-3{grid-template-columns:1fr}}</style>'
        + '<h1>' + esc(lt('t')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>'
        + '<div style="background:var(--surface-muted);color:var(--text);border:1px solid var(--border);border-radius:18px;padding:16px 18px;margin:4px 0 18px;display:flex;gap:12px;align-items:flex-start"><span aria-hidden="true" style="font-size:20px;line-height:1.35">ℹ️</span><span style="line-height:1.55">' + esc(lt('verify')) + '</span></div>';
      const _tot = cl.checklist.length;
      const _got = cl.checklist.filter((c) => c.status === 'received').length;
      const _app = cl.checklist.filter((c) => c.status === 'applied').length;
      const _exp = cl.checklist.filter((c) => c.expiring_soon).length;
      const _pct = _tot ? Math.round(_got / _tot * 100) : 0;
      const _ns = _tot - _got - _app;
      const _circ = 276.5;
      const _off = (_circ * (1 - _pct / 100)).toFixed(1);
      const _urgent = cl.checklist.find((c) => c.expiring_soon);
      html += '<div class="card govt-hero"><div style="display:flex;gap:20px;align-items:center;flex-wrap:wrap">'
        + '<svg class="govt-ring" width="104" height="104" viewBox="0 0 104 104" role="img" aria-label="' + _pct + '%"><circle cx="52" cy="52" r="44" fill="none" stroke="var(--surface-muted)" stroke-width="10"/><circle data-sweep cx="52" cy="52" r="44" fill="none" stroke="var(--accent)" stroke-width="10" stroke-linecap="round" stroke-dasharray="' + _circ + '" stroke-dashoffset="' + _off + '" transform="rotate(-90 52 52)"/><text x="52" y="57" text-anchor="middle" font-size="20" font-weight="800" fill="var(--text)">' + _pct + '%</text></svg>'
        + '<div style="flex:1;min-width:220px"><h3 style="margin:0 0 12px">' + esc(lt('checklist')) + '</h3>'
        + '<div style="display:flex;gap:8px 26px;flex-wrap:wrap">'
        + '<div><div class="govt-stat-num"><span data-count="' + _got + '">' + _got + '</span> / <span data-count="' + _tot + '">' + _tot + '</span></div><div class="govt-stat-lbl">' + esc(lt('received')) + '</div></div>'
        + '<div><div class="govt-stat-num"><span data-count="' + _app + '">' + _app + '</span></div><div class="govt-stat-lbl">' + esc(lt('applied')) + '</div></div>'
        + '<div><div class="govt-stat-num"><span data-count="' + _exp + '">' + _exp + '</span></div><div class="govt-stat-lbl">' + esc(lt('expSoon')) + '</div></div>'
        + '<div><div class="govt-stat-num"><span data-count="' + _ns + '">' + _ns + '</span></div><div class="govt-stat-lbl">' + esc(lt('notStarted')) + '</div></div>'
        + '</div></div></div>'
        + (_urgent ? '<p style="margin:14px 0 0;padding-top:14px;border-top:1px solid var(--border)"><span class="badge">' + esc(lt('expSoon')) + '</span> <strong>' + esc(_urgent.name) + '</strong>' + (_urgent.expiry_date ? ' \u00b7 ' + esc(new Date(_urgent.expiry_date).toLocaleDateString(LANG === 'bn' ? 'bn-BD' : 'en-GB', {dateStyle:'medium'})) : '') + '</p>' : '')
        + '</div>';
      const GROUPS = [
        { k: 'gIdentity', types: ['nid', 'passport', 'birth_cert', 'citizenship', 'driving_licence'] },
        { k: 'gLand', types: ['khatian', 'namjari', 'khajna', 'holding_tax', 'mouza'] },
        { k: 'gWork', types: ['tin', 'trade_licence', 'pension', 'allowance', 'govt_job', 'cert_correction'] },
        { k: 'gLegal', types: ['visa', 'police_clearance', 'court_case', 'legal_aid', 'vehicle', 'expatriate'] },
        { k: 'gFamily', types: ['marriage', 'death_cert', 'mygov_complaint'] }
      ];
      const byType = {};
      cl.checklist.forEach((c) => { byType[c.type] = c; });
      html += '<div class="crd">' + K.cardHead('shield', lt('checklist'), null, _got + '/' + _tot, 'slate') + '<div class="crd-body">';
      GROUPS.forEach((g, gi) => {
        const items = g.types.map((t) => byType[t]).filter(Boolean);
        if (!items.length) return;
        const gGot = items.filter((c) => c.status === 'received').length;
        const gExp = items.filter((c) => c.expiring_soon).length;
        const gOpen = gExp > 0 || (_exp === 0 && gi === 0);
        html += '<details class="govt-group"' + (gOpen ? ' open' : '') + '><summary><span>' + esc(lt(g.k)) + '</span>'
          + '<span class="muted" style="font-weight:600">' + gGot + '/' + items.length + ' ' + esc(lt('received')) + '</span>'
          + (gExp ? ' <span class="badge">' + esc(lt('expSoon')) + ' ' + gExp + '</span>' : '')
          + '<span class="govt-chev" aria-hidden="true">\u25be</span></summary><div class="govt-doc-grid">';
        items.forEach((c) => {
          const di = docIcon(c.type);
          html += '<div class="crd crd-enter">' + K.cardHead(di[0], c.name, lt('req') + ': ' + c.required_docs.join(', '), null, di[1])
          + '<div class="crd-body">'
          + '<div class="crd-chips">' + statusChip(c.status, c.expiring_soon)
          + (c.expiry_date ? K.chip(lt('expiry') + ' · ' + fmtExp(c.expiry_date), c.expiring_soon ? 'danger' : 'neutral') : '') + '</div>'
          + '<div class="crd-row">' + K.tile('doc', di[1]) + '<div class="crd-row-main"><div class="crd-row-t">' + esc(lt('ref')) + '</div><div class="crd-row-s">' + esc(c.ref_number || '—') + '</div></div></div>'
          + '<div class="form-grid form-grid-3"><div class="field"><label>' + esc(lt('status')) + '</label><select data-doc-status="' + esc(c.type) + '">'
          + ['not-started', 'applied', 'received'].map((s) => '<option value="' + s + '"' + (c.status === s ? ' selected' : '') + '>' + esc(stLabel(s)) + '</option>').join('') + '</select></div>'
          + '<div class="field"><label>' + esc(lt('expiry')) + '</label><input type="date" data-doc-expiry="' + esc(c.type) + '" value="' + esc(c.expiry_date || '') + '"></div>'
          + '<div class="field"><label>' + esc(lt('ref')) + '</label><input data-doc-ref="' + esc(c.type) + '" value="' + esc(c.ref_number || '') + '" maxlength="100"></div></div>'
          + '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px"><button class="btn btn-sm btn-primary" data-doc-save="' + esc(c.type) + '">' + esc(lt('save')) + '</button> '
          + '<button class="btn btn-sm btn-outline" data-doc-draft="' + esc(c.type) + '">' + esc(lt('makeDraft')) + '</button></div></div></div>';
        });
        html += '</div></details>';
      });
      html += '</div></div>';
      const p = prof.profile || {};
      html += '<div class="crd">' + K.cardHead('user', lt('profile'), null, null, 'slate') + '<div class="crd-body"><form id="prof-form">'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('fullName')) + '</label><input name="full_name" value="' + esc(p.full_name || '') + '" maxlength="200"></div>'
        + '<div class="field"><label>' + esc(lt('dob')) + '</label><input name="dob" type="date" value="' + esc(p.dob || '') + '"></div></div>'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('father')) + '</label><input name="father_name" value="' + esc(p.father_name || '') + '" maxlength="200"></div>'
        + '<div class="field"><label>' + esc(lt('mother')) + '</label><input name="mother_name" value="' + esc(p.mother_name || '') + '" maxlength="200"></div></div>'
        + '<div class="field"><label>' + esc(lt('address')) + '</label><textarea name="address" maxlength="500">' + esc(p.address || '') + '</textarea></div>'
        + '<div class="field"><label>' + esc(lt('phone')) + '</label><input name="phone" value="' + esc(p.phone || '') + '" maxlength="20"></div>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form></div></div>';
      html += '<div class="crd">' + K.cardHead('doc', lt('drafts'), lt('draftNote'), drafts.drafts.length, 'slate') + '<div class="crd-body">'
        + '<div class="govt-list">' + (drafts.drafts.length ? drafts.drafts.map((d) => '<div class="crd-row">' + K.tile('doc', 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(d.title) + '</div><div class="crd-row-s">' + esc(fmtDate(d.created_at)) + '</div></div><div class="crd-row-side"><button class="btn btn-sm btn-outline" data-view-draft="' + d.id + '">' + esc(lt('view')) + '</button>'
          + ' <button class="btn btn-sm btn-danger" data-del-draft="' + d.id + '">' + esc(lt('del')) + '</button></div></div>').join('')
          : K.empty('doc', lt('noDrafts'), '', 'slate')) + '</div></div></div>';
      view.innerHTML = html;
      view.querySelectorAll('[data-doc-save]').forEach((b) => { b.onclick = async () => {
        const ty = b.dataset.docSave;
        const status = view.querySelector('[data-doc-status="' + ty + '"]').value;
        const expiry = view.querySelector('[data-doc-expiry="' + ty + '"]').value || null;
        const ref = view.querySelector('[data-doc-ref="' + ty + '"]').value;
        try { await api('/api/v2/govt/docs', { method: 'POST', body: JSON.stringify({ doc_type: ty, status: status, expiry_date: expiry, ref_number: ref }) }); toast(lt('save')); load(); }
        catch (e) { toast(e.message); }
      }; });
      view.querySelectorAll('[data-doc-draft]').forEach((b) => { b.onclick = async () => {
        try { await api('/api/v2/govt/drafts', { method: 'POST', body: JSON.stringify({ doc_type: b.dataset.docDraft }) }); toast(lt('save')); load(); }
        catch (e) { toast(e.message); }
      }; });
      document.getElementById('prof-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const body = {}; fd.forEach((v, k) => { body[k] = v; });
        if (!body.dob) body.dob = null;
        try { await api('/api/v2/govt/profile', { method: 'PUT', body: JSON.stringify(body) }); toast(lt('save')); }
        catch (err) { toast(err.message); }
      });
      view.querySelectorAll('[data-view-draft]').forEach((b) => { b.onclick = async () => {
        const d = await api('/api/v2/govt/drafts/' + b.dataset.viewDraft);
        openModal('<pre style="white-space:pre-wrap">' + esc(d.draft.content) + '</pre><button class="btn btn-primary" onclick="window.print()">Print / প্রিন্ট</button>');
      }; });
      view.querySelectorAll('[data-del-draft]').forEach((b) => { b.onclick = async () => {
        if (!confirm(lt('del') + '?')) return;
        await api('/api/v2/govt/drafts/' + b.dataset.delDraft, { method: 'DELETE' }); load();
      }; });
    }
    await load();
    if (window.V2_govt_v3) await window.V2_govt_v3(view);
  }
};

/* v3 additions — features 384-400. */
window.V2_govt_v3 = async function (view) {
  const L = {
    bn: { t: "নতুন: ভিসা, মামলা, জমি, ভাতা, গাড়ি ও প্রবাসী সেবা",
      note: "অনলাইন পোর্টালে আবেদন/স্ট্যাটাস যাচাই এখানে হয় না — সবকিছু আপনার নিজের লেখা রেকর্ড ও খসড়া। ফি, সময় ও নিয়ম অফিসিয়াল অফিস/ওয়েবসাইটে যাচাই করুন।",
      cases: "আদালতের মামলা", caseNo: "মামলার নম্বর", court: "আদালত", hearing: "পরবর্তী শুনানি",
      lawyer: "আইনজীবী", fees: "ফি দেওয়া হয়েছে (৳, আপনার লেখা)", status: "অবস্থা", notes: "নোট",
      add: "যোগ করুন", del: "মুছুন", remind: "রিমাইন্ডার", save: "সংরক্ষণ",
      land: "জমি: খাজনা / হোল্ডিং ট্যাক্স / মৌজা", kind: "ধরন", plot: "দাগ নম্বর",
      mouza: "মৌজা", holding: "হোল্ডিং নম্বর", taxYear: "কর বছর", amount: "পরিমাণ (৳, আপনার লেখা)",
      due: "শেষ তারিখ",
      apps: "আবেদনের ট্র্যাকার (ভিসা, পুলিশ ক্লিয়ারেন্স, পেনশন, ভাতা, সরকারি চাকরি…)",
      service: "সেবা", ref: "রেফারেন্স নম্বর", applied: "আবেদনের তারিখ",
      complaints: "অভিযোগ (৩৩৩ / ভোক্তা / আইনি সহায়তা / জিডি)", channel: "মাধ্যম",
      subject: "বিষয়", tracking: "ট্র্যাকিং নম্বর", draft: "অভিযোগের খসড়া",
      vehicles: "গাড়ি (BRTA)", reg: "রেজিস্ট্রেশন নম্বর", vtype: "গাড়ির ধরন",
      fitness: "ফিটনেসের মেয়াদ", taxToken: "ট্যাক্স টোকেনের মেয়াদ", owner: "মালিকের নাম",
      expiring: "মেয়াদ শেষ হচ্ছে", family: "বিবাহ / মৃত্যু / নাগরিকত্ব সনদ",
      person: "ব্যক্তির নাম", recDate: "তারিখ",
      expat: "প্রবাসী সেবা (BMET)", country: "দেশ", bmet: "BMET রেজিস্ট্রেশন নম্বর",
      pension: "পেনশন", years: "চাকরির বছর", basic: "শেষ মূল বেতন (৳, আপনার লেখা)",
      monthly: "মাসে পাওয়া যায় (৳, আপনার লেখা)", lifeVer: "লাইফ ভেরিফিকেশনের তারিখ",
      month: "মাস (YYYY-MM)", received: "পেয়েছি?", check: "মাসের হিসাব যোগ করুন",
      expAll: "সব মেয়াদ একসাথে দেখুন", noData: "এখনো কোনো তথ্য নেই।", saved: "সংরক্ষিত হয়েছে।", visaKit: "ভিসা কিট (অফিসিয়াল পোর্টাল সহ)", purpose: "উদ্দেশ্য", showKit: "কিট দেখুন", startKit: "খসড়া আবেদন শুরু করুন", portal: "অফিসিয়াল পোর্টাল", checklist: "চেকলিস্ট", feeOpt: "ফি (৳, ঐচ্ছিক — আপনার লেখা)", payDraft: "পেমেন্টের খসড়া", amtDue: "বাকি পরিমাণ (৳)", yearsDue: "বাকি বছর", kitNote: "ফি, প্রসেসিং সময় বা তারিখ এখানে দেখানো হয় না — শুধু অফিসিয়াল পোর্টালে যাচাই করুন। এই কিট থেকে আবেদন জমা হয় না, শুধু খসড়া তৈরি হয়।" },
    en: { t: "New: Visa, Court Cases, Land, Allowances, Vehicles & Expatriate Services",
      note: "Online filing / status checks are not available here — everything is your own records and drafts. Verify fees, times and rules with the official office/website.",
      cases: "Court Cases", caseNo: "Case number", court: "Court", hearing: "Next hearing",
      lawyer: "Lawyer", fees: "Fees paid (৳, your entry)", status: "Status", notes: "Notes",
      add: "Add", del: "Delete", remind: "Reminder", save: "Save",
      land: "Land: Khajna / Holding Tax / Mouza", kind: "Type", plot: "Plot number",
      mouza: "Mouza", holding: "Holding number", taxYear: "Tax year", amount: "Amount (৳, your entry)",
      due: "Due date",
      apps: "Application Tracker (visa, police clearance, pension, allowance, govt job…)",
      service: "Service", ref: "Reference number", applied: "Date applied",
      complaints: "Complaints (333 / consumer / legal aid / GD)", channel: "Channel",
      subject: "Subject", tracking: "Tracking number", draft: "Complaint draft",
      vehicles: "Vehicles (BRTA)", reg: "Registration number", vtype: "Vehicle type",
      fitness: "Fitness expiry", taxToken: "Tax token expiry", owner: "Owner name",
      expiring: "Expiring soon", family: "Marriage / Death / Citizenship Certificates",
      person: "Person's name", recDate: "Date",
      expat: "Expatriate Services (BMET)", country: "Country", bmet: "BMET registration number",
      pension: "Pension", years: "Years of service", basic: "Last basic pay (৳, your entry)",
      monthly: "Monthly received (৳, your entry)", lifeVer: "Life verification date",
      month: "Month (YYYY-MM)", received: "Received?", check: "Add monthly check",
      expAll: "See all expiries", noData: "No data yet.", saved: "Saved.", visaKit: "Visa kit (with official portal)", purpose: "Purpose", showKit: "Show kit", startKit: "Start draft application", portal: "Official portal", checklist: "Checklist", feeOpt: "Fee (৳, optional — your entry)", payDraft: "Payment draft", amtDue: "Amount due (৳)", yearsDue: "Years due", kitNote: "No fee, processing time or date is shown here — verify only on the official portal. Nothing is submitted from this kit; it only makes a draft." }
  };
  const lt = (k) => (L[LANG] || L.en)[k] || k;
  /* CARDKIT (shared card system) + defensive fallback if it failed to load. */
  const K3 = window.__CARDKIT__ || {
    icon: function () { return ''; },
    tile: function () { return ''; },
    cardHead: function (i, t, s, c) { return '<div class="crd-head"><div class="crd-head-text"><h3 class="crd-title">' + esc(t) + '</h3>' + (s ? '<div class="crd-sub">' + esc(s) + '</div>' : '') + '</div>' + (c != null && c !== '' ? '<div class="crd-head-side"><span class="badge">' + esc(c) + '</span></div>' : '') + '</div>'; },
    empty: function (i, tx, cta) { return '<div class="crd-empty"><p>' + esc(tx) + '</p>' + (cta || '') + '</div>'; },
    chip: function (tx, k) { return '<span class="chip chip-' + (k || 'neutral') + '">' + esc(tx) + '</span>'; },
    bar: function (p, k) { return '<div class="crd-bar"><i data-w="' + p + '" class="' + (k || '') + '"></i></div>'; }
  };
  const rowHtml = (icon, tint, title, sub, sideHtml, barPct) => '<div class="crd-row">' + K3.tile(icon, tint) + '<div class="crd-row-main"><div class="crd-row-t">' + title + '</div>' + (sub ? '<div class="crd-row-s">' + sub + '</div>' : '') + (barPct != null ? K3.bar(barPct, barPct >= 100 ? 'ok' : 'warn') : '') + '</div><div class="crd-row-side">' + (sideHtml || '') + '</div></div>';
  const emptyCta = (icon, tint) => K3.empty(icon, lt('noData'), '<button type="button" class="btn btn-sm btn-primary" onclick="var c=this.closest(\'.crd\');var f=c&&c.querySelector(\'input,select,textarea\');if(f){f.focus();f.scrollIntoView({block:\'nearest\'});}">'+esc(lt('add'))+'</button>', tint);
  const csrf = async () => { try { if (typeof ensureCsrf === 'function') await ensureCsrf(); } catch (e) {} };
  const post = async (p, b, m) => { await csrf(); return api(p, { method: m || 'POST', body: JSON.stringify(b || {}) }); };
  const put = async (p, b) => { await csrf(); return api(p, { method: 'PUT', body: JSON.stringify(b || {}) }); };
  const del = async (p) => { await csrf(); return api(p, { method: 'DELETE' }); };
  const box = document.createElement('div');
  box.id = 'v3-govt';
  view.appendChild(box);
  const card = (t, sub, inner, count, icon, tint) => '<section class="crd">' + K3.cardHead(icon || 'doc', t, sub, count, tint || 'slate') + '<div class="crd-body">' + inner + '</div></section>';
  const listWrap = (title, items, inner) => {
    if (items.length > 3) return '<details class="govt-listwrap" open><summary><span>' + esc(title) + '</span><span class="muted" style="font-weight:600">' + items.length + '</span><span class="govt-chev" aria-hidden="true">\u25be</span></summary><div class="govt-list">' + inner + '</div></details>';
    return '<div class="govt-list">' + inner + '</div>';
  };
  const inp = (id, label, type, extra) => '<div class="field"><label>' + esc(label) + '</label><input id="' + id + '" type="' + (type || 'text') + '" ' + (extra || '') + '></div>';
  const sel = (id, label, opts) => '<div class="field"><label>' + esc(label) + '</label><select id="' + id + '">' + opts.map((o) => '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>').join('') + '</select></div>';
  const ta = (id, label, rows) => '<div class="field"><label>' + esc(label) + '</label><textarea id="' + id + '" rows="' + (rows || 2) + '"></textarea></div>';
  const val = (id) => { const el = box.querySelector('#' + id); return el ? el.value.trim() : ''; };
  async function renderAll() {
    let html = '<h2>' + esc(lt('t')) + '</h2>' + '<div style="background:var(--surface-muted);color:var(--text);border:1px solid var(--border);border-radius:18px;padding:16px 18px;margin:4px 0 18px;display:flex;gap:12px;align-items:flex-start"><span aria-hidden="true" style="font-size:20px;line-height:1.35">ℹ️</span><span style="line-height:1.55">' + esc(lt('note')) + '</span></div>';
    // cases
    let cases = [];
    try { cases = (await api('/api/v2/govt/cases')).items || []; } catch (e) {}
    html += card(lt('cases'), '',
      '<div class="form-grid form-grid-3">' + inp('cs-no', lt('caseNo')) + inp('cs-court', lt('court')) + inp('cs-hear', lt('hearing'), 'date') + '</div>'
      + '<div class="field-row">' + inp('cs-law', lt('lawyer')) + inp('cs-fee', lt('fees'), 'number', 'step="0.01"') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="cs-add">' + esc(lt('add')) + '</button>'
      + listWrap(lt('cases'), cases, (cases.length ? cases.map((c) => rowHtml('briefcase', 'rose', '<strong>' + esc(c.case_number) + '</strong>', esc(c.court) + ' · ' + esc(c.next_hearing || '—') + ' · ' + esc(c.status),
        '<button class="btn btn-sm btn-outline" data-cs-rem="' + c.id + '">' + esc(lt('remind')) + '</button>'
        + ' <button class="btn btn-sm btn-danger" data-cs-del="' + c.id + '">' + esc(lt('del')) + '</button>')).join('') : emptyCta('briefcase', 'rose'))), cases.length, 'briefcase', 'rose');
    // land
    let land = [];
    try { land = (await api('/api/v2/govt/land')).items || []; } catch (e) {}
    html += card(lt('land'), '',
      '<div class="form-grid form-grid-4">' + sel('ld-kind', lt('kind'), [['khajna', 'Khajna / খাজনা'], ['holding_tax', 'Holding Tax / হোল্ডিং ট্যাক্স'], ['mouza', 'Mouza / মৌজা']]) + inp('ld-plot', lt('plot')) + inp('ld-mouza', lt('mouza')) + inp('ld-hold', lt('holding')) + '</div>'
      + '<div class="form-grid form-grid-3">' + inp('ld-year', lt('taxYear')) + inp('ld-amt', lt('amount'), 'number', 'step="0.01"') + inp('ld-due', lt('due'), 'date') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="ld-add">' + esc(lt('add')) + '</button>'
      + listWrap(lt('land'), land, (land.length ? land.map((l) => rowHtml('home', 'olive', '<strong>' + esc(l.kind) + '</strong>', esc(l.mouza) + ' · ' + esc(l.plot_no) + ' · ' + esc(fmtMoney(l.amount_paid || 0)) + ' · ' + esc(l.status),
        '<button class="btn btn-sm btn-outline" data-ld-draft="' + l.id + '">' + esc(lt('payDraft')) + '</button>'
        + ' <button class="btn btn-sm btn-outline" data-ld-rem="' + l.id + '">' + esc(lt('remind')) + '</button>'
        + ' <button class="btn btn-sm btn-danger" data-ld-del="' + l.id + '">' + esc(lt('del')) + '</button>')).join('') : emptyCta('home', 'olive'))), land.length, 'home', 'olive');
    // visa kit
    html += card(lt('visaKit'), lt('kitNote'),
      '<div class="form-grid form-grid-3">' + inp('vk-country', lt('country')) + sel('vk-purpose', lt('purpose'), [['tourist', 'Tourist / পর্যটক'], ['student', 'Student / ছাত্র'], ['work', 'Work / চাকরি'], ['business', 'Business / ব্যবসা'], ['medical', 'Medical / চিকিৎসা']]) + inp('vk-fee', lt('feeOpt'), 'number', 'step="0.01"') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="vk-show">' + esc(lt('showKit')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="vk-start">' + esc(lt('startKit')) + '</button><div id="vk-out"></div>', undefined, 'globe', 'sky');
    // applications
    let apps = [];
    try { apps = (await api('/api/v2/govt/applications')).items || []; } catch (e) {}
    html += card(lt('apps'), '',
      '<div class="form-grid form-grid-3">' + sel('ap-svc', lt('service'), [['visa', 'Visa / ভিসা'], ['police_clearance', 'Police Clearance / পুলিশ ক্লিয়ারেন্স'], ['pension', 'Pension / পেনশন'], ['allowance', 'Allowance / ভাতা'], ['govt_job', 'Govt Job / সরকারি চাকরি'], ['cert_correction', 'Certificate Correction / সনদ সংশোধন'], ['mygov_complaint', 'MyGov / ৩৩৩'], ['expatriate', 'Expatriate / প্রবাসী'], ['other', 'Other / অন্যান্য']]) + inp('ap-ref', lt('ref')) + inp('ap-date', lt('applied'), 'date') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="ap-add">' + esc(lt('add')) + '</button>'
      + listWrap(lt('apps'), apps, (apps.length ? apps.map((a) => rowHtml('list', 'slate', '<strong>' + esc(a.service_type) + '</strong>', esc(a.ref_number) + ' · ' + esc(a.status) + ' · ' + esc(a.applied_date || '—'),
        '<button class="btn btn-sm btn-danger" data-ap-del="' + a.id + '">' + esc(lt('del')) + '</button>')).join('') : emptyCta('list', 'slate'))), apps.length, 'list', 'slate');
    // complaints
    let cmps = [];
    try { cmps = (await api('/api/v2/govt/complaints')).items || []; } catch (e) {}
    html += card(lt('complaints'), '',
      '<div class="form-grid form-grid-3">' + sel('cm-ch', lt('channel'), [['333', '333'], ['consumer', 'Consumer / ভোক্তা'], ['legal_aid', 'Legal Aid / আইনি সহায়তা'], ['gd', 'GD / জিডি'], ['other', 'Other / অন্যান্য']]) + inp('cm-subj', lt('subject')) + inp('cm-tr', lt('tracking')) + '</div>'
      + ta('cm-draft', lt('draft'), 3)
      + '<button class="btn btn-primary btn-sm" id="cm-add">' + esc(lt('add')) + '</button>'
      + listWrap(lt('complaints'), cmps, (cmps.length ? cmps.map((c) => rowHtml('message', 'amber', '<strong>' + esc(c.subject) + '</strong>', esc(c.channel) + ' · ' + esc(c.status) + ' · ' + esc(c.tracking_no),
        '<button class="btn btn-sm btn-danger" data-cm-del="' + c.id + '">' + esc(lt('del')) + '</button>')).join('') : emptyCta('message', 'amber'))), cmps.length, 'message', 'amber');
    // vehicles
    let veh = [];
    try { veh = (await api('/api/v2/govt/vehicles')).items || []; } catch (e) {}
    html += card(lt('vehicles'), '',
      '<div class="form-grid form-grid-4">' + inp('vh-reg', lt('reg')) + inp('vh-type', lt('vtype')) + inp('vh-fit', lt('fitness'), 'date') + inp('vh-tax', lt('taxToken'), 'date') + '</div>'
      + inp('vh-owner', lt('owner'))
      + '<button class="btn btn-primary btn-sm" id="vh-add">' + esc(lt('add')) + '</button> '
      + '<button class="btn btn-sm btn-outline" id="vh-exp">' + esc(lt('expiring')) + '</button><div id="vh-out"></div>'
      + listWrap(lt('vehicles'), veh, (veh.length ? veh.map((v) => rowHtml('truck', 'amber', '<strong>' + esc(v.reg_no) + '</strong>', esc(v.vehicle_type) + ' · ' + esc(v.fitness_expiry || '—') + ' / ' + esc(v.tax_token_expiry || '—'),
        '<button class="btn btn-sm btn-outline" data-vh-rem="' + v.id + '">' + esc(lt('remind')) + '</button>'
        + ' <button class="btn btn-sm btn-danger" data-vh-del="' + v.id + '">' + esc(lt('del')) + '</button>')).join('') : emptyCta('truck', 'amber'))), veh.length, 'truck', 'amber');
    // family records
    let fam = [];
    try { fam = (await api('/api/v2/govt/family-records')).items || []; } catch (e) {}
    html += card(lt('family'), '',
      '<div class="form-grid form-grid-4">' + sel('fm-type', lt('status'), [['marriage', 'Marriage / বিবাহ'], ['death', 'Death / মৃত্যু'], ['citizenship', 'Citizenship / নাগরিকত্ব'], ['character', 'Character / চারিত্রিক']]) + inp('fm-person', lt('person')) + inp('fm-date', lt('recDate'), 'date') + inp('fm-ref', lt('ref')) + '</div>'
      + '<button class="btn btn-primary btn-sm" id="fm-add">' + esc(lt('add')) + '</button>'
      + listWrap(lt('family'), fam, (fam.length ? fam.map((f) => rowHtml('heart', 'rose', '<strong>' + esc(f.record_type) + '</strong>', esc(f.person_name) + ' · ' + esc(f.record_date || '—'),
        '<button class="btn btn-sm btn-danger" data-fm-del="' + f.id + '">' + esc(lt('del')) + '</button>')).join('') : emptyCta('heart', 'rose'))), fam.length, 'heart', 'rose');
    // expat + pension
    let exps = [];
    try { exps = (await api('/api/v2/govt/expat')).items || []; } catch (e) {}
    html += card(lt('expat'), '',
      '<div class="field-row">' + inp('ex-country', lt('country')) + inp('ex-bmet', lt('bmet')) + '</div>'
      + '<button class="btn btn-primary btn-sm" id="ex-add">' + esc(lt('add')) + '</button>'
      + listWrap(lt('expat'), exps, (exps.length ? exps.map((x) => { const _done = x.steps.filter((s) => s.done).length; const _pct = x.steps.length ? Math.round(_done / x.steps.length * 100) : 0; return rowHtml('globe', 'teal', '<strong>' + esc(x.country) + '</strong>', esc(x.status) + ' · ' + esc(String(_done)) + '/' + esc(String(x.steps.length)) + ' steps',
        '<button class="btn btn-sm btn-danger" data-ex-del="' + x.id + '">' + esc(lt('del')) + '</button>', _pct > 0 ? _pct : null); }).join('') : emptyCta('globe', 'teal'))), exps.length, 'globe', 'teal');
    let pens = [];
    try { pens = (await api('/api/v2/govt/pension')).items || []; } catch (e) {}
    html += card(lt('pension'), lt('note'),
      '<div class="form-grid form-grid-3">' + inp('pn-name', lt('person')) + inp('pn-years', lt('years'), 'number', 'step="0.5"') + inp('pn-basic', lt('basic'), 'number', 'step="0.01"') + '</div>'
      + '<div class="field-row">' + inp('pn-month', lt('monthly'), 'number', 'step="0.01"') + inp('pn-lv', lt('lifeVer'), 'date') + '</div>'
      + '<button class="btn btn-primary btn-sm" id="pn-add">' + esc(lt('add')) + '</button>'
      + listWrap(lt('pension'), pens, (pens.length ? pens.map((p) => rowHtml('award', 'gold', '<strong>' + esc(p.person_name) + '</strong>', esc(fmtMoney(p.monthly_received || 0)) + '/month',
        '<button class="btn btn-sm btn-danger" data-pn-del="' + p.id + '">' + esc(lt('del')) + '</button>')
        + '<div style="display:flex;gap:10px;align-items:flex-end;padding:2px 6px 12px;flex-wrap:wrap"><div class="field" style="flex:1;min-width:140px;margin:0"><label>' + esc(lt('month')) + '</label><input type="month" data-pn-m="' + p.id + '"></div>'
        + '<button class="btn btn-sm btn-outline" data-pn-check="' + p.id + '">' + esc(lt('check')) + '</button></div>').join('') : emptyCta('award', 'gold'))), pens.length, 'award', 'gold');
    html += card(lt('expAll'), '', '<button class="btn btn-sm btn-outline" id="exp-go">' + esc(lt('expAll')) + '</button><div id="exp-out"></div>', undefined, 'calendar', 'slate');
    box.innerHTML = html;
    const bind = (id, fn) => { const el = box.querySelector('#' + id); if (el) el.onclick = fn; };
    const toastErr = (e) => toast(e.message);
    bind('cs-add', async () => { try { await post('/api/v2/govt/cases', { case_number: val('cs-no'), court: val('cs-court'), next_hearing: val('cs-hear') || null, lawyer: val('cs-law'), fees_paid: val('cs-fee') ? Number(val('cs-fee')) : null }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('ld-add', async () => { try { await post('/api/v2/govt/land', { kind: box.querySelector('#ld-kind').value, plot_no: val('ld-plot'), mouza: val('ld-mouza'), holding_no: val('ld-hold'), tax_year: val('ld-year'), amount_paid: val('ld-amt') ? Number(val('ld-amt')) : null, due_date: val('ld-due') || null }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('ap-add', async () => { try { await post('/api/v2/govt/applications', { service_type: box.querySelector('#ap-svc').value, ref_number: val('ap-ref'), applied_date: val('ap-date') || null }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('cm-add', async () => { try { await post('/api/v2/govt/complaints', { channel: box.querySelector('#cm-ch').value, subject: val('cm-subj'), tracking_no: val('cm-tr'), draft: val('cm-draft') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('vh-add', async () => { try { await post('/api/v2/govt/vehicles', { reg_no: val('vh-reg'), vehicle_type: val('vh-type'), fitness_expiry: val('vh-fit') || null, tax_token_expiry: val('vh-tax') || null, owner_name: val('vh-owner') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('vh-exp', async () => { try { const r = await api('/api/v2/govt/vehicles/expiring'); box.querySelector('#vh-out').innerHTML = r.items.map((v) => '<p>' + esc(v.reg_no) + ' — ' + esc(v.fitness_expiry || '') + '</p>').join('') || emptyCta('truck', 'amber'); } catch (e) { toastErr(e); } });
    bind('fm-add', async () => { try { await post('/api/v2/govt/family-records', { record_type: box.querySelector('#fm-type').value, person_name: val('fm-person'), record_date: val('fm-date') || null, ref_number: val('fm-ref') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('ex-add', async () => { try { await post('/api/v2/govt/expat', { country: val('ex-country'), bmet_reg_no: val('ex-bmet') }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('pn-add', async () => { try { await post('/api/v2/govt/pension', { person_name: val('pn-name'), service_years: val('pn-years') ? Number(val('pn-years')) : null, last_basic_pay: val('pn-basic') ? Number(val('pn-basic')) : null, monthly_received: val('pn-month') ? Number(val('pn-month')) : null, life_verification_date: val('pn-lv') || null }); toast(lt('saved')); renderAll(); } catch (e) { toastErr(e); } });
    bind('vk-show', async () => {
      try {
        const r = await api('/api/v2/govt/visa/kit?country=' + encodeURIComponent(val('vk-country')) + '&purpose=' + encodeURIComponent(box.querySelector('#vk-purpose').value));
        const portal = r.official_portal || {};
        const list = r.checklist_en || r.checklist || [];
        const all = r.all_portals || [];
        box.querySelector('#vk-out').innerHTML = '<div class="crd"><div class="crd-body">'
          + (portal.portal ? '<p><b>' + esc(lt('portal')) + ':</b> <a href="' + esc(portal.portal) + '" target="_blank" rel="noopener">' + esc(portal.portal) + '</a></p>' : '<p class="muted">' + esc(LANG === 'bn' ? 'এই দেশের জন্য যাচাইকৃত অফিসিয়াল পোর্টাল নেই — নিচের তালিকা থেকে অফিসিয়াল সাইটে যাচাই করুন।' : 'No verified official portal for this country — verify on an official site from the list below.') + '</p>')
          + '<p><b>' + esc(lt('checklist')) + ':</b></p><ul>' + (Array.isArray(list) ? list : []).map((c) => '<li>' + esc(c) + '</li>').join('') + '</ul>'
          + (all.length ? '<p><b>' + esc(LANG === 'bn' ? 'যাচাইকৃত পোর্টালসমূহ' : 'Verified portals') + ':</b></p><ul>' + all.map((p) => '<li>' + esc(p.country || '') + ' — <a href="' + esc(p.portal || p.url || '#') + '" target="_blank" rel="noopener">' + esc(p.portal || p.url || '') + '</a></li>').join('') + '</ul>' : '')
          + '</div></div>';
      } catch (e) { toastErr(e); }
    });
    bind('vk-start', async () => {
      try {
        const r = await post('/api/v2/govt/visa/kit/start', { country: val('vk-country'), purpose: box.querySelector('#vk-purpose').value, fee: val('vk-fee') ? Number(val('vk-fee')) : null });
        toast(lt('saved') + ' — ' + (LANG === 'bn' ? 'খসড়া মাত্র, জমা দেওয়া হয়নি।' : 'Draft only, NOT submitted.'));
        if (r && r.notes) box.querySelector('#vk-out').innerHTML = '<p class="muted">' + esc(Array.isArray(r.notes) ? r.notes.join(' ') : r.notes) + '</p>';
      } catch (e) { toastErr(e); }
    });
    box.querySelectorAll('[data-ld-draft]').forEach((b) => b.onclick = async () => {
      const amt = prompt(lt('amtDue'));
      if (amt === null) return;
      const yrs = prompt(lt('yearsDue'));
      if (yrs === null) return;
      try { const r = await post('/api/v2/govt/land/' + b.dataset.ldDraft + '/payment-draft', { amount_due: Number(amt), years_due: Number(yrs) }); toast(lt('saved') + (r && r.run_at ? ' — ' + r.run_at : '')); renderAll(); } catch (e) { toastErr(e); }
    });
    box.querySelectorAll('[data-ld-rem]').forEach((b) => b.onclick = async () => { try { const r = await post('/api/v2/govt/land/' + b.dataset.ldRem + '/remind', {}); toast(lt('saved') + ' — ' + (r.run_at || '')); } catch (e) { toastErr(e); } });
    bind('exp-go', async () => { try { const r = await api('/api/v2/govt/expiring'); box.querySelector('#exp-out').innerHTML = '<p>' + esc(JSON.stringify(r.documents)) + '</p><p>' + esc(JSON.stringify(r.vehicles)) + '</p>'; } catch (e) { toastErr(e); } });
    const delBind = (attr, path) => box.querySelectorAll('[' + attr + ']').forEach((b) => b.onclick = async () => { if (!confirm(lt('del') + '?')) return; try { await del(path + b.getAttribute(attr)); renderAll(); } catch (e) { toastErr(e); } });
    delBind('data-cs-del', '/api/v2/govt/cases/');
    delBind('data-ld-del', '/api/v2/govt/land/');
    delBind('data-ap-del', '/api/v2/govt/applications/');
    delBind('data-cm-del', '/api/v2/govt/complaints/');
    delBind('data-vh-del', '/api/v2/govt/vehicles/');
    delBind('data-fm-del', '/api/v2/govt/family-records/');
    delBind('data-ex-del', '/api/v2/govt/expat/');
    delBind('data-pn-del', '/api/v2/govt/pension/');
    box.querySelectorAll('[data-cs-rem]').forEach((b) => b.onclick = async () => { try { const r = await post('/api/v2/govt/cases/' + b.dataset.csRem + '/remind', {}); toast(lt('saved') + ' — ' + r.run_at); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-vh-rem]').forEach((b) => b.onclick = async () => { try { const r = await post('/api/v2/govt/vehicles/' + b.dataset.vhRem + '/remind', {}); toast(lt('saved') + ' — ' + r.run_at); } catch (e) { toastErr(e); } });
    box.querySelectorAll('[data-pn-check]').forEach((b) => b.onclick = async () => { const id = b.dataset.pnCheck; try { await post('/api/v2/govt/pension/' + id + '/checks', { month: box.querySelector('[data-pn-m="' + id + '"]').value, received: true }); toast(lt('saved')); } catch (e) { toastErr(e); } });
  }
  await renderAll();
};
