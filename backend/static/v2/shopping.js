'use strict';
/* Shopping & e-commerce — v2 page. Category 8 (features 176,177,179-181,186-189,192,197,199,200).
   All prices are user-entered; the history chart is drawn from real entries only. */
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["shopping"] = {
  group_bn: "কেনাকাটা", group_en: "Shopping",
  title_bn: "কেনাকাটা", title_en: "Shopping", icon: "🛒",
  render: async function () {
    const L = {
      bn: { title: "কেনাকাটা", sub: "উইশলিস্ট, দামের ইতিহাস, কেনার তালিকা, অর্ডার, তুলনা, কুপন ও বাজেট — সব দাম আপনার দেওয়া।",
        wish: "উইশলিস্ট", item: "জিনিস", desired: "পছন্দের দাম (৳)", link: "লিংক", priority: "অগ্রাধিকার", shop: "দোকান",
        giftFor: "উপহার কার জন্য", repair: "মেরামতের খরচ (৳)", replace: "নতুন কেনার খরচ (৳)", save: "সংরক্ষণ করুন", del: "মুছুন",
        deal: "ডিল! দাম পছন্দের দামের নিচে", latest: "সর্বশেষ দাম", noData: "এখনো কিছু নেই।",
        prices: "দামের ইতিহাস (আপনার এন্ট্রি)", price: "দাম (৳)", date: "তারিখ", addPrice: "দাম যোগ করুন",
        lists: "কেনার তালিকা", listName: "তালিকার নাম", newList: "নতুন তালিকা", qty: "পরিমাণ", add: "যোগ করুন",
        orders: "অর্ডার (আপনার নিজের কেনাকাটা)", orderId: "অর্ডার আইডি", amount: "টাকা (৳)", status: "অবস্থা",
        delivery: "ডেলিভারির তারিখ", compare: "দামের তুলনা (দোকানভিত্তিক)", months: "কিস্তির মাস", monthly: "মাসিক কিস্তি",
        cheapest: "সবচেয়ে সস্তা", coupons: "কুপন / ভাউচার", code: "কোড", discount: "ছাড়", expiry: "মেয়াদ",
        budgets: "কেনাকাটার বাজেট ও সতর্কতা", category: "ক্যাটাগরি", limit: "সীমা (৳)", month: "মাস (YYYY-MM)",
        spent: "খরচ হয়েছে", remaining: "বাকি", over: "সীমা ছাড়িয়ে গেছে!", note: "নোট", repairVs: "মেরামত বনাম নতুন",
        priceHist: "দামের ইতিহাস", close: "বন্ধ করুন" },
      en: { title: "Shopping", sub: "Wishlist, price history, shopping lists, orders, comparison, coupons and budgets — every price is entered by you.",
        wish: "Wishlist", item: "Item", desired: "Desired price (৳)", link: "Link", priority: "Priority", shop: "Shop",
        giftFor: "Gift for", repair: "Repair cost (৳)", replace: "Replacement cost (৳)", save: "Save", del: "Delete",
        deal: "Deal! Latest price is at or below your desired price", latest: "Latest price", noData: "Nothing yet.",
        prices: "Price history (your entries)", price: "Price (৳)", date: "Date", addPrice: "Add price",
        lists: "Shopping lists", listName: "List name", newList: "New list", qty: "Qty", add: "Add",
        orders: "Orders (your own purchases)", orderId: "Order ID", amount: "Amount (৳)", status: "Status",
        delivery: "Delivery date", compare: "Price comparison (by shop)", months: "EMI months", monthly: "Monthly instalment",
        cheapest: "Cheapest", coupons: "Coupons / vouchers", code: "Code", discount: "Discount", expiry: "Expiry",
        budgets: "Shopping budgets & alerts", category: "Category", limit: "Limit (৳)", month: "Month (YYYY-MM)",
        spent: "Spent", remaining: "Remaining", over: "Over budget!", note: "Note", repairVs: "Repair vs replace",
        priceHist: "Price history", close: "Close" }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    const K = window.__CARDKIT__ || null;
    const head = (icon, title, sub, count, tint) => K ? K.cardHead(icon, title, sub, count, tint) : '<h3>' + esc(title) + '</h3>';
    const setCount = (listSel, n) => { const el = document.querySelector(listSel); const c = el && el.closest('.crd'); if (!c) return; const b = c.querySelector('.crd-head-side .badge'); if (b) b.textContent = String(n); };
    const EMOJI_ICON = { '🛒': ['cart', 'amber'], '📈': ['chart', 'green'], '📝': ['list', 'slate'], '📦': ['bag', 'amber'], '⚖️': ['sliders', 'slate'], '🎟️': ['tag', 'rose'], '💰': ['money', 'gold'] };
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
      + '<div class="crd">' + head('gift', lt('wish'), null, 0, 'rose') + '<div class="crd-body">'
      + '<form id="sh-wish-form"><div class="form-grid form-grid-3">'
      + '<div class="field"><label>' + esc(lt('item')) + '</label><input id="sh-witem" required placeholder="' + esc(lt('item')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('desired')) + '</label><input id="sh-wprice" type="number" min="0" step="0.01" placeholder="' + esc(lt('desired')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('priority')) + '</label><select id="sh-wpri">' + sel([['low','Low / কম'],['medium','Medium / মাঝারি'],['high','High / বেশি']], 'medium') + '</select></div>'
      + '<div class="field"><label>' + esc(lt('shop')) + '</label><input id="sh-wshop" placeholder="' + esc(lt('shop')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('giftFor')) + '</label><input id="sh-wgift" placeholder="' + esc(lt('giftFor')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('link')) + '</label><input id="sh-wlink" placeholder="' + esc(lt('link')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('repair')) + '</label><input id="sh-wrep" type="number" min="0" step="0.01" placeholder="' + esc(lt('repair')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('replace')) + '</label><input id="sh-wrepl" type="number" min="0" step="0.01" placeholder="' + esc(lt('replace')) + '"></div></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="sh-wish"></div></div></div>'
      + '<div class="crd">' + head('chart', lt('prices'), null, 0, 'green') + '<div class="crd-body">'
      + '<form id="sh-price-form"><div class="form-grid form-grid-4">'
      + '<div class="field"><label>' + esc(lt('item')) + '</label><input id="sh-pitem" required placeholder="' + esc(lt('item')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('shop')) + '</label><input id="sh-pshop" placeholder="' + esc(lt('shop')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('price')) + '</label><input id="sh-pprice" required type="number" min="0" step="0.01" placeholder="' + esc(lt('price')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('date')) + '</label><input id="sh-pdate" type="date"></div></div><button class="btn btn-primary" type="submit">' + esc(lt('addPrice')) + '</button></form>'
      + '<div id="sh-chart"></div><div id="sh-prices"></div></div></div>'
      + '<div class="crd">' + head('list', lt('lists'), null, 0, 'amber') + '<div class="crd-body">'
      + '<form id="sh-list-form"><div class="form-row"><input id="sh-lname" required placeholder="' + esc(lt('listName')) + '">'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('newList')) + '</button></div></form><div id="sh-lists"></div></div></div>'
      + '<div class="crd">' + head('bag', lt('orders'), null, 0, 'sky') + '<div class="crd-body">'
      + '<form id="sh-order-form"><div class="form-grid form-grid-3">'
      + '<div class="field"><label>' + esc(lt('orderId')) + '</label><input id="sh-oid" required placeholder="' + esc(lt('orderId')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('shop')) + '</label><input id="sh-oshop" placeholder="' + esc(lt('shop')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('amount')) + '</label><input id="sh-oamt" type="number" min="0" step="0.01" placeholder="' + esc(lt('amount')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('status')) + '</label><select id="sh-ostat">' + sel([['ordered','Ordered / অর্ডার হয়েছে'],['shipped','Shipped / পাঠানো হয়েছে'],['delivered','Delivered / ডেলিভারি হয়েছে'],['cancelled','Cancelled / বাতিল'],['returned','Returned / ফেরত'],['refunded','Refunded / টাকা ফেরত']], 'ordered') + '</select></div>'
      + '<div class="field"><label>' + esc(lt('delivery')) + '</label><input id="sh-odel" type="date" placeholder="' + esc(lt('delivery')) + '"></div></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="sh-orders"></div></div></div>'
      + '<div class="crd">' + head('sliders', lt('compare'), null, 0, 'slate') + '<div class="crd-body"><p class="muted">EMI = ' + esc(lt('price')) + ' ÷ ' + esc(lt('months')) + ' — ' + (LANG === 'bn' ? 'সুদ যোগ হয় না।' : 'no interest added.') + '</p>'
      + '<form id="sh-cmp-form"><div class="form-grid form-grid-4">'
      + '<div class="field"><label>' + esc(lt('item')) + '</label><input id="sh-citem" required placeholder="' + esc(lt('item')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('shop')) + '</label><input id="sh-cshop" placeholder="' + esc(lt('shop')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('price')) + '</label><input id="sh-cprice" required type="number" min="0" step="0.01" placeholder="' + esc(lt('price')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('months')) + '</label><input id="sh-cmonths" type="number" min="1" max="120" placeholder="' + esc(lt('months')) + '"></div></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('add')) + '</button></form><div id="sh-cmp"></div></div></div>'
      + '<div class="crd">' + head('tag', lt('coupons'), null, 0, 'gold') + '<div class="crd-body">'
      + '<form id="sh-coupon-form"><div class="form-grid form-grid-4">'
      + '<div class="field"><label>' + esc(lt('code')) + '</label><input id="sh-ccode" required placeholder="' + esc(lt('code')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('shop')) + '</label><input id="sh-cshop" placeholder="' + esc(lt('shop')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('discount')) + '</label><input id="sh-cdisc" placeholder="' + esc(lt('discount')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('expiry')) + '</label><input id="sh-cexp" type="date"></div></div><button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="sh-coupons"></div></div></div>'
      + '<div class="crd">' + head('money', lt('budgets'), null, 0, 'teal') + '<div class="crd-body">'
      + '<form id="sh-budget-form"><div class="form-grid form-grid-3">'
      + '<div class="field"><label>' + esc(lt('category')) + '</label><input id="sh-bcat" required placeholder="' + esc(lt('category')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('limit')) + '</label><input id="sh-blimit" required type="number" min="0" step="0.01" placeholder="' + esc(lt('limit')) + '"></div>'
      + '<div class="field"><label>' + esc(lt('month')) + '</label><input id="sh-bmonth" required placeholder="YYYY-MM" value="' + esc(new Date().toISOString().slice(0, 7)) + '"></div></div>'
      + '<button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button></form><div id="sh-alerts"></div><div id="sh-budgets"></div></div></div>';

    const q = (s) => view.querySelector(s);
    const delBtn = (id, cls) => '<button class="btn btn-sm btn-danger" data-' + cls + '="' + esc(id) + '">' + esc(lt('del')) + '</button>';

    const loadWish = async () => {
      try {
        const d = await api('/api/v2/shopping/wishlist');
        setCount('#sh-wish', (d.items || []).length);
        q('#sh-wish').innerHTML = (d.items || []).length ? (d.items || []).map((w) =>
          '<div class="crd-row">' + K.tile('gift', 'rose') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(w.item) + (w.shop ? ' · ' + esc(w.shop) : '') + '</div>'
          + '<div class="crd-row-s">' + esc(w.priority)
          + (w.gift_for ? ' · ' + esc(lt('giftFor')) + ': ' + esc(w.gift_for) : '')
          + (w.desired_price != null ? ' · ' + esc(lt('desired')) + ': ' + esc(fmtMoney(w.desired_price)) : '')
          + (w.latest_price ? ' · ' + esc(lt('latest')) + ': ' + esc(fmtMoney(w.latest_price.price)) + ' @ ' + esc(w.latest_price.shop || '') + ' (' + esc(w.latest_price.recorded_on || w.latest_price.created_at || '') + ')' : '')
          + (w.repair_vs_replace ? ' · ' + esc(lt('repairVs')) + ': ' + esc(w.repair_vs_replace) : '') + '</div>'
          + (w.deal_alert ? '<div><b>🎉 ' + esc(lt('deal')) + '</b></div>' : '')
          + (w.link ? '<div class="crd-row-s"><a href="' + esc(w.link) + '" target="_blank" rel="noopener">' + esc(w.link) + '</a></div>' : '')
          + '<div class="crd-chips">' + K.chip(w.priority, w.priority === 'high' ? 'warn' : 'neutral') + '</div></div>'
          + '<div class="crd-row-side">' + delBtn(w.id, 'wish') + ' <button class="btn btn-sm btn-outline" data-wish-hist="' + esc(w.id) + '">' + esc(lt('priceHist')) + '</button></div></div>').join('')
          : emptyIco('🛒', esc(lt('noData')), esc(lt('add')), '#sh-witem');
        q('#sh-wish').querySelectorAll('[data-wish]').forEach((b) => b.addEventListener('click', async () => {
          if (!confirm(lt('del') + '?')) return;
          await api('/api/v2/shopping/wishlist/' + b.getAttribute('data-wish'), { method: 'DELETE' }); loadWish();
        }));
        q('#sh-wish').querySelectorAll('[data-wish-hist]').forEach((b) => b.addEventListener('click', async () => {
          const claimed = prompt(LANG === 'bn' ? 'দোকানের "আগের দাম" কত ছিল? (না জানলে খালি রাখুন)' : 'Claimed "was" price? (leave blank if unknown)', '');
          try {
            const d = await api('/api/v2/shopping/wishlist/' + b.getAttribute('data-wish-hist') + '/price-history' + (claimed ? '?claimed_was=' + encodeURIComponent(claimed) : ''));
            const hist = d.history || d.prices || d.items || [];
            openModal('<h2>' + esc(lt('priceHist')) + '</h2>' + (hist.length ? hist.map((p) => '<p>' + esc(p.recorded_on || p.created_at || '') + ' — <b>' + esc(fmtMoney(p.price)) + '</b> @ ' + esc(p.shop || '') + '</p>').join('') : '<p class="muted">' + esc(lt('noData')) + '</p>') + (d.verdict ? '<p><b>' + esc(d.verdict) + '</b></p>' : '') + (d.note_en ? '<p class="muted">' + esc(d.note_en) + '</p>' : '') + '<button class="btn" id="sh-hist-close">' + esc(lt('close')) + '</button>');
            document.querySelector('#sh-hist-close').onclick = closeModal;
          } catch (e) { toast(e.message); }
        }));
      } catch (e) { q('#sh-wish').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadPrices = async () => {
      try {
        const d = await api('/api/v2/shopping/prices?limit=100');
        const items = d.items || [];
        // SVG chart from real data only (grouped by item, latest 20 points)
        if (items.length >= 2) {
          const pts = items.slice(-20);
          const vals = pts.map((p) => Number(p.price));
          const mn = Math.min.apply(null, vals), mx = Math.max.apply(null, vals);
          const W = 520, H = 120, pad = 8;
          const X = (i) => pad + (W - 2 * pad) * (pts.length > 1 ? i / (pts.length - 1) : 0.5);
          const Y = (v) => H - pad - (H - 2 * pad) * (mx > mn ? (v - mn) / (mx - mn) : 0.5);
          const line = pts.map((p, i) => (i ? 'L' : 'M') + X(i).toFixed(1) + ',' + Y(Number(p.price)).toFixed(1)).join(' ');
          q('#sh-chart').innerHTML = '<svg viewBox="0 0 ' + W + ' ' + H + '" style="width:100%;max-width:560px" role="img"><path d="' + esc(line) + '" fill="none" stroke="var(--accent,#2563eb)" stroke-width="2"/>'
            + pts.map((p, i) => '<circle cx="' + X(i).toFixed(1) + '" cy="' + Y(Number(p.price)).toFixed(1) + '" r="3" fill="var(--accent,#2563eb)"><title>' + esc(p.item) + ' ' + esc(fmtMoney(p.price)) + '</title></circle>').join('')
            + '</svg><p class="muted">' + esc(fmtMoney(mn)) + ' – ' + esc(fmtMoney(mx)) + '</p>';
        } else { q('#sh-chart').innerHTML = ''; }
        setCount('#sh-prices', items.length);
        q('#sh-prices').innerHTML = items.length ? items.slice().reverse().map((p) =>
          '<div class="crd-row">' + K.tile('chart', 'green') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(p.item) + ' — ' + esc(fmtMoney(p.price)) + '</div>'
          + '<div class="crd-row-s">' + esc(p.shop || '—') + ' · ' + esc(p.recorded_on || p.created_at || '') + '</div></div>'
          + '<div class="crd-row-side">' + delBtn(p.id, 'price') + '</div></div>').join('')
          : emptyIco('📈', esc(lt('noData')), esc(lt('addPrice')), '#sh-pitem');
        q('#sh-prices').querySelectorAll('[data-price]').forEach((b) => b.addEventListener('click', async () => {
          if (!confirm(lt('del') + '?')) return;
          await api('/api/v2/shopping/prices/' + b.getAttribute('data-price'), { method: 'DELETE' }); loadPrices(); loadWish();
        }));
      } catch (e) { q('#sh-prices').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadLists = async () => {
      try {
        const d = await api('/api/v2/shopping/lists');
        setCount('#sh-lists', (d.items || []).length);
        q('#sh-lists').innerHTML = (d.items || []).length ? (d.items || []).map((l) =>
          '<div class="crd">' + K.cardHead('list', l.name, '✅ ' + String(l.done_count || 0) + '/' + String((l.items || []).length), null, 'amber')
          + '<div class="crd-body"><div style="float:right">' + delBtn(l.id, 'list') + '</div>'
          + '<div>' + (l.items || []).map((it) =>
            '<label class="check-row"><input type="checkbox" data-li="' + esc(it.id) + '"' + (it.done ? ' checked' : '') + '>'
            + '<span>' + esc(it.item) + ' ×' + esc(String(it.quantity)) + '</span></label>').join('') + '</div>'
          + '<div class="form-row"><input data-newitem="' + esc(l.id) + '" placeholder="' + esc(lt('item')) + '">'
          + '<button class="btn btn-sm btn-primary" data-additem="' + esc(l.id) + '">' + esc(lt('add')) + '</button></div></div></div>').join('')
          : emptyIco('📝', esc(lt('noData')), esc(lt('newList')), '#sh-lname');
        q('#sh-lists').querySelectorAll('[data-list]').forEach((b) => b.addEventListener('click', async () => {
          if (!confirm(lt('del') + '?')) return;
          await api('/api/v2/shopping/lists/' + b.getAttribute('data-list'), { method: 'DELETE' }); loadLists();
        }));
        q('#sh-lists').querySelectorAll('[data-li]').forEach((cb) => cb.addEventListener('change', async () => {
          await api('/api/v2/shopping/list-items/' + cb.getAttribute('data-li'), { method: 'PUT', body: JSON.stringify({ done: cb.checked }) }); loadLists();
        }));
        q('#sh-lists').querySelectorAll('[data-additem]').forEach((b) => b.addEventListener('click', async () => {
          const lid = b.getAttribute('data-additem');
          const inp = q('#sh-lists').querySelector('[data-newitem="' + lid + '"]');
          const v = inp.value.trim();
          if (!v) return;
          await api('/api/v2/shopping/lists/' + lid + '/items', { method: 'POST', body: JSON.stringify({ item: v }) }); loadLists();
        }));
      } catch (e) { q('#sh-lists').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadOrders = async () => {
      try {
        const d = await api('/api/v2/shopping/orders');
        setCount('#sh-orders', (d.items || []).length);
        q('#sh-orders').innerHTML = ((d.items || []).length ? (d.items || []).map((o) =>
          '<div class="crd-row">' + K.tile('bag', 'sky') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(o.order_id) + ' · ' + esc(o.shop || '—') + ' — ' + esc(fmtMoney(o.amount)) + '</div>'
          + '<div class="crd-row-s">' + esc(o.status) + (o.delivery_date ? ' · ' + esc(o.delivery_date) : '') + ' ' + esc(o.note || '') + '</div>'
          + '<div class="crd-chips">' + K.chip(o.status, o.status === 'delivered' ? 'ok' : (o.status === 'cancelled' || o.status === 'returned' ? 'danger' : 'info')) + '</div></div>'
          + '<div class="crd-row-side">' + delBtn(o.id, 'order') + '</div></div>').join('')
          : emptyIco('📦', esc(lt('noData')), esc(lt('add')), '#sh-oid'))
          // v3.1.3 (sweep, ID 189): render the honest official-tracking handoff
          // the API returns — the list itself is only the user's own entries.
          + ((d.track_official || []).length ? '<p class="muted" style="margin-top:8px">' + esc(LANG === 'bn' ? (d.note_bn || '') : (d.note_en || '')) + '</p><p>'
          + d.track_official.map((l) => { const nm = LANG === 'bn' ? (l.name_bn || l.name_en || '') : (l.name_en || l.name_bn || ''); return l.url ? '<a href="' + esc(l.url) + '" target="_blank" rel="noopener">🔗 ' + esc(nm) + '</a>' : esc(nm); }).join(' · ') + '</p>' : '');
        q('#sh-orders').querySelectorAll('[data-order]').forEach((b) => b.addEventListener('click', async () => {
          if (!confirm(lt('del') + '?')) return;
          await api('/api/v2/shopping/orders/' + b.getAttribute('data-order'), { method: 'DELETE' }); loadOrders();
        }));
      } catch (e) { q('#sh-orders').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadCmp = async () => {
      try {
        const d = await api('/api/v2/shopping/compare?limit=100');
        const items = d.items || [];
        const groups = {};
        items.forEach((x) => { (groups[x.item] = groups[x.item] || []).push(x); });
        setCount('#sh-cmp', Object.keys(groups).length);
        q('#sh-cmp').innerHTML = Object.keys(groups).length ? Object.keys(groups).map((name) =>
          '<div class="crd">' + K.cardHead('tag', name, lt('cheapest') + ': ' + (d.cheapest_by_item[name] || ''), null, 'slate') + '<div class="crd-body">'
          + groups[name].map((x) => '<div class="crd-row">' + K.tile('tag', 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.shop || '—') + ' — ' + esc(fmtMoney(x.price)) + '</div>'
            + '<div class="crd-row-s">' + (x.monthly != null ? esc(lt('monthly')) + ': ' + esc(fmtMoney(x.monthly)) + ' × ' + esc(String(x.months)) : '') + ' ' + esc(x.note || '') + '</div></div>'
            + '<div class="crd-row-side">' + delBtn(x.id, 'cmp') + '</div></div>').join('') + '</div></div>').join('')
          : emptyIco('⚖️', esc(lt('noData')), esc(lt('add')), '#sh-citem');
        q('#sh-cmp').querySelectorAll('[data-cmp]').forEach((b) => b.addEventListener('click', async () => {
          if (!confirm(lt('del') + '?')) return;
          await api('/api/v2/shopping/compare/' + b.getAttribute('data-cmp'), { method: 'DELETE' }); loadCmp();
        }));
      } catch (e) { q('#sh-cmp').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadCoupons = async () => {
      try {
        const d = await api('/api/v2/shopping/coupons');
        setCount('#sh-coupons', (d.items || []).length);
        q('#sh-coupons').innerHTML = (d.items || []).length ? (d.items || []).map((c) =>
          '<div class="crd-row">' + K.tile('tag', 'gold') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(c.code) + ' · ' + esc(c.shop || '—') + ' · ' + esc(c.discount || '') + '</div>'
          + '<div class="crd-row-s">' + esc(lt('expiry')) + ': ' + esc(c.expiry_date || '—') + '</div>'
          + (c.used ? '<div class="crd-chips">' + K.chip('used', 'neutral') + '</div>' : '') + '</div>'
          + '<div class="crd-row-side">' + delBtn(c.id, 'coupon') + '</div></div>').join('')
          : emptyIco('🎟️', esc(lt('noData')), esc(lt('add')), '#sh-ccode');
        q('#sh-coupons').querySelectorAll('[data-coupon]').forEach((b) => b.addEventListener('click', async () => {
          if (!confirm(lt('del') + '?')) return;
          await api('/api/v2/shopping/coupons/' + b.getAttribute('data-coupon'), { method: 'DELETE' }); loadCoupons();
        }));
      } catch (e) { q('#sh-coupons').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    const loadBudgets = async () => {
      try {
        const month = new Date().toISOString().slice(0, 7);
        const [a, b] = await Promise.all([api('/api/v2/shopping/budget-alerts?month=' + month), api('/api/v2/shopping/budgets')]);
        q('#sh-alerts').innerHTML = (a.alerts || []).length ? (a.alerts || []).map((x) =>
          '<div class="crd-row">' + K.tile('money', 'teal') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.category) + '</div>'
          + '<div class="crd-row-s">' + esc(lt('spent')) + ': ' + esc(fmtMoney(x.spent)) + ' / ' + esc(fmtMoney(x.limit_amount)) + ' (' + esc(String(x.percent)) + '%)' + (x.over ? '' : ' · ' + esc(lt('remaining')) + ': ' + esc(fmtMoney(x.remaining))) + '</div>'
          + K.bar(x.percent, x.over ? 'danger' : 'ok')
          + (x.over ? '<div class="crd-chips">' + K.chip(lt('over'), 'danger') + '</div>' : '') + '</div></div>').join('')
          : emptyIco('💰', esc(lt('noData')), esc(lt('add')), '#sh-bcat');
        setCount('#sh-budgets', (b.items || []).length);
        q('#sh-budgets').innerHTML = (b.items || []).length ? (b.items || []).map((x) =>
          '<div class="crd-row">' + K.tile('money', 'teal') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.category) + '</div><div class="crd-row-s">' + esc(x.month) + ' · ' + esc(fmtMoney(x.limit_amount)) + '</div></div>'
          + '<div class="crd-row-side">' + delBtn(x.id, 'budget') + '</div></div>').join('') : K.empty('money', lt('noData'), '', 'teal');
        q('#sh-budgets').querySelectorAll('[data-budget]').forEach((bb) => bb.addEventListener('click', async () => {
          if (!confirm(lt('del') + '?')) return;
          await api('/api/v2/shopping/budgets/' + bb.getAttribute('data-budget'), { method: 'DELETE' }); loadBudgets();
        }));
      } catch (e) { q('#sh-alerts').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };

    q('#sh-wish-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/v2/shopping/wishlist', { method: 'POST', body: JSON.stringify({
          item: q('#sh-witem').value.trim(), desired_price: q('#sh-wprice').value ? Number(q('#sh-wprice').value) : undefined,
          priority: q('#sh-wpri').value, shop: q('#sh-wshop').value.trim(), gift_for: q('#sh-wgift').value.trim(),
          link: q('#sh-wlink').value.trim(),
          repair_cost: q('#sh-wrep').value ? Number(q('#sh-wrep').value) : undefined,
          replacement_cost: q('#sh-wrepl').value ? Number(q('#sh-wrepl').value) : undefined }) });
        e.target.reset(); toast('OK'); loadWish();
      } catch (err) { toast(err.message); }
    });
    q('#sh-price-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/v2/shopping/prices', { method: 'POST', body: JSON.stringify({
          item: q('#sh-pitem').value.trim(), shop: q('#sh-pshop').value.trim(),
          price: Number(q('#sh-pprice').value), recorded_on: q('#sh-pdate').value || undefined }) });
        e.target.reset(); toast('OK'); loadPrices(); loadWish();
      } catch (err) { toast(err.message); }
    });
    q('#sh-list-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/v2/shopping/lists', { method: 'POST', body: JSON.stringify({ name: q('#sh-lname').value.trim() }) });
        e.target.reset(); toast('OK'); loadLists();
      } catch (err) { toast(err.message); }
    });
    q('#sh-order-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/v2/shopping/orders', { method: 'POST', body: JSON.stringify({
          order_id: q('#sh-oid').value.trim(), shop: q('#sh-oshop').value.trim(),
          amount: q('#sh-oamt').value ? Number(q('#sh-oamt').value) : 0, status: q('#sh-ostat').value,
          delivery_date: q('#sh-odel').value || undefined }) });
        e.target.reset(); toast('OK'); loadOrders();
      } catch (err) { toast(err.message); }
    });
    q('#sh-cmp-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/v2/shopping/compare', { method: 'POST', body: JSON.stringify({
          item: q('#sh-citem').value.trim(), shop: q('#sh-cshop').value.trim(),
          price: Number(q('#sh-cprice').value), months: q('#sh-cmonths').value ? Number(q('#sh-cmonths').value) : undefined }) });
        e.target.reset(); toast('OK'); loadCmp();
      } catch (err) { toast(err.message); }
    });
    q('#sh-coupon-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/v2/shopping/coupons', { method: 'POST', body: JSON.stringify({
          code: q('#sh-ccode').value.trim(), shop: q('#sh-cshop').value.trim(),
          discount: q('#sh-cdisc').value.trim(), expiry_date: q('#sh-cexp').value || undefined }) });
        e.target.reset(); toast('OK'); loadCoupons();
      } catch (err) { toast(err.message); }
    });
    q('#sh-budget-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/v2/shopping/budgets', { method: 'POST', body: JSON.stringify({
          category: q('#sh-bcat').value.trim(), limit_amount: Number(q('#sh-blimit').value), month: q('#sh-bmonth').value.trim() }) });
        e.target.reset(); toast('OK'); loadBudgets();
      } catch (err) { toast(err.message); }
    });
    await Promise.all([loadWish(), loadPrices(), loadLists(), loadOrders(), loadCmp(), loadCoupons(), loadBudgets()]);
  }
};

