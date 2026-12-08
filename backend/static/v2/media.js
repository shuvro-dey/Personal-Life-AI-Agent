'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["media"] = {
  group_bn: "বিনোদন", group_en: "Entertainment",
  title_bn: "বিনোদন ও শখ", title_en: "Entertainment & Hobbies", icon: "🎬",
  render: async function () {
    const L = {
      bn: {
        title: "বিনোদন ও শখ", sub: "নিজের ছবি ও ভিডিও, পড়ার তালিকা, দেখার তালিকা, শখের লগ ও উক্তি।",
        library: "আমার মিডিয়া লাইব্রেরি", upload: "আপলোড করুন", uploadTitle: "শিরোনাম",
        uploadNote: "ছবি ≤ ৫ MB (PNG/JPG/GIF/WebP), ভিডিও ≤ ১০০ MB (MP4/WebM/MOV)। শুধু আপনার নিজের ছবি/ভিডিও।",
        dropMedia: "ছবি বা ভিডিও এখানে ছাড়ুন", dropBrowse: "অথবা ক্লিক করে ফাইল বেছে নিন", removeFile: "সরান", uploading: "আপলোড হচ্ছে…",
        photo: "ছবি", video: "ভিডিও", all: "সব", none: "এখনো কিছু নেই।",
        books: "পড়ার তালিকা", bookTitle: "বইয়ের নাম", author: "লেখক", progress: "অগ্রগতি %",
        reading: "পড়ছি", finished: "পড়া শেষ", want: "পড়তে চাই",
        watch: "দেখার তালিকা", film: "সিনেমা", series: "সিরিজ", watching: "দেখছি", watched: "দেখা শেষ",
        rating: "রেটিং (১–৫)", add: "যোগ করুন", del: "মুছুন", save: "সংরক্ষণ করুন",
        hobbies: "শখ ও লগ", hobbyName: "শখের নাম (যেমন: বাগান, ছবি আঁকা)", logDate: "তারিখ",
        logNotes: "আজ কী করলেন", addLog: "লগ যোগ করুন", logs: "লগ", entries: "টি লগ",
        quotes: "উক্তি ও কৌতুক", builtIn: "অন্তর্নির্মিত তালিকা — ইন্টারনেট থেকে নেওয়া নয়।",
        newQuote: "নতুন উক্তি", newJoke: "নতুন কৌতুক",
        summary: "মাসের সারাংশ", booksDone: "বই শেষ", booksReading: "পড়ছি", watchedM: "দেখা হয়েছে",
        wantM: "দেখতে চাই", hobbyLogs: "শখের লগ", uploaded: "মিডিয়া আপলোড",
        saved: "সংরক্ষণ হয়েছে", deleted: "মুছে ফেলা হয়েছে", confirmDel: "মুছে ফেলবেন?",
        viewLogs: "লগ দেখুন", cancel: "বাতিল", loading: "লোড হচ্ছে…"
      },
      en: {
        title: "Entertainment & Hobbies", sub: "Your photos and videos, reading list, watchlist, hobby logs and quotes.",
        library: "My media library", upload: "Upload", uploadTitle: "Title",
        uploadNote: "Photos ≤ 5 MB (PNG/JPG/GIF/WebP), videos ≤ 100 MB (MP4/WebM/MOV). Only your own photos/videos.",
        dropMedia: "Drop a photo or video here", dropBrowse: "or click to browse files", removeFile: "Remove", uploading: "Uploading…",
        photo: "Photo", video: "Video", all: "All", none: "Nothing here yet.",
        books: "Reading list", bookTitle: "Book title", author: "Author", progress: "Progress %",
        reading: "Reading", finished: "Finished", want: "Want to read",
        watch: "Watchlist", film: "Film", series: "Series", watching: "Watching", watched: "Watched",
        rating: "Rating (1–5)", add: "Add", del: "Delete", save: "Save",
        hobbies: "Hobbies & logs", hobbyName: "Hobby name (e.g. gardening, drawing)", logDate: "Date",
        logNotes: "What did you do today", addLog: "Add log", logs: "Logs", entries: "logs",
        quotes: "Quotes & jokes", builtIn: "Built-in list — not fetched from the internet.",
        newQuote: "New quote", newJoke: "New joke",
        summary: "Monthly summary", booksDone: "Books finished", booksReading: "Reading", watchedM: "Watched",
        wantM: "Want to watch", hobbyLogs: "Hobby logs", uploaded: "Media uploaded",
        saved: "Saved", deleted: "Deleted", confirmDel: "Delete this?",
        viewLogs: "View logs", cancel: "Cancel", loading: "Loading…"
      }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    const K = window.__CARDKIT__ || null;
    const head = (icon, title, sub, count, tint) => K ? K.cardHead(icon, title, sub, count, tint) : '<h2>' + esc(title) + '</h2>';
    const setCount = (listSel, n) => { const el = document.querySelector(listSel); const c = el && el.closest('.crd'); if (!c) return; const b = c.querySelector('.crd-head-side .badge'); if (b) b.textContent = String(n); };
    const EMOJI_ICON = { '🖼️': ['camera', 'teal'], '📚': ['book', 'amber'], '🎬': ['video', 'rose'], '🎨': ['spark', 'green'], '📓': ['book', 'amber'] };
    const stLabel = (s) => lt(s === 'want' ? 'want' : s);
    const view = document.querySelector('#view');
    view.innerHTML = '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p><p class="empty">' + esc(lt('loading')) + '</p>';
    try {
      const [lib, books, watch, hobbies, summary] = await Promise.all([
        api('/api/v2/media/library'),
        api('/api/v2/media/books'),
        api('/api/v2/media/watchlist'),
        api('/api/v2/media/hobbies'),
        api('/api/v2/media/summary')
      ]);
      let html = '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>';

      html += '<div class="crd">' + head('chart', lt('summary') + ' — ' + summary.month, summary.note_en, null, 'sky') + '<div class="crd-body"><div class="crd-stats">'
        + K.stat(summary.books_finished_this_month, lt('booksDone'))
        + K.stat(summary.books_reading, lt('booksReading'))
        + K.stat(summary.watched_this_month, lt('watchedM'))
        + K.stat(summary.watchlist_want, lt('wantM'))
        + K.stat(summary.hobby_entries_this_month, lt('hobbyLogs'))
        + K.stat(summary.media_uploaded_this_month, lt('uploaded'))
        + '</div></div></div>';

      html += '<div class="crd">' + head('star', lt('quotes'), lt('builtIn'), null, 'gold') + '<div class="crd-body">'
        + '<div id="m-quote" class="crd" style="border-left:4px solid var(--accent);margin-bottom:12px"><div class="crd-body"><p class="muted">' + esc(lt('loading')) + '</p></div></div>'
        + '<div class="row-actions"><button class="btn btn-sm btn-outline" id="m-new-quote">' + esc(lt('newQuote')) + '</button>'
        + '<button class="btn btn-sm btn-outline" id="m-new-joke">' + esc(lt('newJoke')) + '</button></div></div></div>';

      html += '<div class="crd vid-hero">' + head('camera', lt('library'), lt('uploadNote'), 0, 'teal') + '<div class="crd-body">'
        + '<div class="vid-drop" id="m-drop" tabindex="0" role="button" aria-label="' + esc(lt('uploadNote')) + '">'
        + '<input id="m-up-file" type="file" accept="image/*,video/*" aria-hidden="true" tabindex="-1">'
        + '<span class="vid-drop-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V5m0 0-4.5 4.5M12 5l4.5 4.5"/><path d="M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/></svg></span>'
        + '<span class="vid-drop-title">' + esc(lt('dropMedia')) + '</span>'
        + '<span class="vid-drop-sub">' + esc(lt('dropBrowse')) + '</span>'
        + '<span class="vid-chips" aria-hidden="true"><span class="vid-chip">PNG · JPG</span><span class="vid-chip">MP4 · WebM</span><span class="vid-chip">5 / 100 MB</span></span>'
        + '</div>'
        + '<div class="vid-preview" id="m-preview" hidden>'
        + '<img id="m-preview-img" alt="" hidden><video id="m-preview-vid" muted playsinline preload="metadata" hidden></video>'
        + '<div class="vid-preview-meta"><strong id="m-up-file-name"></strong><small id="m-preview-info"></small></div>'
        + '<button type="button" class="vid-preview-x" id="m-file-remove" aria-label="' + esc(lt('removeFile')) + '">✕</button>'
        + '</div>'
        + '<div class="vid-float"><input id="m-up-title" placeholder=" " autocomplete="off"><label for="m-up-title">' + esc(lt('uploadTitle')) + '</label></div>'
        + '<div class="vid-progress indet" id="m-progress" hidden><i></i><span>' + esc(lt('uploading')) + '</span></div>'
        + '<button class="btn btn-primary vid-upload-btn" id="m-upload-btn">' + esc(lt('upload')) + '</button>'
        + '<div class="tabs vid-tabs" style="margin-top:16px"><button class="tab active" data-kind="">' + esc(lt('all')) + '</button>'
        + '<button class="tab" data-kind="photo">' + esc(lt('photo')) + '</button>'
        + '<button class="tab" data-kind="video">' + esc(lt('video')) + '</button></div>'
        + '<div id="m-lib" class="video-grid"></div></div></div>';

      html += '<div class="crd">' + head('book', lt('books'), null, 0, 'amber') + '<div class="crd-body">'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('bookTitle')) + '</label><input id="m-b-title"></div>'
        + '<div class="field"><label>' + esc(lt('author')) + '</label><input id="m-b-author"></div></div>'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('save')) + '</label><select id="m-b-status">'
        + '<option value="reading">' + esc(lt('reading')) + '</option><option value="finished">' + esc(lt('finished')) + '</option>'
        + '<option value="want">' + esc(lt('want')) + '</option></select></div>'
        + '<div class="field"><label>' + esc(lt('progress')) + '</label><input id="m-b-prog" type="number" min="0" max="100" value="0"></div></div>'
        + '<button class="btn btn-primary" id="m-add-book">' + esc(lt('add')) + '</button>'
        + '<div id="m-book-list" style="margin-top:16px"></div></div></div>';

      html += '<div class="crd">' + head('video', lt('watch'), watch.note_en || null, 0, 'rose') + '<div class="crd-body">'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('bookTitle')) + '</label><input id="m-w-title"></div>'
        + '<div class="field"><label>' + esc(lt('film')) + ' / ' + esc(lt('series')) + '</label><select id="m-w-kind">'
        + '<option value="film">' + esc(lt('film')) + '</option><option value="series">' + esc(lt('series')) + '</option></select></div></div>'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('save')) + '</label><select id="m-w-status">'
        + '<option value="want">' + esc(lt('want')) + '</option><option value="watching">' + esc(lt('watching')) + '</option>'
        + '<option value="watched">' + esc(lt('watched')) + '</option></select></div>'
        + '<div class="field"><label>' + esc(lt('rating')) + '</label><input id="m-w-rating" type="number" min="1" max="5"></div></div>'
        + '<button class="btn btn-primary" id="m-add-watch">' + esc(lt('add')) + '</button>'
        + '<div id="m-watch-list" style="margin-top:16px"></div></div></div>';

      html += '<div class="crd">' + head('spark', lt('hobbies'), null, 0, 'green') + '<div class="crd-body">'
        + '<div class="field-row"><div class="field"><input id="m-h-name" placeholder="' + esc(lt('hobbyName')) + '"></div>'
        + '<button class="btn btn-primary" id="m-add-hobby">' + esc(lt('add')) + '</button></div>'
        + '<div id="m-hobby-list" style="margin-top:16px"></div></div></div>';

      view.innerHTML = html;

      const showQuote = async (type) => {
        try {
          const d = await api('/api/v2/media/quotes/random?type=' + type);
          document.querySelector('#m-quote').innerHTML = '<div class="crd-body"><div style="font-size:36px;line-height:1;color:var(--accent);font-weight:800" aria-hidden="true">\u201c</div><p style="font-size:18px;line-height:1.6;margin-top:10px">\u201c' + esc(d.text) + '\u201d</p>'
            + '<small class="muted">' + esc(d.label_en) + '</small></div>';
        } catch (e) { toast(e.message); }
      };
      await showQuote('quote');
      document.querySelector('#m-new-quote').onclick = () => showQuote('quote');
      document.querySelector('#m-new-joke').onclick = () => showQuote('joke');

      let libItems = lib.items || [], bookItems = books.items || [], watchItems = watch.items || [], hobbyItems = hobbies.items || [];
      const emptyBox = (ico, focusSel, attrs) => {
        const ic = EMOJI_ICON[ico] || ['info', 'slate'];
        return K ? K.empty(ic[0], lt('none'), focusSel ? '<button type="button" class="btn btn-sm btn-outline" data-focus="' + focusSel + '">' + esc(lt('add')) + '</button>' : '', ic[1])
          : '<div class="empty has-ico"' + (attrs || '') + '><span class="empty-ico">' + ico + '</span><p>' + esc(lt('none')) + '</p>'
          + (focusSel ? '<button type="button" class="btn btn-sm btn-outline" data-focus="' + focusSel + '">' + esc(lt('add')) + '</button>' : '') + '</div>';
      };
      const renderLib = () => {
        const el = document.querySelector('#m-lib');
        setCount('#m-lib', libItems.length);
        el.innerHTML = libItems.length ? libItems.map((m) => '<div class="video-card"><div class="video-media">'
          + (m.kind === 'video'
            ? '<video src="' + esc(m.url) + '" controls preload="metadata"></video><span class="video-dur" hidden></span><button type="button" class="video-play" aria-label="' + esc(lt('watch')) + '"><svg class="ic-play" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.5v13l11-6.5z"/></svg><svg class="ic-pause" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></svg></button>'
            : '<img src="' + esc(m.url) + '" alt="">')
          + '</div><div class="video-card-body"><strong>' + esc(m.title || m.filename) + '</strong>'
          + '<small class="muted">' + esc(m.kind) + ' · ' + esc(fmtDate(m.created_at)) + '</small><br>'
          + '<button class="btn btn-sm btn-danger" data-delmedia="' + m.id + '">' + esc(lt('del')) + '</button></div></div>').join('')
          : emptyBox('🖼️', '#m-up-title', ' style="grid-column:1/-1"');
        bindMediaCards();
      };
      /* Duration badge + play overlay for library video cards (same
         pattern as the Videos page; photos get no badge). */
      const bindMediaCards = () => {
        document.querySelectorAll('#m-lib .video-card').forEach((card) => {
          const vid = card.querySelector('video');
          const dur = card.querySelector('.video-dur');
          const play = card.querySelector('.video-play');
          if (!vid || !play) return;
          const sync = () => card.classList.toggle('is-playing', !vid.paused);
          vid.addEventListener('loadedmetadata', () => { if (dur && isFinite(vid.duration)) { dur.textContent = fmtDur(vid.duration); dur.hidden = false; } });
          if (vid.readyState >= 1 && isFinite(vid.duration)) { dur.textContent = fmtDur(vid.duration); dur.hidden = false; }
          vid.addEventListener('play', sync);
          vid.addEventListener('pause', sync);
          play.addEventListener('click', () => { if (vid.paused) vid.play(); else vid.pause(); });
          sync();
        });
      };
      const renderBooks = () => {
        const el = document.querySelector('#m-book-list');
        setCount('#m-book-list', bookItems.length);
        el.innerHTML = bookItems.length ? bookItems.map((b) => '<div class="crd-row">' + K.tile('book', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(b.title) + (b.author ? ' — ' + esc(b.author) : '') + '</div>'
          + '<div class="crd-row-s">' + esc(stLabel(b.status)) + ' · ' + b.progress + '%</div>' + K.bar(b.progress, b.status === 'finished' ? 'ok' : '')
          + '<div class="crd-chips">' + K.chip(stLabel(b.status), b.status === 'finished' ? 'ok' : (b.status === 'reading' ? 'info' : 'neutral')) + '</div></div>'
          + '<div class="crd-row-side"><button class="btn btn-sm btn-outline" data-bookdone="' + b.id + '">' + (b.status === 'finished' ? '↩' : '✓') + '</button>'
          + '<button class="btn btn-sm btn-danger" data-delbook="' + b.id + '">' + esc(lt('del')) + '</button></div></div>').join('')
          : emptyBox('📚', '#m-b-title');
      };
      const renderWatch = () => {
        const el = document.querySelector('#m-watch-list');
        setCount('#m-watch-list', watchItems.length);
        el.innerHTML = watchItems.length ? watchItems.map((w) => '<div class="crd-row">' + K.tile('video', 'rose') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(w.title) + ' · ' + esc(lt(w.kind)) + '</div>'
          + '<div class="crd-row-s">' + esc(stLabel(w.status)) + '</div>'
          + (w.rating ? '<div class="crd-chips">' + K.chip('★' + w.rating + '/5', 'info') + '</div>' : '')
          + '<div class="crd-chips">' + K.chip(stLabel(w.status), w.status === 'watched' ? 'ok' : (w.status === 'watching' ? 'info' : 'neutral')) + '</div></div>'
          + '<div class="crd-row-side"><button class="btn btn-sm btn-outline" data-watchdone="' + w.id + '">' + (w.status === 'watched' ? '↩' : '✓') + '</button>'
          + '<button class="btn btn-sm btn-danger" data-delwatch="' + w.id + '">' + esc(lt('del')) + '</button></div></div>').join('')
          : emptyBox('🎬', '#m-w-title');
      };
      const renderHobbies = () => {
        const el = document.querySelector('#m-hobby-list');
        setCount('#m-hobby-list', hobbyItems.length);
        el.innerHTML = hobbyItems.length ? hobbyItems.map((hb) => '<div class="crd-row">' + K.tile('spark', 'green') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(hb.name) + '</div>'
          + '<div class="crd-row-s">' + hb.log_count + ' ' + esc(lt('entries')) + '</div></div>'
          + '<div class="crd-row-side"><button class="btn btn-sm btn-primary" data-openhobby="' + hb.id + '" data-hname="' + esc(hb.name) + '">' + esc(lt('viewLogs')) + '</button>'
          + '<button class="btn btn-sm btn-danger" data-delhobby="' + hb.id + '">' + esc(lt('del')) + '</button></div></div>').join('')
          : emptyBox('🎨', '#m-h-name');
      };
      renderLib(); renderBooks(); renderWatch(); renderHobbies();

      /* Media upload: drag-and-drop + live preview + activity progress.
         Endpoint and payload are unchanged (base64 JSON POST). */
      const mFile = document.querySelector('#m-up-file'), mDrop = document.querySelector('#m-drop'),
        mPreview = document.querySelector('#m-preview'), mPrevImg = document.querySelector('#m-preview-img'),
        mPrevVid = document.querySelector('#m-preview-vid');
      let mPrevUrl = null;
      const mClearFile = () => {
        mFile.value = '';
        if (mPrevUrl) { URL.revokeObjectURL(mPrevUrl); mPrevUrl = null; }
        mPrevImg.removeAttribute('src'); mPrevVid.removeAttribute('src'); mPrevVid.load();
        mPrevImg.hidden = true; mPrevVid.hidden = true; mPreview.hidden = true;
      };
      const mOnFile = (f) => {
        if (!f) { mClearFile(); return; }
        if (mPrevUrl) URL.revokeObjectURL(mPrevUrl);
        mPrevUrl = URL.createObjectURL(f);
        const isVid = (f.type || '').startsWith('video/');
        mPrevImg.hidden = isVid; mPrevVid.hidden = !isVid;
        if (isVid) { mPrevVid.src = mPrevUrl; mPrevVid.onloadedmetadata = () => { document.querySelector('#m-preview-info').textContent = fmtSize(f.size) + ' · ' + fmtDur(mPrevVid.duration); }; }
        else { mPrevImg.src = mPrevUrl; }
        document.querySelector('#m-up-file-name').textContent = f.name;
        document.querySelector('#m-preview-info').textContent = fmtSize(f.size);
        mPreview.hidden = false;
      };
      mFile.addEventListener('change', (e) => mOnFile(e.target.files[0]));
      if (mDrop) {
        mDrop.addEventListener('click', (e) => { if (e.target.closest('#m-file-remove')) return; mFile.click(); });
        mDrop.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); mFile.click(); } });
        ['dragenter', 'dragover'].forEach((ev) => mDrop.addEventListener(ev, (e) => { e.preventDefault(); mDrop.classList.add('dragover'); }));
        ['dragleave', 'drop'].forEach((ev) => mDrop.addEventListener(ev, (e) => { e.preventDefault(); mDrop.classList.remove('dragover'); }));
        mDrop.addEventListener('drop', (e) => {
          const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
          if (!f) return;
          const dt = new DataTransfer();
          dt.items.add(f);
          mFile.files = dt.files;
          mOnFile(f);
        });
      }
      document.querySelector('#m-file-remove').addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); mClearFile(); });
      document.querySelector('#m-upload-btn').onclick = async () => {
        const btn = document.querySelector('#m-upload-btn');
        const prog = document.querySelector('#m-progress');
        try {
          const f = mFile.files[0];
          if (!f) { toast('📎'); return; }
          btn.disabled = true; prog.hidden = false;
          const dataUrl = await new Promise((res, rej) => {
            const r = new FileReader(); r.onload = () => res(r.result); r.onerror = rej; r.readAsDataURL(f);
          });
          await api('/api/v2/media/upload', { method: 'POST', body: JSON.stringify({
            title: document.querySelector('#m-up-title').value,
            filename: f.name, data: dataUrl }) });
          toast(lt('saved')); libItems = (await api('/api/v2/media/library')).items || []; renderLib();
          document.querySelector('#m-up-title').value = ''; mClearFile();
        } catch (e) { toast(e.message); }
        finally { btn.disabled = false; prog.hidden = true; }
      };
      document.querySelectorAll('.tab[data-kind]').forEach((tab) => {
        tab.onclick = async () => {
          document.querySelectorAll('.tab[data-kind]').forEach((t2) => t2.classList.remove('active'));
          tab.classList.add('active');
          const k = tab.dataset.kind;
          libItems = (await api('/api/v2/media/library' + (k ? '?kind=' + k : ''))).items || []; renderLib();
        };
      });
      document.querySelector('#m-add-book').onclick = async () => {
        try {
          await api('/api/v2/media/books', { method: 'POST', body: JSON.stringify({
            title: document.querySelector('#m-b-title').value,
            author: document.querySelector('#m-b-author').value,
            status: document.querySelector('#m-b-status').value,
            progress: Number(document.querySelector('#m-b-prog').value) || 0 }) });
          toast(lt('saved')); bookItems = (await api('/api/v2/media/books')).items || []; renderBooks();
        } catch (e) { toast(e.message); }
      };
      document.querySelector('#m-add-watch').onclick = async () => {
        try {
          await api('/api/v2/media/watchlist', { method: 'POST', body: JSON.stringify({
            title: document.querySelector('#m-w-title').value,
            kind: document.querySelector('#m-w-kind').value,
            status: document.querySelector('#m-w-status').value,
            rating: document.querySelector('#m-w-rating').value || null }) });
          toast(lt('saved')); watchItems = (await api('/api/v2/media/watchlist')).items || []; renderWatch();
        } catch (e) { toast(e.message); }
      };
      document.querySelector('#m-add-hobby').onclick = async () => {
        try {
          await api('/api/v2/media/hobbies', { method: 'POST', body: JSON.stringify({ name: document.querySelector('#m-h-name').value }) });
          toast(lt('saved')); hobbyItems = (await api('/api/v2/media/hobbies')).items || []; renderHobbies();
          document.querySelector('#m-h-name').value = '';
        } catch (e) { toast(e.message); }
      };

      view.onclick = async (e) => {
        const fb = e.target.closest('[data-focus]');
        if (fb) { const t = document.querySelector(fb.dataset.focus); if (t) { t.focus(); t.scrollIntoView({ block: 'center' }); } return; }
        const dm = e.target.closest('[data-delmedia]');
        const db = e.target.closest('[data-delbook]');
        const bd = e.target.closest('[data-bookdone]');
        const dw = e.target.closest('[data-delwatch]');
        const wd = e.target.closest('[data-watchdone]');
        const dh = e.target.closest('[data-delhobby]');
        const oh = e.target.closest('[data-openhobby]');
        try {
          if (dm) {
            if (!confirm(lt('confirmDel'))) return;
            await api('/api/v2/media/library/' + dm.dataset.delmedia, { method: 'DELETE' });
            toast(lt('deleted')); libItems = (await api('/api/v2/media/library')).items || []; renderLib();
          } else if (db) {
            if (!confirm(lt('confirmDel'))) return;
            await api('/api/v2/media/books/' + db.dataset.delbook, { method: 'DELETE' });
            toast(lt('deleted')); bookItems = (await api('/api/v2/media/books')).items || []; renderBooks();
          } else if (bd) {
            const b = bookItems.find((x) => String(x.id) === bd.dataset.bookdone);
            const ns = b.status === 'finished' ? 'reading' : 'finished';
            await api('/api/v2/media/books/' + bd.dataset.bookdone, { method: 'PUT', body: JSON.stringify({
              title: b.title, author: b.author, status: ns, progress: ns === 'finished' ? 100 : b.progress }) });
            bookItems = (await api('/api/v2/media/books')).items || []; renderBooks();
          } else if (dw) {
            if (!confirm(lt('confirmDel'))) return;
            await api('/api/v2/media/watchlist/' + dw.dataset.delwatch, { method: 'DELETE' });
            toast(lt('deleted')); watchItems = (await api('/api/v2/media/watchlist')).items || []; renderWatch();
          } else if (wd) {
            const w = watchItems.find((x) => String(x.id) === wd.dataset.watchdone);
            const ns = w.status === 'watched' ? 'want' : 'watched';
            await api('/api/v2/media/watchlist/' + wd.dataset.watchdone, { method: 'PUT', body: JSON.stringify({
              title: w.title, kind: w.kind, status: ns, rating: w.rating }) });
            watchItems = (await api('/api/v2/media/watchlist')).items || []; renderWatch();
          } else if (dh) {
            if (!confirm(lt('confirmDel'))) return;
            await api('/api/v2/media/hobbies/' + dh.dataset.delhobby, { method: 'DELETE' });
            toast(lt('deleted')); hobbyItems = (await api('/api/v2/media/hobbies')).items || []; renderHobbies();
          } else if (oh) {
            const hid = oh.dataset.openhobby;
            const d = await api('/api/v2/media/hobbies/' + hid + '/logs');
            const logRow = (l) => '<div class="crd-row">' + K.tile('book', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(l.log_date) + '</div><div class="crd-row-s">' + esc(l.notes) + '</div></div>'
              + '<div class="crd-row-side"><button class="btn btn-sm btn-danger" data-dellog="' + l.id + '">✕</button></div></div>';
            const logRows = (items) => (items || []).length ? (items || []).map(logRow).join('') : K.empty('book', lt('none'), '', 'amber');
            openModal('<h2>' + esc(oh.dataset.hname) + ' — ' + esc(lt('logs')) + '</h2>'
              + '<div id="m-logs">' + logRows(d.items) + '</div>'
              + '<div class="field-row" style="margin-top:12px"><div class="field"><label>' + esc(lt('logDate')) + '</label><input id="m-log-date" type="date"></div>'
              + '<div class="field"><label>' + esc(lt('logNotes')) + '</label><input id="m-log-notes"></div></div>'
              + '<button class="btn btn-primary" id="m-add-log">' + esc(lt('addLog')) + '</button>'
              + '<div style="margin-top:16px;text-align:right"><button class="btn btn-sm btn-ghost" onclick="closeModal()">' + esc(lt('cancel')) + '</button></div>');
            document.querySelector('#m-add-log').onclick = async () => {
              try {
                await api('/api/v2/media/hobbies/' + hid + '/logs', { method: 'POST', body: JSON.stringify({
                  log_date: document.querySelector('#m-log-date').value,
                  notes: document.querySelector('#m-log-notes').value }) });
                toast(lt('saved'));
                const dd = await api('/api/v2/media/hobbies/' + hid + '/logs');
                document.querySelector('#m-logs').innerHTML = logRows(dd.items);
                hobbyItems = (await api('/api/v2/media/hobbies')).items || []; renderHobbies();
              } catch (err) { toast(err.message); }
            };
            document.querySelector('.modal').onclick = async (ev) => {
              const dl2 = ev.target.closest('[data-dellog]');
              if (!dl2) return;
              try {
                await api('/api/v2/media/logs/' + dl2.dataset.dellog, { method: 'DELETE' });
                const dd = await api('/api/v2/media/hobbies/' + hid + '/logs');
                document.querySelector('#m-logs').innerHTML = logRows(dd.items);
                hobbyItems = (await api('/api/v2/media/hobbies')).items || []; renderHobbies();
              } catch (err) { toast(err.message); }
            };
          }
        } catch (err) { toast(err.message); }
      };
    } catch (e) {
      view.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>';
    }
  }
};

