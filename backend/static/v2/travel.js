'use strict';
/* Travel & Transport — v2 page. Category 7 (features 151,154-163,172-175).
   Places come from the 192-place Bangladesh DB first; live Nominatim /
   Overpass search is used only when online, with an honest offline message. */
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["travel"] = {
  group_bn: "ভ্রমণ", group_en: "Travel",
  title_bn: "ভ্রমণ ও যাতায়াত", title_en: "Travel & Transport", icon: "✈",
  render: async function () {
    const L = {
      bn: { title: "ভ্রমণ ও যাতায়াত", sub: "ভ্রমণ পরিকল্পনা, প্যাকিং তালিকা, সময়সূচি, ভাড়ার অনুমান ও জায়গার গাইড — কোনো ভাড়া বা সময়সূচি বানানো হয় না।",
        places: "জায়গার গাইড (১৯২টি)", searchPh: "জায়গা খুঁজুন — যেমন কক্সবাজার", search: "খুঁজুন", liveSearch: "লাইভ খোঁজ (Nominatim)",
        nearby: "কাছাকাছি খুঁজুন", kind: "ধরন", lat: "অক্ষাংশ (lat)", lon: "দ্রাঘিমাংশ (lon)",
        trips: "আমার ভ্রমণ", newTrip: "নতুন ভ্রমণ", name: "ভ্রমণের নাম", dest: "গন্তব্য", type: "ধরন",
        start: "শুরুর তারিখ", end: "শেষের তারিখ", budget: "বাজেটের অনুমান (৳)", travellers: "যাত্রী সংখ্যা", notes: "নোট",
        save: "সংরক্ষণ করুন", del: "মুছুন", add: "যোগ করুন", packing: "প্যাকিং / ভিসা চেকলিস্ট", addItem: "জিনিস যোগ করুন", item: "জিনিস",
        timetables: "বাস / ট্রেন / লঞ্চের সময় (আপনার দেওয়া)", route: "রুট — যেমন ঢাকা–কক্সবাজার", transport: "যানবাহন",
        dep: "ছাড়ার সময়", arr: "পৌঁছার সময়", days: "দিন (যেমন Sat, Sun)", fares: "ভাড়ার অনুমান",
        dist: "দূরত্ব (কিমি)", rate: "প্রতি কিমি রেট (৳)", est: "অনুমান", perPerson: "জনপ্রতি (অনুমান)",
        docs: "ভ্রমণের কাগজপত্র (পাসপোর্ট / ভিসা)", holder: "নাম", expiry: "মেয়াদের শেষ তারিখ", expiresIn: "মেয়াদ বাকি",
        summary: "মাসিক যাতায়াত খরচ (আপনার আসল খরচ থেকে)", remind: "রিমাইন্ডার দিন", remindTitle: "রিমাইন্ডারের শিরোনাম",
        noData: "এখনো কিছু নেই।", estNote: "অনুমান মাত্র — আসল ভাড়া যাচাই করুন।", userTimes: "সময়গুলো আপনার দেওয়া।",
        detail: "বিস্তারিত", coordsNA: "অক্ষাংশ/দ্রাঘিমাংশ এখনো যাচাই হয়নি।", daysLeft: "দিন বাকি", overdue: "মেয়াদ শেষ!" },
      en: { title: "Travel & Transport", sub: "Trip plans, packing lists, timetables, fare estimates and place guides — no fare or timetable is ever invented.",
        places: "Place guide (192 places)", searchPh: "Search a place — e.g. Cox's Bazar", search: "Search", liveSearch: "Live search (Nominatim)",
        nearby: "Search nearby", kind: "Type", lat: "Latitude", lon: "Longitude",
        trips: "My trips", newTrip: "New trip", name: "Trip name", dest: "Destination", type: "Type",
        start: "Start date", end: "End date", budget: "Budget estimate (৳)", travellers: "Travellers", notes: "Notes",
        save: "Save", del: "Delete", add: "Add", packing: "Packing / visa checklist", addItem: "Add item", item: "Item",
        timetables: "Bus / train / launch times (entered by you)", route: "Route — e.g. Dhaka–Cox's Bazar", transport: "Transport",
        dep: "Departure", arr: "Arrival", days: "Days (e.g. Sat, Sun)", fares: "Fare estimates",
        dist: "Distance (km)", rate: "Rate per km (৳)", est: "Estimate", perPerson: "Per person (estimate)",
        docs: "Travel documents (passport / visa)", holder: "Holder name", expiry: "Expiry date", expiresIn: "Expires in",
        summary: "Monthly transport spending (from your real expenses)", remind: "Set reminder", remindTitle: "Reminder title",
        noData: "Nothing yet.", estNote: "Estimate only — check the real fare.", userTimes: "Times are entered by you.",
        detail: "Details", coordsNA: "Coordinates not yet verified.", daysLeft: "days left", overdue: "Expired!", }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    const K = window.__CARDKIT__ || null;
    const head = (icon, title, sub, count, tint) => K ? K.cardHead(icon, title, sub, count, tint) : '<h3>' + esc(title) + '</h3>';
    const setCount = (listSel, n) => {
      const el = document.querySelector(listSel); const c = el && el.closest('.crd'); if (!c) return;
      const b = c.querySelector('.crd-head-side .badge'); if (b) b.textContent = String(n);
    };
    const EMOJI_ICON = { '🗺️': 'map', '✈️': 'globe', '🚌': 'truck', '💰': 'money', '🛂': 'shield', '📍': 'pin', '🎒': 'book' };
    const emptyBox = (ico, focusSel) => K ? K.empty(EMOJI_ICON[ico] || 'info', lt('noData'),
      focusSel ? '<button type="button" class="btn btn-sm btn-outline" data-focus="' + focusSel + '">' + esc(lt('add')) + '</button>' : '', 'sky')
      : '<div class="empty has-ico"><span class="empty-ico">' + ico + '</span><p>' + esc(lt('noData')) + '</p>'
      + (focusSel ? '<button type="button" class="btn btn-sm btn-outline" data-focus="' + focusSel + '">' + esc(lt('add')) + '</button>' : '') + '</div>';
    const view = document.querySelector('#view');
    const sel = (opts, v) => opts.map((o) => '<option value="' + o[0] + '"' + (String(o[0]) === String(v) ? ' selected' : '') + '>' + esc(o[1]) + '</option>').join('');
    view.innerHTML = '<div class="crd-hero"><img src="/static/img/travel-hero.jpg" alt=""><div class="crd-hero-body"><h1>' + esc(lt('title')) + '</h1><p>' + esc(lt('sub')) + '</p></div></div>'
      + '<div class="crd">' + head('map', lt('places'), null, 192, 'sky') + '<div class="crd-body">'
      + '<div class="form-row"><input id="tv-q" placeholder="' + esc(lt('searchPh')) + '">'
      + '<button class="btn btn-primary" id="tv-search">' + esc(lt('search')) + '</button>'
      + '<button class="btn btn-sm btn-outline" id="tv-live">' + esc(lt('liveSearch')) + '</button></div>'
      + '<div id="tv-places"></div></div></div>'
      + '<div class="crd">' + head('pin', lt('nearby'), null, 0, 'teal') + '<div class="crd-body">'
      + '<div class="form-grid form-grid-3"><div class="field"><label>' + esc(lt('kind')) + '</label><select id="tv-kind">' + sel([['hospital','🏥 Hospital / হাসপাতাল'],['mosque','🕌 Mosque / মসজিদ'],['atm','🏧 ATM / এটিএম'],['pharmacy','💊 Pharmacy / ফার্মেসি'],['fuel','⛽ Fuel / জ্বালানি'],['restaurant','🍽 Restaurant / রেস্তোরাঁ'],['hotel','🏨 Hotel / হোটেল'],['police','🚔 Police / পুলিশ']], 'hospital') + '</select></div>'
      + '<div class="field"><label>' + esc(lt('lat')) + '</label><input id="tv-lat" inputmode="decimal"></div>'
      + '<div class="field"><label>' + esc(lt('lon')) + '</label><input id="tv-lon" inputmode="decimal"></div></div>'
      + '<div class="row-actions"><button class="btn btn-primary" id="tv-nearby">' + esc(lt('search')) + '</button></div>'
      + '<p class="muted">OpenStreetMap Overpass (free). ' + esc(lt('coordsNA')) + '</p><div id="tv-nearby-res"></div></div></div>'
      + '<div class="crd">' + head('globe', lt('trips'), null, 0, 'sky') + '<div class="crd-body"><div id="tv-summary" class="muted"></div>'
      + '<form id="tv-trip-form"><div class="form-row"><input id="tv-tname" required placeholder="' + esc(lt('name')) + '">'
      + '<input id="tv-tdest" required placeholder="' + esc(lt('dest')) + '"></div>'
      + '<div class="form-row"><select id="tv-ttype">' + sel([['leisure','Leisure / অবসর'],['family','Family / পরিবার'],['business','Business / ব্যবসা'],['hajj_umrah','Hajj & Umrah / হজ ও ওমরাহ'],['commute','Commute / যাতায়াত'],['other','Other / অন্যান্য']], 'leisure') + '</select>'
      + '<input id="tv-tstart" type="date"><input id="tv-tend" type="date"></div>'
      + '<div class="form-row"><input id="tv-tbudget" type="number" min="0" step="1" placeholder="' + esc(lt('budget')) + '">'
      + '<input id="tv-ttrav" type="number" min="1" max="100" value="1" placeholder="' + esc(lt('travellers')) + '"></div>'
      + '<div class="field"><textarea id="tv-tnotes" placeholder="' + esc(lt('notes')) + '"></textarea></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form>'
      + '<div id="tv-trips"></div></div></div>'
      + '<div class="crd">' + head('truck', lt('timetables'), lt('userTimes'), 0, 'amber') + '<div class="crd-body">'
      + '<form id="tv-tt-form"><div class="form-row"><input id="tv-rroute" required placeholder="' + esc(lt('route')) + '">'
      + '<select id="tv-rmode">' + sel([['bus','Bus / বাস'],['train','Train / ট্রেন'],['launch','Launch / লঞ্চ'],['flight','Flight / ফ্লাইট'],['metro','Metro / মেট্রো'],['rickshaw','Rickshaw / রিকশা'],['car','Car / গাড়ি'],['other','Other / অন্যান্য']], 'bus') + '</select></div>'
      + '<div class="form-row"><input id="tv-rdep" required type="time" placeholder="' + esc(lt('dep')) + '"><input id="tv-rarr" type="time" placeholder="' + esc(lt('arr')) + '"><input id="tv-rdays" placeholder="' + esc(lt('days')) + '"></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="tv-tts"></div></div></div>'
      + '<div class="crd">' + head('money', lt('fares'), lt('estNote'), 0, 'gold') + '<div class="crd-body">'
      + '<form id="tv-fare-form"><div class="form-row"><input id="tv-froute" required placeholder="' + esc(lt('route')) + '">'
      + '<select id="tv-fmode">' + sel([['bus','Bus / বাস'],['train','Train / ট্রেন'],['launch','Launch / লঞ্চ'],['flight','Flight / ফ্লাইট'],['metro','Metro / মেট্রো'],['rickshaw','Rickshaw / রিকশা'],['car','Car / গাড়ি'],['other','Other / অন্যান্য']], 'bus') + '</select></div>'
      + '<div class="form-row"><input id="tv-fdist" required type="number" min="0" step="0.1" placeholder="' + esc(lt('dist')) + '">'
      + '<input id="tv-frate" required type="number" min="0" step="0.01" placeholder="' + esc(lt('rate')) + '">'
      + '<input id="tv-ftrav" type="number" min="1" max="100" value="1" placeholder="' + esc(lt('travellers')) + '"></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="tv-fares"></div></div></div>'
      + '<div class="crd">' + head('shield', lt('docs'), null, 0, 'slate') + '<div class="crd-body">'
      + '<form id="tv-doc-form"><div class="form-row"><select id="tv-dtype">' + sel([['passport','Passport / পাসপোর্ট'],['visa','Visa / ভিসা'],['licence','Driving licence / লাইসেন্স'],['insurance','Insurance / বীমা'],['nid','NID / এনআইডি'],['other','Other / অন্যান্য']], 'passport') + '</select>'
      + '<input id="tv-dholder" required placeholder="' + esc(lt('holder')) + '"><input id="tv-dexp" type="date"></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="tv-docs"></div></div></div>';

    const q = (s) => view.querySelector(s);
    const loadPlaces = async (term) => {
      try {
        const d = await api('/api/v2/travel/places' + (term ? '?q=' + encodeURIComponent(term) : '?limit=12'));
        q('#tv-places').innerHTML = (d.items || []).length ? (d.items || []).map((p) =>
          '<div class="crd-row">' + K.tile('pin', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(p.name_en || '') + ' — ' + esc(p.name_bn || '') + '</div>'
          + '<div class="crd-row-s">' + esc(p.district || '') + ' · ' + esc(p.category || '') + '</div></div>'
          + '<div class="crd-row-side"><button class="btn btn-sm btn-outline" data-place="' + esc(p.id) + '">' + esc(lt('detail')) + '</button></div></div>').join('')
          + '<p class="muted">' + esc(d.note_en || '') + '</p>'
          : emptyBox('🗺️', '#tv-q');
        q('#tv-places').querySelectorAll('[data-place]').forEach((b) => b.addEventListener('click', async () => {
          try {
            const pd = await api('/api/v2/travel/places/' + b.getAttribute('data-place'));
            const p = pd.place || {};
            openModal('<h3>' + esc(p.name_en || '') + '</h3><p>' + esc(p.name_bn || '') + '</p>'
              + '<p class="muted">' + esc(p.district || '') + ' · ' + esc(p.city || '') + ' · ' + esc(p.category || '') + '</p>'
              + '<p>' + (p.coords_verified ? 'lat ' + esc(String(p.lat)) + ', lon ' + esc(String(p.lon)) : esc(lt('coordsNA'))) + '</p>'
              + '<button class="btn btn-sm btn-ghost" onclick="closeModal()">OK</button>');
          } catch (e) { toast(e.message); }
        }));
      } catch (e) { q('#tv-places').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadTrips = async () => {
      try {
        const [d, s] = await Promise.all([api('/api/v2/travel/trips'), api('/api/v2/travel/transport-summary').catch(() => null)]);
        q('#tv-summary').innerHTML = s ? '<div class="crd-stats" style="margin:10px 0 4px;grid-template-columns:minmax(0,340px)">' + K.stat(s.total_30d || 0, lt('summary'), 'en', '৳') + '</div>' : '';
        setCount('#tv-trips', (d.items || []).length);
        q('#tv-trips').innerHTML = (d.items || []).length ? (d.items || []).map((tr) =>
          '<div class="crd-row">' + K.tile('globe', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(tr.name) + ' → ' + esc(tr.destination) + '</div>'
          + '<div class="crd-row-s">' + esc(tr.trip_type || '') + ' · ' + esc(tr.start_date || '') + ' → ' + esc(tr.end_date || '')
          + (tr.budget_estimate != null ? ' · ' + esc(lt('budget')) + ': ' + esc(fmtMoney(tr.budget_estimate)) + ' (' + esc(lt('est')) + ')' : '') + '</div>'
          + '<div class="crd-chips">' + K.chip('✅ ' + String(tr.packing_done || 0) + '/' + String(tr.packing_total || 0), 'info') + '</div>'
          + ((tr.packing_total || 0) > 0 ? K.bar(Math.round(100 * (tr.packing_done || 0) / tr.packing_total), 'ok') : '') + '</div>'
          + '<div class="crd-row-side"><button class="btn btn-sm btn-outline" data-pack="' + esc(tr.id) + '">' + esc(lt('packing')) + '</button>'
          + '<button class="btn btn-sm btn-outline" data-remind="' + esc(tr.id) + '">' + esc(lt('remind')) + '</button>'
          + '<button class="btn btn-sm btn-danger" data-del="' + esc(tr.id) + '">' + esc(lt('del')) + '</button></div></div>').join('')
          : emptyBox('✈️', '#tv-tname');
        q('#tv-trips').querySelectorAll('[data-del]').forEach((b) => b.addEventListener('click', async () => {
          if (!confirm(lt('del') + '?')) return;
          await api('/api/v2/travel/trips/' + b.getAttribute('data-del'), { method: 'DELETE' });
          toast('OK'); loadTrips();
        }));
        q('#tv-trips').querySelectorAll('[data-remind]').forEach((b) => b.addEventListener('click', async () => {
          const title = prompt(lt('remindTitle'));
          if (!title) return;
          await api('/api/v2/travel/trips/' + b.getAttribute('data-remind') + '/remind', { method: 'POST', body: JSON.stringify({ title }) });
          toast('OK');
        }));
        q('#tv-trips').querySelectorAll('[data-pack]').forEach((b) => b.addEventListener('click', async () => {
          const tid = b.getAttribute('data-pack');
          const pd = await api('/api/v2/travel/trips/' + tid + '/packing');
          const rows = (pd.items || []).map((it) =>
            '<label class="check-row"><input type="checkbox" data-pk="' + esc(it.id) + '"' + (it.done ? ' checked' : '') + '>'
            + '<span>' + esc(it.item) + ' <small class="muted">(' + esc(it.kind) + ')</small></span></label>').join('') || '<div class="empty has-ico"><span class="empty-ico">🎒</span><p>' + esc(lt('noData')) + '</p></div>';
          openModal('<h3>' + esc(lt('packing')) + '</h3>' + rows
            + '<div class="form-row"><input id="pk-item" placeholder="' + esc(lt('item')) + '">'
            + '<select id="pk-kind"><option value="packing">packing</option><option value="visa">visa</option><option value="document">document</option><option value="other">other</option></select>'
            + '<button class="btn btn-primary" id="pk-add">' + esc(lt('addItem')) + '</button></div>'
            + '<button class="btn btn-sm btn-ghost" onclick="closeModal()">OK</button>');
          document.querySelector('#pk-add').addEventListener('click', async () => {
            const v = document.querySelector('#pk-item').value.trim();
            if (!v) return;
            await api('/api/v2/travel/trips/' + tid + '/packing', { method: 'POST', body: JSON.stringify({ item: v, kind: document.querySelector('#pk-kind').value }) });
            closeModal(); loadTrips();
          });
          document.querySelectorAll('[data-pk]').forEach((cb) => cb.addEventListener('change', async () => {
            await api('/api/v2/travel/packing/' + cb.getAttribute('data-pk'), { method: 'PUT', body: JSON.stringify({ done: cb.checked }) });
            loadTrips();
          }));
        }));
      } catch (e) { q('#tv-trips').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadTT = async () => {
      try {
        const d = await api('/api/v2/travel/timetables');
        setCount('#tv-tts', (d.items || []).length);
        q('#tv-tts').innerHTML = (d.items || []).length ? (d.items || []).map((x) =>
          '<div class="crd-row">' + K.tile('truck', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.route) + '</div>'
          + '<div class="crd-row-s">' + esc(x.transport) + ' · ' + esc(x.departure_time) + (x.arrival_time ? ' → ' + esc(x.arrival_time) : '') + ' · ' + esc(x.days || '') + ' ' + esc(x.note || '') + '</div></div>'
          + '<div class="crd-row-side"><button class="btn btn-sm btn-danger" data-tt="' + esc(x.id) + '">' + esc(lt('del')) + '</button></div></div>').join('')
          : emptyBox('🚌', '#tv-rroute');
        q('#tv-tts').querySelectorAll('[data-tt]').forEach((b) => b.addEventListener('click', async () => {
          if (!confirm(lt('del') + '?')) return;
          await api('/api/v2/travel/timetables/' + b.getAttribute('data-tt'), { method: 'DELETE' }); loadTT();
        }));
      } catch (e) { q('#tv-tts').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadFares = async () => {
      try {
        const d = await api('/api/v2/travel/fares');
        setCount('#tv-fares', (d.items || []).length);
        q('#tv-fares').innerHTML = (d.items || []).length ? (d.items || []).map((x) =>
          '<div class="crd-row">' + K.tile('money', 'gold') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.route) + ' — ' + esc(fmtMoney(x.total_estimate)) + '</div>'
          + '<div class="crd-row-s">' + esc(x.mode) + ' · ' + esc(String(x.distance_km)) + ' km × ' + esc(fmtMoney(x.rate_per_km)) + ' · ' + esc(lt('perPerson')) + ': ' + esc(fmtMoney(x.per_person_estimate)) + ' (' + esc(String(x.travellers)) + ')</div></div>'
          + '<div class="crd-row-side"><button class="btn btn-sm btn-danger" data-f="' + esc(x.id) + '">' + esc(lt('del')) + '</button></div></div>').join('')
          : emptyBox('💰', '#tv-froute');
        q('#tv-fares').querySelectorAll('[data-f]').forEach((b) => b.addEventListener('click', async () => {
          if (!confirm(lt('del') + '?')) return;
          await api('/api/v2/travel/fares/' + b.getAttribute('data-f'), { method: 'DELETE' }); loadFares();
        }));
      } catch (e) { q('#tv-fares').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadDocs = async () => {
      try {
        const d = await api('/api/v2/travel/documents');
        setCount('#tv-docs', (d.items || []).length);
        q('#tv-docs').innerHTML = (d.items || []).length ? (d.items || []).map((x) =>
          '<div class="crd-row">' + K.tile('shield', 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.holder_name) + ' · ' + esc(x.doc_type) + '</div>'
          + '<div class="crd-row-s">' + esc(lt('expiry')) + ': ' + esc(x.expiry_date || '—') + '</div>'
          + (x.days_to_expiry != null ? '<div class="crd-chips">' + K.chip(x.days_to_expiry < 0 ? lt('overdue') : String(x.days_to_expiry) + ' ' + lt('daysLeft'), x.days_to_expiry < 0 ? 'danger' : (x.days_to_expiry < 90 ? 'warn' : 'ok')) + '</div>' : '') + '</div>'
          + '<div class="crd-row-side"><button class="btn btn-sm btn-danger" data-d="' + esc(x.id) + '">' + esc(lt('del')) + '</button></div></div>').join('')
          : emptyBox('🛂', '#tv-dholder');
        q('#tv-docs').querySelectorAll('[data-d]').forEach((b) => b.addEventListener('click', async () => {
          if (!confirm(lt('del') + '?')) return;
          await api('/api/v2/travel/documents/' + b.getAttribute('data-d'), { method: 'DELETE' }); loadDocs();
        }));
      } catch (e) { q('#tv-docs').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };

    view.addEventListener('click', (e) => {
      const fb = e.target.closest('[data-focus]');
      if (!fb) return;
      const t = document.querySelector(fb.dataset.focus);
      if (t) { t.focus(); t.scrollIntoView({ block: 'center' }); }
    });
    q('#tv-search').addEventListener('click', () => loadPlaces(q('#tv-q').value.trim()));
    q('#tv-live').addEventListener('click', async () => {
      const term = q('#tv-q').value.trim();
      if (!term) return;
      try {
        const d = await api('/api/v2/travel/search?q=' + encodeURIComponent(term));
        q('#tv-places').innerHTML = (d.items || []).length ? (d.items || []).map((p) =>
          '<div class="crd-row">' + K.tile('search', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(p.name || '') + '</div><div class="crd-row-s">' + esc(p.type || '') + '</div></div>'
          + '<div class="crd-row-side">' + (p.osm_url ? '<a class="btn btn-sm btn-outline" href="' + esc(p.osm_url) + '" target="_blank" rel="noopener">OSM</a>' : '') + '</div></div>').join('')
          : emptyBox('🗺️', '#tv-q');
      } catch (e) { q('#tv-places').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    q('#tv-nearby').addEventListener('click', async () => {
      try {
        const d = await api('/api/v2/travel/nearby?kind=' + encodeURIComponent(q('#tv-kind').value)
          + '&lat=' + encodeURIComponent(q('#tv-lat').value.trim()) + '&lon=' + encodeURIComponent(q('#tv-lon').value.trim()));
        q('#tv-nearby-res').innerHTML = (d.items || []).length ? (d.items || []).map((p) =>
          '<div class="crd-row">' + K.tile('pin', 'teal') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(p.name || '') + '</div></div>'
          + '<div class="crd-row-side">' + (p.osm_url ? '<a class="btn btn-sm btn-outline" href="' + esc(p.osm_url) + '" target="_blank" rel="noopener">OSM</a>' : '') + '</div></div>').join('')
          : emptyBox('📍', '#tv-lat');
      } catch (e) { q('#tv-nearby-res').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    q('#tv-trip-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/v2/travel/trips', { method: 'POST', body: JSON.stringify({
          name: q('#tv-tname').value.trim(), destination: q('#tv-tdest').value.trim(),
          trip_type: q('#tv-ttype').value, start_date: q('#tv-tstart').value || undefined,
          end_date: q('#tv-tend').value || undefined,
          budget_estimate: q('#tv-tbudget').value ? Number(q('#tv-tbudget').value) : undefined,
          travellers: Number(q('#tv-ttrav').value) || 1, notes: q('#tv-tnotes').value.trim() }) });
        e.target.reset(); toast('OK'); loadTrips();
      } catch (err) { toast(err.message); }
    });
    q('#tv-tt-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/v2/travel/timetables', { method: 'POST', body: JSON.stringify({
          route: q('#tv-rroute').value.trim(), transport: q('#tv-rmode').value,
          departure_time: q('#tv-rdep').value, arrival_time: q('#tv-rarr').value || undefined,
          days: q('#tv-rdays').value.trim() }) });
        e.target.reset(); toast('OK'); loadTT();
      } catch (err) { toast(err.message); }
    });
    q('#tv-fare-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/v2/travel/fares', { method: 'POST', body: JSON.stringify({
          route: q('#tv-froute').value.trim(), mode: q('#tv-fmode').value,
          distance_km: Number(q('#tv-fdist').value), rate_per_km: Number(q('#tv-frate').value),
          travellers: Number(q('#tv-ftrav').value) || 1 }) });
        e.target.reset(); toast('OK'); loadFares();
      } catch (err) { toast(err.message); }
    });
    q('#tv-doc-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/v2/travel/documents', { method: 'POST', body: JSON.stringify({
          doc_type: q('#tv-dtype').value, holder_name: q('#tv-dholder').value.trim(),
          expiry_date: q('#tv-dexp').value || undefined }) });
        e.target.reset(); toast('OK'); loadDocs();
      } catch (err) { toast(err.message); }
    });
    await Promise.all([loadPlaces(''), loadTrips(), loadTT(), loadFares(), loadDocs()]);
  }
};

/* ---- v3 additions: flight/hotel drafts, vehicles, fuel, licences, insurance,
   currency, SIM, price watches, group trips. Prices/rates are user-entered. ---- */
(function () {
  const orig = window.V2PAGES["travel"].render;
  window.V2PAGES["travel"].render = async function () {
    await orig.apply(this, arguments);
    const view = document.querySelector('#view');
    // v3.1.3: timetables are rendered by the base render (loadTT), which
    // cannot see bookLinksHtml (it lives in this IIFE's scope) — so the
    // book_official handoff for timetables is appended here instead.
    try {
      const _tt = await api('/api/v2/travel/timetables');
      const _el = document.querySelector('#tv-tts');
      if (_el && (_tt.book_official || []).length) _el.insertAdjacentHTML('beforeend', bookLinksHtml(_tt));
    } catch (e) { /* the timetables card already shows its own error state */ }
    const L2 = {
      bn: { save: "সংরক্ষণ করুন", del: "মুছুন", add: "যোগ করুন", noData: "এখনো কিছু নেই।", parentId: "প্যারেন্ট আইডি",
        liveNote: "লাইভ বুকিং নেই — খসড়া ও আপনার দেওয়া অপশন মাত্র। কোনো ভাড়া বানানো হয় না।",
        weather: "আবহাওয়া (Open-Meteo, ফ্রি)", convert: "মুদ্রা রূপান্তর (আপনার দেওয়া হার)",
        sched: "নির্ধারিত রিমাইন্ডার", checkPrice: "নতুন দাম দিয়ে যাচাই করুন",
        leaveBy: "কখন রওনা দেবেন (যাতায়াত + বৃষ্টি)", currencyCmp: "মুদ্রার হারের তুলনা", priceCheck: "প্রাইস-ওয়াচ যাচাই ও শিডিউল",
        offlinePack: "অফলাইন প্যাক (ভ্রমণ)", eventTime: "ইভেন্টের সময়", fromLat: "শুরুর অক্ষাংশ", fromLon: "শুরুর দ্রাঘিমাংশ",
        toLat: "গন্তব্যের অক্ষাংশ", toLon: "গন্তব্যের দ্রাঘিমাংশ", buffer: "বাফার (মিনিট)", find: "খুঁজুন", schedule: "শিডিউল করুন",
        watchId: "ওয়াচ ID", curPrice: "বর্তমান দাম (৳)", runAt: "চলবে (YYYY-MM-DD HH:MM:SS)", repeat: "পুনরাবৃত্তি",
        tripId: "ভ্রমণের ID", build: "প্যাক বানান", viewPack: "প্যাক দেখুন", originLat: "শুরুর অক্ষাংশ", originLon: "শুরুর দ্রাঘিমাংশ" },
      en: { save: "Save", del: "Delete", add: "Add", noData: "Nothing yet.", parentId: "Parent ID",
        liveNote: "No live booking — drafts and options you enter only. No fare is ever invented.",
        weather: "Weather (Open-Meteo, free)", convert: "Currency converter (your saved rate)",
        sched: "Scheduled reminders", checkPrice: "Check with a new price",
        leaveBy: "When to leave (travel + rain)", currencyCmp: "Compare currency rates", priceCheck: "Price-watch check & schedule",
        offlinePack: "Offline pack (trip)", eventTime: "Event time", fromLat: "From latitude", fromLon: "From longitude",
        toLat: "To latitude", toLon: "To longitude", buffer: "Buffer (min)", find: "Find", schedule: "Schedule",
        watchId: "Watch ID", curPrice: "Current price (৳)", runAt: "Run at (YYYY-MM-DD HH:MM:SS)", repeat: "Repeat",
        tripId: "Trip ID", build: "Build pack", viewPack: "View pack", originLat: "Origin latitude", originLon: "Origin longitude" }
    };
    const lt = (k) => (L2[LANG] || L2.en)[k] || k;
    const K = window.__CARDKIT__ || null;
    const head = (icon, title, sub, count, tint) => K ? K.cardHead(icon, title, sub, count, tint) : '<h3>' + esc(title) + '</h3>';
    const setCount = (cardEl, n) => { if (!cardEl) return; const b = cardEl.querySelector('.crd-head-side .badge'); if (b) b.textContent = String(n); };
    const slug = (s) => s.replace(/[^a-z0-9]+/gi, '-');
    const ICON = { '/api/v2/travel/flight-drafts': ['globe', 'sky'], '/api/v2/travel/flight-options': ['globe', 'sky'], '/api/v2/travel/hotel-drafts': ['home', 'amber'], '/api/v2/travel/hotel-options': ['home', 'amber'], '/api/v2/travel/vehicles': ['truck', 'slate'], '/api/v2/travel/fuel-logs': ['zap', 'gold'], '/api/v2/travel/services': ['settings', 'slate'], '/api/v2/travel/licences': ['doc', 'teal'], '/api/v2/travel/insurance-drafts': ['shield', 'green'], '/api/v2/travel/currency-rates': ['money', 'gold'], '/api/v2/travel/sim-plans': ['phone', 'teal'], '/api/v2/travel/price-watches': ['bell', 'rose'], '/api/v2/travel/group-trips': ['users', 'sky'], '/api/v2/travel/group-members': ['users', 'sky'], '/api/v2/travel/group-votes': ['checkCircle', 'green'], '/api/v2/travel/group-costs': ['money', 'gold'] };
    const secIcon = (sec) => (ICON[sec.base] || ['doc', 'slate']);
    // v3.1.3 (sweep, IDs 152/153/157): render the honest official-booking
    // handoff the list APIs return (book_official + draft-only note).
    function bookLinksHtml(d) {
      const links = (d && d.book_official) || [];
      if (!links.length) return '';
      const note = LANG === 'bn' ? (d.note_bn || '') : (d.note_en || '');
      return '<p class="muted" style="margin-top:8px">' + esc(note) + '</p><p>'
        + links.map((l) => { const nm = LANG === 'bn' ? (l.name_bn || l.name_en || '') : (l.name_en || l.name_bn || ''); return l.url ? '<a href="' + esc(l.url) + '" target="_blank" rel="noopener">🔗 ' + esc(nm) + '</a>' : esc(nm); }).join(' · ') + '</p>';
    }
    const ICO = { '/api/v2/travel/flight-drafts': '✈️', '/api/v2/travel/flight-options': '✈️', '/api/v2/travel/hotel-drafts': '🏨', '/api/v2/travel/hotel-options': '🏨', '/api/v2/travel/vehicles': '🚗', '/api/v2/travel/fuel-logs': '⛽', '/api/v2/travel/services': '🔧', '/api/v2/travel/licences': '🪪', '/api/v2/travel/insurance-drafts': '🛡️', '/api/v2/travel/currency-rates': '💱', '/api/v2/travel/sim-plans': '📱', '/api/v2/travel/price-watches': '🔔', '/api/v2/travel/group-trips': '👥', '/api/v2/travel/group-members': '👥', '/api/v2/travel/group-votes': '🗳️', '/api/v2/travel/group-costs': '💰' };
    function addCrud(sec) {
      const id = slug(sec.base);
      const ic0 = secIcon(sec);
      const emptyIco = () => K ? K.empty(ic0[0], lt('noData'), '<button type="button" class="btn btn-sm btn-outline" data-focus="#f-' + id + ' input, #f-' + id + ' select, #f-' + id + ' textarea">' + esc(lt('add')) + '</button>', ic0[1])
        : '<div class="empty has-ico"><span class="empty-ico">' + (ICO[sec.base] || '📁') + '</span><p>' + esc(lt('noData')) + '</p><button type="button" class="btn btn-sm btn-outline" data-focus="#f-' + id + ' input, #f-' + id + ' select, #f-' + id + ' textarea">' + esc(lt('add')) + '</button></div>';
      const card = document.createElement('div'); card.className = 'crd';
      const ic = secIcon(sec);
      card.innerHTML = head(ic[0], sec.t[LANG] || sec.t.en, sec.note ? (sec.note[LANG] || sec.note.en) : null, 0, ic[1])
        + '<div class="crd-body">'
        + '<form id="f-' + id + '"><div class="form-row"></div><button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form>'
        + '<div id="l-' + id + '"></div></div>';
      view.appendChild(card);
      const row = card.querySelector('.form-row');
      if (sec.parent) {
        row.insertAdjacentHTML('beforeend', '<input name="__parent" type="number" min="1" placeholder="' + esc(lt('parentId')) + '">');
      }
      sec.fields.forEach((f) => {
        const lab = (f.l && (f.l[LANG] || f.l.en)) || f.k;
        if (f.type === 'select') {
          row.insertAdjacentHTML('beforeend', '<select name="' + esc(f.k) + '">' + f.opts.map((o) => '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>').join('') + '</select>');
        } else if (f.type === 'textarea') {
          row.insertAdjacentHTML('beforeend', '<textarea name="' + esc(f.k) + '" placeholder="' + esc(lab) + '"></textarea>');
        } else {
          row.insertAdjacentHTML('beforeend', '<input name="' + esc(f.k) + '" type="' + (f.type || 'text') + '" placeholder="' + esc(lab) + '"' + (f.req ? ' required' : '') + (f.step ? ' step="' + f.step + '"' : '') + '>');
        }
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
          card.querySelector('#l-' + id).innerHTML = (items.length ? items.map((it) =>
            '<div class="crd-row">' + K.tile(secIcon(sec)[0], secIcon(sec)[1]) + '<div class="crd-row-main">' + sec.fmt(it) + '</div>'
            + '<div class="crd-row-side"><button class="btn btn-sm btn-danger" data-del="' + esc(it.id) + '">' + esc(lt('del')) + '</button></div></div>').join('')
            : emptyIco()) + bookLinksHtml(d);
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
    addCrud(S({ bn: "ফ্লাইটের খসড়া (বুকিং নয়)", en: "Flight drafts (no booking)" }, '/api/v2/travel/flight-drafts',
      [F('route', 'রুট — ঢাকা–কক্সবাজার', 'Route — Dhaka–Cox\'s Bazar', 'text', 1), F('depart_date', 'যাওয়ার তারিখ', 'Departure date', 'date'), F('return_date', 'ফেরার তারিখ', 'Return date', 'date'), F('travellers', 'যাত্রী', 'Travellers', 'number'), F('budget', 'বাজেট (৳)', 'Budget (৳)', 'number'), F('airline_pref', 'পছন্দের এয়ারলাইনস', 'Preferred airline', 'text')],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.route || '') + '</strong> <small class="muted">(' + esc(it.status || 'draft') + ' · ' + esc(it.depart_date || '') + ')</small>',
      { note: { bn: "লাইভ বুকিং নেই — খসড়া মাত্র।", en: "No live booking — draft only." }, singleBase: '/api/v2/travel/flight-drafts/{id}' }));
    addCrud(S({ bn: "ফ্লাইটের অপশন (আপনার দেওয়া দাম)", en: "Flight options (prices you enter)" }, '/api/v2/travel/flight-options',
      [F('airline', 'এয়ারলাইনস', 'Airline', 'text', 1), F('price', 'দাম (৳)', 'Price (৳)', 'number', 1), F('departure_time', 'ছাড়ার সময়', 'Departure', 'text'), F('arrival_time', 'পৌঁছার সময়', 'Arrival', 'text'), F('stops', 'স্টপ', 'Stops', 'number')],
      (it) => '<strong>' + esc(it.airline || '') + '</strong> — ' + esc(fmtMoney(it.price || 0)) + ' <small class="muted">(' + esc(String(it.stops || 0)) + ' stops)</small>',
      { parent: true, parentBase: '/api/v2/travel/flight-drafts/{id}/options', singleBase: '/api/v2/travel/flight-options/{id}' }));
    addCrud(S({ bn: "হোটেলের খসড়া (বুকিং নয়)", en: "Hotel drafts (no booking)" }, '/api/v2/travel/hotel-drafts',
      [F('city', 'শহর', 'City', 'text', 1), F('checkin', 'চেক-ইন', 'Check-in', 'date'), F('checkout', 'চেক-আউট', 'Check-out', 'date'), F('guests', 'অতিথি', 'Guests', 'number'), F('budget', 'বাজেট (৳)', 'Budget (৳)', 'number')],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.city || '') + '</strong> <small class="muted">(' + esc(it.status || 'draft') + ' · ' + esc(it.checkin || '') + ' → ' + esc(it.checkout || '') + ')</small>',
      { singleBase: '/api/v2/travel/hotel-drafts/{id}' }));
    addCrud(S({ bn: "হোটেলের অপশন (আপনার দেওয়া রেট)", en: "Hotel options (rates you enter)" }, '/api/v2/travel/hotel-options',
      [F('hotel', 'হোটেল', 'Hotel', 'text', 1), F('nightly_rate', 'প্রতি রাতের রেট (৳)', 'Nightly rate (৳)', 'number', 1), F('rating', 'রেটিং', 'Rating', 'number')],
      (it) => '<strong>' + esc(it.hotel || '') + '</strong> — ' + esc(fmtMoney(it.nightly_rate || 0)) + '/night' + (it.total_estimate != null ? ' · ' + (LANG === 'bn' ? 'মোট অনুমান' : 'total estimate') + ': <b>' + esc(fmtMoney(it.total_estimate)) + '</b> (' + esc(String(it.nights)) + ' nights)' : ''),
      { parent: true, parentBase: '/api/v2/travel/hotel-drafts/{id}/options', singleBase: '/api/v2/travel/hotel-options/{id}' }));
    addCrud(S({ bn: "গাড়ি / বাইক", en: "Vehicles" }, '/api/v2/travel/vehicles',
      [F('name', 'নাম — যেমন আমার বাইক', 'Name', 'text', 1), F('vehicle_type', 'ধরন', 'Type', 'select', 0, [['car', 'Car / গাড়ি'], ['motorbike', 'Motorbike / বাইক'], ['bicycle', 'Bicycle / সাইকেল'], ['other', 'Other / অন্যান্য']]), F('fuel_type', 'জ্বালানি', 'Fuel', 'select', 0, [['petrol', 'Petrol'], ['octane', 'Octane'], ['diesel', 'Diesel'], ['cng', 'CNG'], ['electric', 'Electric'], ['other', 'Other']]), F('odometer_km', 'ওডোমিটার (কিমি)', 'Odometer (km)', 'number')],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.name || '') + '</strong> <small class="muted">(' + esc(it.vehicle_type || '') + ' · ' + esc(it.fuel_type || '') + ')</small>',
      { singleBase: '/api/v2/travel/vehicles/{id}' }));
    addCrud(S({ bn: "জ্বালানির লগ", en: "Fuel logs" }, '/api/v2/travel/fuel-logs',
      [F('log_date', 'তারিখ', 'Date', 'date', 1), F('litres', 'লিটার', 'Litres', 'number', 1), F('km_driven', 'কিমি', 'Km driven', 'number', 1), F('cost', 'খরচ (৳)', 'Cost (৳)', 'number'), F('station', 'পাম্প', 'Station', 'text')],
      (it) => '<strong>' + esc(it.log_date || '') + '</strong> — ' + esc(String(it.litres)) + ' L · ' + esc(String(it.km_driven)) + ' km' + (it.km_per_litre != null ? ' · <b>' + esc(String(it.km_per_litre)) + ' km/L</b>' : ''),
      { parent: true, parentBase: '/api/v2/travel/vehicles/{id}/fuel-logs', singleBase: '/api/v2/travel/fuel-logs/{id}' }));
    addCrud(S({ bn: "গাড়ির সার্ভিস", en: "Vehicle service" }, '/api/v2/travel/services',
      [F('service_type', 'সার্ভিস', 'Service', 'select', 0, [['engine_oil', 'Engine oil'], ['brake', 'Brake'], ['tyre', 'Tyre'], ['battery', 'Battery'], ['fitness', 'Fitness'], ['tax_token', 'Tax token'], ['insurance', 'Insurance'], ['general', 'General']]), F('last_done', 'শেষ সার্ভিস', 'Last done', 'date'), F('next_due', 'পরের সার্ভিস', 'Next due', 'date'), F('cost', 'খরচ (৳)', 'Cost (৳)', 'number'), F('centre', 'সার্ভিস সেন্টার', 'Centre', 'text')],
      (it) => '<strong>' + esc(it.service_type || '') + '</strong> <small class="muted">' + esc(it.next_due || '') + (it.days_to_due != null ? ' · ' + esc(String(it.days_to_due)) + ' days' : '') + (it.overdue ? ' · <b>OVERDUE</b>' : '') + '</small>',
      { parent: true, parentBase: '/api/v2/travel/vehicles/{id}/services', singleBase: '/api/v2/travel/services/{id}' }));
    addCrud(S({ bn: "ড্রাইভিং লাইসেন্স নবায়ন", en: "Driving licence renewal" }, '/api/v2/travel/licences',
      [F('holder_name', 'নাম', 'Holder name', 'text', 1), F('licence_class', 'শ্রেণি', 'Class', 'text'), F('expiry_date', 'মেয়াদ শেষ', 'Expiry', 'date'), F('renewal_fee_estimate', 'নবায়ন ফির অনুমান (৳)', 'Renewal fee estimate (৳)', 'number')],
      (it) => '<strong>' + esc(it.holder_name || '') + '</strong> <small class="muted">(' + esc(it.licence_class || '') + ' · ' + esc(it.expiry_date || '') + (it.days_to_expiry != null ? ' · ' + esc(String(it.days_to_expiry)) + ' days left' : '') + ')</small>',
      { singleBase: '/api/v2/travel/licences/{id}' }));
    addCrud(S({ bn: "ভ্রমণ বীমার খসড়া", en: "Travel insurance drafts" }, '/api/v2/travel/insurance-drafts',
      [F('destination', 'গন্তব্য', 'Destination', 'text', 1), F('days', 'দিন', 'Days', 'number'), F('travellers', 'যাত্রী', 'Travellers', 'number'), F('coverage', 'কভারেজ', 'Coverage', 'text'), F('premium_estimate', 'প্রিমিয়ামের অনুমান (৳)', 'Premium estimate (৳)', 'number'), F('insurer', 'বীমা কোম্পানি', 'Insurer', 'text')],
      (it) => '<strong>' + esc(it.destination || '') + '</strong> <small class="muted">(' + esc(String(it.days || '')) + ' days · ' + esc(it.status || 'draft') + ')</small>',
      { singleBase: '/api/v2/travel/insurance-drafts/{id}' }));
    addCrud(S({ bn: "মুদ্রার হার (আপনার দেওয়া)", en: "Currency rates (entered by you)" }, '/api/v2/travel/currency-rates',
      [F('from_cur', 'থেকে — USD', 'From — USD', 'text', 1), F('to_cur', 'পর্যন্ত — BDT', 'To — BDT', 'text', 1), F('rate', 'হার', 'Rate', 'number', 1), F('source', 'উৎস', 'Source', 'select', 0, [['bank', 'Bank'], ['exchange', 'Exchange'], ['card', 'Card'], ['other', 'Other']]), F('fee', 'ফি', 'Fee', 'number'), F('recorded_on', 'তারিখ', 'Date', 'date')],
      (it) => '<strong>' + esc(it.from_cur || '') + ' → ' + esc(it.to_cur || '') + '</strong> = ' + esc(String(it.rate)) + ' <small class="muted">(' + esc(it.source || '') + ' · ' + esc(it.recorded_on || '') + ')</small>',
      { singleBase: '/api/v2/travel/currency-rates/{id}' }));
    addCrud(S({ bn: "রোমিং / সিম / ই-সিম", en: "Roaming / SIM / eSIM plans" }, '/api/v2/travel/sim-plans',
      [F('country', 'দেশ', 'Country', 'text', 1), F('provider', 'প্রদানকারী', 'Provider', 'text'), F('plan_type', 'ধরন', 'Type', 'select', 0, [['roaming', 'Roaming'], ['local_sim', 'Local SIM'], ['esim', 'eSIM']]), F('data_gb', 'ডেটা (GB)', 'Data (GB)', 'number'), F('validity_days', 'মেয়াদ (দিন)', 'Validity (days)', 'number'), F('price', 'দাম', 'Price', 'number')],
      (it) => '<strong>' + esc(it.country || '') + ' — ' + esc(it.provider || '') + '</strong> <small class="muted">(' + esc(it.plan_type || '') + ' · ' + esc(String(it.data_gb || '')) + ' GB · ' + esc(fmtMoney(it.price || 0)) + ')</small>',
      { singleBase: '/api/v2/travel/sim-plans/{id}' }));
    addCrud(S({ bn: "দাম কমার সতর্কতা (নিজে যাচাই)", en: "Price-drop watches (check yourself)" }, '/api/v2/travel/price-watches',
      [F('kind', 'ধরন', 'Kind', 'select', 0, [['flight', 'Flight'], ['hotel', 'Hotel']]), F('route_or_hotel', 'রুট / হোটেল', 'Route / hotel', 'text', 1), F('target_price', 'লক্ষ্য দাম (৳)', 'Target price (৳)', 'number', 1), F('current_price', 'বর্তমান দাম (৳)', 'Current price (৳)', 'number')],
      (it) => '<strong>' + esc(it.route_or_hotel || '') + '</strong> — ' + (LANG === 'bn' ? 'লক্ষ্য' : 'target') + ': ' + esc(fmtMoney(it.target_price || 0)) + ' · ' + (LANG === 'bn' ? 'বর্তমান' : 'now') + ': ' + esc(fmtMoney(it.current_price || 0)) + (it.deal_alert ? ' · <b>🎉 ' + (LANG === 'bn' ? 'দাম লক্ষ্যের নিচে!' : 'below target!') + '</b>' : ''),
      { note: { bn: "দাম আপনি নিজে দেন — অ্যাপ লাইভ ভাড়া আনে না।", en: "You enter the price — the app never fetches live fares." }, singleBase: '/api/v2/travel/price-watches/{id}' }));
    addCrud(S({ bn: "গ্রুপ ভ্রমণ", en: "Group trips" }, '/api/v2/travel/group-trips',
      [F('name', 'গ্রুপ ভ্রমণের নাম', 'Group trip name', 'text', 1), F('proposed_dates', 'প্রস্তাবিত তারিখ', 'Proposed dates', 'text'), F('notes', 'নোট', 'Notes', 'text')],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.name || '') + '</strong> <small class="muted">' + esc(it.proposed_dates || '') + '</small>',
      { singleBase: '/api/v2/travel/group-trips/{id}' }));
    addCrud(S({ bn: "গ্রুপের সদস্য", en: "Group members" }, '/api/v2/travel/group-members',
      [F('member_name', 'সদস্যের নাম', 'Member name', 'text', 1), F('budget', 'বাজেট (৳)', 'Budget (৳)', 'number')],
      (it) => '<strong>' + esc(it.member_name || '') + '</strong> <small class="muted">' + esc(fmtMoney(it.budget || 0)) + '</small>',
      { parent: true, parentBase: '/api/v2/travel/group-trips/{id}/members', singleBase: '/api/v2/travel/group-members/{id}' }));
    addCrud(S({ bn: "গ্রুপের ভোট", en: "Group votes" }, '/api/v2/travel/group-votes',
      [F('member_name', 'সদস্য', 'Member', 'text', 1), F('choice', 'পছন্দ — তারিখ/জায়গা', 'Choice — date/place', 'text', 1), F('vote', 'ভোট', 'Vote', 'select', 0, [['yes', 'Yes'], ['no', 'No'], ['maybe', 'Maybe']])],
      (it) => '<strong>' + esc(it.member_name || '') + '</strong> → ' + esc(it.choice || '') + ' <small class="muted">(' + esc(it.vote || '') + ')</small>',
      { parent: true, parentBase: '/api/v2/travel/group-trips/{id}/votes', singleBase: '/api/v2/travel/group-votes/{id}' }));
    addCrud(S({ bn: "গ্রুপের খরচ ও ভাগ", en: "Group costs & split" }, '/api/v2/travel/group-costs',
      [F('description', 'খরচের বিবরণ', 'Description', 'text', 1), F('amount', 'টাকা', 'Amount', 'number', 1), F('paid_by', 'কে দিয়েছে', 'Paid by', 'text')],
      (it) => '<strong>' + esc(it.description || '') + '</strong> — ' + esc(fmtMoney(it.amount || 0)) + ' <small class="muted">(' + esc(it.paid_by || '') + ')</small>',
      { parent: true, parentBase: '/api/v2/travel/group-trips/{id}/costs', singleBase: '/api/v2/travel/group-costs/{id}' }));
    const extra = document.createElement('div'); extra.className = 'crd';
    extra.innerHTML = head('cloud', lt('weather') + ' / ' + lt('convert'), null, null, 'sky') + '<div class="crd-body">'
      + '<div class="form-row"><input id="tv3-lat" placeholder="lat"><input id="tv3-lon" placeholder="lon">'
      + '<button class="btn btn-sm btn-outline" id="tv3-wx">Open-Meteo</button></div><div id="tv3-wxres"></div>'
      + '<div class="form-row"><input id="tv3-cf" placeholder="USD"><input id="tv3-ct" placeholder="BDT">'
      + '<input id="tv3-amt" type="number" value="100"><button class="btn btn-primary" id="tv3-cv">' + esc(lt('convert')) + '</button></div><div id="tv3-cvres"></div>'
      + '<div class="crd-band"><h2>' + esc(lt('sched')) + '</h2></div><div id="tv3-jobs"></div></div>';
    view.appendChild(extra);
    extra.querySelector('#tv3-wx').addEventListener('click', async () => {
      try {
        const d = await api('/api/v2/travel/weather?lat=' + encodeURIComponent(extra.querySelector('#tv3-lat').value) + '&lon=' + encodeURIComponent(extra.querySelector('#tv3-lon').value));
        extra.querySelector('#tv3-wxres').innerHTML = '<p>' + esc(JSON.stringify(d.current || {})) + ' <small class="muted">' + esc(d.source || '') + '</small></p>';
      } catch (e) { extra.querySelector('#tv3-wxres').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    extra.querySelector('#tv3-cv').addEventListener('click', async () => {
      try {
        const d = await api('/api/v2/travel/currency-convert?from=' + encodeURIComponent(extra.querySelector('#tv3-cf').value) + '&to=' + encodeURIComponent(extra.querySelector('#tv3-ct').value) + '&amount=' + encodeURIComponent(extra.querySelector('#tv3-amt').value));
        extra.querySelector('#tv3-cvres').innerHTML = '<p><b>' + esc(String(d.you_receive_estimate)) + ' ' + esc(d.to) + '</b> <small class="muted">' + esc(d.note_en || '') + '</small></p>';
      } catch (e) { extra.querySelector('#tv3-cvres').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    try {
      const j = await api('/api/v2/travel/scheduled-jobs');
      extra.querySelector('#tv3-jobs').innerHTML = (j.items || []).length ? (j.items || []).map((x) => '<div class="crd-row">' + K.tile('clock', 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.kind) + '</div><div class="crd-row-s">' + esc(x.run_at) + ' · ' + esc(x.repeat || '') + ' · ' + esc(x.status || '') + '</div></div></div>').join('') : K.empty('clock', lt('noData'), '', 'slate');
    } catch (e) { extra.querySelector('#tv3-jobs').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    // --- newly wired tools: leave-by, currency compare, price-watch check, offline pack ---
    const extra2 = document.createElement('div'); extra2.className = 'crd';
    extra2.innerHTML = head('compass', lt('leaveBy'), LANG === 'bn' ? 'যাতায়াতের সময় ও বৃষ্টির সম্ভাবনা থেকে হিসাব — লাইভ ট্রাফিক নয়।' : 'Computed from travel time and rain chance — no live traffic.', null, 'teal') + '<div class="crd-body">'
      + '<div class="form-row"><input id="tv3x-ev" type="datetime-local" value="2026-12-02T10:00"><input id="tv3x-flt" placeholder="23.80" value="23.80"><input id="tv3x-fln" placeholder="90.40" value="90.40"><input id="tv3x-tlt" placeholder="23.90" value="23.90"><input id="tv3x-tln" placeholder="90.45" value="90.45"><input id="tv3x-buf" type="number" value="30" placeholder="' + esc(lt('buffer')) + '">'
      + '<button class="btn btn-primary" id="tv3x-lb">' + esc(lt('find')) + '</button> <button class="btn btn-sm btn-outline" id="tv3x-lbs">' + esc(lt('schedule')) + '</button></div><div id="tv3x-lb-out"></div>'
      + '<div class="crd-band"><h2>' + esc(lt('currencyCmp')) + '</h2></div><div class="form-row"><input id="tv3x-cf" placeholder="USD" value="USD"><input id="tv3x-ct" placeholder="BDT" value="BDT"><input id="tv3x-camt" type="number" value="100"><button class="btn btn-primary" id="tv3x-cc">' + esc(lt('find')) + '</button></div><div id="tv3x-cc-out"></div>'
      + '<div class="crd-band"><h2>' + esc(lt('priceCheck')) + '</h2></div><div class="form-row"><input id="tv3x-wid" type="number" placeholder="' + esc(lt('watchId')) + '"><input id="tv3x-cp" type="number" placeholder="' + esc(lt('curPrice')) + '"><button class="btn btn-primary" id="tv3x-pc">' + esc(lt('checkPrice')) + '</button></div>'
      + '<div class="form-row"><input id="tv3x-ra" placeholder="2026-12-10 09:00:00"><select id="tv3x-rp"><option value="once">once</option><option value="daily">daily</option><option value="weekly">weekly</option></select><button class="btn btn-sm btn-outline" id="tv3x-ps">' + esc(lt('schedule')) + '</button></div><div id="tv3x-pc-out"></div>'
      + '<div class="crd-band"><h2>' + esc(lt('offlinePack')) + '</h2></div><div class="form-row"><input id="tv3x-tid" type="number" placeholder="' + esc(lt('tripId')) + '"><input id="tv3x-olat" placeholder="23.81" value="23.81"><input id="tv3x-olon" placeholder="90.41" value="90.41"><button class="btn btn-primary" id="tv3x-pb">' + esc(lt('build')) + '</button> <button class="btn btn-sm btn-outline" id="tv3x-pv">' + esc(lt('viewPack')) + '</button></div><div id="tv3x-p-out"></div></div>';
    view.appendChild(extra2);
    const qx = (id) => extra2.querySelector(id);
    const evTime = () => (qx('#tv3x-ev').value || '').replace('T', ' ');
    qx('#tv3x-lb').addEventListener('click', async () => {
      try {
        const d = await api('/api/v2/travel/leave-by?event_time=' + encodeURIComponent(evTime()) + '&from_lat=' + encodeURIComponent(qx('#tv3x-flt').value) + '&from_lon=' + encodeURIComponent(qx('#tv3x-fln').value) + '&to_lat=' + encodeURIComponent(qx('#tv3x-tlt').value) + '&to_lon=' + encodeURIComponent(qx('#tv3x-tln').value) + '&buffer_min=' + encodeURIComponent(qx('#tv3x-buf').value || 30));
        extra2.dataset.leaveBy = d.leave_by || '';
        qx('#tv3x-lb-out').innerHTML = '<p>' + (LANG === 'bn' ? 'যাতায়াত' : 'Travel') + ': <b>' + esc(String(d.travel_minutes)) + ' min</b> · ' + (LANG === 'bn' ? 'দূরত্ব' : 'distance') + ': ' + esc(String(d.distance_km)) + ' km · ' + (LANG === 'bn' ? 'বৃষ্টির সম্ভাবনা' : 'rain chance') + ': ' + esc(String(d.rain_probability_pct)) + '% · <b>' + (LANG === 'bn' ? 'রওনা' : 'Leave by') + ': ' + esc(d.leave_by || '') + '</b></p>';
      } catch (e) { qx('#tv3x-lb-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    qx('#tv3x-lbs').addEventListener('click', async () => {
      try {
        const runAt = extra2.dataset.leaveBy || prompt(lt('runAt'), '2026-12-02 09:00:00');
        if (!runAt) return;
        const d = await api('/api/v2/travel/leave-by/schedule', { method: 'POST', body: JSON.stringify({ run_at: runAt, repeat: 'once', event_time: evTime(), from_lat: Number(qx('#tv3x-flt').value), from_lon: Number(qx('#tv3x-fln').value), to_lat: Number(qx('#tv3x-tlt').value), to_lon: Number(qx('#tv3x-tln').value), buffer_min: Number(qx('#tv3x-buf').value || 30) }) });
        toast('OK — job #' + (d.job_id || ''));
      } catch (e) { toast(e.message); }
    });
    qx('#tv3x-cc').addEventListener('click', async () => {
      try {
        const d = await api('/api/v2/travel/currency-rates/compare?from=' + encodeURIComponent(qx('#tv3x-cf').value) + '&to=' + encodeURIComponent(qx('#tv3x-ct').value) + '&amount=' + encodeURIComponent(qx('#tv3x-camt').value));
        qx('#tv3x-cc-out').innerHTML = '<p><b>' + esc(String(d.converted ?? d.you_receive_estimate ?? '')) + ' ' + esc(qx('#tv3x-ct').value) + '</b> <small class="muted">' + esc(d.note_en || d.note || '') + '</small></p>';
      } catch (e) { qx('#tv3x-cc-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    qx('#tv3x-pc').addEventListener('click', async () => {
      const wid = qx('#tv3x-wid').value.trim();
      if (!wid) { toast(lt('watchId')); return; }
      try {
        const d = await api('/api/v2/travel/price-watches/' + wid + '/check', { method: 'POST', body: JSON.stringify({ current_price: Number(qx('#tv3x-cp').value) }) });
        qx('#tv3x-pc-out').innerHTML = '<p>' + esc(d.deal_alert ? (LANG === 'bn' ? '🎉 দাম লক্ষ্যের নিচে!' : '🎉 Below target!') : (d.message || d.note_en || 'OK')) + '</p>';
      } catch (e) { qx('#tv3x-pc-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    qx('#tv3x-ps').addEventListener('click', async () => {
      const wid = qx('#tv3x-wid').value.trim();
      if (!wid) { toast(lt('watchId')); return; }
      try {
        const d = await api('/api/v2/travel/price-watches/' + wid + '/schedule-check', { method: 'POST', body: JSON.stringify({ run_at: qx('#tv3x-ra').value, repeat: qx('#tv3x-rp').value }) });
        toast('OK — job #' + (d.job_id || ''));
      } catch (e) { toast(e.message); }
    });
    qx('#tv3x-pb').addEventListener('click', async () => {
      const tid = qx('#tv3x-tid').value.trim();
      if (!tid) { toast(lt('tripId')); return; }
      try {
        const d = await api('/api/v2/travel/trips/' + tid + '/offline-pack', { method: 'POST', body: JSON.stringify({ origin_lat: Number(qx('#tv3x-olat').value), origin_lon: Number(qx('#tv3x-olon').value) }) });
        qx('#tv3x-p-out').innerHTML = '<pre style="white-space:pre-wrap">' + esc(JSON.stringify(d.pack || d, null, 2)) + '</pre>';
      } catch (e) { qx('#tv3x-p-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    qx('#tv3x-pv').addEventListener('click', async () => {
      const tid = qx('#tv3x-tid').value.trim();
      if (!tid) { toast(lt('tripId')); return; }
      try {
        const d = await api('/api/v2/travel/trips/' + tid + '/offline-pack');
        qx('#tv3x-p-out').innerHTML = '<pre style="white-space:pre-wrap">' + esc(JSON.stringify(d.pack || d, null, 2)) + '</pre>';
      } catch (e) { qx('#tv3x-p-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
  };
})();