/* ---- v3 additions (see module docstring for live-service limits) ---- */
(function () {
  const orig = window.V2PAGES["shopping"].render;
  window.V2PAGES["shopping"].render = async function () {
    await orig.apply(this, arguments);
    const view = document.querySelector('#view');
    const L2 = { bn: { save: "সংরক্ষণ করুন", del: "মুছুন", noData: "এখনো কিছু নেই।", parentId: "প্যারেন্ট আইডি", add: "যোগ করুন" },
                 en: { save: "Save", del: "Delete", noData: "Nothing yet.", parentId: "Parent ID", add: "Add" } };
    const K = window.__CARDKIT__ || null;
    const head = (icon, title, sub, count, tint) => K ? K.cardHead(icon, title, sub, count, tint) : '<h3>' + esc(title) + '</h3>';
    const setCount = (cardEl, n) => { if (!cardEl) return; const b = cardEl.querySelector('.crd-head-side .badge'); if (b) b.textContent = String(n); };
    const EMOJI_ICON2 = { '📦': ['bag', 'amber'], '📅': ['calendar', 'slate'], '💊': ['activity', 'green'] };
    const emptyIco2 = (ico, msg, cta, focus) => {
      const ic = EMOJI_ICON2[ico] || ['info', 'slate'];
      return K ? K.empty(ic[0], lt('noData'), cta ? '<button type="button" class="btn btn-sm btn-outline" data-empty-focus="' + focus + '">' + cta + '</button>' : '', ic[1])
        : '<div class="empty has-ico"><span class="empty-ico">' + ico + '</span><p>' + msg + '</p>' + (cta ? '<button type="button" class="btn btn-sm btn-outline" data-empty-focus="' + focus + '">' + cta + '</button>' : '') + '</div>';
    };
    const ICON = { '/api/v2/shopping/size-profiles': ['user', 'slate'], '/api/v2/shopping/size-charts': ['tag', 'amber'], '/api/v2/shopping/baby-profiles': ['heart', 'rose'], '/api/v2/shopping/baby-subs': ['bag', 'rose'], '/api/v2/shopping/medicines': ['activity', 'green'], '/api/v2/shopping/beauty-profiles': ['spark', 'rose'], '/api/v2/shopping/beauty-products': ['spark', 'rose'], '/api/v2/shopping/furniture': ['home', 'amber'], '/api/v2/shopping/review-checks': ['search', 'slate'], '/api/v2/shopping/outfits': ['star', 'gold'], '/api/v2/shopping/outfit-items': ['star', 'gold'], '/api/v2/shopping/sales': ['percent', 'green'], '/api/v2/shopping/sale-items': ['percent', 'green'], '/api/v2/shopping/auth-checks': ['shield', 'teal'], '/api/v2/shopping/custom-orders': ['gift', 'amber'], '/api/v2/shopping/sub-boxes': ['bag', 'sky'], '/api/v2/shopping/intl-orders': ['globe', 'sky'] };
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
            + '<div class="crd-row-side"><button class="btn btn-sm btn-danger" data-del="' + esc(it.id) + '">' + esc(lt('del')) + '</button></div></div>').join('')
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
    addCrud(S({ bn: 'সাইজ প্রোফাইল', en: 'Size profiles' }, '/api/v2/shopping/size-profiles',
      [F('person', 'ব্যক্তি', 'Person', 'text', 1), F('height_cm', 'উচ্চতা (সেমি)', 'Height (cm)', 'number', 0), F('weight_kg', 'ওজন (কেজি)', 'Weight (kg)', 'number', 0), F('fit', 'ফিট', 'Fit', 'select', 0, [['slim', 'Slim'], ['regular', 'Regular'], ['loose', 'Loose']]), F('foot_cm', 'পায়ের দৈর্ঘ্য (সেমি)', 'Foot length (cm)', 'number', 0), F('chest_cm', 'বুক (সেমি)', 'Chest (cm)', 'number', 0)],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.person || '') + '</strong> <small class="muted">(' + esc(String(it.height_cm || '')) + ' cm · ' + esc(String(it.foot_cm || '')) + ' cm foot)</small>', { singleBase: '/api/v2/shopping/size-profiles/{id}' }));
    addCrud(S({ bn: 'সাইজ চার্ট (দোকানের, আপনার দেওয়া)', en: "Size charts (shop's, entered by you)" }, '/api/v2/shopping/size-charts',
      [F('brand', 'ব্র্যান্ড', 'Brand', 'text', 1), F('item_type', 'জিনিস', 'Item', 'select', 0, [['shirt', 'Shirt'], ['panjabi', 'Panjabi'], ['shari', 'Shari'], ['shoe', 'Shoe'], ['other', 'Other']]), F('size_label', 'সাইজ', 'Size', 'text', 1), F('measurement_cm', 'মাপ (সেমি)', 'Measurement (cm)', 'number', 1)],
      (it) => '<strong>' + esc(it.brand || '') + ' — ' + esc(it.size_label || '') + '</strong> <small class="muted">(' + esc(it.item_type || '') + ' · ' + esc(String(it.measurement_cm)) + ' cm)</small>', { singleBase: '/api/v2/shopping/size-charts/{id}' }));
    addCrud(S({ bn: 'শিশুর প্রোফাইল', en: 'Baby profiles' }, '/api/v2/shopping/baby-profiles',
      [F('child_name', 'শিশুর নাম', 'Child name', 'text', 1), F('age_months', 'বয়স (মাস)', 'Age (months)', 'number', 0)],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.child_name || '') + '</strong> <small class="muted">(' + esc(String(it.age_months || '')) + ' months)</small>', { singleBase: '/api/v2/shopping/baby-profiles/{id}' }));
    addCrud(S({ bn: 'শিশুর পণ্যের সাবস্ক্রিপশন', en: 'Baby product subscriptions' }, '/api/v2/shopping/baby-subs',
      [F('product', 'পণ্য — ডায়াপার/দুধ', 'Product', 'text', 1), F('usage_per_day', 'দৈনিক ব্যবহার', 'Use per day', 'number', 1), F('stock_qty', 'মজুদ', 'Stock', 'number', 1), F('price', 'দাম (৳)', 'Price (৳)', 'number', 0), F('delivery_interval_days', 'ডেলিভারি ব্যবধান (দিন)', 'Delivery interval (days)', 'number', 0)],
      (it) => '<strong>' + esc(it.product || '') + '</strong> — ' + (it.days_left != null ? esc(String(it.days_left)) + ' ' + (LANG==='bn' ? 'দিন বাকি' : 'days left') : '') + (it.running_low ? ' · <b>' + (LANG==='bn' ? 'প্রায় শেষ!' : 'running low!') + '</b>' : ''), { parent: true, parentBase: '/api/v2/shopping/baby-profiles/{id}/subs', singleBase: '/api/v2/shopping/baby-subs/{id}' }));
    addCrud(S({ bn: 'ওষুধের অর্ডার / মজুদ', en: 'Medicine orders & stock' }, '/api/v2/shopping/medicines',
      [F('name', 'ওষুধের নাম', 'Medicine name', 'text', 1), F('dose', 'ডোজ', 'Dose', 'text', 0), F('qty', 'পরিমাণ', 'Qty', 'number', 0), F('pharmacy', 'ফার্মেসি', 'Pharmacy', 'text', 0), F('price', 'দাম (৳)', 'Price (৳)', 'number', 0), F('expiry_date', 'মেয়াদ শেষ', 'Expiry', 'date', 0), F('refill_date', 'আবার কেনার তারিখ', 'Refill date', 'date', 0)],
      (it) => '<strong>' + esc(it.name || '') + '</strong> <small class="muted">(' + esc(it.dose || '') + ' · ' + esc(it.pharmacy || '') + ')' + (it.dose_conflict ? ' · <b>' + (LANG==='bn' ? 'ডোজের সতর্কতা — ডাক্তারকে জিজ্ঞেস করুন' : 'dose warning — ask your doctor') + '</b>' : '') + (it.refill_soon ? ' · <b>refill soon</b>' : '') + '</small>', { note: { bn: 'ডোজ বদলানোর আগে ডাক্তারকে জিজ্ঞেস করুন।', en: 'Ask your doctor before changing a dose.' }, singleBase: '/api/v2/shopping/medicines/{id}' }));
    addCrud(S({ bn: 'ত্বকের প্রোফাইল', en: 'Skin profiles' }, '/api/v2/shopping/beauty-profiles',
      [F('skin_type', 'ত্বকের ধরন', 'Skin type', 'select', 0, [['oily', 'Oily'], ['dry', 'Dry'], ['sensitive', 'Sensitive'], ['combination', 'Combination'], ['normal', 'Normal']]), F('concerns', 'সমস্যা', 'Concerns', 'text', 0)],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.skin_type || '') + '</strong> <small class="muted">' + esc(it.concerns || '') + '</small>', { singleBase: '/api/v2/shopping/beauty-profiles/{id}' }));
    addCrud(S({ bn: 'সৌন্দর্যের পণ্য ও ফলাফল', en: 'Beauty products & results' }, '/api/v2/shopping/beauty-products',
      [F('product', 'পণ্য', 'Product', 'text', 1), F('ingredients', 'উপাদান', 'Ingredients', 'text', 0), F('routine', 'রুটিন', 'Routine', 'select', 0, [['morning', 'Morning'], ['night', 'Night'], ['both', 'Both']]), F('outcome', 'ফলাফল', 'Outcome', 'select', 0, [['worked', 'Worked'], ['did_not_work', 'Did not work'], ['unsure', 'Unsure'], ['not_tried', 'Not tried']]), F('rating', 'রেটিং ১-৫', 'Rating 1-5', 'number', 0)],
      (it) => '<strong>' + esc(it.product || '') + '</strong> <small class="muted">(' + esc(it.outcome || '') + ' · ' + esc(String(it.rating || '')) + '/5)</small>', { parent: true, parentBase: '/api/v2/shopping/beauty-profiles/{id}/products', singleBase: '/api/v2/shopping/beauty-products/{id}' }));
    addCrud(S({ bn: 'আসবাব ও ঘর সাজানো', en: 'Furniture & home decor' }, '/api/v2/shopping/furniture',
      [F('room', 'ঘর', 'Room', 'text', 0), F('item', 'আসবাব', 'Item', 'text', 1), F('length_cm', 'দৈর্ঘ্য (সেমি)', 'Length (cm)', 'number', 0), F('width_cm', 'প্রস্থ (সেমি)', 'Width (cm)', 'number', 0), F('room_length_cm', 'ঘরের দৈর্ঘ্য (সেমি)', 'Room length (cm)', 'number', 0), F('room_width_cm', 'ঘরের প্রস্থ (সেমি)', 'Room width (cm)', 'number', 0), F('material', 'উপাদান', 'Material', 'select', 0, [['wood', 'Wood'], ['board', 'Board'], ['metal', 'Metal'], ['other', 'Other']]), F('price', 'দাম (৳)', 'Price (৳)', 'number', 0), F('delivery_cost', 'ডেলিভারি (৳)', 'Delivery (৳)', 'number', 0)],
      (it) => '<strong>' + esc(it.item || '') + '</strong> <small class="muted">(' + esc(it.room || '') + ' · ' + (it.fits === true ? (LANG==='bn' ? 'আঁটবে ✓' : 'fits ✓') : it.fits === false ? (LANG==='bn' ? 'আঁটবে না!' : 'does NOT fit!') : '') + ' · ' + esc(fmtMoney(it.total_cost || 0)) + ')</small>', { singleBase: '/api/v2/shopping/furniture/{id}' }));
    addCrud(S({ bn: 'ভুয়া রিভিউ যাচাই (আপনার দেওয়া রিভিউ)', en: 'Fake-review check (reviews you paste)' }, '/api/v2/shopping/review-checks',
      [F('product', 'পণ্য', 'Product', 'text', 1), F('shop', 'দোকান', 'Shop', 'text', 0), F('claimed_rating', 'দাবি করা রেটিং', 'Claimed rating', 'number', 0), F('total_reviews', 'মোট রিভিউ', 'Total reviews', 'number', 0), F('five_star_count', '৫-তারকা রিভিউ', '5-star reviews', 'number', 0), F('reviews_text', 'রিভিউগুলো পেস্ট করুন', 'Paste reviews', 'textarea', 0)],
      (it) => '<strong>' + esc(it.product || '') + '</strong> — ' + (LANG==='bn' ? 'সন্দেহের স্কোর' : 'suspicion') + ': <b>' + esc(String(it.suspicion_score || 0)) + '/100</b> <small class="muted">(' + esc(it.verdict || '') + ')</small>', { note: { bn: 'শুধু আপনার পেস্ট করা রিভিউ থেকে অনুমান — দোকানের তথ্য আনা হয় না।', en: 'Heuristic only, from reviews you pasted.' }, singleBase: '/api/v2/shopping/review-checks/{id}' }));
    addCrud(S({ bn: 'আউটফিট (অনুষ্ঠান অনুযায়ী)', en: 'Outfits (by occasion)' }, '/api/v2/shopping/outfits',
      [F('occasion', 'অনুষ্ঠান', 'Occasion', 'select', 0, [['wedding', 'Wedding'], ['office', 'Office'], ['eid', 'Eid'], ['travel', 'Travel'], ['daily', 'Daily'], ['other', 'Other']]), F('season', 'ঋতু', 'Season', 'select', 0, [['summer', 'Summer'], ['winter', 'Winter'], ['monsoon', 'Monsoon'], ['other', 'Other']]), F('total_budget', 'বাজেট (৳)', 'Budget (৳)', 'number', 0)],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.occasion || '') + '</strong> <small class="muted">(' + esc(it.season || '') + ' · ' + esc(fmtMoney(it.items_total || 0)) + ' / ' + esc(fmtMoney(it.total_budget || 0)) + ')</small>', { singleBase: '/api/v2/shopping/outfits/{id}' }));
    addCrud(S({ bn: 'আউটফিটের জিনিস', en: 'Outfit items' }, '/api/v2/shopping/outfit-items',
      [F('item', 'জিনিস', 'Item', 'text', 1), F('price', 'দাম (৳)', 'Price (৳)', 'number', 0), F('shop', 'দোকান', 'Shop', 'text', 0)],
      (it) => '<strong>' + esc(it.item || '') + '</strong> — ' + esc(fmtMoney(it.price || 0)), { parent: true, parentBase: '/api/v2/shopping/outfits/{id}/items', singleBase: '/api/v2/shopping/outfit-items/{id}' }));
    addCrud(S({ bn: 'মৌসুমি ছাড়ের ক্যালেন্ডার (তারিখ আপনার দেওয়া)', en: 'Seasonal sale calendar (dates you enter)' }, '/api/v2/shopping/sales',
      [F('name', 'ছাড়ের নাম — ১১.১১ / ঈদ সেল', 'Sale name', 'text', 1), F('sale_date', 'তারিখ', 'Date', 'date', 0), F('shop', 'দোকান', 'Shop', 'text', 0)],
      (it) => '<strong>' + esc(it.name || '') + '</strong> <small class="muted">(' + esc(it.sale_date || '') + ' · ' + esc(it.shop || '') + ')</small>', { note: { bn: 'ছাড়ের তারিখ অ্যাপ জানে না — আপনিই দেন।', en: 'Sale dates are entered by you — the app does not know them.' }, singleBase: '/api/v2/shopping/sales/{id}' }));
    addCrud(S({ bn: 'ছাড়ে কেনার জিনিস', en: 'Sale items to buy' }, '/api/v2/shopping/sale-items',
      [F('item', 'জিনিস', 'Item', 'text', 1), F('expected_price', 'আশা করা দাম (৳)', 'Expected price (৳)', 'number', 0)],
      (it) => '<strong>' + esc(it.item || '') + '</strong> — ' + esc(fmtMoney(it.expected_price || 0)), { parent: true, parentBase: '/api/v2/shopping/sales/{id}/items', singleBase: '/api/v2/shopping/sale-items/{id}' }));
    addCrud(S({ bn: 'আসল-নকল যাচাই', en: 'Authenticity checks' }, '/api/v2/shopping/auth-checks',
      [F('product', 'পণ্য', 'Product', 'text', 1), F('brand', 'ব্র্যান্ড', 'Brand', 'text', 0), F('seller', 'বিক্রেতা', 'Seller', 'text', 0), F('price', 'দাম (৳)', 'Price (৳)', 'number', 0), F('official_price', 'অফিসিয়াল দাম (৳)', 'Official price (৳)', 'number', 0), F('serial', 'সিরিয়াল নম্বর', 'Serial no.', 'text', 0)],
      (it) => '<strong>' + esc(it.product || '') + '</strong> — ' + (LANG==='bn' ? 'ঝুঁকি' : 'risk') + ': <b>' + esc(it.risk || '') + ' (' + esc(String(it.risk_score || 0)) + '/100)</b>', { note: { bn: 'শুধু আপনার দেওয়া তথ্য থেকে হিসাব — এটি যাচাই নয়।', en: 'Computed only from your entries — not a verification.' }, singleBase: '/api/v2/shopping/auth-checks/{id}' }));
    addCrud(S({ bn: 'কাস্টম অর্ডার', en: 'Custom orders' }, '/api/v2/shopping/custom-orders',
      [F('order_type', 'ধরন', 'Type', 'select', 0, [['gift', 'Gift'], ['mug', 'Mug'], ['panjabi', 'Panjabi'], ['cake', 'Cake'], ['other', 'Other']]), F('custom_text', 'নাম/লেখা', 'Custom text', 'text', 0), F('details', 'বিবরণ', 'Details', 'text', 0), F('due_date', 'কবে লাগবে', 'Needed by', 'date', 0), F('price', 'দাম (৳)', 'Price (৳)', 'number', 0), F('status', 'অবস্থা', 'Status', 'select', 0, [['draft', 'Draft'], ['approved', 'Approved'], ['ordered', 'Ordered'], ['delivered', 'Delivered']])],
      (it) => '<strong>' + esc(it.order_type || '') + '</strong> — ' + esc(it.custom_text || '') + ' <small class="muted">(' + esc(it.status || 'draft') + ' · ' + esc(it.due_date || '') + ')</small>', { singleBase: '/api/v2/shopping/custom-orders/{id}' }));
    addCrud(S({ bn: 'সাবস্ক্রিপশন বাক্স', en: 'Subscription boxes' }, '/api/v2/shopping/sub-boxes',
      [F('box_type', 'বাক্সের ধরন', 'Box type', 'select', 0, [['snacks', 'Snacks'], ['books', 'Books'], ['beauty', 'Beauty'], ['toys', 'Toys'], ['other', 'Other']]), F('provider', 'প্রদানকারী', 'Provider', 'text', 0), F('price_per_box', 'প্রতি বাক্স (৳)', 'Price per box (৳)', 'number', 0), F('next_delivery', 'পরের ডেলিভারি', 'Next delivery', 'date', 0), F('status', 'অবস্থা', 'Status', 'select', 0, [['active', 'Active'], ['paused', 'Paused'], ['cancelled', 'Cancelled']])],
      (it) => '<strong>' + esc(it.box_type || '') + ' — ' + esc(it.provider || '') + '</strong> <small class="muted">(' + esc(it.status || '') + ' · ' + esc(fmtMoney(it.price_per_box || 0)) + ' · ' + esc(it.next_delivery || '') + ')</small>', { singleBase: '/api/v2/shopping/sub-boxes/{id}' }));
    addCrud(S({ bn: 'আন্তর্জাতিক কেনাকাটা ও কাস্টমস', en: 'International shopping & customs' }, '/api/v2/shopping/intl-orders',
      [F('item', 'পণ্য', 'Item', 'text', 1), F('shop', 'দোকান', 'Shop', 'text', 0), F('country', 'দেশ', 'Country', 'text', 0), F('price_usd', 'দাম (USD)', 'Price (USD)', 'number', 1), F('fx_rate', 'ডলারের রেট (৳)', 'FX rate (৳)', 'number', 1), F('shipping_bdt', 'শিপিং (৳)', 'Shipping (৳)', 'number', 0), F('duty_percent', 'শুল্ক % (আপনার দেওয়া)', 'Duty % (you enter)', 'number', 0), F('delivery_days', 'পৌঁছাতে (দিন)', 'Delivery (days)', 'number', 0)],
      (it) => '<strong>' + esc(it.item || '') + '</strong> — ' + (LANG==='bn' ? 'মোট অনুমান' : 'total estimate') + ': <b>' + esc(fmtMoney(it.total_bdt_estimate || 0)) + '</b>' + (it.restricted ? ' · <b>RESTRICTED?</b>' : ''), { note: { bn: 'শুল্কের হার ও ডলারের রেট আপনার দেওয়া — অফিসিয়াল শুল্ক দেখা হয় না।', en: 'Duty % and FX rate are entered by you — official duty is not looked up.' }, singleBase: '/api/v2/shopping/intl-orders/{id}' }));


    const extra = document.createElement('div'); extra.className = 'crd';
    extra.innerHTML = head('tag', LANG === 'bn' ? 'সাইজ সুপারিশ (আপনার চার্ট থেকে)' : 'Size recommendation (from your chart)', null, null, 'amber') + '<div class="crd-body">'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'সাইজ সুপারিশ (আপনার চার্ট থেকে)' : 'Size recommendation (from your chart)') + '</h2></div>'
      + '<div class="form-row"><input id="sp-brand" placeholder="Brand"><select id="sp-type"><option value="shirt">shirt</option><option value="panjabi">panjabi</option><option value="shari">shari</option><option value="shoe">shoe</option><option value="other">other</option></select>'
      + '<input id="sp-cm" type="number" step="0.1" placeholder="cm"><button class="btn btn-primary" id="sp-go">OK</button></div><div id="sp-res"></div>'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'নির্ধারিত রিমাইন্ডার' : 'Scheduled reminders') + '</h2></div><div id="sp-jobs"></div></div>';
    view.appendChild(extra);
    extra.querySelector('#sp-go').addEventListener('click', async () => {
      try {
        const d = await api('/api/v2/shopping/size-recommend?brand=' + encodeURIComponent(extra.querySelector('#sp-brand').value) + '&item_type=' + encodeURIComponent(extra.querySelector('#sp-type').value) + '&measurement_cm=' + encodeURIComponent(extra.querySelector('#sp-cm').value));
        extra.querySelector('#sp-res').innerHTML = '<p><b>' + esc(d.recommendation.size_label || '') + '</b> <small class="muted">' + esc(d.note_en || '') + '</small></p>';
      } catch (e) { extra.querySelector('#sp-res').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    try {
      const j = await api('/api/v2/shopping/scheduled-jobs');
      extra.querySelector('#sp-jobs').innerHTML = (j.items || []).length ? (j.items || []).map((x) => '<div class="crd-row">' + K.tile('clock', 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.kind) + '</div><div class="crd-row-s">' + esc(x.run_at) + ' · ' + esc(x.repeat || '') + ' · ' + esc(x.status || '') + '</div></div></div>').join('') : emptyIco2('📅', esc(lt('noData')));
    } catch (e) { extra.querySelector('#sp-jobs').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }

    // --- newly wired tools: medicine order drafts, used-item check, best coupon, bazar ---
    const extra2 = document.createElement('div'); extra2.className = 'crd';
    extra2.innerHTML = head('activity', LANG === 'bn' ? 'ওষুধের অর্ডারের খসড়া (অনুমোদন ছাড়া অর্ডার হয় না)' : 'Medicine order drafts (nothing is ordered without approval)', null, null, 'green') + '<div class="crd-body">'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'ওষুধের অর্ডারের খসড়া (অনুমোদন ছাড়া অর্ডার হয় না)' : 'Medicine order drafts (nothing is ordered without approval)') + '</h2></div>'
      + '<div class="form-row"><input id="sp2-med-ids" placeholder="' + esc(LANG === 'bn' ? 'ওষুধের ID (কমা দিয়ে)' : 'Medicine IDs (comma separated)') + '"><button class="btn btn-primary" id="sp2-med-draft">' + esc(LANG === 'bn' ? 'খসড়া বানান' : 'Make draft') + '</button> <button class="btn btn-outline" id="sp2-med-list">' + esc(LANG === 'bn' ? 'খসড়া দেখুন' : 'Show drafts') + '</button></div><div id="sp2-med-out"></div>'
      + '<div class="form-row"><input id="sp2-ref-id" type="number" placeholder="' + esc(LANG === 'bn' ? 'ওষুধের ID (রিফিল)' : 'Medicine ID (refill)') + '"><input id="sp2-ref-at" placeholder="2026-12-15 09:00:00"><button class="btn btn-outline" id="sp2-ref-go">' + esc(LANG === 'bn' ? 'রিফিল শিডিউল করুন' : 'Schedule refill') + '</button></div><div id="sp2-ref-out"></div>'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'পুরনো জিনিস — কিনবো কি?' : 'Used item — worth buying?') + '</h2></div>'
      + '<div class="form-row"><select id="sp2-u-cat"><option value="phone">phone</option><option value="laptop">laptop</option><option value="bike">bike</option><option value="furniture">furniture</option><option value="other">other</option></select><input id="sp2-u-item" placeholder="iPhone 12"><input id="sp2-u-new" type="number" placeholder="' + esc(LANG === 'bn' ? 'নতুন দাম (৳)' : 'New price (৳)') + '"><input id="sp2-u-ask" type="number" placeholder="' + esc(LANG === 'bn' ? 'চাওয়া দাম (৳)' : 'Asking price (৳)') + '"><input id="sp2-u-age" type="number" placeholder="' + esc(LANG === 'bn' ? 'বয়স (মাস)' : 'Age (months)') + '"><select id="sp2-u-cond"><option value="good">good</option><option value="like_new">like_new</option><option value="fair">fair</option><option value="poor">poor</option></select><button class="btn btn-primary" id="sp2-u-go">' + esc(LANG === 'bn' ? 'যাচাই করুন' : 'Check') + '</button></div><div id="sp2-u-out"></div>'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'সেরা কুপন' : 'Best coupon') + '</h2></div>'
      + '<div class="form-row"><input id="sp2-c-amt" type="number" value="1000" placeholder="' + esc(LANG === 'bn' ? 'টাকা (৳)' : 'Amount (৳)') + '"><input id="sp2-c-shop" placeholder="Daraz"><button class="btn btn-primary" id="sp2-c-go">' + esc(LANG === 'bn' ? 'খুঁজুন' : 'Find') + '</button></div><div id="sp2-c-out"></div>'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'বাজারের হিসাব' : 'Bazar estimate') + '</h2></div>'
      + '<div class="form-row"><input id="sp2-b-items" placeholder="Rice, Oil"><button class="btn btn-primary" id="sp2-b-go">' + esc(LANG === 'bn' ? 'হিসাব করুন' : 'Estimate') + '</button></div><div id="sp2-b-out"></div></div>';
    view.appendChild(extra2);
    const q2 = (id) => extra2.querySelector(id);
    const loadMedDrafts = async () => {
      try {
        const d = await api('/api/v2/shopping/medicines/order-drafts');
        const items = d.items || d.drafts || [];
        q2('#sp2-med-out').innerHTML = items.length ? items.map((x) => '<div class="crd-row">' + K.tile('activity', 'green') + '<div class="crd-row-main"><div class="crd-row-t">#' + esc(x.id) + ' — ' + esc(x.status || 'draft') + ' · ' + esc(fmtMoney(x.total || 0)) + '</div>' + (x.items ? '<div class="crd-row-s">' + esc(JSON.stringify(x.items).slice(0, 200)) + '</div>' : '') + '</div><div class="crd-row-side">' + (x.status !== 'approved' ? '<button class="btn btn-sm btn-primary" data-med-appr="' + x.id + '">' + esc(LANG === 'bn' ? 'অনুমোদন' : 'Approve') + '</button>' : '') + '</div></div>').join('') : emptyIco2('💊', esc(lt('noData')), (LANG === 'bn' ? 'খসড়া বানান' : 'Make draft'), '#sp2-med-ids');
        q2('#sp2-med-out').querySelectorAll('[data-med-appr]').forEach((b) => b.addEventListener('click', async () => {
          try { await api('/api/v2/shopping/medicines/order-drafts/' + b.getAttribute('data-med-appr') + '/approve', { method: 'POST', body: '{}' }); toast('OK'); loadMedDrafts(); } catch (e) { toast(e.message); }
        }));
      } catch (e) { q2('#sp2-med-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    q2('#sp2-med-draft').addEventListener('click', async () => {
      const ids = q2('#sp2-med-ids').value.split(',').map((s) => Number(s.trim())).filter(Boolean);
      if (!ids.length) { toast(LANG === 'bn' ? 'ওষুধের ID দিন' : 'Enter medicine IDs'); return; }
      try { const d = await api('/api/v2/shopping/medicines/order-draft', { method: 'POST', body: JSON.stringify({ medicine_ids: ids }) }); toast('OK — draft #' + (d.draft ? d.draft.id : d.id || '')); loadMedDrafts(); } catch (e) { toast(e.message); }
    });
    q2('#sp2-med-list').addEventListener('click', loadMedDrafts);
    q2('#sp2-ref-go').addEventListener('click', async () => {
      const mid = q2('#sp2-ref-id').value.trim();
      if (!mid) { toast(LANG === 'bn' ? 'ওষুধের ID দিন' : 'Enter medicine ID'); return; }
      try {
        const d = await api('/api/v2/shopping/medicines/' + mid + '/schedule-refill', { method: 'POST', body: JSON.stringify({ run_at: q2('#sp2-ref-at').value || undefined, repeat: 'monthly' }) });
        q2('#sp2-ref-out').innerHTML = '<p>OK — job #' + esc(d.job_id || '') + ' · ' + esc(d.run_at || '') + '</p>';
      } catch (e) { q2('#sp2-ref-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    q2('#sp2-u-go').addEventListener('click', async () => {
      try {
        const d = await api('/api/v2/shopping/used/check', { method: 'POST', body: JSON.stringify({ category: q2('#sp2-u-cat').value, item: q2('#sp2-u-item').value, new_price: Number(q2('#sp2-u-new').value), asking_price: Number(q2('#sp2-u-ask').value), age_months: Number(q2('#sp2-u-age').value), condition: q2('#sp2-u-cond').value }) });
        q2('#sp2-u-out').innerHTML = '<p><b>' + esc(d.verdict || d.result || '') + '</b> — ' + esc(d.fair_price != null ? (LANG === 'bn' ? 'ন্যায্য দাম' : 'fair price') + ': ' + fmtMoney(d.fair_price) : '') + '</p><p class="muted">' + esc(d.note_en || d.reason || '') + '</p>';
      } catch (e) { q2('#sp2-u-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    q2('#sp2-c-go').addEventListener('click', async () => {
      try {
        const d = await api('/api/v2/shopping/coupons/best?amount=' + encodeURIComponent(q2('#sp2-c-amt').value) + '&shop=' + encodeURIComponent(q2('#sp2-c-shop').value));
        const best = d.best || d.coupon || d;
        q2('#sp2-c-out').innerHTML = '<p>' + (best && best.code ? '<b>' + esc(best.code) + '</b> — ' + esc(best.discount || '') : (LANG === 'bn' ? 'এই দোকানের জন্য কুপন নেই।' : 'No coupon for this shop.')) + '</p><p class="muted">' + esc(d.note_en || '') + '</p>';
      } catch (e) { q2('#sp2-c-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    q2('#sp2-b-go').addEventListener('click', async () => {
      const items = q2('#sp2-b-items').value.trim();
      if (!items) return;
      try {
        const d = await api('/api/v2/shopping/bazar?items=' + encodeURIComponent(items));
        const list = d.items || d.estimates || [];
        q2('#sp2-b-out').innerHTML = (list.length ? list.map((x) => '<p><b>' + esc(x.item || x.name || '') + '</b> — ' + esc(fmtMoney(x.price || x.estimate || 0)) + (x.shop ? ' @ ' + esc(x.shop) : '') + '</p>').join('') : '<p class="muted">' + esc(lt('noData')) + '</p>') + (d.total != null ? '<p><b>' + esc(LANG === 'bn' ? 'মোট' : 'Total') + ': ' + esc(fmtMoney(d.total)) + '</b></p>' : '') + '<p class="muted">' + esc(d.note_en || '') + '</p>';
      } catch (e) { q2('#sp2-b-out').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });

  };
})();
