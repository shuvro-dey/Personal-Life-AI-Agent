'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["family"] = {
  group_bn: "পরিবার", group_en: "Family",
  title_bn: "পরিবার ও সম্পর্ক", title_en: "Family & Relationships", icon: "👨‍👩‍👧",
  render: async function () {
    const L = {
      bn: {
        title: "পরিবার ও সম্পর্ক", sub: "পরিচিতি, জন্মদিন, উপহার, পারিবারিক ক্যালেন্ডার, শুভেচ্ছা কার্ড ও শেয়ার করা তালিকা।",
        contacts: "পরিচিতি", name: "নাম", relation: "সম্পর্ক", phone: "ফোন (আপনি যা লিখবেন)", birthday: "জন্মদিন",
        anniversary: "বিবাহবার্ষিকী", notes: "নোট", emergency: "জরুরি যোগাযোগ", lastContact: "শেষ যোগাযোগ",
        add: "যোগ করুন", save: "সংরক্ষণ করুন", del: "মুছুন", edit: "সম্পাদনা", cancel: "বাতিল",
        upcoming: "আগামী ৩০ দিনে বিশেষ দিন", daysLeft: "দিন বাকি", none: "এখনো কিছু নেই।",
        gifts: "উপহারের ধারণা", occasion: "উপলক্ষ", idea: "ধারণা", budget: "বাজেট (৳)", status: "অবস্থা",
        ideaSt: "ধারণা", bought: "কেনা হয়েছে", given: "দেওয়া হয়েছে",
        events: "পারিবারিক ক্যালেন্ডার", evTitle: "অনুষ্ঠানের নাম", evDate: "তারিখ", evTime: "সময় (HH:MM)",
        cards: "শুভেচ্ছা কার্ড (খসড়া)", cardKind: "ধরন", cardMsg: "বার্তা (খালি রাখলে টেমপ্লেট বসবে)",
        cardNote: "কার্ডগুলো শুধু খসড়া — এখান থেকে কাউকে কিছু পাঠানো হয় না।",
        lists: "শেয়ার করা তালিকা", listTitle: "তালিকার নাম", items: "আইটেম", share: "গ্রুপের সাথে শেয়ার",
        shareNote: "শুধু আপনার নিজের গ্রুপের সাথে শেয়ার করা যায়।", sharedWith: "শেয়ার করা হয়েছে",
        unshare: "শেয়ার বাতিল", addItem: "আইটেম যোগ", itemPh: "আইটেম লিখুন",
        saved: "সংরক্ষণ হয়েছে", deleted: "মুছে ফেলা হয়েছে", confirmDel: "মুছে ফেলবেন?",
        relMother: "মা", relFather: "বাবা", relSpouse: "স্বামী/স্ত্রী", relPartner: "সঙ্গী",
        relSon: "ছেলে", relDaughter: "মেয়ে", relBrother: "ভাই", relSister: "বোন",
        relGrandparent: "দাদা/দাদি/নানা/নানি", relGrandchild: "নাতি/নাতনি", relUncle: "চাচা/মামা",
        relAunt: "চাচি/মামি", relCousin: "চাচাতো/মামাতো ভাইবোন", relFriend: "বন্ধু",
        relTeacher: "শিক্ষক", relNeighbour: "প্রতিবেশী", relOther: "অন্যান্য",
        kBirthday: "জন্মদিন", kAnniversary: "বিবাহবার্ষিকী", kEid: "ঈদ", kLove: "ভালোবাসা",
        kThankyou: "ধন্যবাদ", kApology: "দুঃখিত", loading: "লোড হচ্ছে…"
      },
      en: {
        title: "Family & Relationships", sub: "Contacts, birthdays, gifts, family calendar, greeting cards and shared lists.",
        contacts: "Contacts", name: "Name", relation: "Relation", phone: "Phone (what you enter)", birthday: "Birthday",
        anniversary: "Anniversary", notes: "Notes", emergency: "Emergency contact", lastContact: "Last contact",
        add: "Add", save: "Save", del: "Delete", edit: "Edit", cancel: "Cancel",
        upcoming: "Special days in the next 30 days", daysLeft: "days left", none: "Nothing here yet.",
        gifts: "Gift ideas", occasion: "Occasion", idea: "Idea", budget: "Budget (৳)", status: "Status",
        ideaSt: "Idea", bought: "Bought", given: "Given",
        events: "Family calendar", evTitle: "Event name", evDate: "Date", evTime: "Time (HH:MM)",
        cards: "Greeting cards (drafts)", cardKind: "Type", cardMsg: "Message (leave empty for a template)",
        cardNote: "Cards are drafts only — nothing is sent to anyone from here.",
        lists: "Shared lists", listTitle: "List name", items: "Items", share: "Share with a group",
        shareNote: "You can only share with a group you own.", sharedWith: "Shared with",
        unshare: "Unshare", addItem: "Add item", itemPh: "Write an item",
        saved: "Saved", deleted: "Deleted", confirmDel: "Delete this?",
        relMother: "Mother", relFather: "Father", relSpouse: "Spouse", relPartner: "Partner",
        relSon: "Son", relDaughter: "Daughter", relBrother: "Brother", relSister: "Sister",
        relGrandparent: "Grandparent", relGrandchild: "Grandchild", relUncle: "Uncle",
        relAunt: "Aunt", relCousin: "Cousin", relFriend: "Friend",
        relTeacher: "Teacher", relNeighbour: "Neighbour", relOther: "Other",
        kBirthday: "Birthday", kAnniversary: "Anniversary", kEid: "Eid", kLove: "Love",
        kThankyou: "Thank you", kApology: "Sorry", loading: "Loading…"
      }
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
    const relLabel = (r) => lt('rel' + r.charAt(0).toUpperCase() + r.slice(1));
    const view = document.querySelector('#view');
    view.innerHTML = '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p><p class="empty">' + esc(lt('loading')) + '</p>';
    const RELS = ['mother','father','spouse','partner','son','daughter','brother','sister','grandparent','grandchild','uncle','aunt','cousin','friend','teacher','neighbour','other'];
    const KINDS = ['birthday','anniversary','eid','love','thankyou','apology'];
    const kindLabel = (k) => lt('k' + k.charAt(0).toUpperCase() + k.slice(1));
    let contacts = [], gifts = [], events = [], cards = [], lists = [], groups = [];
    const reloadAll = async () => {
      contacts = (await api('/api/v2/family/contacts')).items || [];
      gifts = (await api('/api/v2/family/gifts')).items || [];
      events = (await api('/api/v2/family/events')).items || [];
      cards = (await api('/api/v2/family/cards')).items || [];
      lists = (await api('/api/v2/family/lists')).items || [];
      try { groups = (await api('/api/groups')).groups || (await api('/api/groups')) || []; } catch (e) { groups = []; }
      if (!Array.isArray(groups)) groups = groups.groups || [];
    };
    const contactName = (id) => (contacts.find((c) => c.id === id) || {}).name || '—';
    const contactOpts = () => '<option value="">—</option>' + contacts.map((c) => '<option value="' + c.id + '">' + esc(c.name) + '</option>').join('');
    try {
      await reloadAll();
      const upcoming = (await api('/api/v2/family/upcoming')).items || [];
      let html = '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>';

      html += crdOpen('calendar', lt('upcoming'), null, upcoming.length, 'teal')
        + (upcoming.length ? upcoming.map((u) => '<div class="crd-row">' + ckTile('calendar', 'teal') + '<div class="crd-row-main"><strong>' + esc(u.name) + '</strong> — '
          + esc(kindLabel(u.kind)) + ' · ' + esc(u.next_date) + '</div><div class="crd-row-side">' + ckChip(u.days_left + ' ' + lt('daysLeft'), u.days_left <= 7 ? 'warn' : 'neutral') + '</div></div>').join('')
          : ckEmpty('calendar', lt('none'), '', 'teal')) + crdClose;

      html += crdOpen('users', lt('contacts'), null, contacts.length, 'teal')
        + '<div class="field-row"><div class="field"><label>' + esc(lt('name')) + '</label><input id="f-name"></div>'
        + '<div class="field"><label>' + esc(lt('relation')) + '</label><select id="f-rel">'
        + RELS.map((r) => '<option value="' + r + '">' + esc(relLabel(r)) + '</option>').join('') + '</select></div></div>'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('phone')) + '</label><input id="f-phone" placeholder="+8801XXXXXXXXX"></div>'
        + '<div class="field"><label>' + esc(lt('birthday')) + '</label><input id="f-bday" type="date"></div>'
        + '<div class="field"><label>' + esc(lt('anniversary')) + '</label><input id="f-anni" type="date"></div></div>'
        + '<div class="field"><label>' + esc(lt('notes')) + '</label><input id="f-notes"></div>'
        + '<label class="switch"><input type="checkbox" id="f-emg"><span class="switch-track" aria-hidden="true"></span><span class="switch-label">' + esc(lt('emergency')) + '</span></label>'
        + '<button class="btn btn-primary" id="f-add-contact">' + esc(lt('add')) + '</button>'
        + '<div id="f-contact-list" style="margin-top:16px"></div>' + crdClose;

      html += crdOpen('gift', lt('gifts'), null, gifts.length, 'teal')
        + '<div class="field-row"><div class="field"><label>' + esc(lt('contacts')) + '</label><select id="f-g-contact">' + contactOpts() + '</select></div>'
        + '<div class="field"><label>' + esc(lt('occasion')) + '</label><input id="f-g-occ" placeholder="birthday / eid"></div>'
        + '<div class="field"><label>' + esc(lt('budget')) + '</label><input id="f-g-budget" type="number" min="0"></div></div>'
        + '<div class="field"><label>' + esc(lt('idea')) + '</label><input id="f-g-idea"></div>'
        + '<button class="btn btn-primary" id="f-add-gift">' + esc(lt('add')) + '</button>'
        + '<div id="f-gift-list" style="margin-top:16px"></div>' + crdClose;

      html += crdOpen('calendar', lt('events'), null, events.length, 'teal')
        + '<div class="field-row"><div class="field"><label>' + esc(lt('evTitle')) + '</label><input id="f-e-title"></div>'
        + '<div class="field"><label>' + esc(lt('evDate')) + '</label><input id="f-e-date" type="date"></div>'
        + '<div class="field"><label>' + esc(lt('evTime')) + '</label><input id="f-e-time" placeholder="18:00"></div></div>'
        + '<button class="btn btn-primary" id="f-add-event">' + esc(lt('add')) + '</button>'
        + '<div id="f-event-list" style="margin-top:16px"></div>' + crdClose;

      html += crdOpen('mail', lt('cards'), lt('cardNote'), cards.length, 'teal')
        + '<div class="field-row"><div class="field"><label>' + esc(lt('contacts')) + '</label><select id="f-c-contact">' + contactOpts() + '</select></div>'
        + '<div class="field"><label>' + esc(lt('cardKind')) + '</label><select id="f-c-kind">'
        + KINDS.map((k) => '<option value="' + k + '">' + esc(kindLabel(k)) + '</option>').join('') + '</select></div></div>'
        + '<div class="field"><label>' + esc(lt('cardMsg')) + '</label><textarea id="f-c-msg"></textarea></div>'
        + '<button class="btn btn-primary" id="f-add-card">' + esc(lt('add')) + '</button>'
        + '<div id="f-card-list" style="margin-top:16px"></div>' + crdClose;

      html += crdOpen('list', lt('lists'), lt('shareNote'), lists.length, 'teal')
        + '<div class="field-row"><div class="field"><input id="f-l-title" placeholder="' + esc(lt('listTitle')) + '"></div>'
        + '<button class="btn btn-primary" id="f-add-list">' + esc(lt('add')) + '</button></div>'
        + '<div id="f-list-list" style="margin-top:16px"></div>' + crdClose;

      view.innerHTML = html;

      const renderContacts = () => {
        const el = document.querySelector('#f-contact-list');
        el.innerHTML = contacts.length ? contacts.map((c) => '<div class="crd-row">' + ckTile('user', c.emergency ? 'rose' : 'teal') + '<div class="crd-row-main"><strong>' + esc(c.name) + '</strong>'
          + (c.emergency ? ' ' + ckChip(lt('emergency'), 'danger') : '') + ' · ' + esc(relLabel(c.relation))
          + (c.phone ? ' · ' + esc(c.phone) : '')
          + (c.birthday ? '<br><small class="muted">' + esc(lt('birthday')) + ': ' + esc(c.birthday) + '</small>' : '')
          + (c.anniversary ? ' <small class="muted">' + esc(lt('anniversary')) + ': ' + esc(c.anniversary) + '</small>' : '')
          + (c.notes ? '<br><small>' + esc(c.notes) + '</small>' : '')
          + '</div><button class="btn btn-sm btn-danger" data-delcontact="' + c.id + '">' + esc(lt('del')) + '</button></div>').join('')
          : ckEmpty('users', lt('none'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'f-name\').focus()">' + esc(lt('add')) + '</button>', 'teal');
      };
      const renderGifts = () => {
        const el = document.querySelector('#f-gift-list');
        el.innerHTML = gifts.length ? gifts.map((g) => '<div class="crd-row">' + ckTile('gift', 'teal') + '<div class="crd-row-main"><strong>' + esc(g.idea) + '</strong> — '
          + esc(contactName(g.contact_id)) + ' · ' + esc(g.occasion)
          + (g.budget != null ? ' · ৳' + esc(String(g.budget)) : '')
          + ' ' + ckChip(g.status, g.status === 'given' ? 'ok' : g.status === 'bought' ? 'info' : 'neutral') + '</div>'
          + '<button class="btn btn-sm btn-outline" data-giftstatus="' + g.id + '" data-cur="' + g.status + '">'
          + (g.status === 'idea' ? esc(lt('bought')) : g.status === 'bought' ? esc(lt('given')) : '✓') + '</button>'
          + '<button class="btn btn-sm btn-danger" data-delgift="' + g.id + '">' + esc(lt('del')) + '</button></div>').join('')
          : ckEmpty('gift', lt('none'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'f-g-idea\').focus()">' + esc(lt('add')) + '</button>', 'teal');
      };
      const renderEvents = () => {
        const el = document.querySelector('#f-event-list');
        el.innerHTML = events.length ? events.map((ev) => '<div class="crd-row">' + ckTile('calendar', 'teal') + '<div class="crd-row-main"><strong>' + esc(ev.title) + '</strong> · '
          + esc(ev.event_date) + (ev.event_time ? ' ' + esc(ev.event_time) : '')
          + (ev.notes ? '<br><small>' + esc(ev.notes) + '</small>' : '') + '</div>'
          + '<button class="btn btn-sm btn-danger" data-delevent="' + ev.id + '">' + esc(lt('del')) + '</button></div>').join('')
          : ckEmpty('calendar', lt('none'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'f-e-title\').focus()">' + esc(lt('add')) + '</button>', 'teal');
      };
      const renderCards = () => {
        const el = document.querySelector('#f-card-list');
        el.innerHTML = cards.length ? cards.map((c) => '<div class="crd-row">' + ckTile('mail', 'teal') + '<div class="crd-row-main"><strong>' + esc(kindLabel(c.kind)) + '</strong>'
          + (c.contact_id ? ' — ' + esc(contactName(c.contact_id)) : '') + '<br>' + esc(c.message) + '</div>'
          + '<button class="btn btn-sm btn-danger" data-delcard="' + c.id + '">' + esc(lt('del')) + '</button></div>').join('')
          : ckEmpty('mail', lt('none'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'f-c-msg\').focus()">' + esc(lt('add')) + '</button>', 'teal');
      };
      const renderLists = () => {
        const el = document.querySelector('#f-list-list');
        el.innerHTML = lists.length ? lists.map((l) => '<div class="crd-row">' + ckTile('list', 'teal') + '<div class="crd-row-main"><strong>' + esc(l.title) + '</strong>'
          + ' · ' + l.item_count + ' ' + esc(lt('items'))
          + (l.share_count ? ' · ' + esc(lt('sharedWith')) + ' ' + l.share_count : '') + '</div>'
          + '<button class="btn btn-sm btn-primary" data-openlist="' + l.id + '">' + esc(lt('items')) + '</button>'
          + '<button class="btn btn-sm btn-danger" data-dellist="' + l.id + '">' + esc(lt('del')) + '</button></div>').join('')
          : ckEmpty('list', lt('none'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'f-l-title\').focus()">' + esc(lt('add')) + '</button>', 'teal');
      };
      renderContacts(); renderGifts(); renderEvents(); renderCards(); renderLists();

      document.querySelector('#f-add-contact').onclick = async () => {
        try {
          await api('/api/v2/family/contacts', { method: 'POST', body: JSON.stringify({
            name: document.querySelector('#f-name').value,
            relation: document.querySelector('#f-rel').value,
            phone: document.querySelector('#f-phone').value,
            birthday: document.querySelector('#f-bday').value || null,
            anniversary: document.querySelector('#f-anni').value || null,
            notes: document.querySelector('#f-notes').value,
            emergency: document.querySelector('#f-emg').checked }) });
          toast(lt('saved')); await reloadAll(); renderContacts(); renderGifts(); renderCards();
          document.querySelector('#f-g-contact').innerHTML = contactOpts();
          document.querySelector('#f-c-contact').innerHTML = contactOpts();
        } catch (e) { toast(e.message); }
      };
      document.querySelector('#f-add-gift').onclick = async () => {
        try {
          const cid = document.querySelector('#f-g-contact').value;
          await api('/api/v2/family/gifts', { method: 'POST', body: JSON.stringify({
            contact_id: cid ? Number(cid) : null,
            occasion: document.querySelector('#f-g-occ').value,
            idea: document.querySelector('#f-g-idea').value,
            budget: document.querySelector('#f-g-budget').value || null }) });
          toast(lt('saved')); gifts = (await api('/api/v2/family/gifts')).items || []; renderGifts();
        } catch (e) { toast(e.message); }
      };
      document.querySelector('#f-add-event').onclick = async () => {
        try {
          await api('/api/v2/family/events', { method: 'POST', body: JSON.stringify({
            title: document.querySelector('#f-e-title').value,
            event_date: document.querySelector('#f-e-date').value,
            event_time: document.querySelector('#f-e-time').value || null }) });
          toast(lt('saved')); events = (await api('/api/v2/family/events')).items || []; renderEvents();
        } catch (e) { toast(e.message); }
      };
      document.querySelector('#f-add-card').onclick = async () => {
        try {
          const cid = document.querySelector('#f-c-contact').value;
          await api('/api/v2/family/cards', { method: 'POST', body: JSON.stringify({
            contact_id: cid ? Number(cid) : null,
            kind: document.querySelector('#f-c-kind').value,
            message: document.querySelector('#f-c-msg').value }) });
          toast(lt('saved')); cards = (await api('/api/v2/family/cards')).items || []; renderCards();
          document.querySelector('#f-c-msg').value = '';
        } catch (e) { toast(e.message); }
      };
      document.querySelector('#f-add-list').onclick = async () => {
        try {
          await api('/api/v2/family/lists', { method: 'POST', body: JSON.stringify({ title: document.querySelector('#f-l-title').value }) });
          toast(lt('saved')); lists = (await api('/api/v2/family/lists')).items || []; renderLists();
          document.querySelector('#f-l-title').value = '';
        } catch (e) { toast(e.message); }
      };

      view.onclick = async (e) => {
        const dc = e.target.closest('[data-delcontact]');
        const dg = e.target.closest('[data-delgift]');
        const gs = e.target.closest('[data-giftstatus]');
        const de = e.target.closest('[data-delevent]');
        const dk = e.target.closest('[data-delcard]');
        const dl = e.target.closest('[data-dellist]');
        const ol = e.target.closest('[data-openlist]');
        try {
          if (dc) {
            if (!confirm(lt('confirmDel'))) return;
            await api('/api/v2/family/contacts/' + dc.dataset.delcontact, { method: 'DELETE' });
            toast(lt('deleted')); await reloadAll(); renderContacts(); renderGifts(); renderCards();
          } else if (dg) {
            if (!confirm(lt('confirmDel'))) return;
            await api('/api/v2/family/gifts/' + dg.dataset.delgift, { method: 'DELETE' });
            toast(lt('deleted')); gifts = (await api('/api/v2/family/gifts')).items || []; renderGifts();
          } else if (gs) {
            const next = gs.dataset.cur === 'idea' ? 'bought' : gs.dataset.cur === 'bought' ? 'given' : 'idea';
            const g = gifts.find((x) => String(x.id) === gs.dataset.giftstatus);
            await api('/api/v2/family/gifts/' + gs.dataset.giftstatus, { method: 'PUT', body: JSON.stringify({
              contact_id: g.contact_id, occasion: g.occasion, idea: g.idea, budget: g.budget, status: next }) });
            gifts = (await api('/api/v2/family/gifts')).items || []; renderGifts();
          } else if (de) {
            if (!confirm(lt('confirmDel'))) return;
            await api('/api/v2/family/events/' + de.dataset.delevent, { method: 'DELETE' });
            toast(lt('deleted')); events = (await api('/api/v2/family/events')).items || []; renderEvents();
          } else if (dk) {
            if (!confirm(lt('confirmDel'))) return;
            await api('/api/v2/family/cards/' + dk.dataset.delcard, { method: 'DELETE' });
            toast(lt('deleted')); cards = (await api('/api/v2/family/cards')).items || []; renderCards();
          } else if (dl) {
            if (!confirm(lt('confirmDel'))) return;
            await api('/api/v2/family/lists/' + dl.dataset.dellist, { method: 'DELETE' });
            toast(lt('deleted')); lists = (await api('/api/v2/family/lists')).items || []; renderLists();
          } else if (ol) {
            const lid = ol.dataset.openlist;
            const d = await api('/api/v2/family/lists/' + lid);
            const l = d.item;
            const myGroups = groups.filter((g) => g.owner_id === (currentUser && currentUser.id));
            openModal('<h2>' + esc(l.title) + '</h2>'
              + '<div id="m-items">' + (l.items || []).map((it) => '<div class="crd-row"><div class="crd-row-main">' + (it.done ? '✅ ' : '') + esc(it.text) + '</div>'
                + '<button class="btn btn-sm btn-outline" data-toggleitem="' + it.id + '">' + (it.done ? '↩' : '✓') + '</button>'
                + '<button class="btn btn-sm btn-danger" data-delitem="' + it.id + '">✕</button></div>').join('') + '</div>'
              + '<div class="field-row" style="margin-top:12px"><div class="field"><input id="m-new-item" placeholder="' + esc(lt('itemPh')) + '"></div>'
              + '<button class="btn btn-primary" id="m-add-item">' + esc(lt('addItem')) + '</button></div>'
              + '<div class="field"><label>' + esc(lt('share')) + '</label><select id="m-share-group">'
              + myGroups.map((g) => '<option value="' + g.id + '">' + esc(g.name) + '</option>').join('') + '</select></div>'
              + '<button class="btn btn-outline" id="m-share-btn">' + esc(lt('share')) + '</button>'
              + '<div style="margin-top:8px">' + (l.shares || []).map((s) => '<span class="chip">' + esc(s.group_name)
                + ' <a href="#" data-unshare="' + s.group_id + '">✕</a></span>').join('') + '</div>'
              + '<div style="margin-top:16px;text-align:right"><button class="btn btn-outline" onclick="closeModal()">' + esc(lt('cancel')) + '</button></div>');
            const refreshModal = async () => { closeModal(); const dd = await api('/api/v2/family/lists/' + lid); lists = (await api('/api/v2/family/lists')).items || []; renderLists(); };
            document.querySelector('#m-add-item').onclick = async () => {
              try {
                await api('/api/v2/family/lists/' + lid + '/items', { method: 'POST', body: JSON.stringify({ text: document.querySelector('#m-new-item').value }) });
                const dd = await api('/api/v2/family/lists/' + lid);
                document.querySelector('#m-items').innerHTML = (dd.item.items || []).map((it) => '<div class="crd-row"><div class="crd-row-main">' + (it.done ? '✅ ' : '') + esc(it.text) + '</div>'
                  + '<button class="btn btn-sm btn-outline" data-toggleitem="' + it.id + '">' + (it.done ? '↩' : '✓') + '</button>'
                  + '<button class="btn btn-sm btn-danger" data-delitem="' + it.id + '">✕</button></div>').join('');
              } catch (err) { toast(err.message); }
            };
            document.querySelector('#m-share-btn').onclick = async () => {
              try {
                await api('/api/v2/family/lists/' + lid + '/share', { method: 'POST', body: JSON.stringify({ group_id: Number(document.querySelector('#m-share-group').value) }) });
                toast(lt('saved')); await refreshModal();
              } catch (err) { toast(err.message); }
            };
            document.querySelector('.modal').addEventListener('click', async (ev) => {
              const tg = ev.target.closest('[data-toggleitem]');
              const di2 = ev.target.closest('[data-delitem]');
              const us = ev.target.closest('[data-unshare]');
              try {
                if (tg) {
                  const it = l.items.find((x) => String(x.id) === tg.dataset.toggleitem);
                  await api('/api/v2/family/lists/' + lid + '/items/' + tg.dataset.toggleitem, { method: 'PUT', body: JSON.stringify({ done: !it.done }) });
                  await refreshModal();
                } else if (di2) {
                  await api('/api/v2/family/lists/' + lid + '/items/' + di2.dataset.delitem, { method: 'DELETE' });
                  await refreshModal();
                } else if (us) {
                  ev.preventDefault();
                  await api('/api/v2/family/lists/' + lid + '/share/' + us.dataset.unshare, { method: 'DELETE' });
                  await refreshModal();
                }
              } catch (err) { toast(err.message); }
            });
          }
        } catch (err) { toast(err.message); }
      };
      async function loadV3() {
        const L3 = {
          bn: { v3: "আরও — ঝগড়া, বিয়ে, স্কুল, ভ্রমণ ও স্মৃতি", conflicts: "ঝগড়া মেটানো ও নিরপেক্ষ পরামর্শ", person: "কার সঙ্গে", situation: "পরিস্থিতি", advice: "নিরপেক্ষ পরামর্শ চান", weddings: "বিয়ের পরিকল্পনা", wedTitle: "বিয়ের নাম", wedDate: "তারিখ", venue: "ভেন্যু", budget: "বাজেট", network: "নতুন পরিচয় ও নেটওয়ার্কিং", name: "নাম", metAt: "কোথায় দেখা", decisions: "পরিবারের আর্থিক সিদ্ধান্ত", decTitle: "সিদ্ধান্তের বিষয়", options: "বিকল্প (কমা দিয়ে)", school: "সন্তানের স্কুল ও শিক্ষক", child: "সন্তানের নাম", teacher: "শিক্ষক", msg: "বার্তা", reply: "উত্তর লিখুন", replyKind: "উত্তরের ধরন", neighbours: "প্রতিবেশী ও নতুন বাসা", newArea: "নতুন এলাকা", moves: "বাসা বদল", trips: "বন্ধুদের সঙ্গে ভ্রমণ", dest: "গন্তব্য", guides: "সামাজিক অনুষ্ঠানের গাইড", evTitle: "অনুষ্ঠানের নাম", childFriends: "সন্তানের বন্ধু", friendName: "বন্ধুর নাম", albums: "পরিবারের ছবি ও স্মৃতি অ্যালবাম", albumTitle: "অ্যালবামের নাম", talents: "সন্তানের প্রতিভা", talent: "প্রতিভা", save: "সংরক্ষণ করুন", del: "মুছুন", empty: "এখনো কিছু নেই।", saved: "সংরক্ষণ হয়েছে", draft: "খসড়া দেখুন",
            note: "⚠️ কোনো বার্তাই এখান থেকে পাঠানো হয় না — খসড়া বানিয়ে অনুমোদনের পর আপনি নিজে পাঠাবেন। হোয়াটসঅ্যাপ গ্রুপ কখনো পড়া হয় না।" },
          en: { v3: "More — conflicts, weddings, school, trips & memories", conflicts: "Conflict resolution & neutral advice", person: "With whom", situation: "Situation", advice: "Get neutral advice", weddings: "Wedding planner", wedTitle: "Wedding name", wedDate: "Date", venue: "Venue", budget: "Budget", network: "New people & networking", name: "Name", metAt: "Where you met", decisions: "Family financial decisions", decTitle: "Decision topic", options: "Options (comma separated)", school: "Child's school & teacher", child: "Child's name", teacher: "Teacher", msg: "Message", reply: "Write reply", replyKind: "Reply kind", neighbours: "Neighbours & new home", newArea: "New area", moves: "Moving home", trips: "Friends trip planner", dest: "Destination", guides: "Social event guide", evTitle: "Event name", childFriends: "Child's friends", friendName: "Friend's name", albums: "Family photo & memory album", albumTitle: "Album name", talents: "Child's talent", talent: "Talent", save: "Save", del: "Delete", empty: "Nothing here yet.", saved: "Saved", draft: "Show draft",
            note: "⚠️ No message is ever sent from here — drafts are made for your approval and you send them yourself. WhatsApp groups are never read." }
        };
        const t3 = (k) => (L3[LANG] || L3.en)[k] || k;
        const v3 = document.createElement('div');
        v3.id = 'v3';
        view.appendChild(v3);
        const sec = (ic, title, inner) => crdOpen(ic || 'users', title, null, null, 'teal') + inner + crdClose;
        const fld = (label, inner) => '<div class="field"><label>' + esc(label) + '</label>' + inner + '</div>';
        const inp = (id, ph) => '<input id="' + id + '" placeholder="' + esc(ph || '') + '">';
        const btn = (id, label) => '<button class="btn btn-primary" id="' + id + '">' + esc(label) + '</button>';
        let html = '<div class="crd-band"><h2>' + esc(t3('v3')) + '</h2></div><p class="muted">' + esc(t3('note')) + '</p>';
        html += sec('shield', t3('conflicts'), '<div class="field-row">' + fld(t3('person'), inp('v3-cf-person')) + fld(t3('situation'), inp('v3-cf-sit')) + '</div>' + btn('v3-cf-add', t3('save')) + ' ' + btn('v3-cf-adv', t3('advice')) + '<div id="v3-cf-list" style="margin-top:12px"></div>');
        html += sec('heart', t3('weddings'), '<div class="field-row">' + fld(t3('wedTitle'), inp('v3-wd-title')) + fld(t3('wedDate'), inp('v3-wd-date', '2026-12-20')) + fld(t3('venue'), inp('v3-wd-venue')) + fld(t3('budget'), inp('v3-wd-budget')) + '</div>' + btn('v3-wd-add', t3('save')) + '<div id="v3-wd-list" style="margin-top:12px"></div>');
        html += sec('users', t3('network'), '<div class="field-row">' + fld(t3('name'), inp('v3-nw-name')) + fld(t3('metAt'), inp('v3-nw-met')) + '</div>' + btn('v3-nw-add', t3('save')) + '<div id="v3-nw-list" style="margin-top:12px"></div>');
        html += sec('money', t3('decisions'), '<div class="field-row">' + fld(t3('decTitle'), inp('v3-dc-title')) + fld(t3('options'), inp('v3-dc-opts', 'A, B')) + fld(t3('budget'), inp('v3-dc-budget')) + '</div>' + btn('v3-dc-add', t3('save')) + '<div id="v3-dc-list" style="margin-top:12px"></div>');
        html += sec('grad', t3('school'), '<div class="field-row">' + fld(t3('child'), inp('v3-sc-child')) + fld(t3('teacher'), inp('v3-sc-teacher')) + fld(t3('msg'), inp('v3-sc-msg')) + '</div>' + btn('v3-sc-add', t3('save')) + ' ' + btn('v3-sc-ev', t3('school')) + ' ' + fld(t3('replyKind'), '<select id="v3-sc-kind"><option value="thanks">thanks</option><option value="leave_request">leave_request</option><option value="absence">absence</option><option value="meeting_request">meeting_request</option><option value="fees_query">fees_query</option></select>') + '<div id="v3-sc-list" style="margin-top:12px"></div><div id="v3-sc-out"></div>');
        html += sec('home', t3('neighbours'), '<div class="field-row">' + fld(t3('name'), inp('v3-nb-name')) + fld(t3('newArea'), inp('v3-nb-area')) + '</div>' + btn('v3-nb-add', t3('save')) + ' ' + btn('v3-nb-move', t3('moves')) + '<div id="v3-nb-list" style="margin-top:12px"></div>');
        html += sec('map', t3('trips'), '<div class="field-row">' + fld(t3('evTitle'), inp('v3-tr-title')) + fld(t3('dest'), inp('v3-tr-dest')) + fld(t3('budget'), inp('v3-tr-budget')) + '</div>' + btn('v3-tr-add', t3('save')) + '<div id="v3-tr-list" style="margin-top:12px"></div>');
        html += sec('book', t3('guides'), fld(t3('evTitle'), inp('v3-sg-title')) + btn('v3-sg-add', t3('save')) + '<div id="v3-sg-list" style="margin-top:12px"></div>');
        html += sec('users', t3('childFriends'), '<div class="field-row">' + fld(t3('child'), inp('v3-ch-child')) + fld(t3('friendName'), inp('v3-ch-friend')) + '</div>' + btn('v3-ch-add', t3('save')) + '<div id="v3-ch-list" style="margin-top:12px"></div>');
        html += sec('camera', t3('albums'), fld(t3('albumTitle'), inp('v3-al-title')) + btn('v3-al-add', t3('save')) + '<div id="v3-al-list" style="margin-top:12px"></div>');
        html += sec('star', t3('talents'), '<div class="field-row">' + fld(t3('child'), inp('v3-tl-child')) + fld(t3('talent'), inp('v3-tl-talent')) + '</div>' + btn('v3-tl-add', t3('save')) + '<div id="v3-tl-list" style="margin-top:12px"></div>');
        v3.innerHTML = html;
        const val = (id) => document.querySelector('#' + id).value;
        const listHtml = (items, fmt) => items.length ? items.map(fmt).join('') : ckEmpty('users', t3('empty'), '', 'teal');
        const refresh = async () => {
          try {
            const cf = await api('/api/v2/family/conflicts');
            document.querySelector('#v3-cf-list').innerHTML = listHtml(cf.items || [], (c) => '<div class="crd-row">' + ckTile('users', 'teal') + '<div class="crd-row-main"><div>' + esc(c.person || '') + ' — ' + esc(c.situation.slice(0, 100)) + '</div><small class="muted">' + esc(c.kind) + ' · ' + esc(c.status) + '</small><div class="muted">✍ ' + esc((c.draft || '').slice(0, 200)) + '</div></div><button class="btn btn-sm btn-danger" data-v3del="conflicts/' + c.id + '">✕</button></div>');
            const wd = await api('/api/v2/family/weddings');
            document.querySelector('#v3-wd-list').innerHTML = listHtml(wd.items || [], (w) => '<div class="crd-row">' + ckTile('users', 'teal') + '<div class="crd-row-main"><div>' + esc(w.title) + ' — ' + esc(w.wed_date) + '</div><small class="muted">' + esc(w.venue || '') + '</small></div><button class="btn btn-sm btn-outline" data-v3wd="' + w.id + '">Summary</button> <button class="btn btn-sm btn-danger" data-v3del="weddings/' + w.id + '">✕</button></div>');
            const nw = await api('/api/v2/family/network');
            document.querySelector('#v3-nw-list').innerHTML = listHtml(nw.items || [], (n) => '<div class="crd-row">' + ckTile('users', 'teal') + '<div class="crd-row-main"><div>' + esc(n.name) + ' — ' + esc(n.met_at || '') + '</div></div><button class="btn btn-sm btn-outline" data-v3nw="' + n.id + '">' + esc(t3('draft')) + '</button> <button class="btn btn-sm btn-danger" data-v3del="network/' + n.id + '">✕</button></div>');
            const dc = await api('/api/v2/family/decisions');
            document.querySelector('#v3-dc-list').innerHTML = listHtml(dc.items || [], (d) => '<div class="crd-row">' + ckTile('users', 'teal') + '<div class="crd-row-main"><div>' + esc(d.title) + '</div><small class="muted">' + esc((d.options || []).join(', ')) + ' · ' + esc(d.status) + (d.decision ? ' → ' + esc(d.decision) : '') + '</small></div><button class="btn btn-sm btn-danger" data-v3del="decisions/' + d.id + '">✕</button></div>');
            const sc = await api('/api/v2/family/school');
            document.querySelector('#v3-sc-list').innerHTML = listHtml(sc.items || [], (s) => '<div class="crd-row">' + ckTile('users', 'teal') + '<div class="crd-row-main"><div>' + esc(s.child_name) + ' — ' + esc(s.teacher || '') + '</div><small class="muted">' + esc(s.summary || '') + '</small>' + (s.draft_reply ? '<div class="muted">✍ ' + esc(s.draft_reply) + '</div>' : '') + '</div><button class="btn btn-sm btn-outline" data-v3screply="' + s.id + '">' + esc(t3('reply')) + '</button> <button class="btn btn-sm btn-danger" data-v3del="school/' + s.id + '">✕</button></div>');
            const nb = await api('/api/v2/family/neighbours');
            document.querySelector('#v3-nb-list').innerHTML = listHtml(nb.items || [], (n) => '<div class="crd-row">' + ckTile('users', 'teal') + '<div class="crd-row-main"><div>' + esc(n.name) + '</div><small class="muted">' + esc(n.note || '') + '</small></div><button class="btn btn-sm btn-danger" data-v3del="neighbours/' + n.id + '">✕</button></div>');
            const tr = await api('/api/v2/family/trips');
            document.querySelector('#v3-tr-list').innerHTML = listHtml(tr.items || [], (t) => '<div class="crd-row">' + ckTile('users', 'teal') + '<div class="crd-row-main"><div>' + esc(t.title) + ' — ' + esc(t.destination || '') + '</div></div><button class="btn btn-sm btn-outline" data-v3tr="' + t.id + '">Split</button> <button class="btn btn-sm btn-danger" data-v3del="trips/' + t.id + '">✕</button></div>');
            const sg = await api('/api/v2/family/social-guides');
            document.querySelector('#v3-sg-list').innerHTML = listHtml(sg.items || [], (g) => '<div class="crd-row">' + ckTile('users', 'teal') + '<div class="crd-row-main"><div>' + esc(g.event_title) + '</div><small class="muted">' + esc(g.intro_script || '') + '</small></div><button class="btn btn-sm btn-danger" data-v3del="social-guides/' + g.id + '">✕</button></div>');
            const ch = await api('/api/v2/family/child-friends');
            document.querySelector('#v3-ch-list').innerHTML = listHtml(ch.items || [], (c) => '<div class="crd-row">' + ckTile('users', 'teal') + '<div class="crd-row-main"><div>' + esc(c.child_name) + ' — ' + esc(c.friend_name) + '</div></div><button class="btn btn-sm btn-danger" data-v3del="child-friends/' + c.id + '">✕</button></div>');
            const al = await api('/api/v2/family/albums');
            document.querySelector('#v3-al-list').innerHTML = listHtml(al.items || [], (a) => '<div class="crd-row">' + ckTile('users', 'teal') + '<div class="crd-row-main"><div>' + esc(a.title) + '</div><small class="muted">' + a.items + ' photos</small></div><button class="btn btn-sm btn-danger" data-v3del="albums/' + a.id + '">✕</button></div>');
            const tl = await api('/api/v2/family/talents');
            document.querySelector('#v3-tl-list').innerHTML = listHtml(tl.items || [], (t) => '<div class="crd-row">' + ckTile('users', 'teal') + '<div class="crd-row-main"><div>' + esc(t.child_name) + ' — ' + esc(t.talent) + '</div><small class="muted">' + esc(t.plan || '') + '</small></div><button class="btn btn-sm btn-danger" data-v3del="talents/' + t.id + '">✕</button></div>');
          } catch (e) { toast(e.message); }
        };
        const post = async (path, body) => { await api(path, { method: 'POST', body: JSON.stringify(body || {}) }); toast(t3('saved')); refresh(); };
        document.querySelector('#v3-cf-add').onclick = () => post('/api/v2/family/conflicts', { person: val('v3-cf-person'), situation: val('v3-cf-sit') }).catch((e) => toast(e.message));
        document.querySelector('#v3-cf-adv').onclick = async () => { try { const d = await api('/api/v2/family/advice', { method: 'POST', body: JSON.stringify({ situation: val('v3-cf-sit') }) }); toast(d.advice); refresh(); } catch (e) { toast(e.message); } };
        document.querySelector('#v3-wd-add').onclick = () => post('/api/v2/family/weddings', { title: val('v3-wd-title'), wed_date: val('v3-wd-date'), venue: val('v3-wd-venue'), budget: val('v3-wd-budget') ? Number(val('v3-wd-budget')) : null }).catch((e) => toast(e.message));
        document.querySelector('#v3-nw-add').onclick = () => post('/api/v2/family/network', { name: val('v3-nw-name'), met_at: val('v3-nw-met') }).catch((e) => toast(e.message));
        document.querySelector('#v3-dc-add').onclick = () => post('/api/v2/family/decisions', { title: val('v3-dc-title'), options: val('v3-dc-opts').split(',').map((s) => s.trim()).filter(Boolean), budget: val('v3-dc-budget') ? Number(val('v3-dc-budget')) : null }).catch((e) => toast(e.message));
        document.querySelector('#v3-sc-add').onclick = async () => {
          try {
            const d = await api('/api/v2/family/school', { method: 'POST', body: JSON.stringify({ child_name: val('v3-sc-child'), teacher: val('v3-sc-teacher'), message: val('v3-sc-msg') }) });
            const dr = d.draft_reply || (d.item && d.item.draft_reply) || '';
            if (dr) document.querySelector('#v3-sc-out').innerHTML = '<div class="crd"><p><b>' + esc(t3('draft')) + ':</b></p><p>' + esc(dr) + '</p><p class="muted">' + esc(LANG === 'bn' ? 'খসড়া মাত্র — পাঠানো হয়নি।' : 'Draft only — not sent.') + '</p></div>';
            toast(t3('saved')); refresh();
          } catch (e) { toast(e.message); }
        };
        document.querySelector('#v3-sc-ev').onclick = async () => { try { const d = await api('/api/v2/family/school-events'); toast('School events: ' + (d.items || []).length); } catch (e) { toast(e.message); } };
        document.querySelector('#v3-nb-add').onclick = () => post('/api/v2/family/neighbours', { name: val('v3-nb-name') }).catch((e) => toast(e.message));
        document.querySelector('#v3-nb-move').onclick = () => post('/api/v2/family/moves', { new_area: val('v3-nb-area') }).catch((e) => toast(e.message));
        document.querySelector('#v3-tr-add').onclick = () => post('/api/v2/family/trips', { title: val('v3-tr-title'), destination: val('v3-tr-dest'), budget: val('v3-tr-budget') ? Number(val('v3-tr-budget')) : null }).catch((e) => toast(e.message));
        document.querySelector('#v3-sg-add').onclick = () => post('/api/v2/family/social-guides', { event_title: val('v3-sg-title') }).catch((e) => toast(e.message));
        document.querySelector('#v3-ch-add').onclick = () => post('/api/v2/family/child-friends', { child_name: val('v3-ch-child'), friend_name: val('v3-ch-friend') }).catch((e) => toast(e.message));
        document.querySelector('#v3-al-add').onclick = () => post('/api/v2/family/albums', { title: val('v3-al-title') }).catch((e) => toast(e.message));
        document.querySelector('#v3-tl-add').onclick = () => post('/api/v2/family/talents', { child_name: val('v3-tl-child'), talent: val('v3-tl-talent') }).catch((e) => toast(e.message));
        v3.addEventListener('click', async (e) => {
          try {
            const del = e.target.closest('[data-v3del]');
            const wd = e.target.closest('[data-v3wd]');
            const nw = e.target.closest('[data-v3nw]');
            const tr = e.target.closest('[data-v3tr]');
            const screp = e.target.closest('[data-v3screply]');
            if (del) { if (!confirm(t3('del') + '?')) return; await api('/api/v2/family/' + del.dataset.v3del, { method: 'DELETE' }); toast(t3('saved')); refresh(); }
            else if (screp) {
              const kind = (document.querySelector('#v3-sc-kind') || {}).value || 'thanks';
              const d = await api('/api/v2/family/school/' + screp.dataset.v3screply + '/reply', { method: 'POST', body: JSON.stringify({ reply_kind: kind }) });
              const dr = d.draft_reply || d.draft || '';
              document.querySelector('#v3-sc-out').innerHTML = dr ? '<div class="crd"><p><b>' + esc(t3('reply')) + ' (' + esc(kind) + '):</b></p><p>' + esc(dr) + '</p><p class="muted">' + esc(LANG === 'bn' ? 'খসড়া মাত্র — পাঠানো হয়নি।' : 'Draft only — not sent.') + '</p></div>' : '<p class="muted">' + esc(t3('saved')) + '</p>';
              refresh();
            }
            else if (wd) { const d = await api('/api/v2/family/weddings/' + wd.dataset.v3wd + '/summary'); toast('Guests: ' + JSON.stringify(d.guests_by_rsvp) + ' · Tasks: ' + d.tasks_done + '/' + d.tasks_total); }
            else if (nw) { const d = await api('/api/v2/family/network/' + nw.dataset.v3nw + '/followup', { method: 'POST', body: '{}' }); toast(d.draft); }
            else if (tr) { const d = await api('/api/v2/family/trips/' + tr.dataset.v3tr + '/split'); toast('Per person: ' + d.per_person_share); }
          } catch (err) { toast(err.message); }
        });
        refresh();
      }
      loadV3();

    } catch (e) {
      view.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>';
    }
  }
};
