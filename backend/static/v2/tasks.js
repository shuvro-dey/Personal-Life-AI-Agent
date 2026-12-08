'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["tasks"] = {
  group_bn: "কাজ ও অভ্যাস", group_en: "Tasks & Habits",
  title_bn: "কাজ ও অভ্যাস", title_en: "Tasks & Habits", icon: "✅",
  render: async function () {
    const view = document.querySelector('#view');
    const lang = (typeof LANG !== 'undefined' ? LANG : 'en');
    const L = {
      bn: { title: 'কাজ ও অভ্যাস', sub: 'টু-ডু তালিকা, অভ্যাসের স্ট্রিক, পমোডোরো ফোকাস ও দিনের পর্যালোচনা।', lists: 'তালিকা', tasks: 'কাজ', habits: 'অভ্যাস', pomo: 'পমোডোরো ফোকাস', review: 'পর্যালোচনা', newList: 'নতুন তালিকা', newTask: 'নতুন কাজ', newHabit: 'নতুন অভ্যাস', listName: 'তালিকার নাম', kind: 'ধরন', taskTitle: 'কাজের শিরোনাম', notes: 'নোট', priority: 'অগ্রাধিকার', due: 'শেষ তারিখ', status: 'অবস্থা', rec: 'পুনরাবৃত্তি', habitName: 'অভ্যাসের নাম', timeOfDay: 'সময়', target: 'সপ্তাহে লক্ষ্য (দিন)', save: 'সেভ করুন', cancel: 'বাতিল', del: 'মুছুন', done: 'সম্পন্ন', undo: 'ফেরান', checkin: 'চেক-ইন', checked: 'আজ চেক-ইন হয়েছে', streak: 'স্ট্রিক', weekHits: 'এই সপ্তাহে', focusMin: 'ফোকাস মিনিট', tasksDone: 'সম্পন্ন কাজ', tasksOpen: 'খোলা কাজ', overdue: 'মেয়াদোত্তীর্ণ', habitHits: 'অভ্যাস চেক-ইন', start: 'শুরু', pause: 'থামান', reset: 'রিসেট', focus: 'ফোকাস ২৫ মিনিট', shortBreak: 'ছোট বিরতি ৫ মিনিট', sessions: 'সেশন', saved: 'সেভ হয়েছে।', deleted: 'মুছে ফেলা হয়েছে।', logged: 'ফোকাস সেশন লগ হয়েছে।', confirmDel: 'মুছে ফেলতে চান?', noTasks: 'কোনো কাজ নেই।', noHabits: 'কোনো অভ্যাস নেই।', noLists: 'কোনো তালিকা নেই।', today: 'আজ', thisWeek: 'এই সপ্তাহে', noTasksFilter: 'এই ফিল্টারে কোনো কাজ নেই।', noTasksYet: 'এখনো কোনো কাজ নেই — প্রথম কাজটি যোগ করুন।', daily: 'দৈনিক', weekly: 'সাপ্তাহিক', all: 'সব', subtask: 'সাব-টাস্ক', addSub: 'সাব-টাস্ক যোগ করুন', progress: 'অগ্রগতি', kinds: { general: 'সাধারণ', grocery: 'বাজার', study: 'পড়া', reading: 'পড়ার তালিকা', checklist: 'চেকলিস্ট', someday: 'পরে করবো' }, prios: { high: 'উচ্চ', medium: 'মাঝারি', low: 'নিম্ন' }, stats: { todo: 'করতে হবে', doing: 'চলছে', done: 'সম্পন্ন', waiting: 'অপেক্ষায়', someday: 'পরে করবো' }, recs: { none: 'একবার', daily: 'প্রতিদিন', weekly: 'সাপ্তাহিক', monthly: 'মাসিক' }, tod: { morning: 'সকাল', night: 'রাত', any: 'যেকোনো সময়' } },
      en: { title: 'Tasks & Habits', sub: 'To-do lists, habit streaks, Pomodoro focus and your daily review.', lists: 'Lists', tasks: 'Tasks', habits: 'Habits', pomo: 'Pomodoro Focus', review: 'Review', newList: 'New list', newTask: 'New task', newHabit: 'New habit', listName: 'List name', kind: 'Type', taskTitle: 'Task title', notes: 'Notes', priority: 'Priority', due: 'Due date', status: 'Status', rec: 'Repeats', habitName: 'Habit name', timeOfDay: 'Time of day', target: 'Weekly target (days)', save: 'Save', cancel: 'Cancel', del: 'Delete', done: 'Done', undo: 'Undo', checkin: 'Check in', checked: 'Checked in today', streak: 'Streak', weekHits: 'This week', focusMin: 'Focus minutes', tasksDone: 'Tasks done', tasksOpen: 'Open tasks', overdue: 'Overdue', habitHits: 'Habit check-ins', start: 'Start', pause: 'Pause', reset: 'Reset', focus: 'Focus 25 min', shortBreak: 'Short break 5 min', sessions: 'sessions', saved: 'Saved.', deleted: 'Deleted.', logged: 'Focus session logged.', confirmDel: 'Delete this?', noTasks: 'No tasks.', noHabits: 'No habits yet.', noLists: 'No lists yet.', today: 'Today', thisWeek: 'This week', noTasksFilter: 'No tasks match this filter.', noTasksYet: 'No tasks yet — add your first one.', daily: 'Daily', weekly: 'Weekly', all: 'All', subtask: 'Sub-task', addSub: 'Add sub-task', progress: 'Progress', kinds: { general: 'General', grocery: 'Grocery', study: 'Study', reading: 'Reading list', checklist: 'Checklist', someday: 'Someday' }, prios: { high: 'High', medium: 'Medium', low: 'Low' }, stats: { todo: 'To do', doing: 'Doing', done: 'Done', waiting: 'Waiting', someday: 'Someday' }, recs: { none: 'Once', daily: 'Daily', weekly: 'Weekly', monthly: 'Monthly' }, tod: { morning: 'Morning', night: 'Night', any: 'Any time' } }
    }[lang] || {};
    const lt = (k) => L[k] || k;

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
    let lists = [], tasks = [], habits = [], reviewData = null, reviewPeriod = 'daily';
    let filterList = '', filterStatus = '', filterDue = 'all';

    // ---- Pomodoro (client-side; completed focus sessions are logged) ----
    let pomoTimer = null, pomoLeft = 25 * 60, pomoMode = 'focus', pomoRunning = false, pomoDone = 0;
    function pomoLabel() { return String(Math.floor(pomoLeft / 60)).padStart(2, '0') + ':' + String(pomoLeft % 60).padStart(2, '0'); }
    async function logFocus(minutes, kind) {
      try { await api('/api/v2/tasks/focus', { method: 'POST', body: JSON.stringify({ minutes, kind }) }); toast(lt('logged')); loadReview(); } catch (e) { toast(e.message); }
    }
    function pomoTick() {
      pomoLeft -= 1;
      const el = document.querySelector('#pomo-clock');
      if (el) el.textContent = pomoLabel();
      if (pomoLeft <= 0) {
        clearInterval(pomoTimer); pomoTimer = null; pomoRunning = false;
        if (pomoMode === 'focus') { pomoDone += 1; logFocus(25, 'focus'); pomoMode = 'break'; pomoLeft = 5 * 60; }
        else { logFocus(5, 'break'); pomoMode = 'focus'; pomoLeft = 25 * 60; }
        const c = document.querySelector('#pomo-clock'); if (c) c.textContent = pomoLabel();
        const m = document.querySelector('#pomo-mode'); if (m) m.textContent = pomoMode === 'focus' ? lt('focus') : lt('shortBreak');
        const b = document.querySelector('#pomo-start'); if (b) b.textContent = lt('start');
        const s = document.querySelector('#pomo-count'); if (s) s.textContent = pomoDone + ' ' + lt('sessions');
      }
    }

    async function loadAll() {
      [lists, tasks, habits] = await Promise.all([
        api('/api/v2/tasks/lists').then((r) => r.items || []),
        api('/api/v2/tasks?limit=200').then((r) => r.items || []),
        api('/api/v2/tasks/habits').then((r) => r.items || []),
      ]);
    }
    async function loadReview() {
      try { reviewData = await api('/api/v2/tasks/review?period=' + reviewPeriod); const el = document.querySelector('#review-box'); if (el) el.innerHTML = reviewHtml(); syncHeroStats(); } catch (e) { /* review is best-effort */ }
    }
    /* Hero stats live in the completion card and follow the Day/Week
       review period; loadReview refreshes them after each fetch. */
    function syncHeroStats() {
      if (!reviewData) return;
      const set = (id, v) => { const el = document.querySelector('#' + id); if (el) el.textContent = v; };
      set('hero-done', reviewData.tasks_done); set('hero-open', reviewData.tasks_open);
      set('hero-over', reviewData.tasks_overdue); set('hero-focus', reviewData.focus_minutes);
    }
    /* Progress ring: r=36, C=226.2 (see .ring in styles.css). */
    function ringHtml(pct, center) {
      const p = Math.max(0, Math.min(100, pct));
      const off = (226.2 * (1 - p / 100)).toFixed(1);
      return '<div class="ring"><svg viewBox="0 0 84 84" aria-hidden="true"><circle class="ring-bg" cx="42" cy="42" r="36"/><circle class="ring-fg" cx="42" cy="42" r="36" stroke-dasharray="226.2" stroke-dashoffset="' + off + '"/></svg><span class="ring-val">' + esc(center) + '</span></div>';
    }
    function reviewHtml() {
      if (!reviewData) return '';
      const r = reviewData;
      return '<p class="muted">' + esc(r.start) + ' – ' + esc(r.end) + '</p>';
    }
    function taskHtml(tk) {
      const subs = tk.subtasks || [];
      const pct = tk.progress_pct || 0;
      const isDone = tk.status === 'done';
      const prio = tk.priority || 'medium';
      const today = new Date().toISOString().slice(0, 10);
      const dueOver = tk.due_date && tk.due_date < today && !isDone;
      const dueToday = tk.due_date && tk.due_date === today && !isDone;
      const dueCls = dueOver ? ' tk-due-over' : (dueToday ? ' tk-due-today' : '');
      const dueTxt = dueOver ? esc(lt('overdue')) + ' · ' + esc(tk.due_date)
        : dueToday ? esc(lt('today')) + ' · ' + esc(tk.due_date)
        : esc(tk.due_date);
      let h = '<div class="crd tk-task tk-prio-' + esc(prio) + (isDone ? ' tk-done' : '') + '"><div style="display:flex;gap:10px;align-items:flex-start"><input type="checkbox" ' + (isDone ? 'checked' : '') + ' data-toggle="' + tk.id + '" class="tk-check" style="width:20px;height:20px;margin-top:2px">'
        + '<div style="flex:1;min-width:0"><div class="tk-title-row"><strong class="tk-title"' + (isDone ? ' style="text-decoration:line-through"' : '') + '>' + esc(tk.title) + '</strong> '
        + '<span class="badge tk-chip tk-chip-' + esc(prio) + '"><span class="tk-dot"></span>' + esc(L.prios[prio] || prio) + '</span></div>'
        + '<div class="tk-chip-row"><span class="badge">' + esc(L.stats[tk.status] || tk.status) + '</span>'
        + (tk.due_date ? ' <span class="badge tk-due' + dueCls + '">' + dueTxt + '</span>' : '')
        + (tk.recurrence && tk.recurrence !== 'none' ? ' <span class="badge badge-accent">' + esc(L.recs[tk.recurrence]) + '</span>' : '') + '</div>'
        + (tk.notes ? '<div class="muted tk-notes">' + esc(tk.notes) + '</div>' : '')
        + '<div class="tk-prog-row"><span class="muted">' + esc(lt('progress')) + ': ' + pct + '%</span><div style="flex:1;max-width:260px">' + ckBar(pct, isDone ? 'ok' : '') + '</div></div>'
        + (subs.length ? '<ul>' + subs.map((s) => '<li>' + (s.status === 'done' ? '✓ ' : '○ ') + esc(s.title) + ' <button class="btn btn-sm btn-outline" data-subtoggle="' + s.id + '">' + esc(s.status === 'done' ? lt('undo') : lt('done')) + '</button></li>').join('') + '</ul>' : '')
        + '<div style="display:flex;gap:8px;margin-top:8px;flex-wrap:wrap"><button class="btn btn-sm btn-outline" data-addsub="' + tk.id + '">' + esc(lt('addSub')) + '</button>'
        + '<button class="btn btn-sm btn-danger" data-deltask="' + tk.id + '">' + esc(lt('del')) + '</button></div></div></div></div>';
      return h;
    }
    function taskForm(parentId) {
      openModal('<div style="padding:4px"><h3>' + esc(parentId ? lt('addSub') : lt('newTask')) + '</h3><form id="tk-form">'
        + '<div class="field"><label>' + esc(lt('taskTitle')) + '</label><input id="tk-title" required maxlength="200"></div>'
        + '<div class="field"><label>' + esc(lt('notes')) + '</label><textarea id="tk-notes"></textarea></div>'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('priority')) + '</label><select id="tk-prio">' + Object.keys(L.prios).map((p) => '<option value="' + p + '"' + (p === 'medium' ? ' selected' : '') + '>' + esc(L.prios[p]) + '</option>').join('') + '</select></div>'
        + '<div class="field"><label>' + esc(lt('due')) + '</label><input id="tk-due" type="date"></div>'
        + '<div class="field"><label>' + esc(lt('rec')) + '</label><select id="tk-rec">' + Object.keys(L.recs).map((r) => '<option value="' + r + '">' + esc(L.recs[r]) + '</option>').join('') + '</select></div></div>'
        + (parentId ? '' : '<div class="field"><label>' + esc(lt('lists')) + '</label><select id="tk-list"><option value="">—</option>' + lists.map((l) => '<option value="' + l.id + '">' + esc(l.name) + '</option>').join('') + '</select></div>')
        + '<div style="display:flex;gap:8px"><button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button><button class="btn btn-outline" type="button" id="tk-cancel">' + esc(lt('cancel')) + '</button></div></form></div>');
      document.querySelector('#tk-cancel').onclick = closeModal;
      document.querySelector('#tk-form').onsubmit = async (e) => {
        e.preventDefault();
        const payload = { title: document.querySelector('#tk-title').value, notes: document.querySelector('#tk-notes').value, priority: document.querySelector('#tk-prio').value, due_date: document.querySelector('#tk-due').value || null, recurrence: document.querySelector('#tk-rec').value };
        if (parentId) payload.parent_id = parentId;
        else { const lv = document.querySelector('#tk-list').value; if (lv) payload.list_id = parseInt(lv, 10); }
        try { await api('/api/v2/tasks', { method: 'POST', body: JSON.stringify(payload) }); closeModal(); toast(lt('saved')); render(); } catch (err) { toast(err.message); }
      };
    }

    /* God-level pass (tasks only): priority stripe + chips, due chip with
       overdue/today states, slim progress bar, collapsible v3 strip, and a
       one-row due-date seg. All colours reuse the existing semantic tokens
       (danger / warn / ok / accent); blue stays an accent only. */
    const TK_CSS = '<style>'
      + '.tk-task{position:relative;overflow:hidden;padding:14px 16px 14px 20px}'
      + '.tk-task::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--border-strong)}'
      + '.tk-task.tk-prio-high::before{background:var(--danger)}'
      + '.tk-task.tk-prio-medium::before{background:var(--warn)}'
      + '.tk-task.tk-prio-low::before{background:var(--border-strong)}'
      + '.tk-task.tk-done::before{background:var(--ok)}'
      + '.tk-task.tk-done{background:var(--surface-2)}'
      + '.tk-title-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}'
      + '.tk-title{font-size:15.5px}'
      + '.tk-done .tk-title{color:var(--muted)}'
      + '.tk-chip-row{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}'
      + '.tk-chip .tk-dot{width:7px;height:7px;border-radius:50%;background:currentColor;display:inline-block}'
      + '.tk-chip-high{background:var(--danger-soft);color:var(--danger);border-color:transparent}'
      + '.tk-chip-medium{background:var(--warn-soft);color:var(--warn);border-color:transparent}'
      + '.tk-chip-low{background:var(--surface-muted);color:var(--muted);border-color:var(--border)}'
      + '.tk-due{font-variant-numeric:tabular-nums}'
      + '.tk-due-over{background:var(--danger-soft);color:var(--danger);border-color:transparent}'
      + '.tk-due-today{background:var(--accent-soft);color:var(--accent-text);border-color:transparent}'
      + '.tk-notes{margin-top:6px}'
      + '.tk-prog-row{display:flex;align-items:center;gap:10px;margin-top:10px}'
      + '.tk-prog-row .muted{font-size:12.5px;font-weight:700;white-space:nowrap;font-variant-numeric:tabular-nums}'
      + '.tk-prog{flex:1;height:6px;border-radius:99px;background:var(--surface-muted);overflow:hidden;max-width:260px}'
      + '.tk-prog>i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,var(--accent-bright),var(--accent))}'
      + '.tk-check{accent-color:var(--accent);flex-shrink:0}'
      + '.tk-done .tk-check{accent-color:var(--ok)}'
      + '.tk-due-seg{display:flex;flex-wrap:nowrap;overflow-x:auto;max-width:100%;scrollbar-width:none;-webkit-overflow-scrolling:touch}'
      + '.tk-due-seg::-webkit-scrollbar{display:none}'
      + '.tk-due-seg .seg-btn{flex:0 0 auto;white-space:nowrap}'
      + '@media (max-width:480px){.tk-due-seg .seg-btn{padding:8px 12px;font-size:13px;min-height:34px}}'
      + '#v3-nav.tk-v3strip{padding:0;overflow:hidden}'
      + '.tk-v3-row{display:flex;align-items:center;gap:8px;padding:9px 12px}'
      + '.tk-v3-row .badge{flex-shrink:0}'
      + '.tk-v3-sum{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-weight:600}'
      + '.tk-v3-chev{flex-shrink:0;width:30px;height:30px;border-radius:50%;border:1px solid var(--border);background:var(--surface-muted);color:var(--text);font-size:14px;line-height:1;cursor:pointer;transition:transform .2s var(--ease)}'
      + '.tk-v3-chev.open{transform:rotate(180deg)}'
      + '.tk-v3-links{display:flex;flex-wrap:wrap;gap:6px;padding:10px 12px 12px;border-top:1px solid var(--border)}'
      + '.tk-v3-links[hidden]{display:none}'
      + '.tk-v3-links a{display:inline-flex;padding:7px 12px;border-radius:999px;background:var(--surface-muted);border:1px solid var(--border);font-weight:700;font-size:13px;color:var(--text)}'
      + '.tk-v3-links a:hover{border-color:var(--accent);color:var(--accent-text)}'
      + '</style>';
    async function render() {
      view.innerHTML = '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p><p class="empty">…</p>';
      try { await loadAll(); await loadReview(); } catch (e) { view.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; return; }
      let html = TK_CSS + '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px">'
        + '<button class="btn btn-primary" id="tk-add">' + esc(lt('newTask')) + '</button>'
        + '<button class="btn btn-outline" id="tk-addlist">' + esc(lt('newList')) + '</button>'
        + '<button class="btn btn-outline" id="tk-addhabit">' + esc(lt('newHabit')) + '</button>'
        + '<select id="tk-filter-list"><option value="">' + esc(lt('all')) + ' — ' + esc(lt('lists')) + '</option>' + lists.map((l) => '<option value="' + l.id + '"' + (String(filterList) === String(l.id) ? ' selected' : '') + '>' + esc(l.name) + '</option>').join('') + '</select>'
        + '<select id="tk-filter-status"><option value="">' + esc(lt('all')) + '</option>' + Object.keys(L.stats).map((s) => '<option value="' + s + '"' + (filterStatus === s ? ' selected' : '') + '>' + esc(L.stats[s]) + '</option>').join('') + '</select></div>';
      /* Hero: completion ring from the REAL top-level task count
         (done/total) + stat cards from the real Day/Week review.
         No tasks at all -> friendly empty state, never a fake 0% ring. */
      const topTasks = tasks.filter((tk) => !tk.parent_id);
      const doneN = topTasks.filter((tk) => tk.status === 'done').length;
      const compPct = topTasks.length ? Math.round((doneN / topTasks.length) * 100) : 0;
      const heroRing = topTasks.length
        ? '<div class="ring-wrap" style="margin-top:12px">' + ringHtml(compPct, compPct + '%')
          + '<div><div style="font-weight:800;font-size:17px;font-variant-numeric:tabular-nums">' + esc(String(doneN)) + ' / ' + esc(String(topTasks.length)) + '</div>'
          + '<div class="ring-label">' + esc(lt('tasksDone')) + (reviewData && reviewData.tasks_overdue ? ' · ' + esc(lt('overdue')) + ': ' + reviewData.tasks_overdue : '') + '</div></div></div>'
        : '<div style="margin-top:12px">' + ckEmpty('checkCircle', lt('noTasksYet'), '<button type="button" class="btn btn-primary" id="hero-add-task">' + esc(lt('newTask')) + '</button>', 'green') + '</div>';
      const heroStat = (id, val, label) => '<div class="crd-stat"><b id="' + id + '">' + (val == null ? '—' : esc(String(val))) + '</b><span>' + esc(label) + '</span></div>';
      html += crdOpen('checkCircle', lt('review') + ' (' + lt(reviewPeriod) + ')', null, topTasks.length, 'green') + '<div class="seg" role="group" aria-label="' + esc(lt('review')) + '" style="margin-bottom:8px"><button type="button" class="seg-btn' + (reviewPeriod === 'daily' ? ' active' : '') + '" id="rv-daily">' + esc(lt('daily')) + '</button><button type="button" class="seg-btn' + (reviewPeriod === 'weekly' ? ' active' : '') + '" id="rv-weekly">' + esc(lt('weekly')) + '</button></div>'
        + heroRing
        + '<div class="crd-stats" style="margin-top:14px">'
        + heroStat('hero-done', reviewData ? reviewData.tasks_done : null, lt('tasksDone'))
        + heroStat('hero-open', reviewData ? reviewData.tasks_open : null, lt('tasksOpen'))
        + heroStat('hero-over', reviewData ? reviewData.tasks_overdue : null, lt('overdue'))
        + heroStat('hero-focus', reviewData ? reviewData.focus_minutes : null, lt('focusMin'))
        + '</div><div id="review-box">' + reviewHtml() + '</div>' + crdClose;
      html += crdOpen('clock', lt('pomo'), null, null, 'sky') + '<div id="pomo-mode">' + esc(pomoMode === 'focus' ? lt('focus') : lt('shortBreak')) + '</div>'
        + '<div id="pomo-clock" style="font-size:2.2rem;font-weight:800">' + pomoLabel() + '</div>'
        + '<div id="pomo-count">' + pomoDone + ' ' + esc(lt('sessions')) + '</div>'
        + '<div style="display:flex;gap:8px;margin-top:8px;flex-wrap:wrap"><button class="btn btn-primary" id="pomo-start">' + esc(pomoRunning ? lt('pause') : lt('start')) + '</button>'
        + '<button class="btn btn-sm btn-outline" id="pomo-reset">' + esc(lt('reset')) + '</button>'
        + '<button class="btn btn-sm btn-outline" id="pomo-focus25">' + esc(lt('focus')) + '</button>'
        + '<button class="btn btn-sm btn-outline" id="pomo-break5">' + esc(lt('shortBreak')) + '</button></div>' + crdClose;
      html += crdOpen('list', lt('lists'), null, lists.length, 'sky')
        + (lists.length ? lists.map((l) => ckRow('<div class="crd-row-t"><strong>' + esc(l.name) + '</strong></div><div class="crd-row-s">' + esc(L.kinds[l.kind] || l.kind) + ' · ' + l.done_tasks + '/' + l.total_tasks + '</div>', '<button class="btn btn-sm btn-danger" data-dellist="' + l.id + '">' + esc(lt('del')) + '</button>', 'list', 'sky')).join('') : ckEmpty('list', lt('noLists'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'tk-addlist\').click()">' + esc(lt('newList')) + '</button>', 'sky')) + crdClose;
      /* Day/Week/Overdue segmented filter — only shown when at least
         one task actually carries a due date; it filters the real
         due_date values, nothing is invented. */
      const todayStr = new Date().toISOString().slice(0, 10);
      const weekEndStr = new Date(Date.now() + 6 * 86400000).toISOString().slice(0, 10);
      const hasDue = tasks.some((tk) => tk.due_date);
      function dueOk(tk) {
        if (filterDue === 'all') return true;
        if (!tk.due_date) return false;
        if (filterDue === 'today') return tk.due_date === todayStr;
        if (filterDue === 'week') return tk.due_date >= todayStr && tk.due_date <= weekEndStr;
        if (filterDue === 'overdue') return tk.due_date < todayStr && tk.status !== 'done';
        return true;
      }
      const dueSeg = hasDue ? '<div class="seg tk-due-seg" role="group" aria-label="' + esc(lt('due')) + '" style="margin-bottom:10px">'
        + [['all', lt('all')], ['today', lt('today')], ['week', lt('thisWeek')], ['overdue', lt('overdue')]].map((p) =>
          '<button type="button" class="seg-btn' + (filterDue === p[0] ? ' active' : '') + '" data-due="' + p[0] + '">' + esc(p[1]) + '</button>').join('') + '</div>' : '';
      const shown = tasks.filter((tk) => !tk.parent_id && (!filterList || String(tk.list_id) === String(filterList)) && (!filterStatus || tk.status === filterStatus) && dueOk(tk));
      html += crdOpen('checkCircle', lt('tasks'), null, shown.length, 'green') + dueSeg + (shown.length ? shown.map(taskHtml).join('') : ckEmpty('checkCircle', tasks.length ? lt('noTasksFilter') : lt('noTasksYet'), tasks.length ? '' : '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'tk-add\').click()">' + esc(lt('newTask')) + '</button>', 'green')) + crdClose;
      html += crdOpen('flame', lt('habits'), null, habits.length, 'amber')
        + (habits.length ? habits.map((hb) => ckRow('<div class="crd-row-t"><strong>' + esc(hb.name) + '</strong></div><div class="crd-row-s">' + esc(L.tod[hb.time_of_day] || hb.time_of_day) + ' · ' + esc(lt('streak')) + ': ' + hb.streak + ' · ' + esc(lt('weekHits')) + ': ' + hb.week_hits + '/' + hb.target_per_week + ' · ' + hb.total_checkins + '</div>' + ckBar(hb.target_per_week ? Math.min(100, Math.round((hb.week_hits / hb.target_per_week) * 100)) : 0, hb.checked_today ? 'ok' : ''), (hb.checked_today ? ckChip(lt('checked'), 'ok') : '<button class="btn btn-sm btn-primary" data-checkin="' + hb.id + '">' + esc(lt('checkin')) + '</button>') + ' <button class="btn btn-sm btn-danger" data-delhabit="' + hb.id + '">' + esc(lt('del')) + '</button>', 'flame', 'amber')).join('') : ckEmpty('flame', lt('noHabits'), '<button type="button" class="btn btn-sm btn-outline" onclick="document.getElementById(\'tk-addhabit\').click()">' + esc(lt('newHabit')) + '</button>', 'amber')) + crdClose;
      view.innerHTML = html;
      document.querySelector('#tk-add').onclick = () => taskForm(null);
      const heroAdd = document.querySelector('#hero-add-task');
      if (heroAdd) heroAdd.onclick = () => taskForm(null);
      view.querySelectorAll('[data-due]').forEach((b) => { b.onclick = () => { filterDue = b.getAttribute('data-due'); render(); }; });
      document.querySelector('#tk-addlist').onclick = () => {
        openModal('<div style="padding:4px"><h3>' + esc(lt('newList')) + '</h3><form id="ls-form"><div class="field"><label>' + esc(lt('listName')) + '</label><input id="ls-name" required maxlength="100"></div><div class="field"><label>' + esc(lt('kind')) + '</label><select id="ls-kind">' + Object.keys(L.kinds).map((k) => '<option value="' + k + '">' + esc(L.kinds[k]) + '</option>').join('') + '</select></div><div style="display:flex;gap:8px"><button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button><button class="btn btn-outline" type="button" id="ls-cancel">' + esc(lt('cancel')) + '</button></div></form></div>');
        document.querySelector('#ls-cancel').onclick = closeModal;
        document.querySelector('#ls-form').onsubmit = async (e) => { e.preventDefault(); try { await api('/api/v2/tasks/lists', { method: 'POST', body: JSON.stringify({ name: document.querySelector('#ls-name').value, kind: document.querySelector('#ls-kind').value }) }); closeModal(); toast(lt('saved')); render(); } catch (err) { toast(err.message); } };
      };
      document.querySelector('#tk-addhabit').onclick = () => {
        openModal('<div style="padding:4px"><h3>' + esc(lt('newHabit')) + '</h3><form id="hb-form"><div class="field"><label>' + esc(lt('habitName')) + '</label><input id="hb-name" required maxlength="100"></div><div class="field-row"><div class="field"><label>' + esc(lt('timeOfDay')) + '</label><select id="hb-tod">' + Object.keys(L.tod).map((k) => '<option value="' + k + '">' + esc(L.tod[k]) + '</option>').join('') + '</select></div><div class="field"><label>' + esc(lt('target')) + '</label><input id="hb-target" type="number" min="1" max="7" value="5"></div></div><div style="display:flex;gap:8px"><button class="btn btn-primary" type="submit">' + esc(lt('save')) + '</button><button class="btn btn-outline" type="button" id="hb-cancel">' + esc(lt('cancel')) + '</button></div></form></div>');
        document.querySelector('#hb-cancel').onclick = closeModal;
        document.querySelector('#hb-form').onsubmit = async (e) => { e.preventDefault(); try { await api('/api/v2/tasks/habits', { method: 'POST', body: JSON.stringify({ name: document.querySelector('#hb-name').value, time_of_day: document.querySelector('#hb-tod').value, target_per_week: parseInt(document.querySelector('#hb-target').value || '5', 10) }) }); closeModal(); toast(lt('saved')); render(); } catch (err) { toast(err.message); } };
      };
      document.querySelector('#tk-filter-list').onchange = (e) => { filterList = e.target.value; render(); };
      document.querySelector('#tk-filter-status').onchange = (e) => { filterStatus = e.target.value; render(); };
      document.querySelector('#rv-daily').onclick = (e) => { reviewPeriod = 'daily'; document.querySelector('#rv-daily').classList.add('active'); document.querySelector('#rv-weekly').classList.remove('active'); loadReview(); };
      document.querySelector('#rv-weekly').onclick = (e) => { reviewPeriod = 'weekly'; document.querySelector('#rv-weekly').classList.add('active'); document.querySelector('#rv-daily').classList.remove('active'); loadReview(); };
      document.querySelector('#pomo-start').onclick = (e) => {
        if (pomoRunning) { clearInterval(pomoTimer); pomoTimer = null; pomoRunning = false; e.target.textContent = lt('start'); }
        else { pomoRunning = true; e.target.textContent = lt('pause'); pomoTimer = setInterval(pomoTick, 1000); }
      };
      document.querySelector('#pomo-reset').onclick = () => { clearInterval(pomoTimer); pomoTimer = null; pomoRunning = false; pomoLeft = pomoMode === 'focus' ? 25 * 60 : 5 * 60; const c = document.querySelector('#pomo-clock'); if (c) c.textContent = pomoLabel(); const b = document.querySelector('#pomo-start'); if (b) b.textContent = lt('start'); };
      document.querySelector('#pomo-focus25').onclick = () => { clearInterval(pomoTimer); pomoTimer = null; pomoRunning = false; pomoMode = 'focus'; pomoLeft = 25 * 60; const c = document.querySelector('#pomo-clock'); if (c) c.textContent = pomoLabel(); const m = document.querySelector('#pomo-mode'); if (m) m.textContent = lt('focus'); };
      document.querySelector('#pomo-break5').onclick = () => { clearInterval(pomoTimer); pomoTimer = null; pomoRunning = false; pomoMode = 'break'; pomoLeft = 5 * 60; const c = document.querySelector('#pomo-clock'); if (c) c.textContent = pomoLabel(); const m = document.querySelector('#pomo-mode'); if (m) m.textContent = lt('shortBreak'); };
      view.querySelectorAll('[data-toggle]').forEach((cb) => { cb.onchange = async () => { const id = cb.getAttribute('data-toggle'); try { await api('/api/v2/tasks/' + id + (cb.checked ? '/done' : '/undone'), { method: 'POST', body: '{}' }); render(); } catch (e) { toast(e.message); } }; });
      view.querySelectorAll('[data-subtoggle]').forEach((b) => { b.onclick = async () => { const id = b.getAttribute('data-subtoggle'); try { const cur = await api('/api/v2/tasks/' + id); await api('/api/v2/tasks/' + id + (cur.task.status === 'done' ? '/undone' : '/done'), { method: 'POST', body: '{}' }); render(); } catch (e) { toast(e.message); } }; });
      view.querySelectorAll('[data-addsub]').forEach((b) => { b.onclick = () => taskForm(parseInt(b.getAttribute('data-addsub'), 10)); });
      view.querySelectorAll('[data-deltask]').forEach((b) => { b.onclick = async () => { if (!confirm(lt('confirmDel'))) return; try { await api('/api/v2/tasks/' + b.getAttribute('data-deltask'), { method: 'DELETE' }); toast(lt('deleted')); render(); } catch (e) { toast(e.message); } }; });
      view.querySelectorAll('[data-dellist]').forEach((b) => { b.onclick = async () => { if (!confirm(lt('confirmDel'))) return; try { await api('/api/v2/tasks/lists/' + b.getAttribute('data-dellist'), { method: 'DELETE' }); toast(lt('deleted')); render(); } catch (e) { toast(e.message); } }; });
      view.querySelectorAll('[data-delhabit]').forEach((b) => { b.onclick = async () => { if (!confirm(lt('confirmDel'))) return; try { await api('/api/v2/tasks/habits/' + b.getAttribute('data-delhabit'), { method: 'DELETE' }); toast(lt('deleted')); render(); } catch (e) { toast(e.message); } }; });
      view.querySelectorAll('[data-checkin]').forEach((b) => { b.onclick = async () => { try { await api('/api/v2/tasks/habits/' + b.getAttribute('data-checkin') + '/checkin', { method: 'POST', body: '{}' }); toast(lt('saved')); render(); } catch (e) { toast(e.message); } }; });
      /* The v3 strip lives above this view and is wiped by every
         inner re-render (toggle/filter/delete) — re-add it here so it
         survives in-page actions. It starts closed after a re-render. */
      if (window.__ensureTasksV3Strip) window.__ensureTasksV3Strip();
    }
    await render();
  }
};