/* ---- v3 additions (see module docstring for live-service limits) ---- */
(function () {
  const orig = window.V2PAGES["media"].render;
  window.V2PAGES["media"].render = async function () {
    await orig.apply(this, arguments);
    const view = document.querySelector('#view');
    const L2 = { bn: { save: "সংরক্ষণ করুন", del: "মুছুন", add: "যোগ করুন", noData: "এখনো কিছু নেই।", parentId: "প্যারেন্ট আইডি" },
                 en: { save: "Save", del: "Delete", add: "Add", noData: "Nothing yet.", parentId: "Parent ID" } };
    const lt = (k) => (L2[LANG] || L2.en)[k] || k;
    const K = window.__CARDKIT__ || null;
    const head = (icon, title, sub, count, tint) => K ? K.cardHead(icon, title, sub, count, tint) : '<h3>' + esc(title) + '</h3>';
    const setCount = (cardEl, n) => { if (!cardEl) return; const b = cardEl.querySelector('.crd-head-side .badge'); if (b) b.textContent = String(n); };
    const slug = (s) => s.replace(/[^a-z0-9]+/gi, '-');
    const ICON = { '/api/v2/media/playlists': ['music', 'rose'], '/api/v2/media/playlist-tracks': ['music', 'rose'], '/api/v2/media/teams': ['users', 'green'], '/api/v2/media/matches': ['award', 'gold'], '/api/v2/media/recipes': ['coffee', 'amber'], '/api/v2/media/menus': ['list', 'amber'], '/api/v2/media/craft-lessons': ['spark', 'rose'], '/api/v2/media/games': ['play', 'slate'], '/api/v2/media/game-sessions': ['play', 'slate'], '/api/v2/media/plants': ['leaf', 'green'], '/api/v2/media/photo-lessons': ['camera', 'teal'], '/api/v2/media/albums': ['folder', 'sky'], '/api/v2/media/album-items': ['folder', 'sky'], '/api/v2/media/instruments': ['music', 'amber'], '/api/v2/media/practice': ['music', 'amber'], '/api/v2/media/sports': ['activity', 'green'], '/api/v2/media/sport-sessions': ['activity', 'green'], '/api/v2/media/weekly-plans': ['calendar', 'sky'], '/api/v2/media/audiobooks': ['mic', 'teal'], '/api/v2/media/festivals': ['gift', 'rose'], '/api/v2/media/events': ['flag', 'amber'], '/api/v2/media/puzzle-attempts': ['target', 'slate'], '/api/v2/media/pets': ['heart', 'rose'], '/api/v2/media/pet-records': ['heart', 'rose'], '/api/v2/media/shows': ['star', 'gold'], '/api/v2/media/show-moments': ['star', 'gold'], '/api/v2/media/journal': ['book', 'amber'] };
    const secIcon = (sec) => (ICON[sec.base] || ['doc', 'slate']);
    const ICO = { '/api/v2/media/playlists': '🎵', '/api/v2/media/playlist-tracks': '🎵', '/api/v2/media/teams': '⚽', '/api/v2/media/matches': '🏆', '/api/v2/media/recipes': '🍳', '/api/v2/media/menus': '🍽️', '/api/v2/media/craft-lessons': '🎨', '/api/v2/media/games': '🎮', '/api/v2/media/game-sessions': '🎮', '/api/v2/media/plants': '🌱', '/api/v2/media/photo-lessons': '📷', '/api/v2/media/albums': '🖼️', '/api/v2/media/album-items': '🖼️', '/api/v2/media/instruments': '🎸', '/api/v2/media/practice': '🎼', '/api/v2/media/sports': '🏅', '/api/v2/media/sport-sessions': '🏅', '/api/v2/media/weekly-plans': '📅', '/api/v2/media/audiobooks': '🎧', '/api/v2/media/festivals': '🎉', '/api/v2/media/events': '🎪', '/api/v2/media/puzzle-attempts': '🧩', '/api/v2/media/pets': '🐾', '/api/v2/media/pet-records': '🐾', '/api/v2/media/shows': '🎤', '/api/v2/media/show-moments': '✨', '/api/v2/media/journal': '📓' };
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
      if (sec.parent) row.insertAdjacentHTML('beforeend', '<input name="__parent" type="number" min="1" placeholder="' + esc(lt('parentId')) + '">');
      sec.fields.forEach((f) => {
        const lab = (f.l && (f.l[LANG] || f.l.en)) || f.k;
        if (f.type === 'select') row.insertAdjacentHTML('beforeend', '<select name="' + esc(f.k) + '">' + f.opts.map((o) => '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>').join('') + '</select>');
        else if (f.type === 'textarea') row.insertAdjacentHTML('beforeend', '<textarea name="' + esc(f.k) + '" placeholder="' + esc(lab) + '"></textarea>');
        else row.insertAdjacentHTML('beforeend', '<input name="' + esc(f.k) + '" type="' + (f.type || 'text') + '" placeholder="' + esc(lab) + '"' + (f.req ? ' required' : '') + '>');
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
            : emptyIco();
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
    addCrud(S({ bn: 'গানের প্লেলিস্ট (শুধু আপনার গানের নাম)', en: 'Music playlists (your song titles only)' }, '/api/v2/media/playlists',
      [F('name', 'প্লেলিস্টের নাম', 'Playlist name', 'text', 1), F('mood', 'মেজাজ', 'Mood', 'select', 0, [['happy', 'Happy'], ['calm', 'Calm'], ['sad', 'Sad'], ['energetic', 'Energetic'], ['focus', 'Focus'], ['sleep', 'Sleep'], ['other', 'Other']]), F('activity', 'কাজ', 'Activity', 'select', 0, [['reading', 'Reading'], ['exercise', 'Exercise'], ['sleep', 'Sleep'], ['work', 'Work'], ['travel', 'Travel'], ['other', 'Other']])],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.name || '') + '</strong> <small class="muted">(' + esc(it.mood || '') + ' · ' + esc(it.activity || '') + ')</small>', { note: { bn: 'এখান থেকে গান বাজে না — স্ট্রিমিং নেই।', en: 'Nothing plays from here — no streaming.' }, singleBase: '/api/v2/media/playlists/{id}' }));
    addCrud(S({ bn: 'প্লেলিস্টের গান', en: 'Playlist tracks' }, '/api/v2/media/playlist-tracks',
      [F('title', 'গানের নাম', 'Song title', 'text', 1), F('artist', 'গায়ক', 'Artist', 'text', 0)],
      (it) => '<strong>' + esc(it.title || '') + '</strong> <small class="muted">' + esc(it.artist || '') + '</small>', { parent: true, parentBase: '/api/v2/media/playlists/{id}/tracks', singleBase: '/api/v2/media/playlist-tracks/{id}' }));
    addCrud(S({ bn: 'প্রিয় দল', en: 'Favourite teams' }, '/api/v2/media/teams',
      [F('team', 'দল', 'Team', 'text', 1), F('sport', 'খেলা', 'Sport', 'select', 0, [['cricket', 'Cricket'], ['football', 'Football'], ['other', 'Other']])],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.team || '') + '</strong> <small class="muted">(' + esc(it.sport || '') + ')</small>', { note: { bn: 'লাইভ স্কোর নেই — ফলাফল আপনিই লেখেন।', en: 'No live scores — you enter results.' }, singleBase: '/api/v2/media/teams/{id}' }));
    addCrud(S({ bn: 'খেলার ফলাফল (আপনার দেওয়া)', en: 'Match results (entered by you)' }, '/api/v2/media/matches',
      [F('opponent', 'প্রতিপক্ষ', 'Opponent', 'text', 1), F('match_date', 'তারিখ', 'Date', 'text', 0), F('venue', 'মাঠ', 'Venue', 'text', 0), F('score', 'ফলাফল', 'Score', 'text', 0), F('highlights', 'সেরা মুহূর্ত', 'Highlights', 'text', 0)],
      (it) => '<strong>' + esc(it.opponent || '') + '</strong> — ' + esc(it.score || '') + ' <small class="muted">(' + esc(it.match_date || '') + ')</small>', { parent: true, parentBase: '/api/v2/media/teams/{id}/matches', singleBase: '/api/v2/media/matches/{id}' }));
    addCrud(S({ bn: 'রান্নার রেসিপি', en: 'Cooking recipes' }, '/api/v2/media/recipes',
      [F('title', 'রেসিপির নাম', 'Recipe name', 'text', 1), F('ingredients', 'উপকরণ', 'Ingredients', 'textarea', 1), F('steps', 'ধাপ', 'Steps', 'textarea', 1), F('servings', 'কজনের জন্য', 'Servings', 'number', 0), F('health_tags', 'স্বাস্থ্য ট্যাগ', 'Health tags', 'text', 0), F('prep_min', 'সময় (মিনিট)', 'Time (min)', 'number', 0)],
      (it) => '<strong>' + esc(it.title || '') + '</strong> <small class="muted">(' + esc(String(it.servings || '')) + ' servings · ' + esc(String(it.prep_min || '')) + ' min)</small>', { singleBase: '/api/v2/media/recipes/{id}' }));
    addCrud(S({ bn: 'সপ্তাহের মেনু', en: 'Weekly menu' }, '/api/v2/media/menus',
      [F('week_start', 'সপ্তাহ শুরু', 'Week start', 'date', 0), F('day', 'দিন', 'Day', 'select', 0, [['mon', 'Mon'], ['tue', 'Tue'], ['wed', 'Wed'], ['thu', 'Thu'], ['fri', 'Fri'], ['sat', 'Sat'], ['sun', 'Sun']]), F('meal', 'বেলা', 'Meal', 'select', 0, [['breakfast', 'Breakfast'], ['lunch', 'Lunch'], ['dinner', 'Dinner'], ['snack', 'Snack']]), F('recipe_id', 'রেসিপি আইডি', 'Recipe ID', 'number', 0)],
      (it) => '<strong>' + esc(it.day || '') + ' — ' + esc(it.meal || '') + '</strong> <small class="muted">(recipe #' + esc(String(it.recipe_id || '')) + ')</small>', { singleBase: '/api/v2/media/menus/{id}' }));
    addCrud(S({ bn: 'আঁকা ও হস্তশিল্পের পাঠ', en: 'Drawing & craft lessons' }, '/api/v2/media/craft-lessons',
      [F('skill', 'কী শিখবেন', 'Skill', 'text', 1), F('level', 'স্তর', 'Level', 'select', 0, [['beginner', 'Beginner'], ['intermediate', 'Intermediate'], ['advanced', 'Advanced']]), F('steps', 'ধাপ', 'Steps', 'text', 0), F('materials', 'জিনিসপত্র', 'Materials', 'text', 0), F('progress', 'অগ্রগতি %', 'Progress %', 'number', 0)],
      (it) => '<strong>' + esc(it.skill || '') + '</strong> <small class="muted">(' + esc(it.level || '') + ' · ' + esc(String(it.progress || 0)) + '%)</small>', { singleBase: '/api/v2/media/craft-lessons/{id}' }));
    addCrud(S({ bn: 'গেম ও সাপ্তাহিক সীমা', en: 'Games & weekly limits' }, '/api/v2/media/games',
      [F('name', 'গেমের নাম', 'Game name', 'text', 1), F('genre', 'ধরন', 'Genre', 'text', 0), F('weekly_limit_min', 'সাপ্তাহিক সীমা (মিনিট)', 'Weekly limit (min)', 'number', 0)],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.name || '') + '</strong> <small class="muted">(' + esc(String(it.minutes_last_7d || 0)) + ' min / 7d · limit ' + esc(String(it.weekly_limit_min || '')) + ')' + (it.over_weekly_limit ? ' · <b>OVER LIMIT</b>' : '') + '</small>', { singleBase: '/api/v2/media/games/{id}' }));
    addCrud(S({ bn: 'গেমের সেশন', en: 'Game sessions' }, '/api/v2/media/game-sessions',
      [F('session_date', 'তারিখ', 'Date', 'date', 1), F('minutes', 'মিনিট', 'Minutes', 'number', 1)],
      (it) => '<strong>' + esc(it.session_date || '') + '</strong> — ' + esc(String(it.minutes)) + ' min', { parent: true, parentBase: '/api/v2/media/games/{id}/sessions', singleBase: '/api/v2/media/game-sessions/{id}' }));
    addCrud(S({ bn: 'গাছের যত্ন', en: 'Plant care' }, '/api/v2/media/plants',
      [F('name', 'গাছের নাম', 'Plant name', 'text', 1), F('water_interval_days', 'পানি দেওয়ার ব্যবধান (দিন)', 'Water every (days)', 'number', 0), F('last_watered', 'শেষ পানি', 'Last watered', 'date', 0), F('last_fertilised', 'শেষ সার', 'Last fertilised', 'date', 0), F('health_note', 'অবস্থা', 'Health note', 'text', 0)],
      (it) => '<strong>' + esc(it.name || '') + '</strong> <small class="muted">(' + (LANG==='bn' ? 'পরের পানি' : 'next water') + ': ' + esc(it.next_watering || '') + ')' + (it.needs_water ? ' · <b>' + (LANG==='bn' ? 'পানি দিন!' : 'needs water!') + '</b>' : '') + '</small>', { singleBase: '/api/v2/media/plants/{id}' }));
    addCrud(S({ bn: 'ফটোগ্রাফির পাঠ', en: 'Photography lessons' }, '/api/v2/media/photo-lessons',
      [F('topic', 'বিষয়', 'Topic', 'text', 1), F('level', 'স্তর', 'Level', 'select', 0, [['beginner', 'Beginner'], ['intermediate', 'Intermediate'], ['advanced', 'Advanced']]), F('tips', 'পরামর্শ', 'Tips', 'text', 0)],
      (it) => '<strong>' + esc(it.topic || '') + '</strong> <small class="muted">(' + esc(it.level || '') + ')</small>', { singleBase: '/api/v2/media/photo-lessons/{id}' }));
    addCrud(S({ bn: 'ছবির অ্যালবাম', en: 'Photo albums' }, '/api/v2/media/albums',
      [F('name', 'অ্যালবামের নাম', 'Album name', 'text', 1)],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.name || '') + '</strong>', { singleBase: '/api/v2/media/albums/{id}' }));
    addCrud(S({ bn: 'অ্যালবামের ছবি', en: 'Album photos' }, '/api/v2/media/album-items',
      [F('media_item_id', 'মিডিয়া আইটেম আইডি', 'Media item ID', 'number', 0)],
      (it) => '<strong>media #' + esc(String(it.media_item_id || '')) + '</strong>', { parent: true, parentBase: '/api/v2/media/albums/{id}/items', singleBase: '/api/v2/media/album-items/{id}' }));
    addCrud(S({ bn: 'বাদ্যযন্ত্র', en: 'Musical instruments' }, '/api/v2/media/instruments',
      [F('instrument', 'বাদ্যযন্ত্র', 'Instrument', 'text', 1), F('level', 'স্তর', 'Level', 'select', 0, [['beginner', 'Beginner'], ['intermediate', 'Intermediate'], ['advanced', 'Advanced']])],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.instrument || '') + '</strong> <small class="muted">(' + esc(it.level || '') + ')</small>', { singleBase: '/api/v2/media/instruments/{id}' }));
    addCrud(S({ bn: 'অনুশীলনের লগ', en: 'Practice log' }, '/api/v2/media/practice',
      [F('practice_date', 'তারিখ', 'Date', 'date', 1), F('minutes', 'মিনিট', 'Minutes', 'number', 1), F('piece', 'কোন গান/সুর', 'Piece', 'text', 0)],
      (it) => '<strong>' + esc(it.practice_date || '') + '</strong> — ' + esc(String(it.minutes)) + ' min <small class="muted">' + esc(it.piece || '') + '</small>', { parent: true, parentBase: '/api/v2/media/instruments/{id}/practice', singleBase: '/api/v2/media/practice/{id}' }));
    addCrud(S({ bn: 'খেলাধুলার শখ', en: 'Sports hobbies' }, '/api/v2/media/sports',
      [F('sport', 'খেলা', 'Sport', 'text', 1), F('partners', 'সঙ্গী', 'Partners', 'text', 0), F('equipment', 'সরঞ্জাম', 'Equipment', 'text', 0)],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.sport || '') + '</strong> <small class="muted">' + esc(it.partners || '') + '</small>', { singleBase: '/api/v2/media/sports/{id}' }));
    addCrud(S({ bn: 'খেলার সেশন', en: 'Sport sessions' }, '/api/v2/media/sport-sessions',
      [F('session_date', 'তারিখ', 'Date', 'date', 1), F('minutes', 'মিনিট', 'Minutes', 'number', 1)],
      (it) => '<strong>' + esc(it.session_date || '') + '</strong> — ' + esc(String(it.minutes)) + ' min', { parent: true, parentBase: '/api/v2/media/sports/{id}/sessions', singleBase: '/api/v2/media/sport-sessions/{id}' }));
    addCrud(S({ bn: 'সাপ্তাহিক বিনোদন পরিকল্পনা', en: 'Weekly entertainment planner' }, '/api/v2/media/weekly-plans',
      [F('week_start', 'সপ্তাহ শুরু', 'Week start', 'date', 0), F('day', 'দিন', 'Day', 'select', 0, [['mon', 'Mon'], ['tue', 'Tue'], ['wed', 'Wed'], ['thu', 'Thu'], ['fri', 'Fri'], ['sat', 'Sat'], ['sun', 'Sun']]), F('activity_type', 'ধরন', 'Type', 'select', 0, [['film', 'Film'], ['music', 'Music'], ['book', 'Book'], ['family', 'Family'], ['outing', 'Outing'], ['game', 'Game'], ['other', 'Other']]), F('title', 'কী করবেন', 'Title', 'text', 1), F('cost_estimate', 'খরচের অনুমান (৳)', 'Cost estimate (৳)', 'number', 0), F('mood', 'মেজাজ', 'Mood', 'text', 0)],
      (it) => '<strong>' + esc(it.day || '') + ' — ' + esc(it.title || '') + '</strong> <small class="muted">(' + esc(it.activity_type || '') + ' · ' + esc(fmtMoney(it.cost_estimate || 0)) + ')</small>', { singleBase: '/api/v2/media/weekly-plans/{id}' }));
    addCrud(S({ bn: 'অডিওবুক', en: 'Audiobooks' }, '/api/v2/media/audiobooks',
      [F('title', 'নাম', 'Title', 'text', 1), F('author', 'লেখক', 'Author', 'text', 0), F('duration_min', 'মোট মিনিট', 'Total minutes', 'number', 0), F('progress_min', 'শোনা মিনিট', 'Listened minutes', 'number', 0)],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.title || '') + '</strong> <small class="muted">(' + esc(String(it.progress_pct || 0)) + '% · ' + esc(String(it.remaining_min || 0)) + ' min left)</small>', { singleBase: '/api/v2/media/audiobooks/{id}' }));
    addCrud(S({ bn: 'উৎসব ও ছুটির পরিকল্পনা', en: 'Festival & holiday plans' }, '/api/v2/media/festivals',
      [F('festival', 'উৎসব', 'Festival', 'text', 1), F('festival_date', 'তারিখ', 'Date', 'date', 0), F('budget', 'বাজেট (৳)', 'Budget (৳)', 'number', 0), F('activities', 'কী করবেন', 'Activities', 'text', 0)],
      (it) => '<strong>' + esc(it.festival || '') + '</strong> <small class="muted">(' + esc(it.festival_date || '') + ' · ' + esc(fmtMoney(it.budget || 0)) + ')</small>', { singleBase: '/api/v2/media/festivals/{id}' }));
    addCrud(S({ bn: 'স্থানীয় অনুষ্ঠান ও মেলা (আপনার দেওয়া তথ্য)', en: 'Local events & fairs (info you enter)' }, '/api/v2/media/events',
      [F('name', 'অনুষ্ঠানের নাম', 'Event name', 'text', 1), F('place', 'জায়গা', 'Place', 'text', 0), F('event_date', 'তারিখ/সময়', 'Date/time', 'text', 0), F('category', 'ধরন', 'Category', 'text', 0), F('ticket_price', 'টিকিট (৳)', 'Ticket (৳)', 'number', 0)],
      (it) => '<strong>' + esc(it.name || '') + '</strong> <small class="muted">(' + esc(it.place || '') + ' · ' + esc(it.event_date || '') + ')</small>', { note: { bn: 'লাইভ অনুষ্ঠানের তালিকা নেই — তথ্য আপনিই দেন।', en: 'No live event feed — you enter the details.' }, singleBase: '/api/v2/media/events/{id}' }));
    addCrud(S({ bn: 'ধাঁধার চেষ্টা', en: 'Puzzle attempts' }, '/api/v2/media/puzzle-attempts',
      [F('puzzle_key', 'ধাঁধার কোড — p1..p8', 'Puzzle key', 'text', 1), F('solved', 'পেরেছেন?', 'Solved', 'select', 0, [['1', 'Yes'], ['0', 'No']]), F('seconds', 'কত সেকেন্ড', 'Seconds', 'number', 0), F('attempt_date', 'তারিখ', 'Date', 'date', 0)],
      (it) => '<strong>' + esc(it.puzzle_key || '') + '</strong> — ' + (it.solved ? '✅' : '❌') + ' <small class="muted">' + esc(String(it.seconds || '')) + 's</small>', { singleBase: '/api/v2/media/puzzle-attempts/{id}' }));
    addCrud(S({ bn: 'পোষা প্রাণী', en: 'Pets' }, '/api/v2/media/pets',
      [F('name', 'নাম', 'Name', 'text', 1), F('pet_type', 'ধরন', 'Type', 'select', 0, [['cat', 'Cat'], ['dog', 'Dog'], ['bird', 'Bird'], ['fish', 'Fish'], ['other', 'Other']]), F('food', 'খাবার', 'Food', 'text', 0)],
      (it) => '<strong>#' + esc(it.id) + ' ' + esc(it.name || '') + '</strong> <small class="muted">(' + esc(it.pet_type || '') + ')</small>', { singleBase: '/api/v2/media/pets/{id}' }));
    addCrud(S({ bn: 'পোষা প্রাণীর রেকর্ড', en: 'Pet records' }, '/api/v2/media/pet-records',
      [F('kind', 'ধরন', 'Kind', 'select', 0, [['feeding', 'Feeding'], ['vaccination', 'Vaccination'], ['vet', 'Vet'], ['play', 'Play'], ['other', 'Other']]), F('record_date', 'তারিখ', 'Date', 'date', 1), F('detail', 'বিবরণ', 'Detail', 'text', 1)],
      (it) => '<strong>' + esc(it.kind || '') + '</strong> — ' + esc(it.detail || '') + ' <small class="muted">(' + esc(it.record_date || '') + ')</small>', { parent: true, parentBase: '/api/v2/media/pets/{id}/records', singleBase: '/api/v2/media/pet-records/{id}' }));
    addCrud(S({ bn: 'ঘরে বসে কনসার্ট ও অনুষ্ঠান', en: 'At-home concerts & shows' }, '/api/v2/media/shows',
      [F('artist', 'শিল্পী', 'Artist', 'text', 0), F('title', 'অনুষ্ঠান', 'Show', 'text', 1), F('show_date', 'তারিখ/সময়', 'Date/time', 'text', 0), F('link', 'লিংক', 'Link', 'text', 0)],
      (it) => '<strong>' + esc(it.title || '') + '</strong> <small class="muted">(' + esc(it.artist || '') + ' · ' + esc(it.show_date || '') + ')</small>', { note: { bn: 'লিংক ও সময় আপনিই দেন — কোনো স্ট্রিমিং নেই।', en: 'You enter the link and time — no streaming.' }, singleBase: '/api/v2/media/shows/{id}' }));
    addCrud(S({ bn: 'অনুষ্ঠানের প্রিয় মুহূর্ত', en: 'Favourite show moments' }, '/api/v2/media/show-moments',
      [F('moment', 'মুহূর্ত', 'Moment', 'text', 1)],
      (it) => esc(it.moment || ''), { parent: true, parentBase: '/api/v2/media/shows/{id}/moments', singleBase: '/api/v2/media/show-moments/{id}' }));
    addCrud(S({ bn: 'ডায়েরি ও জার্নাল', en: 'Diary & journal' }, '/api/v2/media/journal',
      [F('entry_date', 'তারিখ', 'Date', 'date', 1), F('text', 'আজকের কথা', "Today's entry", 'textarea', 1), F('mood', 'মেজাজ', 'Mood', 'select', 0, [['happy', 'Happy'], ['calm', 'Calm'], ['sad', 'Sad'], ['tired', 'Tired'], ['excited', 'Excited'], ['other', 'Other']]), F('favourite', 'প্রিয়?', 'Favourite', 'select', 0, [['1', 'Yes'], ['0', 'No']])],
      (it) => '<strong>' + esc(it.entry_date || '') + '</strong> <small class="muted">(' + esc(it.mood || '') + ')' + (it.favourite ? ' · ⭐' : '') + '</small><br>' + esc((it.text || '').slice(0, 200)), { singleBase: '/api/v2/media/journal/{id}' }));


    const extra = document.createElement('div'); extra.className = 'crd';
    extra.innerHTML = head('target', LANG === 'bn' ? 'আজকের ধাঁধা (অন্তর্নির্মিত)' : 'Daily puzzle (built-in)', null, null, 'slate') + '<div class="crd-body">'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'আজকের ধাঁধা (অন্তর্নির্মিত)' : 'Daily puzzle (built-in)') + '</h2></div>'
      + '<div class="form-row"><button class="btn btn-primary" id="md-pz">' + (LANG === 'bn' ? 'ধাঁধা দেখুন' : 'Show puzzle') + '</button>'
      + '<button class="btn btn-sm btn-outline" id="md-ans">' + (LANG === 'bn' ? 'উত্তর' : 'Answer') + '</button></div><div id="md-pzres"></div>'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'ডায়েরির মেজাজের সারাংশ' : 'Journal mood summary') + '</h2></div>'
      + '<div class="form-row"><input id="md-month" type="month"><button class="btn btn-sm btn-outline" id="md-mo">OK</button></div><div id="md-mores"></div>'
      + '<div class="crd-band"><h2>' + esc(LANG === 'bn' ? 'নির্ধারিত রিমাইন্ডার' : 'Scheduled reminders') + '</h2></div><div id="md-jobs"></div></div>';
    view.appendChild(extra);
    const showPz = async (ans) => {
      try {
        const d = await api('/api/v2/media/puzzles/daily' + (ans ? '?answer=1' : ''));
        extra.querySelector('#md-pzres').innerHTML = '<p>' + esc(d.question || '') + (d.answer ? '<br><b>' + esc(d.answer) + '</b>' : '') + '</p>';
      } catch (e) { extra.querySelector('#md-pzres').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    extra.querySelector('#md-pz').addEventListener('click', () => showPz(false));
    extra.querySelector('#md-ans').addEventListener('click', () => showPz(true));
    extra.querySelector('#md-mo').addEventListener('click', async () => {
      try {
        const d = await api('/api/v2/media/journal/mood-summary?month=' + encodeURIComponent(extra.querySelector('#md-month').value));
        extra.querySelector('#md-mores').innerHTML = '<p>' + esc(JSON.stringify(d.by_mood || [])) + '</p>';
      } catch (e) { extra.querySelector('#md-mores').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    });
    try {
      const j = await api('/api/v2/media/scheduled-jobs');
      extra.querySelector('#md-jobs').innerHTML = (j.items || []).length ? (j.items || []).map((x) => '<div class="crd-row">' + K.tile('clock', 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.kind) + '</div><div class="crd-row-s">' + esc(x.run_at) + ' · ' + esc(x.repeat || '') + ' · ' + esc(x.status || '') + '</div></div></div>').join('') : K.empty('clock', lt('noData'), '', 'slate');
    } catch (e) { extra.querySelector('#md-jobs').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }

    // --- newly wired tools: privacy self-search, file check, watchlist, sports, audiobooks, events ---
    const extra2 = document.createElement('div'); extra2.className = 'crd';
    const BN2 = LANG === 'bn';
    extra2.innerHTML = head('shield', BN2 ? 'নিজের তথ্য খোঁজা (প্রাইভেসি)' : 'Privacy self-search', BN2 ? 'আপনার নাম/তথ্য ইন্টারনেটে আছে কিনা দেখুন — সম্মতি ছাড়া খোঁজা হয় না।' : 'Check whether your name/info appears online — never searched without your consent.', null, 'teal') + '<div class="crd-body">'
      + '<div class="crd-band"><h2>' + esc(BN2 ? 'নিজের তথ্য খোঁজা (প্রাইভেসি)' : 'Privacy self-search') + '</h2></div>'
      + '<div class="form-row"><input id="md2-ps-q" placeholder="Rahim Uddin Dhaka"><label class="switch"><input type="checkbox" id="md2-ps-consent"><span class="switch-track" aria-hidden="true"></span><span class="switch-label">' + esc(BN2 ? 'আমি সম্মতি দিচ্ছি' : 'I consent') + '</span></label><button class="btn btn-primary" id="md2-ps-go">' + esc(BN2 ? 'খুঁজুন' : 'Search') + '</button> <button class="btn btn-sm btn-outline" id="md2-ps-hist">' + esc(BN2 ? 'আগের খোঁজ' : 'Past searches') + '</button></div><div id="md2-ps-out"></div>'
      + '<div class="crd-band"><h2>' + esc(BN2 ? 'ফাইল যাচাই ও কোয়ারেন্টাইন' : 'File check & quarantine') + '</h2></div>'
      + '<div class="form-row"><input id="md2-fc-name" placeholder="invoice.pdf.exe"><input id="md2-fc-hex" placeholder="' + esc(BN2 ? 'শুরুর বাইট (hex, ঐচ্ছিক)' : 'First bytes (hex, optional)') + '"><button class="btn btn-primary" id="md2-fc-go">' + esc(BN2 ? 'যাচাই করুন' : 'Check') + '</button> <button class="btn btn-sm btn-outline" id="md2-fc-q">' + esc(BN2 ? 'কোয়ারেন্টাইন দেখুন' : 'Show quarantine') + '</button></div><div id="md2-fc-out"></div>'
      + '<div class="crd-band"><h2>' + esc(BN2 ? 'ওয়াচলিস্ট — আজ কী দেখবো?' : 'Watchlist — what to watch?') + '</h2></div>'
      + '<div class="form-row"><select id="md2-wl-genre"><option value="comedy">comedy</option><option value="drama">drama</option><option value="action">action</option><option value="family">family</option><option value="documentary">documentary</option></select><label class="switch"><input type="checkbox" id="md2-wl-fam" checked><span class="switch-track" aria-hidden="true"></span><span class="switch-label">' + esc(BN2 ? 'পরিবারের সঙ্গে' : 'family-friendly') + '</span></label><button class="btn btn-primary" id="md2-wl-go">' + esc(BN2 ? 'বেছে নিন' : 'Pick') + '</button></div><div id="md2-wl-out"></div>'
      + '<div class="crd-band"><h2>' + esc(BN2 ? 'খেলার স্কোর (লাইভ, OpenLigaDB)' : 'Sports scores (live, OpenLigaDB)') + '</h2></div><p class="muted">' + esc(BN2 ? 'লাইভ স্কোর ইন্টারনেট থেকে আসে; না থাকলে ফলব্যাক দেখাবে।' : 'Live scores come from the internet; a fallback is shown when offline.') + '</p>'
      + '<div class="form-row"><select id="md2-sp-league"><option value="bl1">Bundesliga (bl1)</option><option value="pl">Premier League (pl)</option><option value="pd">La Liga (pd)</option><option value="sa">Serie A (sa)</option></select><input id="md2-sp-season" value="2026" placeholder="2026"><input id="md2-sp-team" placeholder="Bayern"><button class="btn btn-primary" id="md2-sp-go">' + esc(BN2 ? 'স্কোর দেখুন' : 'Scores') + '</button> <button class="btn btn-sm btn-outline" id="md2-sp-lg">' + esc(BN2 ? 'লিগ দেখুন' : 'Leagues') + '</button> <button class="btn btn-sm btn-outline" id="md2-sp-dg">' + esc(BN2 ? 'ডাইজেস্ট' : 'Digest') + '</button></div><div id="md2-sp-out"></div>'
      + '<div class="form-row"><input id="md2-sp-team2" placeholder="FC Bayern München"><input id="md2-sp-lg2" placeholder="bl1" value="bl1"><input id="md2-sp-sn2" placeholder="2026" value="2026"><button class="btn btn-primary" id="md2-sp-fav">' + esc(BN2 ? 'প্রিয় দল যোগ করুন' : 'Add favourite') + '</button> <button class="btn btn-sm btn-outline" id="md2-sp-favs">' + esc(BN2 ? 'প্রিয় দল দেখুন' : 'Show favourites') + '</button></div><div id="md2-sp-fav-out"></div>'
      + '<div class="form-row"><input id="md2-sp-fid" type="number" placeholder="' + esc(BN2 ? 'প্রিয় দলের ID' : 'Favourite ID') + '"><input id="md2-sp-runat" placeholder="2026-12-05 09:00:00"><button class="btn btn-primary" id="md2-sp-notify">' + esc(BN2 ? 'নোটিফাই শিডিউল' : 'Schedule notify') + '</button></div>'
      + '<h4>' + esc(BN2 ? 'নিজের খেলার ফলাফল' : 'Your own match results') + '</h4>'
      + '<div class="form-row"><select id="md2-sp-sport"><option>Cricket</option><option>Football</option><option>Badminton</option><option>Other</option></select><input id="md2-sp-t1" placeholder="Bangladesh"><input id="md2-sp-t2" placeholder="India"><input id="md2-sp-s1" type="number" placeholder="250"><input id="md2-sp-s2" type="number" placeholder="248"><input id="md2-sp-date" type="date"><button class="btn btn-primary" id="md2-sp-res-add">' + esc(BN2 ? 'যোগ করুন' : 'Add') + '</button> <button class="btn btn-sm btn-outline" id="md2-sp-res-list">' + esc(BN2 ? 'ফলাফল দেখুন' : 'Show results') + '</button></div><div id="md2-sp-res-out"></div>'
      + '<div class="crd-band"><h2>' + esc(BN2 ? 'অডিওবুক — চিহ্ন ও আপলোড' : 'Audiobooks — marks & upload') + '</h2></div>'
      + '<div class="form-row"><input id="md2-ab-id" type="number" placeholder="' + esc(BN2 ? 'অডিওবুক ID' : 'Audiobook ID') + '"><input id="md2-ab-min" type="number" placeholder="45"><input id="md2-ab-label" placeholder="The clever jackal"><button class="btn btn-primary" id="md2-ab-mark">' + esc(BN2 ? 'চিহ্ন যোগ করুন' : 'Add mark') + '</button> <button class="btn btn-sm btn-outline" id="md2-ab-marks">' + esc(BN2 ? 'চিহ্ন দেখুন' : 'Show marks') + '</button></div><div id="md2-ab-out"></div>'
      + '<div class="form-row"><div class="file-picker"><input type="file" id="md2-ab-file" accept="audio/*"><label class="btn btn-outline" for="md2-ab-file">📎 ফাইল বেছে নিন</label><span class="file-picker-name" id="md2-ab-file-name">কোনো ফাইল বেছে নেওয়া হয়নি</span></div><button class="btn btn-primary" id="md2-ab-up">' + esc(BN2 ? 'আপলোড করুন' : 'Upload') + '</button> <button class="btn btn-sm btn-outline" id="md2-ab-files">' + esc(BN2 ? 'ফাইল দেখুন' : 'Show files') + '</button></div><div id="md2-ab-file-out"></div>'
      + '<div class="crd-band"><h2>' + esc(BN2 ? 'অনুষ্ঠানের বোর্ড' : 'Events board') + '</h2></div>'
      + '<button class="btn btn-primary" id="md2-ev-go">' + esc(BN2 ? 'বোর্ড দেখুন' : 'Show board') + '</button><div id="md2-ev-out"></div></div>';
    view.appendChild(extra2);
    const q2 = (id) => extra2.querySelector(id);
    const errBox = (el, e) => { el.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; };
    q2('#md2-ps-go').addEventListener('click', async () => {
      if (!q2('#md2-ps-consent').checked) { toast(BN2 ? 'সম্মতি ছাড়া খোঁজা যাবে না।' : 'Consent is required.'); return; }
      try {
        const d = await api('/api/v2/media/privacy/self-search', { method: 'POST', body: JSON.stringify({ query: q2('#md2-ps-q').value, consent: true }) });
        q2('#md2-ps-out').innerHTML = '<p><b>' + (d.live_available ? (BN2 ? 'লাইভ খোঁজ' : 'Live search') : (BN2 ? 'লাইভ খোঁজ নেই — অফলাইন গাইড' : 'No live search — offline guide')) + '</b></p>' + (d.takedown_steps || []).map((s) => '<p>• ' + esc(s) + '</p>').join('') + (d.results ? '<p class="muted">' + esc(JSON.stringify(d.results).slice(0, 500)) + '</p>' : '');
      } catch (e) { errBox(q2('#md2-ps-out'), e); }
    });
    q2('#md2-ps-hist').addEventListener('click', async () => {
      try { const d = await api('/api/v2/media/privacy/searches'); q2('#md2-ps-out').innerHTML = (d.items || []).length ? (d.items || []).map((s) => '<p>• ' + esc(s.query || '') + ' <small class="muted">' + esc(s.created_at || '') + '</small></p>').join('') : K.empty('search', lt('noData'), '', 'slate'); } catch (e) { errBox(q2('#md2-ps-out'), e); }
    });
    q2('#md2-fc-go').addEventListener('click', async () => {
      try {
        const body = { filename: q2('#md2-fc-name').value };
        if (q2('#md2-fc-hex').value.trim()) body.first_bytes_hex = q2('#md2-fc-hex').value.trim();
        const d = await api('/api/v2/media/files/check', { method: 'POST', body: JSON.stringify(body) });
        q2('#md2-fc-out').innerHTML = '<p><b>' + esc(d.verdict || '') + '</b> · score ' + esc(String(d.score)) + (d.quarantined ? ' · ' + (BN2 ? 'কোয়ারেন্টাইনে গেছে' : 'quarantined') : '') + '</p><p class="muted">' + esc(d.reason || d.note_en || '') + '</p>';
      } catch (e) { errBox(q2('#md2-fc-out'), e); }
    });
    const loadQuarantine = async () => {
      try {
        const d = await api('/api/v2/media/quarantine');
        q2('#md2-fc-out').innerHTML = (d.items || []).length ? (d.items || []).map((x) => '<div class="crd-row">' + K.tile('shield', 'rose') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.filename || '') + '</div><div class="crd-row-s">' + esc(x.verdict || '') + ' · ' + esc(x.created_at || '') + '</div></div><div class="crd-row-side"><button class="btn btn-sm btn-outline" data-qrel="' + x.id + '">' + esc(BN2 ? 'ছেড়ে দিন' : 'Release') + '</button> <button class="btn btn-sm btn-danger" data-qdel="' + x.id + '">' + esc(BN2 ? 'মুছুন' : 'Delete') + '</button></div></div>').join('') : K.empty('shield', lt('noData'), '', 'rose');
        q2('#md2-fc-out').querySelectorAll('[data-qrel]').forEach((b) => b.addEventListener('click', async () => { try { await api('/api/v2/media/quarantine/' + b.getAttribute('data-qrel') + '/release', { method: 'POST', body: '{}' }); loadQuarantine(); } catch (e) { toast(e.message); } }));
        q2('#md2-fc-out').querySelectorAll('[data-qdel]').forEach((b) => b.addEventListener('click', async () => { if (!confirm(lt('del') + '?')) return; try { await api('/api/v2/media/quarantine/' + b.getAttribute('data-qdel') + '/delete', { method: 'POST', body: '{}' }); loadQuarantine(); } catch (e) { toast(e.message); } }));
      } catch (e) { errBox(q2('#md2-fc-out'), e); }
    };
    q2('#md2-fc-q').addEventListener('click', loadQuarantine);
    q2('#md2-wl-go').addEventListener('click', async () => {
      try {
        const d = await api('/api/v2/media/watchlist/pick?genre=' + encodeURIComponent(q2('#md2-wl-genre').value) + '&family=' + (q2('#md2-wl-fam').checked ? '1' : '0'));
        const p = d.pick;
        q2('#md2-wl-out').innerHTML = p ? '<p><b>' + esc(p.title || p.name || '') + '</b>' + (p.genre ? ' · ' + esc(p.genre) : '') + (p.tags ? '<br><small class="muted">' + esc((Array.isArray(p.tags) ? p.tags : [p.tags]).join(', ')) + '</small>' : '') + '</p>' : K.empty('video', lt('noData'), '', 'rose');
      } catch (e) { errBox(q2('#md2-wl-out'), e); }
    });
    q2('#md2-sp-go').addEventListener('click', async () => {
      try {
        const d = await api('/api/v2/media/sports/scores?league=' + encodeURIComponent(q2('#md2-sp-league').value) + '&season=' + encodeURIComponent(q2('#md2-sp-season').value) + '&team=' + encodeURIComponent(q2('#md2-sp-team').value));
        const list = d.scores || d.matches || d.items || [];
        q2('#md2-sp-out').innerHTML = (list.length ? list.map((m) => '<p><b>' + esc(m.home_team || m.team1 || '') + ' ' + esc(String(m.home_score ?? m.score1 ?? '')) + ' – ' + esc(String(m.away_score ?? m.score2 ?? '')) + ' ' + esc(m.away_team || m.team2 || '') + '</b> <small class="muted">' + esc(m.match_date || m.date || '') + '</small></p>').join('') : K.empty('star', lt('noData'), '', 'green')) + '<p class="muted">' + esc(d.note_en || d.live_note_en || '') + '</p>';
      } catch (e) { errBox(q2('#md2-sp-out'), e); }
    });
    q2('#md2-sp-lg').addEventListener('click', async () => {
      try { const d = await api('/api/v2/media/sports/leagues'); q2('#md2-sp-out').innerHTML = (d.leagues || d.items || []).map((l) => '<p>• <b>' + esc(l.code || l.id || '') + '</b> — ' + esc(l.name || '') + '</p>').join('') || K.empty('star', lt('noData'), '', 'green'); } catch (e) { errBox(q2('#md2-sp-out'), e); }
    });
    q2('#md2-sp-dg').addEventListener('click', async () => {
      try { const d = await api('/api/v2/media/sports/digest'); q2('#md2-sp-out').innerHTML = '<pre style="white-space:pre-wrap">' + esc(JSON.stringify(d.digest || d, null, 2)) + '</pre>'; } catch (e) { errBox(q2('#md2-sp-out'), e); }
    });
    const loadFavs = async () => {
      try {
        const d = await api('/api/v2/media/sports/favourites');
        q2('#md2-sp-fav-out').innerHTML = (d.items || d.favourites || []).length ? (d.items || d.favourites || []).map((f) => '<div class="crd-row">' + K.tile('star', 'gold') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(f.team || '') + '</div><div class="crd-row-s">' + esc(f.league || '') + ' · ' + esc(String(f.season || '')) + '</div></div><div class="crd-row-side"><button class="btn btn-sm btn-danger" data-favdel="' + f.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : K.empty('star', lt('noData'), '', 'gold');
        q2('#md2-sp-fav-out').querySelectorAll('[data-favdel]').forEach((b) => b.addEventListener('click', async () => { try { await api('/api/v2/media/sports/favourites/' + b.getAttribute('data-favdel'), { method: 'DELETE' }); loadFavs(); } catch (e) { toast(e.message); } }));
      } catch (e) { errBox(q2('#md2-sp-fav-out'), e); }
    };
    q2('#md2-sp-fav').addEventListener('click', async () => {
      try { await api('/api/v2/media/sports/favourites', { method: 'POST', body: JSON.stringify({ team: q2('#md2-sp-team2').value, league: q2('#md2-sp-lg2').value, season: Number(q2('#md2-sp-sn2').value) }) }); toast('OK'); loadFavs(); } catch (e) { toast(e.message); }
    });
    q2('#md2-sp-favs').addEventListener('click', loadFavs);
    q2('#md2-sp-notify').addEventListener('click', async () => {
      try { const d = await api('/api/v2/media/sports/notify', { method: 'POST', body: JSON.stringify({ favourite_id: Number(q2('#md2-sp-fid').value), run_at: q2('#md2-sp-runat').value, repeat: 'daily' }) }); toast('OK — job #' + (d.job_id || '')); } catch (e) { toast(e.message); }
    });
    q2('#md2-sp-res-add').addEventListener('click', async () => {
      try {
        await api('/api/v2/media/sports/results', { method: 'POST', body: JSON.stringify({ sport: q2('#md2-sp-sport').value, team1: q2('#md2-sp-t1').value, team2: q2('#md2-sp-t2').value, score1: Number(q2('#md2-sp-s1').value), score2: Number(q2('#md2-sp-s2').value), match_date: q2('#md2-sp-date').value }) });
        toast('OK');
      } catch (e) { toast(e.message); }
    });
    q2('#md2-sp-res-list').addEventListener('click', async () => {
      try { const d = await api('/api/v2/media/sports/results'); q2('#md2-sp-res-out').innerHTML = (d.items || []).length ? (d.items || []).map((r) => '<p><b>' + esc(r.team1 || '') + ' ' + esc(String(r.score1 ?? '')) + ' – ' + esc(String(r.score2 ?? '')) + ' ' + esc(r.team2 || '') + '</b> <small class="muted">' + esc(r.sport || '') + ' · ' + esc(r.match_date || '') + '</small></p>').join('') : K.empty('award', lt('noData'), '', 'gold'); } catch (e) { errBox(q2('#md2-sp-res-out'), e); }
    });
    const loadAbMarks = async () => {
      const id = q2('#md2-ab-id').value.trim();
      if (!id) { toast(BN2 ? 'অডিওবুক ID দিন' : 'Enter audiobook ID'); return; }
      try {
        const d = await api('/api/v2/media/audiobooks/' + id + '/marks');
        q2('#md2-ab-out').innerHTML = (d.items || d.marks || []).length ? (d.items || d.marks || []).map((m) => '<div class="crd-row">' + K.tile('mic', 'teal') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(String(m.at_min)) + ' min — ' + esc(m.label || '') + '</div></div><div class="crd-row-side"><button class="btn btn-sm btn-danger" data-markdel="' + m.id + '">' + esc(lt('del')) + '</button></div></div>').join('') : K.empty('mic', lt('noData'), '', 'teal');
        q2('#md2-ab-out').querySelectorAll('[data-markdel]').forEach((b) => b.addEventListener('click', async () => { try { await api('/api/v2/media/audiobooks/' + id + '/marks/' + b.getAttribute('data-markdel'), { method: 'DELETE' }); loadAbMarks(); } catch (e) { toast(e.message); } }));
      } catch (e) { errBox(q2('#md2-ab-out'), e); }
    };
    q2('#md2-ab-mark').addEventListener('click', async () => {
      const id = q2('#md2-ab-id').value.trim();
      if (!id) { toast(BN2 ? 'অডিওবুক ID দিন' : 'Enter audiobook ID'); return; }
      try { await api('/api/v2/media/audiobooks/' + id + '/marks', { method: 'POST', body: JSON.stringify({ at_min: Number(q2('#md2-ab-min').value), label: q2('#md2-ab-label').value }) }); toast('OK'); loadAbMarks(); } catch (e) { toast(e.message); }
    });
    q2('#md2-ab-marks').addEventListener('click', loadAbMarks);
    q2('#md2-ab-file').addEventListener('change', (e) => {
      const nm = q2('#md2-ab-file-name');
      const f = e.target.files[0];
      if (nm) { nm.textContent = f ? f.name : 'কোনো ফাইল বেছে নেওয়া হয়নি'; nm.classList.toggle('has-file', !!f); }
    });
    q2('#md2-ab-up').addEventListener('click', async () => {
      const id = q2('#md2-ab-id').value.trim();
      const f = q2('#md2-ab-file').files[0];
      if (!id) { toast(BN2 ? 'অডিওবুক ID দিন' : 'Enter audiobook ID'); return; }
      if (!f) { toast(BN2 ? 'ফাইল বেছে নিন' : 'Choose a file'); return; }
      const data = await new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = rej; r.readAsDataURL(f); });
      try {
        const d = await api('/api/v2/media/audiobooks/' + id + '/upload', { method: 'POST', body: JSON.stringify({ filename: f.name, data: data }) });
        q2('#md2-ab-file-out').innerHTML = '<p>OK — ' + esc(d.stored_url || '') + '</p>';
      } catch (e) { errBox(q2('#md2-ab-file-out'), e); }
    });
    q2('#md2-ab-files').addEventListener('click', async () => {
      const id = q2('#md2-ab-id').value.trim();
      if (!id) { toast(BN2 ? 'অডিওবুক ID দিন' : 'Enter audiobook ID'); return; }
      try { const d = await api('/api/v2/media/audiobooks/' + id + '/files'); q2('#md2-ab-file-out').innerHTML = (d.items || d.files || []).length ? (d.items || d.files || []).map((x) => '<p>• <a href="' + esc(x.url || x.stored_url || '#') + '" target="_blank">' + esc(x.filename || x.name || '') + '</a></p>').join('') : K.empty('folder', lt('noData'), '', 'sky'); } catch (e) { errBox(q2('#md2-ab-file-out'), e); }
    });
    q2('#md2-ev-go').addEventListener('click', async () => {
      try {
        const d = await api('/api/v2/media/events/board');
        const annual = d.annual_events || [];
        const yours = d.your_events || [];
        q2('#md2-ev-out').innerHTML = '<h4>' + esc(BN2 ? 'বার্ষিক অনুষ্ঠান' : 'Annual events') + '</h4>' + annual.map((x) => '<div class="crd-row">' + K.tile('flag', 'amber') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.name || x.title || '') + '</div><div class="crd-row-s">' + esc(x.date_text || x.event_date || '') + '</div></div><div class="crd-row-side"><button class="btn btn-sm btn-outline" data-evplan="' + x.id + '">' + esc(BN2 ? 'পরিকল্পনা' : 'Plan') + '</button></div></div>').join('')
          + '<h4>' + esc(BN2 ? 'আপনার অনুষ্ঠান' : 'Your events') + '</h4>' + (yours.length ? yours.map((x) => '<p>• <b>' + esc(x.name || x.title || '') + '</b> <small class="muted">' + esc(x.date_text || x.event_date || '') + '</small></p>').join('') : K.empty('gift', lt('noData'), '', 'rose'));
        q2('#md2-ev-out').querySelectorAll('[data-evplan]').forEach((b) => b.addEventListener('click', async () => {
          try { const r = await api('/api/v2/media/events/' + b.getAttribute('data-evplan') + '/plan', { method: 'POST', body: '{}' }); toast('OK — ' + (r.run_at || ('job #' + (r.job_id || '')))); } catch (e) { toast(e.message); }
        }));
      } catch (e) { errBox(q2('#md2-ev-out'), e); }
    });

  };
})();
