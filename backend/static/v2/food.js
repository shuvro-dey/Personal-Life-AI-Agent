'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["food"] = {
  group_bn: "খাবার ও রান্নাঘর", group_en: "Food & Kitchen",
  title_bn: "খাবার ও বাজার", title_en: "Food & Grocery", icon: "🍲",
  render: async function (parts) {
    const L = {
      bn: { title: "খাবার ও বাজার", sub: "বাজারের তালিকা, প্যান্ট্রি, রেসিপি ও সপ্তাহের মেনু। কোনো অর্ডার দেওয়া হয় না; ক্যালোরি দেখানো হয় না।",
        summary: "সারাংশ", grocery: "বাজারের তালিকা", pantry: "প্যান্ট্রি", recipes: "রেসিপি", planner: "মেনু পরিকল্পনা", more: "আরও", v3note: "এই বিভাগের দাম ও অর্ডার শুধু আপনার নিজের লেখা — কোনো অর্ডার পাঠানো হয় না, দোকানের লাইভ দাম জানা যায় না। ক্যালোরি দেখানো হয় না।",
        section: "বিভাগ", add: "যোগ করুন", weekly: "সপ্তাহের সারাংশ", tips: "কমানোর উপায়", total: "মোট",
        approved: "অনুমোদিত (তবু পাঠানো হয়নি)", priceCompare: "দামের তুলনা", item: "জিনিস", dietAdvice: "স্বাস্থ্যকর খাবারের পরামর্শ",
        ramadanGen: "রমজানের মেনু বানান", startDate: "শুরুর তারিখ", days: "দিন", people: "মানুষ", quantities: "পরিমাণ হিসাব",
        ricePerGuest: "জনপ্রতি চাল (কেজি)", meatPerGuest: "জনপ্রতি মাংস (গ্রাম)", rice: "চাল", meat: "মাংস",
        leftoverIdeas: "বেঁচে যাওয়া খাবারের ধারণা", dish: "খাবার", step: "ধাপ", addTimer: "টাইমার যোগ করুন",
        timerLabel: "টাইমারের নাম", minutes: "মিনিট", allergyCheck: "অ্যালার্জি যাচাই", noFlag: "কোনো অ্যালার্জির উপকরণ পাওয়া যায়নি।",
        totals: "মোট হিসাব", paid: "পরিশোধিত", unpaid: "বাকি", addMember: "সদস্য যোগ করুন", name: "নাম",
        recipeCheck: "রেসিপি যাচাই", recipeId: "রেসিপির আইডি", report: "রিপোর্ট", limit: "সীমা", actual: "আসল খরচ",
        festivalMenu: "উৎসবের মেনু", festival: "উৎসব", addedCount: "যোগ হয়েছে", 
        add: "যোগ করুন", save: "সেভ করুন", cancel: "বাতিল", del: "মুছুন", empty: "এখনো কিছু নেই।", confirmDel: "মুছে ফেলতে চান?",
        buildDraft: "বাজারের তালিকা থেকে খসড়া", discover: "কাছের রেস্তোরাঁ খুঁজুন", rate: "রেট করুন",
        fishCuts: "মাছের কাট", draftOrder: "খসড়া অর্ডার", showGuide: "মৌসুমি গাইড দেখুন", addToMenu: "মেনুতে যোগ করুন",
        lat: "অক্ষাংশ", lon: "দ্রাঘিমাংশ", season: "মৌসুম", weekStart: "সপ্তাহের শুরু", day: "দিন", meal: "বেলা",
        items: "আইটেম (কমা দিয়ে)", weight: "ওজন (কেজি)", cut: "কাট", rating: "রেটিং ১–৫", store: "দোকান",
        item: "জিনিস", quantity: "পরিমাণ", price: "দাম (৳, ঐচ্ছিক — নিজের লেখা)", expiry: "মেয়াদের তারিখ", unit: "একক",
        expiringSoon: "মেয়াদ শেষ হতে যাচ্ছে", expired: "মেয়াদ শেষ", useItUp: "এটা দিয়ে রান্না করুন", seasonal: "মৌসুমি বাজার গাইড",
        spentMonth: "এই মাসে বাজারে খরচ (নিজের লেখা দাম)", serves: "জনের জন্য", ingredients: "উপকরণ", steps: "ধাপ",
        addMissing: "যা নেই তা বাজারের তালিকায় যোগ করুন", scale: "পরিমাণ বদলান", day: "দিন", meal: "বেলা", dish: "খাবার",
        breakfast: "সকাল", lunch: "দুপুর", snack: "বিকেল", dinner: "রাত",
        sat: "শনি", sun: "রবি", mon: "সোম", tue: "মঙ্গল", wed: "বুধ", thu: "বৃহ", fri: "শুক্র",
        weekStart: "সপ্তাহের শুরু", addPlan: "মেনু যোগ করুন", addRecipe: "নিজের রেসিপি যোগ করুন", title: "নাম", pageTitle: "খাবার ও বাজার",
        allergens: "অ্যালার্জির উপকরণ", stepsHint: "প্রতি লাইনে একটি ধাপ", ingsHint: "প্রতি লাইনে একটি উপকরণ",
        view: "দেখুন", note: "দাম শুধু আপনার নিজের লেখা; বাজারের আসল দাম নয়। ক্যালোরি দেখানো হয় না।" },
      en: { title: "Food & Grocery", sub: "Grocery list, pantry, recipes and the weekly menu. No orders are placed; no calories are shown.",
        summary: "Summary", grocery: "Grocery list", pantry: "Pantry", recipes: "Recipes", planner: "Meal planner", more: "More", v3note: "Prices and orders here are only your own entries — no order is ever sent, and no live store price is known. No calories are shown.",
        section: "Section", add: "Add", weekly: "Weekly summary", tips: "How to cut waste", total: "Total",
        approved: "Approved (still not sent)", priceCompare: "Compare prices", item: "Item", dietAdvice: "Healthy eating advice",
        ramadanGen: "Generate Ramadan menu", startDate: "Start date", days: "Days", people: "People", quantities: "Quantities",
        ricePerGuest: "Rice per guest (kg)", meatPerGuest: "Meat per guest (g)", rice: "Rice", meat: "Meat",
        leftoverIdeas: "Leftover ideas", dish: "Dish", step: "Step", addTimer: "Add timer",
        timerLabel: "Timer name", minutes: "Minutes", allergyCheck: "Allergy check", noFlag: "No allergen found.",
        totals: "Totals", paid: "Paid", unpaid: "Unpaid", addMember: "Add member", name: "Name",
        recipeCheck: "Check a recipe", recipeId: "Recipe ID", report: "Report", limit: "Limit", actual: "Actual spend",
        festivalMenu: "Festival menu", festival: "Festival", addedCount: "Added", 
        add: "Add", save: "Save", cancel: "Cancel", del: "Delete", empty: "Nothing here yet.", confirmDel: "Delete this?",
        buildDraft: "Build from grocery list", discover: "Discover nearby restaurants", rate: "Rate",
        fishCuts: "Fish cuts", draftOrder: "Draft order", showGuide: "Show seasonal guide", addToMenu: "Add to menu",
        lat: "Latitude", lon: "Longitude", season: "Season", weekStart: "Week start", day: "Day", meal: "Meal",
        items: "Items (comma separated)", weight: "Weight (kg)", cut: "Cut", rating: "Rating 1–5", store: "Store",
        item: "Item", quantity: "Quantity", price: "Price (৳, optional — your own entry)", expiry: "Expiry date", unit: "Unit",
        expiringSoon: "Expiring soon", expired: "Expired", useItUp: "Cook with this", seasonal: "Seasonal bazar guide",
        spentMonth: "Spent on groceries this month (your own prices)", serves: "servings", ingredients: "Ingredients", steps: "Steps",
        addMissing: "Add missing items to grocery list", scale: "Scale servings", day: "Day", meal: "Meal", dish: "Dish",
        breakfast: "Breakfast", lunch: "Lunch", snack: "Snack", dinner: "Dinner",
        sat: "Sat", sun: "Sun", mon: "Mon", tue: "Tue", wed: "Wed", thu: "Thu", fri: "Fri",
        weekStart: "Week starts", addPlan: "Add to menu", addRecipe: "Add your own recipe", title: "Name", pageTitle: "Food & Grocery",
        allergens: "Allergen ingredients", stepsHint: "One step per line", ingsHint: "One ingredient per line",
        view: "View", note: "Prices are only your own entries, not market prices. No calories are shown." }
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
    const DAYS = ['sat', 'sun', 'mon', 'tue', 'wed', 'thu', 'fri'];
    const MEALS = ['breakfast', 'lunch', 'snack', 'dinner'];
    let tab = 'summary';
    const today = new Date().toISOString().slice(0, 10);
    const monday = (() => { const d = new Date(); d.setDate(d.getDate() - ((d.getDay() + 6) % 7)); return d.toISOString().slice(0, 10); })();

    function tabsHtml() {
      return '<div class="tabs">' + ['summary', 'grocery', 'pantry', 'recipes', 'planner', 'more'].map((t) =>
        '<button class="tab' + (tab === t ? ' active' : '') + '" data-tab="' + t + '">' + esc(lt(t)) + '</button>').join('') + '</div>';
    }
    function head(extra) {
      return '<h1>' + esc(lt('pageTitle')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>' + tabsHtml() + (extra || '');
    }
    function bindTabs() { view.querySelectorAll('[data-tab]').forEach((b) => b.onclick = () => { tab = b.dataset.tab; render(); }); }
    function field(label, inner, hint) {
      return '<div class="field"><label>' + esc(label) + '</label>' + inner + (hint ? '<div class="hint">' + esc(hint) + '</div>' : '') + '</div>';
    }
    function modalForm(title, fieldsHtml, onSave) {
      openModal('<h2>' + esc(title) + '</h2><div class="modal-error"></div><form id="ff">' + fieldsHtml +
        '<div style="display:flex;gap:8px"><button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button>' +
        '<button class="btn btn-ghost" type="button" id="f-cancel">' + esc(lt('cancel')) + '</button></div></form>');
      document.querySelector('#f-cancel').onclick = closeModal;
      document.querySelector('#ff').onsubmit = async (e) => {
        e.preventDefault();
        try { await onSave(new FormData(e.target)); closeModal(); toast(lt('save')); render(); }
        catch (err2) { const b = document.querySelector('.modal-error'); if (b) b.innerHTML = '<div class="error-box">' + esc(err2.message) + '</div>'; }
      };
    }

    async function renderSummary() {
      const [s, seas] = await Promise.all([api('/api/v2/food/summary'), api('/api/v2/food/seasonal')]);
      const exp = s.expiring || [];
      const use = s.use_it_up || [];
      const seasons = seas.seasons || {};
      view.innerHTML = head(
        '<p><button class="btn btn-primary" id="f-quick-add">' + (LANG === 'bn' ? 'খাবার যোগ করুন' : 'Add food') + '</button></p>' +
        '<div class="crd-stats">' +
        ckStat(s.grocery_total || 0, lt('grocery') + ' · ' + (s.grocery_checked || 0) + ' ✓') +
        ckStat(s.pantry_total || 0, lt('pantry')) +
        ckStat(s.spent_this_month || 0, lt('spentMonth'), 'en', '৳') + '</div>' +
        crdOpen('clock', lt('expiringSoon'), null, exp.length, 'amber') +
        (exp.length ? exp.map((x) => '<div class="crd-row">' + ckTile('clock', 'amber') + '<div class="crd-row-main"><strong>' + esc(x.item) + '</strong> · ' + esc(x.expiry_date) + '</div><div class="crd-row-side">' + ckChip(x.status === 'expired' ? lt('expired') : lt('expiringSoon'), x.status === 'expired' ? 'danger' : 'warn') + '</div></div>').join('') : ckEmpty('coffee', lt('empty'), '', 'amber')) +
        (use.length ? '<div style="font-weight:800;margin:16px 0 4px">' + esc(lt('useItUp')) + '</div>' + use.map((u) => '<div class="crd-row">' + ckTile('coffee', 'amber') + '<div class="crd-row-main"><strong>' + esc(u.pantry_item) + '</strong> → ' + esc(u.recipe_title_bn || u.recipe_title) + '</div></div>').join('') : '') + crdClose +
        crdOpen('leaf', lt('seasonal'), lt('note'), null, 'amber') + Object.keys(seasons).map((k) => '<p><strong>' + esc(seasons[k].en) + ' / ' + esc(seasons[k].bn) + ':</strong> ' + esc((seasons[k].items || []).map((it) => typeof it === 'string' ? it : (it.name || '') + (it.your_price != null ? ' · ৳' + it.your_price + (it.your_store ? ' (' + it.your_store + ')' : '') : '')).join(', ')) + '</p>').join('') + crdClose);
      bindTabs();
      document.querySelector('#f-quick-add').onclick = () => { tab = 'grocery'; render(); };
    }

    async function renderGrocery() {
      const d = await api('/api/v2/food/grocery');
      const items = d.items || [];
      view.innerHTML = head('<button class="btn btn-primary" id="f-add-g">' + esc(lt('add')) + '</button>' + crdOpen('cart', lt('grocery'), null, items.length, 'amber') +
        (items.length ? items.map((x) => '<div class="crd-row' + (x.checked ? ' done' : '') + '">' + ckTile('cart', 'amber') + '<input type="checkbox" ' + (x.checked ? 'checked' : '') + ' data-check="' + x.id + '" style="width:20px;height:20px"><div class="crd-row-main"' + (x.checked ? ' style="opacity:.55;text-decoration:line-through"' : '') + '><strong>' + esc(x.item) + '</strong>' + (x.quantity ? ' · ' + esc(x.quantity) : '') + (x.price != null ? ' · ৳' + esc(String(x.price)) : '') + '</div><button class="btn btn-danger btn-sm" data-del="' + x.id + '">' + esc(lt('del')) + '</button></div>').join('') : ckEmpty('cart', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'f-add-g\').click()">' + esc(lt('add')) + '</button>', 'amber')) + crdClose);
      bindTabs();
      document.querySelector('#f-add-g').onclick = () => {
        modalForm(lt('add'),
          field(lt('item'), '<input name="item" required>') +
          field(lt('quantity'), '<input name="quantity">') +
          field(lt('price'), '<input name="price" type="number" step="any" min="0">'),
          async (fd) => {
            const o = Object.fromEntries(fd.entries());
            if (o.price === '') delete o.price; else if (o.price) o.price = Number(o.price);
            await api('/api/v2/food/grocery', { method: 'POST', body: JSON.stringify(o) });
          });
      };
      view.querySelectorAll('[data-check]').forEach((c) => c.onchange = async () => {
        await api('/api/v2/food/grocery/' + c.dataset.check, { method: 'PUT', body: JSON.stringify({ checked: c.checked }) }); render();
      });
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/food/grocery/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }

    async function renderPantry() {
      const d = await api('/api/v2/food/pantry');
      const items = d.items || [];
      view.innerHTML = head('<button class="btn btn-primary" id="f-add-p">' + esc(lt('add')) + '</button>' + crdOpen('archive', lt('pantry'), null, items.length, 'amber') +
        (items.length ? items.map((x) => '<div class="crd-row">' + ckTile('archive', 'amber') + '<div class="crd-row-main"><strong>' + esc(x.item) + '</strong>' + (x.quantity ? ' · ' + esc(x.quantity) + ' ' + esc(x.unit || '') : '') + '<br><small>' + (x.expiry_date ? esc(x.expiry_date) + ' ' : '') + (x.status && x.status !== 'ok' ? ckChip(x.status === 'expired' ? lt('expired') : lt('expiringSoon'), x.status === 'expired' ? 'danger' : 'warn') : '') + '</small></div><button class="btn btn-danger btn-sm" data-del="' + x.id + '">' + esc(lt('del')) + '</button></div>').join('') : ckEmpty('archive', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'f-add-p\').click()">' + esc(lt('add')) + '</button>', 'amber')) + crdClose);
      bindTabs();
      document.querySelector('#f-add-p').onclick = () => {
        modalForm(lt('add'),
          field(lt('item'), '<input name="item" required>') +
          field(lt('quantity'), '<input name="quantity">') +
          field(lt('unit'), '<input name="unit">') +
          field(lt('expiry'), '<input name="expiry_date" type="date">'),
          async (fd) => { await api('/api/v2/food/pantry', { method: 'POST', body: JSON.stringify(Object.fromEntries(fd.entries())) }); });
      };
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/food/pantry/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }

    async function renderRecipes() {
      const d = await api('/api/v2/food/recipes');
      const items = d.items || [];
      view.innerHTML = head('<button class="btn btn-primary" id="f-add-r">' + esc(lt('addRecipe')) + '</button>' +
        '<div class="crd-grid">' + (items.length ? items.map((r) => crdOpen('book', r.title + (r.title_bn ? ' ' + r.title_bn : ''), lt('serves') + ': ' + r.servings, null, 'amber') +
          (r.allergens ? '<div class="crd-chips">' + ckChip(r.allergens, 'warn') + '</div>' : '') +
          '<div style="display:flex;gap:8px;margin-top:12px;flex-wrap:wrap"><button class="btn btn-sm btn-outline" data-view="' + r.id + '">' + esc(lt('view')) + '</button>' +
          '<button class="btn btn-sm btn-outline" data-tog="' + r.id + '">' + esc(lt('addMissing')) + '</button>' +
          (r.source === 'user' ? '<button class="btn btn-danger btn-sm" data-del="' + r.id + '">' + esc(lt('del')) + '</button>' : '') + '</div>' + crdClose).join('') : ckEmpty('book', lt('empty'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'f-add-r\').click()">' + esc(lt('addRecipe')) + '</button>', 'amber')) + '</div>');
      bindTabs();
      document.querySelector('#f-add-r').onclick = () => {
        modalForm(lt('addRecipe'),
          field(lt('title'), '<input name="title" required>') +
          field(lt('serves'), '<input name="servings" type="number" min="1" max="50" value="4">') +
          field(lt('ingredients'), '<textarea name="ingredients"></textarea>', lt('ingsHint')) +
          field(lt('steps'), '<textarea name="steps"></textarea>', lt('stepsHint')) +
          field(lt('allergens'), '<input name="allergens">'),
          async (fd) => {
            const o = Object.fromEntries(fd.entries());
            o.servings = Number(o.servings || 4);
            o.ingredients = o.ingredients.split('\n').map((s) => s.trim()).filter(Boolean);
            o.steps = o.steps.split('\n').map((s) => s.trim()).filter(Boolean);
            await api('/api/v2/food/recipes', { method: 'POST', body: JSON.stringify(o) });
          });
      };
      view.querySelectorAll('[data-view]').forEach((b) => b.onclick = async () => {
        const r = await api('/api/v2/food/recipes/' + b.dataset.view);
        const it = r.item;
        openModal('<h2>' + esc(it.title) + ' ' + esc(it.title_bn || '') + '</h2>' +
          '<p class="muted">' + esc(String(it.servings)) + ' ' + esc(lt('serves')) + (it.allergens ? ' · ⚠ ' + esc(it.allergens) : '') + '</p>' +
          '<h3>' + esc(lt('ingredients')) + '</h3><ul>' + (it.ingredients || []).map((i) => '<li>' + esc(i.name) + (i.qty != null ? ' — ' + esc(String(i.qty)) + ' ' + esc(i.unit || '') : '') + '</li>').join('') + '</ul>' +
          '<h3>' + esc(lt('steps')) + '</h3><ol>' + (it.steps || []).map((s) => '<li>' + esc(s) + '</li>').join('') + '</ol>' +
          '<div class="field-row"><div class="field"><label>' + esc(lt('scale')) + '</label><input id="f-serv" type="number" min="1" max="50" value="' + esc(String(it.servings)) + '"></div></div>' +
          '<button class="btn btn-primary" id="f-scale">' + esc(lt('scale')) + '</button> <button class="btn btn-outline" onclick="closeModal()">' + esc(lt('cancel')) + '</button>');
        document.querySelector('#f-scale').onclick = async () => {
          const n = document.querySelector('#f-serv').value;
          const r2 = await api('/api/v2/food/recipes/' + it.id + '?servings=' + n);
          const it2 = r2.item;
          toast(lt('ingredients') + ': ' + (it2.ingredients || []).map((i) => i.name + ' ' + (i.qty == null ? '' : i.qty + ' ' + (i.unit || ''))).join(', '));
        };
      });
      view.querySelectorAll('[data-tog]').forEach((b) => b.onclick = async () => {
        const r = await api('/api/v2/food/recipes/' + b.dataset.tog + '/to-grocery', { method: 'POST', body: JSON.stringify({}) });
        toast(lt('addMissing') + ': ' + r.count); render();
      });
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/food/recipes/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }

    async function renderPlanner() {
      const d = await api('/api/v2/food/planner?week_start=' + monday);
      const items = d.items || [];
      const byDay = {};
      items.forEach((x) => { (byDay[x.day] = byDay[x.day] || []).push(x); });
      view.innerHTML = head('<p class="muted">' + esc(lt('weekStart')) + ': ' + esc(monday) + '</p><button class="btn btn-primary" id="f-add-plan">' + esc(lt('addPlan')) + '</button>' +
        '<div class="crd-grid">' + DAYS.map((day) => crdOpen('calendar', lt(day), null, (byDay[day] || []).length, 'amber') +
          ((byDay[day] || []).length ? (byDay[day] || []).map((x) => '<div class="crd-row">' + ckTile('coffee', 'amber') + '<div class="crd-row-main"><strong>' + esc(lt(x.meal)) + '</strong>: ' + esc(x.dish) + '</div><button class="btn btn-danger btn-sm" data-del="' + x.id + '">' + esc(lt('del')) + '</button></div>').join('') : ckEmpty('calendar', lt('empty'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'f-add-plan\').click()">' + esc(lt('add')) + '</button>', 'amber')) + crdClose).join('') + '</div>');
      bindTabs();
      document.querySelector('#f-add-plan').onclick = () => {
        modalForm(lt('addPlan'),
          field(lt('day'), '<select name="day">' + DAYS.map((x) => '<option value="' + x + '">' + esc(lt(x)) + '</option>').join('') + '</select>') +
          field(lt('meal'), '<select name="meal">' + MEALS.map((x) => '<option value="' + x + '">' + esc(lt(x)) + '</option>').join('') + '</select>') +
          field(lt('dish'), '<input name="dish" required>'),
          async (fd) => {
            const o = Object.fromEntries(fd.entries()); o.week_start = monday;
            await api('/api/v2/food/planner', { method: 'POST', body: JSON.stringify(o) });
          });
      };
      view.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        await api('/api/v2/food/planner/' + b.dataset.del, { method: 'DELETE' }); render();
      });
    }


    // ---- v3 sections (generic renderer) ----
    const V3F = [
      { key: 'order-drafts', bn: 'বাজার অর্ডারের খসড়া', en: 'Grocery order drafts', ep: '/api/v2/food/order-drafts', fields: [
        { n: 'store', t: 'select', opts: ['chaldal', 'shwapno', 'foodpanda', 'local', 'other'], req: 1 },
        { n: 'items', t: 'jsonlist', req: 1 }, { n: 'delivery_time', t: 'text' }, { n: 'address', t: 'text' }, { n: 'note', t: 'text' }],
        itemSpecials: [{ k: 'approve', bn: 'অনুমোদন করুন', en: 'Approve', run: async (it) => {
          const d = await api('/api/v2/food/order-drafts/' + it.id + '/approve', { method: 'POST', body: JSON.stringify({}) });
          openModal('<h2>' + esc(lt('approved')) + '</h2><p class="muted">' + esc(d.note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
          document.querySelector('#v3-cancel').onclick = closeModal; render();
        } }],
        specials: [{ k: 'build', bn: 'বাজারের তালিকা থেকে খসড়া', en: 'Build from grocery list', run: async () => {
          modalForm(lt('buildDraft'), field(lt('store'), '<select name="store"><option>chaldal</option><option>shwapno</option><option>foodpanda</option><option>local</option><option>other</option></select>'), async (fd) => {
            const d = await api('/api/v2/food/order-drafts/build', { method: 'POST', body: JSON.stringify({ store: fd.get('store') }) });
            const html = '<h2>' + esc(lt('buildDraft')) + '</h2><pre style="white-space:pre-wrap">' + esc(JSON.stringify(d.draft || d, null, 2)) + '</pre><p class="muted">' + esc(d.note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>';
            setTimeout(() => { openModal(html); document.querySelector('#v3-cancel').onclick = closeModal; render(); }, 50);
          });
        } }] },
      { key: 'prices', bn: 'দামের তুলনা', en: 'Price comparison', ep: '/api/v2/food/prices', fields: [
        { n: 'item', t: 'text', req: 1 }, { n: 'store', t: 'text', req: 1 }, { n: 'price', t: 'number', req: 1 },
        { n: 'recorded_date', t: 'date', req: 1 }, { n: 'note', t: 'text' }],
        specials: [{ k: 'compare', bn: 'দাম তুলনা করুন', en: 'Compare prices', run: async () => {
          modalForm(lt('priceCompare'), field(lt('item'), '<input name="item" required>'), async (fd) => {
            const d = await api('/api/v2/food/prices/compare?item=' + encodeURIComponent(fd.get('item')));
            const html = '<h2>' + esc(d.item || '') + '</h2>' + (d.prices || []).map((x) => '<p>' + esc(x.store) + ': ৳' + esc(String(x.price)) + ' (' + esc(x.recorded_date) + ')</p>').join('') + '<p class="muted">' + esc(d.note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>';
            setTimeout(() => { openModal(html); document.querySelector('#v3-cancel').onclick = closeModal; }, 50);
          });
        } }] },
      { key: 'fav-orders', bn: 'প্রিয় অর্ডার', en: 'Favourite orders', ep: '/api/v2/food/fav-orders', fields: [
        { n: 'restaurant', t: 'text', req: 1 }, { n: 'dish', t: 'text', req: 1 }, { n: 'price', t: 'number' }, { n: 'note', t: 'text' }],
        itemSpecials: [{ k: 'repeat', bn: 'আবার অর্ডারের খসড়া', en: 'Repeat as draft', run: async (it) => {
          await api('/api/v2/food/fav-orders/' + it.id + '/repeat', { method: 'POST', body: JSON.stringify({}) });
          toast(lt('save')); render();
        } }] },
      { key: 'restaurants', bn: 'রেস্তোরাঁ', en: 'Restaurants', ep: '/api/v2/food/restaurants', fields: [
        { n: 'name', t: 'text', req: 1 }, { n: 'cuisine', t: 'text' }, { n: 'area', t: 'text' }, { n: 'price_range', t: 'text' },
        { n: 'rating', t: 'number' }, { n: 'halal', t: 'select', opts: ['0', '1'] }, { n: 'veg', t: 'select', opts: ['0', '1'] },
        { n: 'family_friendly', t: 'select', opts: ['0', '1'] }, { n: 'open_hours', t: 'text' }, { n: 'note', t: 'text' }],
        specials: [{ k: 'discover', bn: 'কাছের রেস্তোরাঁ খুঁজুন', en: 'Discover nearby', run: async () => {
          modalForm(lt('discover'), field(lt('lat'), '<input name="lat" type="number" step="0.000001" value="23.81" required>') + field(lt('lon'), '<input name="lon" type="number" step="0.000001" value="90.41" required>'), async (fd) => {
            const d = await api('/api/v2/food/restaurants/discover?lat=' + encodeURIComponent(fd.get('lat')) + '&lon=' + encodeURIComponent(fd.get('lon')));
            const list = d.restaurants || d.results || d.items || [];
            const html = '<h2>' + esc(lt('discover')) + '</h2>' + (list.length ? list.map((x) => '<p><b>' + esc(x.name || '') + '</b> — ' + esc(x.cuisine || x.area || '') + (x.distance_km ? ' · ' + esc(String(x.distance_km)) + ' km' : '') + '</p>').join('') : '<p class="muted">' + esc(lt('empty')) + '</p>') + '<p class="muted">' + esc(d.note_en || d.live_note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>';
            setTimeout(() => { openModal(html); document.querySelector('#v3-cancel').onclick = closeModal; }, 50);
          });
        } }],
        itemSpecials: [{ k: 'rate', bn: 'রেট করুন', en: 'Rate', run: async (it) => {
          modalForm(lt('rate'), field(lt('rating'), '<input name="rating" type="number" min="1" max="5" step="0.5" value="5" required>'), async (fd) => {
            await api('/api/v2/food/restaurants/' + it.id + '/rate', { method: 'POST', body: JSON.stringify({ rating: Number(fd.get('rating')) }) });
            toast(lt('save')); render();
          });
        } }] },
      { key: 'diet-log', bn: 'ডায়েট লগ', en: 'Diet log', ep: '/api/v2/food/diet-log', fields: [
        { n: 'meal', t: 'select', opts: ['breakfast', 'lunch', 'dinner', 'snack'], req: 1 }, { n: 'dish', t: 'text', req: 1 },
        { n: 'log_date', t: 'date', req: 1 }, { n: 'portion', t: 'text' }, { n: 'calories_user', t: 'number' }, { n: 'note', t: 'text' }],
        specials: [{ k: 'daily', bn: 'দিনের হিসাব', en: "Today's log", run: async () => {
          const d = await api('/api/v2/food/diet-log/daily?date=' + encodeURIComponent(today));
          openModal('<h2>' + esc(d.date) + '</h2>' + (d.items || []).map((x) => '<p>' + esc(x.meal) + ' — ' + esc(x.dish) + '</p>').join('') + '<p class="muted">' + esc(d.calories_note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
          document.querySelector('#v3-cancel').onclick = closeModal;
        } }] },
      { key: 'diet-profiles', bn: 'ডায়েট প্রোফাইল', en: 'Diet profiles', ep: '/api/v2/food/diet-profiles', fields: [
        { n: 'person', t: 'text', req: 1 }, { n: 'condition', t: 'select', opts: ['diabetes', 'high_bp', 'other'], req: 1 },
        { n: 'doctor_rules', t: 'text' }, { n: 'note', t: 'text' }] },
      { key: 'diet-flags', bn: 'খাবারের সতর্কতা', en: 'Food flags', ep: '/api/v2/food/diet-flags', fields: [
        { n: 'dish', t: 'text', req: 1 }, { n: 'flag', t: 'select', opts: ['avoid', 'caution', 'ok'], req: 1 },
        { n: 'condition', t: 'select', opts: ['diabetes', 'high_bp', 'other'] }, { n: 'note', t: 'text' }],
        specials: [{ k: 'advice', bn: 'সাধারণ পরামর্শ', en: 'General advice', run: async () => {
          const d = await api('/api/v2/food/diet-profiles/advice?condition=diabetes');
          openModal('<h2>' + esc(lt('dietAdvice')) + '</h2>' + (d.advice_en || []).map((x) => '<p>• ' + esc(x) + '</p>').join('') + '<p class="muted">' + esc(d.disclaimer_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
          document.querySelector('#v3-cancel').onclick = closeModal;
        } }] },
      { key: 'ramadan', bn: 'রমজান মেনু', en: 'Ramadan menu', ep: '/api/v2/food/ramadan', fields: [
        { n: 'plan_date', t: 'date', req: 1 }, { n: 'sehri_dish', t: 'text' }, { n: 'iftar_dish', t: 'text' },
        { n: 'sehri_time', t: 'text' }, { n: 'iftar_time', t: 'text' }, { n: 'people', t: 'number' }, { n: 'note', t: 'text' }],
        specials: [{ k: 'generate', bn: 'কয়েক দিনের মেনু বানান', en: 'Generate days', run: async () => {
          modalForm(lt('ramadanGen'), field(lt('startDate'), '<input name="start_date" type="date" required value="' + today + '">') + field(lt('days'), '<input name="days" type="number" min="1" max="30" value="7">') + field(lt('people'), '<input name="people" type="number" min="1" value="4">'), async (fd) => {
            await api('/api/v2/food/ramadan/generate', { method: 'POST', body: JSON.stringify({ start_date: fd.get('start_date'), days: Number(fd.get('days')), people: Number(fd.get('people')) }) });
          });
        } }] },
      { key: 'guest-plans', bn: 'অতিথির খাবার', en: 'Guest meals', ep: '/api/v2/food/guest-plans', fields: [
        { n: 'event_date', t: 'date', req: 1 }, { n: 'guests', t: 'number', req: 1 },
        { n: 'meal_type', t: 'select', opts: ['lunch', 'dinner'] }, { n: 'menu', t: 'jsonlist' }, { n: 'budget', t: 'number' }, { n: 'note', t: 'text' }],
        itemSpecials: [
          { k: 'qty', bn: 'পরিমাণ হিসাব', en: 'Quantities', run: async (it) => {
            modalForm(lt('quantities'), field(lt('ricePerGuest'), '<input name="rice_per_guest_kg" type="number" step="0.01" required>') + field(lt('meatPerGuest'), '<input name="meat_per_guest_g" type="number" required>'), async (fd) => {
              const d = await api('/api/v2/food/guest-plans/' + it.id + '/quantities', { method: 'POST', body: JSON.stringify({ rice_per_guest_kg: Number(fd.get('rice_per_guest_kg')), meat_per_guest_g: Number(fd.get('meat_per_guest_g')) }) });
              const html = '<h2>' + esc(lt('quantities')) + '</h2><p>' + esc(lt('rice')) + ': ' + esc(String(d.rice_total_kg)) + ' kg · ' + esc(lt('meat')) + ': ' + esc(String(d.meat_total_kg)) + ' kg</p><p class="muted">' + esc(d.label_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>';
              setTimeout(() => { openModal(html); document.querySelector('#v3-cancel').onclick = closeModal; }, 50);
            });
          } },
          { k: 'grocery', bn: 'বাজারের তালিকায় নিন', en: 'Send to grocery', run: async (it) => {
            const d = await api('/api/v2/food/guest-plans/' + it.id + '/to-grocery', { method: 'POST', body: JSON.stringify({}) });
            toast(lt('addedCount') + ': ' + d.count); render();
          } }] },
      { key: 'leftovers', bn: 'বেঁচে যাওয়া খাবার', en: 'Leftovers', ep: '/api/v2/food/leftovers', fields: [
        { n: 'dish', t: 'text', req: 1 }, { n: 'quantity', t: 'text' }, { n: 'saved_date', t: 'date', req: 1 }, { n: 'use_by', t: 'date' }, { n: 'note', t: 'text' }],
        specials: [{ k: 'ideas', bn: 'নতুন রেসিপির ধারণা', en: 'Reuse ideas', run: async () => {
          modalForm(lt('leftoverIdeas'), field(lt('dish'), '<input name="dish" required>'), async (fd) => {
            const d = await api('/api/v2/food/leftovers/ideas?dish=' + encodeURIComponent(fd.get('dish')));
            const html = '<h2>' + esc(d.dish || '') + '</h2>' + (d.ideas || []).map((x) => '<p>• ' + esc(x) + '</p>').join('') + '<p class="muted">' + esc(d.storage_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>';
            setTimeout(() => { openModal(html); document.querySelector('#v3-cancel').onclick = closeModal; }, 50);
          });
        } }] },
      { key: 'cook-sessions', bn: 'রান্নার ধাপ', en: 'Cooking sessions', ep: '/api/v2/food/cook-sessions', fields: [
        { n: 'dish', t: 'text', req: 1 }, { n: 'recipe_id', t: 'number' }],
        itemSpecials: [
          { k: 'view', bn: 'ধাপ দেখুন', en: 'View steps', run: async (it) => {
            const d = await api('/api/v2/food/cook-sessions/' + it.id);
            const s = d.item || {};
            openModal('<h2>' + esc(s.dish || '') + '</h2><p>' + esc(lt('step')) + ' ' + esc(String((s.current_step || 0) + 1)) + ' / ' + esc(String(s.total_steps || 0)) + '</p><p><b>' + esc(s.current_step_text || '') + '</b></p>' + (s.steps || []).map((x, i) => '<p>' + esc(String(i + 1)) + '. ' + esc(x) + '</p>').join('') + '<button class="btn btn-sm btn-ghost" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
          } },
          { k: 'next', bn: 'পরের ধাপ', en: 'Next step', run: async (it) => {
            await api('/api/v2/food/cook-sessions/' + it.id + '/next', { method: 'POST', body: JSON.stringify({}) });
            toast(lt('save')); render();
          } },
          { k: 'timer', bn: 'টাইমার যোগ করুন', en: 'Add timer', run: async (it) => {
            modalForm(lt('addTimer'), field(lt('timerLabel'), '<input name="label" required>') + field(lt('minutes'), '<input name="minutes" type="number" min="1" required>'), async (fd) => {
              await api('/api/v2/food/cook-sessions/' + it.id + '/timers', { method: 'POST', body: JSON.stringify({ label: fd.get('label'), minutes: Number(fd.get('minutes')) }) });
            });
          } }] },
      { key: 'tiffin', bn: 'টিফিন', en: 'Tiffin', ep: '/api/v2/food/tiffin', fields: [
        { n: 'week_start', t: 'date', req: 1 }, { n: 'day', t: 'select', opts: DAYS, req: 1 }, { n: 'dish', t: 'text', req: 1 },
        { n: 'child_name', t: 'text' }, { n: 'note', t: 'text' }],
        specials: [{ k: 'allergy', bn: 'অ্যালার্জি যাচাই', en: 'Allergy check', run: async () => {
          const d = await api('/api/v2/food/tiffin/allergy-check');
          const flagged = (d.items || []).filter((x) => (x.flagged || []).length);
          openModal('<h2>' + esc(lt('allergyCheck')) + '</h2>' + (flagged.length ? flagged.map((x) => '<p>⚠️ ' + esc(x.dish) + ' — ' + esc((x.flagged || []).map((f) => f.person + ': ' + f.allergen).join(', ')) + '</p>').join('') : '<p class="muted">' + esc(lt('noFlag')) + '</p>') + '<button class="btn btn-sm btn-ghost" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
          document.querySelector('#v3-cancel').onclick = closeModal;
        } }] },
      { key: 'group-lunch', bn: 'অফিসের লাঞ্চ', en: 'Group lunch', ep: '/api/v2/food/group-lunch', fields: [
        { n: 'lunch_date', t: 'date', req: 1 }, { n: 'restaurant', t: 'text' }, { n: 'note', t: 'text' }],
        itemSpecials: [
          { k: 'totals', bn: 'হিসাব দেখুন', en: 'Show totals', run: async (it) => {
            const d = await api('/api/v2/food/group-lunch/' + it.id + '/totals');
            openModal('<h2>' + esc(lt('totals')) + '</h2><p>' + esc(lt('total')) + ': ৳' + esc(String(d.total)) + ' · ' + esc(lt('paid')) + ': ৳' + esc(String(d.paid_total)) + ' · ' + esc(lt('unpaid')) + ': ৳' + esc(String(d.unpaid_total)) + '</p>' + (d.members || []).map((x) => '<p>' + esc(x.name) + ' — ' + esc(x.dish) + ' ৳' + esc(String(x.price || 0)) + (x.paid ? ' ✅' : '') + '</p>').join('') + '<button class="btn btn-sm btn-ghost" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
          } },
          { k: 'member', bn: 'সদস্য যোগ করুন', en: 'Add member', run: async (it) => {
            modalForm(lt('addMember'), field(lt('name'), '<input name="name" required>') + field(lt('dish'), '<input name="dish" required>') + field(lt('price'), '<input name="price" type="number" min="0">'), async (fd) => {
              const o = { name: fd.get('name'), dish: fd.get('dish') };
              if (fd.get('price')) o.price = Number(fd.get('price'));
              await api('/api/v2/food/group-lunch/' + it.id + '/lunch-members', { method: 'POST', body: JSON.stringify(o) });
            });
          } }] },
      { key: 'allergy-profiles', bn: 'অ্যালার্জি প্রোফাইল', en: 'Allergy profiles', ep: '/api/v2/food/allergy-profiles', fields: [
        { n: 'person', t: 'text', req: 1 }, { n: 'allergen', t: 'text', req: 1 },
        { n: 'severity', t: 'select', opts: ['mild', 'moderate', 'severe'] }, { n: 'note', t: 'text' }],
        specials: [{ k: 'check', bn: 'রেসিপি যাচাই করুন', en: 'Check a recipe', run: async () => {
          modalForm(lt('recipeCheck'), field(lt('recipeId'), '<input name="recipe_id" type="number" required>'), async (fd) => {
            const d = await api('/api/v2/food/allergy-profiles/check?recipe_id=' + encodeURIComponent(fd.get('recipe_id')));
            const html = '<h2>' + esc(d.recipe_title || '') + '</h2>' + (d.safe ? '<p class="muted">' + esc(lt('noFlag')) + '</p>' : '<p>⚠️ ' + esc(d.warning_en || '') + '</p>' + (d.flagged || []).map((x) => '<p>' + esc(x.person) + ': ' + esc(x.allergen) + ' (' + esc(x.severity) + ')</p>').join('')) + '<button class="btn btn-sm btn-ghost" id="v3-cancel">' + esc(lt('cancel')) + '</button>';
            setTimeout(() => { openModal(html); document.querySelector('#v3-cancel').onclick = closeModal; }, 50);
          });
        } }] },
      { key: 'fish-orders', bn: 'মাছ-মাংসের অর্ডার', en: 'Fish & meat orders', ep: '/api/v2/food/fish-orders', fields: [
        { n: 'item', t: 'text', req: 1 }, { n: 'cut', t: 'select', opts: ['piece', 'whole', 'fillet'] },
        { n: 'weight_kg', t: 'number' }, { n: 'price', t: 'number' }, { n: 'order_date', t: 'date' }, { n: 'note', t: 'text' }],
        specials: [
          { k: 'cuts', bn: 'মাছের কাট দেখুন', en: 'Fish cuts', run: async () => {
            const d = await api('/api/v2/food/fish-orders/cuts');
            const cuts = d.cuts || d.items || [];
            openModal('<h2>' + esc(lt('fishCuts')) + '</h2>' + (cuts.length ? cuts.map((c) => '<p>• ' + esc(typeof c === 'string' ? c : (c.cut || c.name || JSON.stringify(c))) + '</p>').join('') : '<p class="muted">' + esc(lt('empty')) + '</p>') + '<button class="btn btn-sm btn-ghost" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
            document.querySelector('#v3-cancel').onclick = closeModal;
          } },
          { k: 'draft', bn: 'খসড়া অর্ডার', en: 'Draft order', run: async () => {
            modalForm(lt('draftOrder'), field(lt('item'), '<input name="item" required placeholder="Rui">') + field(lt('cut'), '<select name="cut"><option>piece</option><option>whole</option><option>fillet</option></select>') + field(lt('weight'), '<input name="weight_kg" type="number" step="0.1" min="0.1" value="2">'), async (fd) => {
              await api('/api/v2/food/fish-orders/draft', { method: 'POST', body: JSON.stringify({ item: fd.get('item'), cut: fd.get('cut'), weight_kg: Number(fd.get('weight_kg')) }) });
              toast(lt('save')); render();
            });
          } }] },
      { key: 'kitchen-budgets', bn: 'রান্নাঘরের বাজেট', en: 'Kitchen budget', ep: '/api/v2/food/kitchen-budgets', fields: [
        { n: 'month', t: 'text', req: 1 }, { n: 'category', t: 'select', opts: ['rice_dal', 'fish_meat', 'veg', 'eating_out', 'other'], req: 1 },
        { n: 'limit_amount', t: 'number', req: 1 }, { n: 'note', t: 'text' }],
        specials: [{ k: 'report', bn: 'মাসের রিপোর্ট', en: 'Monthly report', run: async () => {
          const d = await api('/api/v2/food/kitchen-budgets/report?month=' + encodeURIComponent(today.slice(0, 7)));
          openModal('<h2>' + esc(lt('report')) + ' — ' + esc(d.month) + '</h2><p>' + esc(lt('limit')) + ': ৳' + esc(String(d.limit_total)) + ' · ' + esc(lt('actual')) + ': ৳' + esc(String(d.actual_total)) + (d.over_budget ? ' ⚠️' : '') + '</p>' + (d.budgets || []).map((x) => '<p>' + esc(x.category) + ': ৳' + esc(String(x.limit_amount)) + '</p>').join('') + '<p class="muted">' + esc(d.note_en || '') + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
          document.querySelector('#v3-cancel').onclick = closeModal;
        } }] },
      { key: 'video-recipes', bn: 'ভিডিও রেসিপি', en: 'Video recipes', ep: '/api/v2/food/video-recipes', fields: [
        { n: 'video_url', t: 'text', req: 1 }, { n: 'video_title', t: 'text' }, { n: 'ingredients', t: 'jsonlist' },
        { n: 'steps_summary', t: 'text' }, { n: 'note', t: 'text' }],
        itemSpecials: [{ k: 'grocery', bn: 'বাজারের তালিকায় নিন', en: 'Send to grocery', run: async (it) => {
          const d = await api('/api/v2/food/video-recipes/' + it.id + '/to-grocery', { method: 'POST', body: JSON.stringify({}) });
          toast(lt('addedCount') + ': ' + d.count); render();
        } }] },
      { key: 'festivals', bn: 'উৎসবের খাবার', en: 'Festival food', ep: '/api/v2/food/festivals', fields: [
        { n: 'festival', t: 'select', opts: ['eid_fitr', 'eid_adha', 'pohela_boishakh', 'puja', 'other'], req: 1 },
        { n: 'event_date', t: 'date' }, { n: 'guests', t: 'number' }, { n: 'menu', t: 'jsonlist' }, { n: 'note', t: 'text' }],
        specials: [{ k: 'template', bn: 'উৎসবের মেনু দেখুন', en: 'Festival menu', run: async () => {
          modalForm(lt('festivalMenu'), field(lt('festival'), '<select name="festival"><option value="eid_fitr">Eid-ul-Fitr</option><option value="eid_adha">Eid-ul-Adha</option><option value="pohela_boishakh">Pohela Boishakh</option><option value="puja">Puja</option><option value="other">Other</option></select>'), async (fd) => {
            const d = await api('/api/v2/food/festivals/template?festival=' + encodeURIComponent(fd.get('festival')));
            const html = '<h2>' + esc(d.festival) + '</h2>' + (d.menu || []).map((x) => '<p>• ' + esc(x) + '</p>').join('') + '<button class="btn btn-sm btn-ghost" id="v3-cancel">' + esc(lt('cancel')) + '</button>';
            setTimeout(() => { openModal(html); document.querySelector('#v3-cancel').onclick = closeModal; }, 50);
          });
        } }],
        itemSpecials: [{ k: 'grocery', bn: 'বাজারের তালিকায় নিন', en: 'Send to grocery', run: async (it) => {
          const d = await api('/api/v2/food/festivals/' + it.id + '/to-grocery', { method: 'POST', body: JSON.stringify({}) });
          toast(lt('addedCount') + ': ' + d.count); render();
        } }] },
      { key: 'waste', bn: 'খাবারের অপচয়', en: 'Food waste', ep: '/api/v2/food/waste', fields: [
        { n: 'item', t: 'text', req: 1 }, { n: 'quantity', t: 'text' },
        { n: 'reason', t: 'select', opts: ['overcooked', 'storage', 'expired', 'other'] }, { n: 'log_date', t: 'date', req: 1 }, { n: 'note', t: 'text' }],
        specials: [{ k: 'weekly', bn: 'সপ্তাহের অপচয়', en: 'Weekly waste', run: async () => {
          const d = await api('/api/v2/food/waste/weekly');
          openModal('<h2>' + esc(lt('weekly')) + '</h2><p>' + esc(lt('total')) + ': ' + esc(String(d.total_items)) + '</p>' + (d.by_reason || []).map((x) => '<p>' + esc(x.reason) + ': ' + esc(String(x.count)) + '</p>').join('') + '<h3>' + esc(lt('tips')) + '</h3>' + (d.tips_en || []).map((x) => '<p>• ' + esc(x) + '</p>').join('') + '<button class="btn btn-sm btn-ghost" id="v3-cancel">' + esc(lt('cancel')) + '</button>');
          document.querySelector('#v3-cancel').onclick = closeModal;
        } }] },
      { key: 'seasonal', bn: 'মৌসুমি খাবার', en: 'Seasonal food', ep: '', readonly: true, toolsOnly: true, fields: [],
        specials: [
          { k: 'guide', bn: 'গাইড দেখুন', en: 'Show guide', run: async () => {
            const d = await api('/api/v2/food/seasonal');
            const guide = d.seasons || d.guide || {};
            const fmtItem = (it) => typeof it === 'string' ? it : (it.name || '') + (it.your_price != null ? ' · ৳' + it.your_price + (it.your_store ? ' (' + it.your_store + ')' : '') : '');
            const html = '<h2>' + esc(lt('showGuide')) + '</h2>' + Object.keys(guide).map((k) => '<p><strong>' + esc(guide[k].en || k) + ' / ' + esc(guide[k].bn || '') + ':</strong> ' + esc((guide[k].items || []).map(fmtItem).join(', ')) + '</p>').join('') + '<p class="muted">' + esc(d.note_bn && LANG === 'bn' ? d.note_bn : (d.note_en || '')) + '</p><button class="btn btn-outline" id="v3-cancel">' + esc(lt('cancel')) + '</button>';
            openModal(html);
            document.querySelector('#v3-cancel').onclick = closeModal;
          } },
          { k: 'addmenu', bn: 'মেনুতে যোগ করুন', en: 'Add to menu', run: async () => {
            modalForm(lt('addToMenu'), field(lt('season'), '<select name="season"><option value="summer">summer</option><option value="monsoon">monsoon</option><option value="autumn">autumn</option><option value="winter">winter</option><option value="spring">spring</option></select>') + field(lt('items'), '<input name="items" required placeholder="Mango / আম">') + field(lt('weekStart'), '<input name="week_start" type="date" required value="' + today + '">') + field(lt('day'), '<select name="day"><option>sat</option><option>sun</option><option>mon</option><option>tue</option><option>wed</option><option>thu</option><option>fri</option></select>') + field(lt('meal'), '<select name="meal"><option>lunch</option><option>breakfast</option><option>dinner</option><option>snack</option></select>'), async (fd) => {
              await api('/api/v2/food/seasonal/add-to-menu', { method: 'POST', body: JSON.stringify({ season: fd.get('season'), items: fd.get('items').split(',').map((s) => s.trim()).filter(Boolean), week_start: fd.get('week_start'), day: fd.get('day'), meal: fd.get('meal') }) });
              toast(lt('save')); render();
            });
          } }] },
      { key: 'scheduled', bn: 'রিমাইন্ডার', en: 'Reminders', ep: '/api/v2/food/scheduled', readonly: true, fields: [] },
    ];
    let v3sec = 'order-drafts';
    const v3label = (s) => (LANG === 'bn' ? s.bn : s.en);
    function v3input(f) {
      if (f.t === 'select') return '<select name="' + f.n + '">' + (f.opts || []).map((o) => '<option value="' + esc(String(o)) + '">' + esc(String(o)) + '</option>').join('') + '</select>';
      if (f.t === 'date') return '<input name="' + f.n + '" type="date"' + (f.req ? ' required' : '') + '>';
      if (f.t === 'number') return '<input name="' + f.n + '" type="number" min="0" step="any"' + (f.req ? ' required' : '') + '>';
      return '<input name="' + f.n + '"' + (f.req ? ' required' : '') + (f.t === 'jsonlist' ? ' placeholder="a, b, c"' : '') + '>';
    }
    function v3parse(fd, sec) {
      const o = {};
      sec.fields.forEach((f) => {
        const v = (fd.get(f.n) || '').toString().trim();
        if (v === '') return;
        if (f.t === 'number') o[f.n] = Number(v);
        else if (f.t === 'jsonlist') o[f.n] = v.split(',').map((x) => x.trim()).filter(Boolean);
        else o[f.n] = v;
      });
      return o;
    }
    async function renderV3() {
      const sec = V3F.find((s) => s.key === v3sec) || V3F[0];
      let items = [];
      try { if (!sec.toolsOnly) items = (await api(sec.ep)).items || []; } catch (e) { items = []; }
      view.innerHTML = head('<p class="muted">' + esc(lt('v3note')) + '</p>'
        + '<div class="field"><label>' + esc(lt('section')) + '</label><select id="v3-sec">' + V3F.map((s) => '<option value="' + s.key + '"' + (s.key === sec.key ? ' selected' : '') + '>' + esc(v3label(s)) + '</option>').join('') + '</select></div>'
        + ((sec.specials || []).map((sp, i) => '<button class="btn btn-outline" data-v3sp="' + i + '">' + esc(v3label(sp)) + '</button> ').join('')))
        + (!sec.readonly ? '<p><button class="btn btn-primary" id="v3-add-btn">' + esc(lt('add')) + ' — ' + esc(v3label(sec)) + '</button></p>' : '')
        + (sec.toolsOnly ? '' : crdOpen('coffee', v3label(sec), null, items.length, 'amber')
        + (items.length ? items.map((it) => ckRow('<div class="crd-row-t"><strong>' + esc(it.name || it.dish || it.item || it.store || it.restaurant || it.video_title || it.situation || ('#' + it.id)) + '</strong></div>'
          + sec.fields.filter((f) => !['name', 'dish', 'item', 'store', 'restaurant', 'video_title', 'situation'].includes(f.n)).map((f) => { const v = it[f.n]; if (v === null || v === undefined || v === '') return ''; return '<div class="crd-row-s">' + esc(f.n) + ': ' + esc(Array.isArray(v) ? v.join(', ') : String(v)) + '</div>'; }).join(''),
          ((sec.itemSpecials || []).map((sp, i) => '<button class="btn btn-sm btn-outline" data-v3is="' + it.id + ':' + i + '">' + esc(v3label(sp)) + '</button> ').join(''))
          + (!sec.readonly ? '<button class="btn btn-sm btn-danger" data-v3del="' + it.id + '">' + esc(lt('del')) + '</button>' : ''), 'coffee', 'amber')).join('') : ckEmpty('coffee', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" onclick="var b=document.getElementById(\'v3-add-btn\');if(b)b.click();">' + esc(lt('add')) + '</button>', 'amber')) + crdClose);
      bindTabs();
      document.querySelector('#v3-sec').addEventListener('change', (e) => { v3sec = e.target.value; renderV3(); });
      const addBtn = document.querySelector('#v3-add-btn');
      if (addBtn) addBtn.onclick = () => modalForm(v3label(sec), sec.fields.map((f) => field(f.n + (f.req ? ' *' : ''), v3input(f))).join(''), async (fd) => {
        await api(sec.ep, { method: 'POST', body: JSON.stringify(v3parse(fd, sec)) });
      });
      view.querySelectorAll('[data-v3del]').forEach((b) => b.onclick = async () => {
        if (!confirm(lt('confirmDel'))) return;
        try { await api(sec.ep + '/' + b.dataset.v3del, { method: 'DELETE' }); render(); } catch (e) { toast(e.message); }
      });
      view.querySelectorAll('[data-v3sp]').forEach((b) => b.onclick = async () => {
        try { await (sec.specials[Number(b.dataset.v3sp)].run)(); } catch (e) { toast(e.message); }
      });
      view.querySelectorAll('[data-v3is]').forEach((b) => b.onclick = async () => {
        const p = b.dataset.v3is.split(':');
        const it = items.find((x) => String(x.id) === p[0]);
        if (!it) return;
        try { await (sec.itemSpecials[Number(p[1])].run)(it); } catch (e) { toast(e.message); }
      });
    }

    async function render() {
      view.innerHTML = '<p class="empty">' + esc(lt('title')) + '…</p>';
      try {
        if (tab === 'summary') await renderSummary();
        else if (tab === 'grocery') await renderGrocery();
        else if (tab === 'pantry') await renderPantry();
        else if (tab === 'recipes') await renderRecipes();
        else if (tab === 'more') await renderV3();
        else await renderPlanner();
      } catch (e) { view.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    }
    await render();
  }
};