/* ---- v3 additions (features 58, 65, 66, 68, 69, 73) ----
   Reached at #/v2/tasks/v3. Delegation never messages anyone;
   voice notes have no speech-to-text (paste the transcript);
   replans are capped at 2/day and apply only after approval. */
(function () {
  const _orig = window.V2PAGES["tasks"].render;
  const SECTIONS = [
    ["delegate", "দায়িত্ব ভাগ", "Delegation"],
    ["guides", "ধাপে ধাপে গাইড", "Step guides"],
    ["goals", "লক্ষ্য", "Goals"],
    ["voice", "ভয়েস নোট", "Voice notes"],
    ["notes", "নোট থেকে কাজ", "Notes to tasks"],
    ["replan", "দিন নতুন করে সাজান", "Replan day"],
  ];
  let sec = "delegate";
  /* The inner render() re-renders #view on every toggle/filter/delete,
     which wipes the strip; this helper re-adds it, and the inner
     render() calls it at its end. Starts closed after a re-render. */
  window.__ensureTasksV3Strip = function () {
    const view = document.querySelector("#view");
    if (!view || view.querySelector("#v3-nav")) return;
    const lang = (typeof LANG !== "undefined" ? LANG : "en");
    const div = document.createElement("div");
    div.id = "v3-nav"; div.className = "crd tk-v3strip";
    const sumTxt = lang === "bn" ? "দায়িত্ব ভাগ, গাইড, লক্ষ্য, ভয়েস নোট, দিন সাজানো…" : "Delegation, guides, goals, voice notes, replan…";
    div.innerHTML = "<div class=\"tk-v3-row\"><span class=\"badge badge-accent\">" + (lang === "bn" ? "নতুন (v3)" : "New in v3") + "</span>"
      + "<a class=\"tk-v3-sum\" href=\"#/v2/tasks/v3\">" + esc(sumTxt) + "</a>"
      + "<button type=\"button\" class=\"tk-v3-chev\" id=\"v3-toggle\" aria-expanded=\"false\" aria-controls=\"v3-links\">▾</button></div>"
      + "<div class=\"tk-v3-links\" id=\"v3-links\" hidden>"
      + SECTIONS.map((x) => "<a href=\"#/v2/tasks/v3/" + x[0] + "\">" + esc(lang === "bn" ? x[1] : x[2]) + "</a>").join("") + "</div>";
    view.prepend(div);
    const tog = div.querySelector("#v3-toggle");
    tog.onclick = () => {
      const links = div.querySelector("#v3-links");
      const open = links.hidden;
      links.hidden = !open;
      tog.classList.toggle("open", open);
      tog.setAttribute("aria-expanded", String(open));
    };
  };
  window.V2PAGES["tasks"].render = async function (parts) {
    if (parts && parts[0] === "v3") { await renderV3(parts[1] || "delegate"); return; }
    await _orig(parts);
    window.__ensureTasksV3Strip();
  };
  async function renderV3(s) {
    sec = SECTIONS.some((x) => x[0] === s) ? s : "delegate";
    const lang = (typeof LANG !== "undefined" ? LANG : "en");
    const view = document.querySelector("#view");
    let html = "<h1>" + esc(lang === "bn" ? "কাজ ও অভ্যাস — নতুন ফিচার (v3)" : "Tasks & Habits — new features (v3)") + "</h1>"
      + "<p class=\"muted\">" + esc(lang === "bn" ? "দায়িত্ব ভাগ করলে কাউকে মেসেজ যায় না। ভয়েস নোটে কথা শোনা যায় না — ট্রান্সক্রিপ্ট পেস্ট করুন।" : "Delegating never messages anyone. Voice notes are not transcribed by the app — paste the transcript.") + "</p>"
      + "<p><a href=\"#/v2/tasks\">" + esc(lang === "bn" ? "← কাজে ফিরুন" : "← Back to Tasks") + "</a></p><div style=\"display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px\">"
      + SECTIONS.map((x) => "<button class=\"btn btn-sm" + (x[0] === sec ? " btn-primary" : "") + "\" data-sec=\"" + x[0] + "\">" + esc(lang === "bn" ? x[1] : x[2]) + "</button>").join("") + "</div><div id=\"v3-body\"><p class=\"empty\">…</p></div>";
    view.innerHTML = html;
    view.querySelectorAll("[data-sec]").forEach((b) => { b.onclick = () => renderV3(b.getAttribute("data-sec")); });
    const body = view.querySelector("#v3-body");
    try { body.innerHTML = await SECTION_HTML[sec](lang); } catch (e) { body.innerHTML = "<div class=\"error-box\">" + esc(e.message) + "</div>"; }
    bindSection(body);
  }
  function field(label, inner) { return "<div class=\"field\"><label>" + esc(label) + "</label>" + inner + "</div>"; }
  function btn(id, label, cls) { return "<button class=\"btn " + (cls || "") + "\" id=\"" + id + "\">" + esc(label) + "</button>"; }
  const SECTION_HTML = {
    delegate: async () => {
      const [dels, tasks] = await Promise.all([api("/api/v2/tasks/delegations"), api("/api/v2/tasks?limit=100")]);
      const open = (tasks.items || []).filter((t) => t.status !== "done");
      return "<div class=\"card\"><h3>Shared task delegation</h3><p class=\"muted\">Draft only — nobody is messaged. A pending delegation waits until the assignee accepts or declines it here, in the app. Only the assignee can accept/decline — if that is not you, the server will refuse.</p>"
        + (dels.items || []).map((d) => "<div>• <b>" + esc(d.task_title || ("task #" + d.task_id)) + "</b> → " + esc(d.assignee_name) + " · " + esc(d.status)
          + (d.status === "pending" ? " <button class=\"btn btn-sm btn-primary\" data-del-accept=\"" + d.id + "\">Accept</button> <button class=\"btn btn-sm\" data-del-decline=\"" + d.id + "\">Decline</button>" : "")
          + " <select data-del-st=\"" + d.id + "\">" + ["pending", "accepted", "done", "declined"].map((s) => "<option" + (d.status === s ? " selected" : "") + ">" + s + "</option>").join("") + "</select>"
          + " <button class=\"btn btn-sm btn-danger\" data-del-del=\"" + d.id + "\">Delete</button></div>").join("") + "</div>"
        + "<div class=\"card\">" + field("Task", "<select id=\"dg-task\">" + open.map((t) => "<option value=\"" + t.id + "\">" + esc(t.title) + "</option>").join("") + "</select>")
        + field("Assignee name", "<input id=\"dg-name\">") + field("Assignee app user id (optional)", "<input id=\"dg-uid\" type=\"number\">")
        + btn("dg-add", "Delegate (draft)", "btn-primary") + "</div>";
    },
    guides: async () => {
      const gs = await api("/api/v2/tasks/guides");
      return "<div class=\"card\"><h3>Step-by-step guides</h3>"
        + (gs.items || []).map((g) => "<div><b>" + esc(g.title) + "</b> (" + esc(g.kind) + ") — " + g.total_minutes + " min total"
          + "<ol>" + g.steps.map((s) => "<li>" + esc(s.text) + (s.minutes ? " (" + s.minutes + " min)" : "") + (s.materials ? " · " + esc(s.materials) : "") + "</li>").join("") + "</ol>"
          + "<button class=\"btn btn-sm\" data-guide-rem=\"" + g.id + "\" data-step=\"1\">Remind me of step 1 in 10 min</button> <button class=\"btn btn-sm btn-danger\" data-guide-del=\"" + g.id + "\">Delete</button></div>").join("") + "</div>"
        + "<div class=\"card\">" + field("Title (e.g. Chicken curry)", "<input id=\"gd-title\">")
        + field("Kind", "<select id=\"gd-kind\"><option>cooking</option><option>sewing</option><option>repair</option><option>other</option></select>")
        + field("Steps (one per line: text | minutes | materials)", "<textarea id=\"gd-steps\" rows=\"5\" placeholder=\"Heat oil | 5 | oil, pan&#10;Add onions | 10 | onions\"></textarea>")
        + btn("gd-add", "Create guide", "btn-primary") + "</div>";
    },
    goals: async () => {
      const gs = await api("/api/v2/tasks/goals");
      return "<div class=\"card\"><h3>Goals & milestones</h3>"
        + (gs.items || []).map((g) => "<div><b>" + esc(g.title) + "</b> — " + g.current_value + "/" + g.target_value + " " + esc(g.unit) + " (" + g.progress_pct + "%)"
          + "<ul>" + g.milestones.map((m) => "<li>" + esc(m.title) + " — " + m.target_value + " by " + esc(m.due_date || "—") + (m.done ? " ✓" : "") + "</li>").join("") + "</ul>"
          + field("Update progress", "<input id=\"goal-val-" + g.id + "\" type=\"number\" step=\"any\" value=\"" + g.current_value + "\"> <button class=\"btn btn-sm\" data-goal-prog=\"" + g.id + "\">Update</button>")
          + " <button class=\"btn btn-sm btn-danger\" data-goal-del=\"" + g.id + "\">Delete</button></div>").join("") + " <div id=\"goal-out\"></div></div>"
        + "<div class=\"card\">" + field("Goal title", "<input id=\"gl-title\">") + field("Target value", "<input id=\"gl-target\" type=\"number\" step=\"any\">")
        + field("Unit (e.g. books, kg, ৳)", "<input id=\"gl-unit\">") + field("Target date", "<input id=\"gl-date\" type=\"date\">")
        + btn("gl-add", "Create goal", "btn-primary") + "</div>";
    },
    voice: async () => "<div class=\"card\"><h3>Voice notes → tasks</h3><p class=\"muted\">No speech-to-text locally: paste the transcript of your voice note. Draft tasks only — none added without approval.</p>"
      + field("Transcript (paste)", "<textarea id=\"vn-text\" rows=\"5\" placeholder=\"- Buy milk 2026-12-05&#10;- Call Rahim\"></textarea>")
      + btn("vn-parse", "Parse into task drafts", "btn-primary") + " <div id=\"vn-out\"></div></div>",
    notes: async () => {
      const ns = await api("/api/v2/tasks/notes");
      return "<div class=\"card\"><h3>Notes → tasks</h3><p class=\"muted\">Your note is never changed — task drafts only.</p>"
        + (ns.items || []).map((n) => "<div><b>" + esc(n.title || "(no title)") + "</b><pre>" + esc(n.body) + "</pre> <button class=\"btn btn-sm\" data-note-tasks=\"" + n.id + "\">Create tasks from this note</button> <button class=\"btn btn-sm btn-danger\" data-note-del=\"" + n.id + "\">Delete</button></div>").join("") + " <div id=\"note-out\"></div></div>"
        + "<div class=\"card\">" + field("Title", "<input id=\"nt-title\">") + field("Note body (use - lines for tasks)", "<textarea id=\"nt-body\" rows=\"5\"></textarea>")
        + btn("nt-add", "Save note + parse drafts", "btn-primary") + " <div id=\"nt-out\"></div></div>";
    },
    replan: async () => {
      const rp = await api("/api/v2/tasks/replans");
      return "<div class=\"card\"><h3>Replan day on urgent task</h3><p class=\"muted\">Max 2 replans per day. Nothing moves until you approve the preview. Today: " + rp.replans_today + "/2 used.</p>"
        + (rp.items || []).map((r) => "<div>• " + esc(r.replan_date) + " — urgent “" + esc(r.urgent_title) + "”, moved " + r.moved_count + "</div>").join("") + "</div>"
        + "<div class=\"card\">" + field("Urgent task", "<input id=\"rp-title\">") + field("Due date", "<input id=\"rp-date\" type=\"date\">")
        + btn("rp-make", "Make replan draft", "btn-primary") + " <div id=\"rp-out\"></div></div>";
    },
  };
  function bindSection(body) {
    const q = (id) => body.querySelector("#" + id);
    const on = (id, fn) => { const el = q(id); if (el) el.onclick = fn; };
    const reload = () => renderV3(sec);
    on("dg-add", async () => { try { await api("/api/v2/tasks/" + q("dg-task").value + "/delegate", { method: "POST", body: JSON.stringify({ assignee_name: q("dg-name").value, assignee_user_id: q("dg-uid").value ? Number(q("dg-uid").value) : undefined }) }); reload(); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-del-st]").forEach((s) => { s.onchange = async () => { try { await api("/api/v2/tasks/delegations/" + s.getAttribute("data-del-st"), { method: "PUT", body: JSON.stringify({ status: s.value }) }); toast("Updated."); } catch (e) { toast(e.message); reload(); } }; });
    body.querySelectorAll("[data-del-accept]").forEach((b) => { b.onclick = async () => { try { await api("/api/v2/tasks/delegations/" + b.getAttribute("data-del-accept") + "/accept", { method: "POST", body: "{}" }); toast("Accepted."); reload(); } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-del-decline]").forEach((b) => { b.onclick = async () => { try { await api("/api/v2/tasks/delegations/" + b.getAttribute("data-del-decline") + "/decline", { method: "POST", body: "{}" }); toast("Declined."); reload(); } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-del-del]").forEach((b) => { b.onclick = async () => { if (!confirm("Delete?")) return; try { await api("/api/v2/tasks/delegations/" + b.getAttribute("data-del-del"), { method: "DELETE" }); reload(); } catch (e) { toast(e.message); } }; });
    on("gd-add", async () => { const steps = q("gd-steps").value.split("\n").filter((l) => l.trim()).map((l) => { const p = l.split("|").map((x) => x.trim()); return { text: p[0], minutes: Number(p[1]) || 0, materials: p[2] || "" }; }); try { await api("/api/v2/tasks/guides", { method: "POST", body: JSON.stringify({ title: q("gd-title").value, kind: q("gd-kind").value, steps }) }); reload(); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-guide-del]").forEach((b) => { b.onclick = async () => { if (!confirm("Delete?")) return; try { await api("/api/v2/tasks/guides/" + b.getAttribute("data-guide-del"), { method: "DELETE" }); reload(); } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-guide-rem]").forEach((b) => { b.onclick = async () => { const run = new Date(Date.now() + 10 * 60 * 1000); const runAt = run.toISOString().slice(0, 19).replace("T", " "); try { await api("/api/v2/tasks/guides/" + b.getAttribute("data-guide-rem") + "/step-reminder", { method: "POST", body: JSON.stringify({ step_no: Number(b.getAttribute("data-step")), run_at: runAt }) }); toast("Step reminder scheduled."); } catch (e) { toast(e.message); } }; });
    on("gl-add", async () => { try { await api("/api/v2/tasks/goals", { method: "POST", body: JSON.stringify({ title: q("gl-title").value, target_value: Number(q("gl-target").value), unit: q("gl-unit").value, target_date: q("gl-date").value || null }) }); reload(); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-goal-prog]").forEach((b) => { b.onclick = async () => { const gid = b.getAttribute("data-goal-prog"); try { const r = await api("/api/v2/tasks/goals/" + gid + "/progress", { method: "POST", body: JSON.stringify({ current_value: Number(q("goal-val-" + gid).value) }) }); q("goal-out").innerHTML = r.goal.congratulations ? "<p><b>" + esc(r.goal.congratulations) + "</b></p>" : "<p>Progress updated: " + r.goal.progress_pct + "%</p>"; reload(); } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-goal-del]").forEach((b) => { b.onclick = async () => { if (!confirm("Delete?")) return; try { await api("/api/v2/tasks/goals/" + b.getAttribute("data-goal-del"), { method: "DELETE" }); reload(); } catch (e) { toast(e.message); } }; });
    on("vn-parse", async () => { try { const r = await api("/api/v2/tasks/voice-notes", { method: "POST", body: JSON.stringify({ transcript: q("vn-text").value }) }); q("vn-out").innerHTML = "<div class=\"card\"><p>Draft tasks:</p><ul>" + r.draft_tasks.map((t) => "<li>" + esc(t) + "</li>").join("") + "</ul><button class=\"btn btn-primary\" id=\"vn-add\">Add these tasks</button></div>"; body.querySelector("#vn-add").onclick = async () => { try { const r2 = await api("/api/v2/tasks/voice-notes/" + r.voice_note_id + "/to-tasks", { method: "POST", body: "{}" }); toast("Created " + r2.count + " task(s)."); } catch (e) { toast(e.message); } }; } catch (e) { toast(e.message); } });
    on("nt-add", async () => { try { const r = await api("/api/v2/tasks/notes", { method: "POST", body: JSON.stringify({ title: q("nt-title").value, body: q("nt-body").value }) }); q("nt-out").innerHTML = "<p>Draft tasks: " + r.draft_tasks.map(esc).join("; ") + "</p><p>Dates found: " + (r.dates_found || []).join(", ") + "</p>"; reload(); } catch (e) { toast(e.message); } });
    body.querySelectorAll("[data-note-tasks]").forEach((b) => { b.onclick = async () => { try { const r = await api("/api/v2/tasks/notes/" + b.getAttribute("data-note-tasks") + "/to-tasks", { method: "POST", body: "{}" }); q("note-out").textContent = "Created " + r.count + " task(s)."; } catch (e) { toast(e.message); } }; });
    body.querySelectorAll("[data-note-del]").forEach((b) => { b.onclick = async () => { if (!confirm("Delete?")) return; try { await api("/api/v2/tasks/notes/" + b.getAttribute("data-note-del"), { method: "DELETE" }); reload(); } catch (e) { toast(e.message); } }; });
    on("rp-make", async () => { try { const r = await api("/api/v2/tasks/replan", { method: "POST", body: JSON.stringify({ urgent_title: q("rp-title").value, urgent_due_date: q("rp-date").value || undefined }) }); q("rp-out").innerHTML = "<div class=\"card\"><pre>" + esc(JSON.stringify(r.plan, null, 2)) + "</pre><p class=\"muted\">Draft only — approve via AI chat (ask: 'replan today urgent: " + esc(q("rp-title").value) + "') to apply.</p></div>"; } catch (e) { toast(e.message); } });
  }
})();
