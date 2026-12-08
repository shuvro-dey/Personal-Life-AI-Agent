'use strict';
/* Storage (feature 632) — a Google-Drive-like personal drive inside the
   app. Files live on this device (uploads/files/) and are served by the
   local server, so saved files are reachable with NO internet and no
   cloud. The 5 GB quota is a soft display quota — the real limit is
   this device's free disk space (the UI says so).

   Security: sharing is friends-only and preview-gated — the share dialog
   shows exactly which file and which friend, and sharing only happens
   after an explicit confirm. HTML/SVG uploads never render inline. */
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["storage"] = {
  group_bn: "কাজ ও অভ্যাস", group_en: "Work & Productivity",
  title_bn: "স্টোরেজ", title_en: "Storage", icon: "▩",
  render: async function () {
    const L = {
      bn: {
        title: "স্টোরেজ", sub: "আপনার গুরুত্বপূর্ণ ফাইল, ছবি, গান — সব এক জায়গায়, আপনার নিজের ডিভাইসে।",
        localNote: "ফাইলগুলো আপনার নিজের ডিভাইসে সংরক্ষিত থাকে (কোনো ক্লাউড নয়) — তাই ইন্টারনেট না থাকলেও সেভ করা ফাইল খুলতে পারবেন। ৫ GB একটি নরম সীমা; আসল সীমা এই ডিভাইসের খালি জায়গা।",
        myDrive: "আমার ড্রাইভ", shared: "আমার সাথে শেয়ার করা", recent: "সাম্প্রতিক", starred: "তারকাচিহ্নিত", trash: "ট্র্যাশ", allFiles: "সব ফাইল",
        upload: "আপলোড করুন", newFolder: "নতুন ফোল্ডার", search: "ফাইল খুঁজুন…", sort: "সাজান", byDate: "তারিখ অনুযায়ী", byName: "নাম অনুযায়ী", bySize: "আকার অনুযায়ী",
        grid: "গ্রিড", list: "তালিকা", dropHere: "ফাইল এখানে ছেড়ে দিন — আপলোড হবে",
        folderName: "ফোল্ডারের নাম", create: "তৈরি করুন", cancel: "বাতিল", save: "সংরক্ষণ করুন",
        empty: "এখানে এখনো কিছু নেই — উপরে থেকে ফাইল আপলোড করুন বা ফোল্ডার বানান।",
        emptyTrash: "ট্র্যাশ খালি।", emptyShared: "কেউ এখনো আপনার সাথে কিছু শেয়ার করেনি।", emptySearch: "এই নামে কিছু পাওয়া যায়নি।",
        used: "ব্যবহৃত", of: "এর মধ্যে", quotaNote: "নরম সীমা — আসল সীমা এই ডিভাইসের খালি জায়গা।",
        details: "বিস্তারিত", download: "ডাউনলোড", preview: "প্রিভিউ", rename: "নাম বদলান", move: "সরান", star: "তারকা দিন", unstar: "তারকা সরান",
        trashIt: "ট্র্যাশে পাঠান", restore: "ফিরিয়ে আনুন", deleteForever: "চিরতরে মুছুন", share: "শেয়ার করুন",
        newName: "নতুন নাম", moveTo: "কোথায় সরাবেন", root: "মূল ফোল্ডার (রুট)",
        confirmDel: "এই ফাইলটি চিরতরে মুছে ফেলবেন? ফাইলটি ডিভাইস থেকেও মুছে যাবে।", confirmDelFolder: "এই ফোল্ডারটি মুছে ফেলবেন?",
        sharedWith: "শেয়ার করা হয়েছে", owner: "মালিক", type: "ধরন", size: "আকার", uploaded: "আপলোড হয়েছে", musicFile: "মিউজিকের ফাইল", readOnly: "শুধু দেখা যাবে — মিউজিক অ্যাপ থেকে পরিচালনা করুন",
        shareTitle: "শেয়ার করার আগে দেখে নিন", sharePreview: "আপনি এই ফাইলটি শেয়ার করতে যাচ্ছেন", shareWith: "যার সাথে শেয়ার হবে", shareConfirm: "হ্যাঁ, শেয়ার করুন", shareDone: "শেয়ার করা হয়েছে", unshare: "শেয়ার বন্ধ করুন", unshared: "শেয়ার বন্ধ হয়েছে",
        pickFriend: "বন্ধু বেছে নিন", noFriends: "শেয়ার করার মতো কোনো বন্ধু নেই — আগে বন্ধু যোগ করুন।",
        previewNA: "এই ধরনের ফাইলের প্রিভিউ দেখা যায় না — ডাউনলোড করে দেখুন।",
        uploading: "আপলোড হচ্ছে…", uploaded: "আপলোড সম্পূর্ণ হয়েছে", uploadFail: "আপলোড হয়নি", folderCreated: "ফোল্ডার তৈরি হয়েছে", renamed: "নাম বদলানো হয়েছে", moved: "সরানো হয়েছে", trashed: "ট্র্যাশে পাঠানো হয়েছে", restored: "ফিরিয়ে আনা হয়েছে", deleted: "চিরতরে মোছা হয়েছে",
        blocked: "এই ধরনের ফাইল সংরক্ষণ করা যায় না (এক্সিকিউটেবল ফাইল নিরাপত্তা ঝুঁকি)।",
        items: "টি ফাইল", folders: "টি ফোল্ডার", by: "দ্বারা", musicApp: "মিউজিক",
        open: "খুলুন", close: "বন্ধ করুন", loading: "লোড হচ্ছে…"
      },
      en: {
        title: "Storage", sub: "Your important files, photos, music — all in one place, on your own device.",
        localNote: "Files are stored on your own device (no cloud) — so saved files open even without internet. 5 GB is a soft limit; the real limit is this device's free space.",
        myDrive: "My Drive", shared: "Shared with me", recent: "Recent", starred: "Starred", trash: "Trash", allFiles: "All files",
        upload: "Upload", newFolder: "New folder", search: "Search files…", sort: "Sort", byDate: "By date", byName: "By name", bySize: "By size",
        grid: "Grid", list: "List", dropHere: "Drop files here to upload",
        folderName: "Folder name", create: "Create", cancel: "Cancel", save: "Save",
        empty: "Nothing here yet — upload a file or create a folder above.",
        emptyTrash: "Trash is empty.", emptyShared: "Nobody has shared anything with you yet.", emptySearch: "Nothing matches that name.",
        used: "Used", of: "of", quotaNote: "Soft limit — the real limit is this device's free space.",
        details: "Details", download: "Download", preview: "Preview", rename: "Rename", move: "Move", star: "Star", unstar: "Unstar",
        trashIt: "Move to trash", restore: "Restore", deleteForever: "Delete forever", share: "Share",
        newName: "New name", moveTo: "Move to", root: "Root folder",
        confirmDel: "Delete this file forever? It will also be removed from the device.", confirmDelFolder: "Delete this folder?",
        sharedWith: "Shared with", owner: "Owner", type: "Type", size: "Size", uploaded: "Uploaded", musicFile: "Music file", readOnly: "View only — manage it from the Music app",
        shareTitle: "Check before you share", sharePreview: "You are about to share this file", shareWith: "Sharing with", shareConfirm: "Yes, share it", shareDone: "Shared", unshare: "Stop sharing", unshared: "Sharing stopped",
        pickFriend: "Choose a friend", noFriends: "No friends to share with — add a friend first.",
        previewNA: "Preview is not available for this file type — download it to view.",
        uploading: "Uploading…", uploaded: "Upload complete", uploadFail: "Upload failed", folderCreated: "Folder created", renamed: "Renamed", moved: "Moved", trashed: "Moved to trash", restored: "Restored", deleted: "Deleted forever",
        blocked: "This kind of file cannot be stored (executable files are a security risk).",
        items: "files", folders: "folders", by: "by", musicApp: "Music",
        open: "Open", close: "Close", loading: "Loading…"
      }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    const view = document.querySelector('#view');
    if (!document.querySelector('#st-style')) {
      const st = document.createElement('style');
      st.id = 'st-style';
      st.textContent =
        '.st-wrap{display:flex;gap:18px;align-items:flex-start}'
        + '.st-side{flex:0 0 200px;position:sticky;top:76px}'
        + '.st-side .st-nav{display:flex;flex-direction:column;gap:4px;margin:8px 0 14px}'
        + '.st-side .st-nav button{text-align:left;padding:9px 12px;border:1px solid transparent;background:transparent;border-radius:10px;cursor:pointer;font:inherit;color:var(--text,#222)}'
        + '.st-side .st-nav button.active{background:var(--surface-muted,rgba(37,99,235,.10));border-color:var(--border,#E2E8F0);font-weight:700}'
        + '.st-side .st-nav button:hover{background:var(--surface-muted,rgba(37,99,235,.06))}'
        + '.st-usage{padding:12px;border:1px solid var(--border,#E2E8F0);border-radius:12px;background:var(--surface,#fff)}'
        + '.st-bar{height:8px;border-radius:99px;background:var(--surface-muted,#eee);overflow:hidden;margin:8px 0 6px}'
        + '.st-bar i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,#2563EB,#1D4ED8)}'
        + '.st-main{flex:1;min-width:0}'
        + '.st-drop{border:2px dashed var(--border,#ddd);border-radius:14px;padding:10px 14px;margin:10px 0;color:var(--muted,#666)}'
        + '.st-drop.over{border-color:#2563EB;background:rgba(37,99,235,.06)}'
        + '.st-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}'
        + '.st-card{border:1px solid var(--border,#E2E8F0);border-radius:14px;overflow:hidden;background:var(--surface,#fff);cursor:pointer;transition:transform .15s ease,box-shadow .15s ease}'
        + '.st-card:hover{transform:translateY(-2px);box-shadow:0 8px 22px rgba(0,0,0,.10)}'
        + '.st-thumb{height:110px;display:flex;align-items:center;justify-content:center;background:var(--surface-muted,#F1F5F9);font-size:2.2rem;position:relative}'
        + '.st-thumb img{width:100%;height:100%;object-fit:cover;display:block}'
        + '.st-thumb-ico{display:flex;align-items:center;justify-content:center}'
        + '.st-thumb-ico svg{display:block}'
        + '.st-type-chip{position:absolute;left:8px;bottom:8px;font-size:.66rem;font-weight:800;letter-spacing:.07em;padding:2px 8px;border-radius:99px;background:rgba(255,255,255,.88);box-shadow:0 1px 4px rgba(0,0,0,.18);text-transform:uppercase}'
        + '.st-ico svg{display:block}'
        + '.st-card .st-meta{padding:9px 10px}'
        + '.st-card .st-name{font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'
        + '.st-card .st-sub{font-size:.82rem;color:var(--muted,#666);margin-top:2px}'
        + '.st-row{display:flex;align-items:center;gap:10px;padding:10px 12px;border:1px solid var(--border,#E2E8F0);border-radius:12px;background:var(--surface,#fff);margin-bottom:8px;cursor:pointer}'
        + '.st-row:hover{box-shadow:0 4px 14px rgba(0,0,0,.07)}'
        + '.st-ico{width:38px;height:38px;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:1.25rem;background:var(--surface-muted,#F1F5F9);flex:0 0 auto}'
        + '.st-crumb{color:var(--muted,#666);cursor:pointer}.st-crumb:hover{text-decoration:underline}'
        + '.st-prog{height:6px;border-radius:99px;background:var(--surface-muted,#eee);overflow:hidden;margin-top:4px}'
        + '.st-prog i{display:block;height:100%;background:#2563EB}'
        + '.st-badge{display:inline-block;font-size:.75rem;padding:2px 8px;border-radius:99px;background:var(--surface-muted,#F1F5F9);color:var(--muted,#64748B);margin-left:6px}'
        + '.st-star{color:#D97706}'
        + '@media (max-width:700px){.st-wrap{flex-direction:column}.st-side{position:static;flex:none;width:100%}.st-side .st-nav{flex-direction:row;flex-wrap:wrap}.st-side .st-nav button{padding:7px 10px}}';
      document.head.appendChild(st);
    }

    const S = window.__ST__ = window.__ST__ || {
      view: 'drive', folderId: null, crumbs: [], q: '', sort: 'date',
      layout: 'grid', files: [], folders: [], usage: null, friends: null
    };
    const fmtSize = (n) => {
      n = Number(n) || 0;
      if (n < 1024) return n + ' B';
      if (n < 1024 * 1024) return (n / 1024).toFixed(1) + ' KB';
      if (n < 1024 * 1024 * 1024) return (n / 1048576).toFixed(1) + ' MB';
      return (n / 1073741824).toFixed(2) + ' GB';
    };
    const fmtDate = (s) => { try { return new Date((s || '').replace(' ', 'T')).toLocaleDateString(LANG === 'bn' ? 'bn-BD' : 'en-GB', { year: 'numeric', month: 'short', day: 'numeric' }); } catch (e) { return s || ''; } };
    /* Type tiles: a distinct inline-SVG icon per file type on its own soft
       tint (neutral/earth/slate — no blue fill), plus a chip showing the
       file's real extension. The tile says "a file of type X" — it never
       pretends to preview the file's contents. Real image thumbnails are
       untouched: the browser shows the image itself. */
    const TYPE_META = {
      image: { bg: '#E9F1E4', ink: '#2F5233', label: 'IMAGE' },
      audio: { bg: '#F4E7EF', ink: '#7A2E4F', label: 'AUDIO' },
      video: { bg: '#FBE9DC', ink: '#9A3412', label: 'VIDEO' },
      pdf: { bg: '#FBE7E2', ink: '#9B2C2C', label: 'PDF' },
      document: { bg: '#EFE7D6', ink: '#6B4F2A', label: 'DOC' },
      spreadsheet: { bg: '#DDF0E2', ink: '#166534', label: 'SHEET' },
      presentation: { bg: '#F3E8E2', ink: '#7C2D12', label: 'SLIDES' },
      text: { bg: '#EEF2F7', ink: '#475569', label: 'TEXT' },
      archive: { bg: '#E9E6E1', ink: '#44403C', label: 'ZIP' },
      file: { bg: '#F4F4F3', ink: '#57534E', label: 'FILE' },
      folder: { bg: '#FEF3C7', ink: '#92400E', label: 'FOLDER' }
    };
    const TYPE_ICONS = {
      image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.5-3.5L6 21"/>',
      audio: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
      video: '<rect x="2" y="2" width="20" height="20" rx="2"/><path d="M7 2v20M17 2v20M2 12h20M2 7h5M2 17h5M17 17h5M17 7h5"/>',
      pdf: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M9 13h6M9 17h6M9 9h2"/>',
      document: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M9 13h6M9 17h6"/>',
      spreadsheet: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M3 15h18M9 3v18M15 3v18"/>',
      presentation: '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/><path d="m10 7 5 3.5-5 3.5z"/>',
      text: '<path d="M4 6h16M4 12h16M4 18h10"/>',
      archive: '<path d="M21 8v13H3V8"/><path d="M1 3h22v5H1z"/><path d="M10 12h4"/>',
      file: '<path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M13 2v6h6"/>',
      folder: '<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>'
    };
    const extOf = (name) => {
      const parts = String(name || '').split('.');
      return parts.length > 1 ? parts[parts.length - 1].toLowerCase() : '';
    };
    /* Extension wins over the backend kind where it is more specific
       (spreadsheet / presentation live inside backend kind "document",
       CSV inside "text") — the tile then matches the real file. */
    const typeOf = (f, isFolder) => {
      if (isFolder) return 'folder';
      const ext = extOf(f.name);
      if (ext === 'xls' || ext === 'xlsx' || ext === 'csv' || ext === 'ods') return 'spreadsheet';
      if (ext === 'ppt' || ext === 'pptx' || ext === 'odp') return 'presentation';
      if (ext === 'doc' || ext === 'docx' || ext === 'odt' || ext === 'rtf') return 'document';
      const k = f.kind || 'file';
      return TYPE_META[k] ? k : 'file';
    };
    const typeSvg = (ty, size) => '<svg width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (TYPE_ICONS[ty] || TYPE_ICONS.file) + '</svg>';
    const chipLabel = (f, isFolder) => {
      if (isFolder) return 'FOLDER';
      const ext = extOf(f.name);
      if (ext) return ext.toUpperCase().slice(0, 5);
      return (TYPE_META[typeOf(f, false)] || TYPE_META.file).label;
    };

    async function loadUsage() {
      try { S.usage = await api('/api/v2/storage/usage'); } catch (e) { S.usage = null; }
    }
    async function loadView() {
      const box = document.querySelector('#st-items');
      if (box) box.innerHTML = '<p class="muted">' + esc(lt('loading')) + '</p>';
      try {
        if (S.view === 'shared') {
          const d = await api('/api/v2/storage/shared?limit=200');
          S.files = d.items || []; S.folders = [];
        } else if (S.view === 'all') {
          const d = await api('/api/v2/storage/all-files?limit=200');
          S.files = d.items || []; S.folders = [];
        } else {
          const params = new URLSearchParams({ limit: '200', sort: S.sort });
          if (S.q) params.set('q', S.q);
          if (S.view !== 'drive') params.set('view', S.view);
          else if (S.folderId) params.set('folder_id', String(S.folderId));
          const d = await api('/api/v2/storage/files?' + params.toString());
          S.files = d.items || [];
          const fd = await api('/api/v2/storage/folders?' + (S.q ? 'q=' + encodeURIComponent(S.q) : (S.folderId ? 'parent_id=' + S.folderId : '')));
          S.folders = S.view === 'drive' ? (fd.items || []) : [];
        }
      } catch (e) { if (box) showError(box, e.message); return; }
      renderItems();
    }
    function crumbsHtml() {
      if (S.view !== 'drive') return '';
      let h = '<span class="st-crumb" data-act="crumb" data-id="">' + esc(lt('myDrive')) + '</span>';
      S.crumbs.forEach((c) => { h += ' &nbsp;/&nbsp; <span class="st-crumb" data-act="crumb" data-id="' + c.id + '">' + esc(c.name) + '</span>'; });
      return '<div style="margin:6px 0 2px">' + h + '</div>';
    }
    function itemCard(f, isFolder) {
      const ty = typeOf(f, isFolder);
      const meta = TYPE_META[ty];
      const thumb = (!isFolder && f.kind === 'image')
        ? '<img src="' + esc(f.preview_url) + '" alt="" loading="lazy" onerror="this.style.display=\'none\'">'
        : '<span class="st-thumb-ico" aria-hidden="true">' + typeSvg(ty, 44) + '</span>'
        + '<span class="st-type-chip" style="color:' + meta.ink + '">' + esc(chipLabel(f, isFolder)) + '</span>';
      const sub = isFolder
        ? ((f.file_count || 0) + ' ' + esc(lt('items')))
        : fmtSize(f.size) + ' · ' + fmtDate(f.created_at) + (f.starred ? ' <span class="st-star">★</span>' : '') + (f.source === 'music' ? '<span class="st-badge">' + esc(lt('musicApp')) + '</span>' : '');
      return '<div class="st-card" data-act="' + (isFolder ? 'open-folder' : 'open-file') + '" data-id="' + f.id + '">'
        + '<div class="st-thumb" style="background:' + meta.bg + ';color:' + meta.ink + '">' + thumb + '</div>'
        + '<div class="st-meta"><div class="st-name">' + esc(f.name) + (isFolder ? ' <button type="button" class="st-menu-btn" data-act="folder-menu" data-id="' + f.id + '" aria-label="⋯">⋯</button>' : '') + '</div><div class="st-sub">' + sub + '</div></div></div>';
    }
    function itemRow(f, isFolder) {
      const ty = typeOf(f, isFolder);
      const meta = TYPE_META[ty];
      const sub = isFolder
        ? ((f.file_count || 0) + ' ' + esc(lt('items')))
        : fmtSize(f.size) + ' · ' + fmtDate(f.created_at) + (f.owner_name ? ' · ' + esc(lt('by')) + ' ' + esc(f.owner_name) : '') + (f.starred ? ' <span class="st-star">★</span>' : '') + (f.source === 'music' ? '<span class="st-badge">' + esc(lt('musicApp')) + '</span>' : '');
      return '<div class="st-row" data-act="' + (isFolder ? 'open-folder' : 'open-file') + '" data-id="' + f.id + '">'
        + '<span class="st-ico" style="background:' + meta.bg + ';color:' + meta.ink + '" aria-hidden="true">' + (isFolder ? typeSvg('folder', 20) : (f.kind === 'image' ? '<img src="' + esc(f.preview_url) + '" alt="" style="width:38px;height:38px;object-fit:cover;border-radius:8px" onerror="__ST__.imgFallback(this)">' : typeSvg(ty, 20))) + '</span>'
        + '<span style="min-width:0;flex:1"><span style="display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600">' + esc(f.name) + '</span><span class="muted" style="font-size:.85rem">' + sub + '</span></span>'
        + (isFolder ? '<button type="button" class="st-menu-btn" data-act="folder-menu" data-id="' + f.id + '" aria-label="⋯">⋯</button>' : '') + '</div>';
    }
    function renderItems() {
      const box = document.querySelector('#st-items');
      if (!box) return;
      const emptyKey = S.view === 'trash' ? 'emptyTrash' : S.view === 'shared' ? 'emptyShared' : (S.q ? 'emptySearch' : 'empty');
      if (!S.folders.length && !S.files.length) {
        box.innerHTML = '<div class="st-empty"><span class="st-empty-ico" aria-hidden="true"><svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.2 3.9A2 2 0 0 0 7.51 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/></svg></span><p>' + esc(lt(emptyKey)) + '</p></div>';
        return;
      }
      const fn = S.layout === 'grid' ? itemCard : itemRow;
      const wrap = S.layout === 'grid' ? 'st-grid' : '';
      box.innerHTML = '<div class="' + wrap + '">'
        + S.folders.map((f) => fn(f, true)).join('')
        + S.files.map((f) => fn(f, false)).join('') + '</div>';
    }
    function usageHtml() {
      if (!S.usage) return '';
      const pct = Math.min(100, (S.usage.used_bytes / S.usage.quota_bytes) * 100);
      return '<div class="st-usage"><div class="st-usage-head"><strong>' + esc(lt('used')) + ': ' + fmtSize(S.usage.used_bytes) + '</strong><span class="st-usage-pct">' + pct.toFixed(0) + '%</span></div>'
        + '<div class="st-bar"><i style="width:' + pct.toFixed(1) + '%"></i></div>'
        + '<div class="muted" style="font-size:.85rem">' + esc(lt('of')) + ' 5 GB · ' + esc(lt('quotaNote')) + '</div>'
        + (S.usage.music_bytes ? '<div class="muted" style="font-size:.85rem;margin-top:4px">' + esc(lt('musicApp')) + ': ' + fmtSize(S.usage.music_bytes) + '</div>' : '')
        + '</div>';
    }

    function renderShell() {
      view.innerHTML = '<div class="st-page"><div class="page-head"><h1>' + esc(lt('title')) + '</h1><p>' + esc(lt('sub')) + '</p></div>'
        + '<p class="muted st-local-note">' + esc(lt('localNote')) + '</p>'
        + '<div class="st-wrap"><aside class="st-side"><div class="st-nav">'
        + [['drive', 'myDrive', '📁'], ['shared', 'shared', '👥'], ['recent', 'recent', '🕐'], ['starred', 'starred', '★'], ['trash', 'trash', '🗑️'], ['all', 'allFiles', '▦']]
          .map(([v, k, ic]) => '<button type="button" data-act="view" data-id="' + v + '" class="' + (S.view === v ? 'active' : '') + '"><span class="st-nav-ico" aria-hidden="true">' + ic + '</span><span>' + esc(lt(k)) + '</span></button>').join('')
        + '</div>' + usageHtml() + '</aside>'
        + '<div class="st-main"><div class="st-toolbar">'
        + '<button type="button" class="btn btn-primary" data-act="upload-btn">⬆ ' + esc(lt('upload')) + '</button>'
        + '<button type="button" class="btn btn-outline" data-act="new-folder">📂 ' + esc(lt('newFolder')) + '</button>'
        + '<div class="st-search-wrap"><svg class="st-search-ico" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.8-3.8"/></svg><input id="st-q" class="st-search" type="search" placeholder="' + esc(lt('search')) + '" value="' + esc(S.q) + '" aria-label="' + esc(lt('search')) + '"></div>'
        + '<select id="st-sort" class="st-sort" aria-label="' + esc(lt('sort')) + '"><option value="date"' + (S.sort === 'date' ? ' selected' : '') + '>' + esc(lt('byDate')) + '</option>'
        + '<option value="name"' + (S.sort === 'name' ? ' selected' : '') + '>' + esc(lt('byName')) + '</option>'
        + '<option value="size"' + (S.sort === 'size' ? ' selected' : '') + '>' + esc(lt('bySize')) + '</option></select>'
        + '<div class="st-seg" role="group"><button type="button" class="st-seg-btn' + (S.layout === 'grid' ? ' active' : '') + '" data-act="layout-set" data-layout="grid">⊞ ' + esc(lt('grid')) + '</button><button type="button" class="st-seg-btn' + (S.layout === 'list' ? ' active' : '') + '" data-act="layout-set" data-layout="list">☰ ' + esc(lt('list')) + '</button></div>'
        + '</div>'
        + '<div id="st-drop" class="st-drop"><span class="st-drop-ico" aria-hidden="true"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="M12 12v9"/><path d="m16 16-4-4-4 4"/></svg></span><span>' + esc(lt('dropHere')) + '</span></div>'
        + '<div id="st-prog"></div>'
        + crumbsHtml()
        + '<div id="st-items" style="margin-top:10px"></div>'
        + '</div></div>'
        + '<input type="file" id="st-file" multiple hidden></div>';
      const q = document.querySelector('#st-q');
      let deb = null;
      q.addEventListener('input', () => { clearTimeout(deb); deb = setTimeout(() => { S.q = q.value.trim(); loadView(); }, 350); });
      document.querySelector('#st-sort').addEventListener('change', (e) => { S.sort = e.target.value; loadView(); });
      const drop = document.querySelector('#st-drop');
      ['dragover', 'dragenter'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add('over'); }));
      ['dragleave', 'drop'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove('over'); }));
      drop.addEventListener('drop', async (e) => { await ensureCsrf(); uploadFiles(e.dataTransfer.files); });
      document.querySelector('#st-file').addEventListener('change', async (e) => { await ensureCsrf(); uploadFiles(e.target.files); e.target.value = ''; });
      if (!view.__stBound) {
        view.__stBound = true;
        view.addEventListener('click', async (e) => {
          const el = e.target.closest('[data-act]');
          if (!el || !el.closest('.st-wrap')) return;
          const act = el.dataset.act, id = el.dataset.id;
          if (act === 'view') { S.view = id; S.folderId = null; S.crumbs = []; S.q = ''; renderShell(); loadView(); }
          else if (act === 'crumb') { navToCrumb(id === '' ? null : Number(id)); }
          else if (act === 'open-folder') { const f = S.folders.find((x) => String(x.id) === String(id)); if (f) { S.folderId = f.id; S.crumbs.push({ id: f.id, name: f.name }); renderShell(); loadView(); } }
          else if (act === 'folder-menu') { e.stopPropagation(); openFolderMenu(Number(id)); }
          else if (act === 'open-file') { openDetails(Number(id)); }
          else if (act === 'upload-btn') { await ensureCsrf(); document.querySelector('#st-file').click(); }
          else if (act === 'new-folder') { openNewFolder(); }
          else if (act === 'layout-set') { const nl = el.dataset.layout; if (nl && nl !== S.layout) { S.layout = nl; document.querySelectorAll('.st-seg-btn').forEach((b) => b.classList.toggle('active', b.dataset.layout === nl)); renderItems(); } }
        });
      }
    }
    function navToCrumb(id) {
      if (id === null) { S.folderId = null; S.crumbs = []; }
      else { const i = S.crumbs.findIndex((c) => c.id === id); S.folderId = id; S.crumbs = S.crumbs.slice(0, i + 1); }
      renderShell(); loadView();
    }
    async function refreshUsage() {
      await loadUsage();
      const u = document.querySelector('.st-usage');
      if (u) u.outerHTML = usageHtml();
    }
    function uploadFiles(fileList) {
      const files = Array.from(fileList || []);
      if (!files.length) return;
      const prog = document.querySelector('#st-prog');
      files.forEach((file) => {
        const row = document.createElement('div');
        row.innerHTML = '<div style="font-size:.9rem;margin-top:6px">' + esc(file.name) + ' — <span class="st-pct">0%</span></div><div class="st-prog"><i style="width:0%"></i></div>';
        prog.appendChild(row);
        const bar = row.querySelector('.st-prog i'), pct = row.querySelector('.st-pct');
        const fd = new FormData();
        fd.append('file', file);
        if (S.view === 'drive' && S.folderId) fd.append('folder_id', String(S.folderId));
        const xhr = new XMLHttpRequest();
        xhr.open('POST', '/api/v2/storage/upload', true);
        xhr.withCredentials = true;
        xhr.upload.onprogress = (e) => { if (e.lengthComputable) { const p = Math.round((e.loaded / e.total) * 100); bar.style.width = p + '%'; pct.textContent = p + '%'; } };
        xhr.onload = () => {
          let d = {}; try { d = JSON.parse(xhr.responseText || '{}'); } catch (e) { /* ignore */ }
          if (xhr.status === 201 || xhr.status === 200) { pct.textContent = '✓ ' + lt('uploaded'); setTimeout(() => row.remove(), 2500); loadView(); refreshUsage(); }
          else { pct.textContent = '✗ ' + (d.error || lt('uploadFail')); bar.style.background = '#b3261e'; }
        };
        xhr.onerror = () => { pct.textContent = '✗ ' + lt('uploadFail'); };
        xhr.setRequestHeader('X-CSRF-Token', (typeof csrfToken !== 'undefined' && csrfToken) || '');
        xhr.send(fd);
      });
    }
    function previewHtml(f) {
      if (f.kind === 'image') return '<img src="' + esc(f.preview_url) + '" alt="" style="max-width:100%;max-height:320px;border-radius:10px;display:block;margin:0 auto">';
      if (f.kind === 'audio') return '<audio controls src="' + esc(f.preview_url) + '" style="width:100%"></audio>';
      if (f.kind === 'video') return '<video controls src="' + esc(f.preview_url) + '" style="max-width:100%;max-height:320px;border-radius:10px;display:block;margin:0 auto"></video>';
      if (f.kind === 'pdf') return '<iframe src="' + esc(f.preview_url) + '" style="width:100%;height:320px;border:0;border-radius:10px"></iframe>';
      if (f.kind === 'text') return '<div id="st-textprev" class="muted">' + esc(lt('loading')) + '</div>';
      return '<p class="muted">' + esc(lt('previewNA')) + '</p>';
    }
    async function openDetails(id) {
      let f;
      try { f = (await api('/api/v2/storage/files/' + id)).file; }
      catch (e) { const m = S.files.find((x) => x.id === id); if (!m) { toast(e.message); return; } f = m; }
      const isOwner = !f.shared && f.source !== 'music';
      const inTrash = !!f.deleted_at;
      const ro = f.source === 'music' || f.read_only;
      let h = '<h3 style="margin-top:0">' + esc(f.name) + (f.starred ? ' <span class="st-star">★</span>' : '') + (ro ? '<span class="st-badge">' + esc(lt('musicFile')) + '</span>' : '') + '</h3>';
      if (ro) h += '<p class="muted" style="font-size:.9rem">' + esc(lt('readOnly')) + '</p>';
      if (['image', 'audio', 'video', 'pdf', 'text'].includes(f.kind)) h += '<div style="margin:10px 0">' + previewHtml(f) + '</div>';
      else h += '<p class="muted">' + esc(lt('previewNA')) + '</p>';
      h += '<table style="width:100%;font-size:.92rem"><tr><td class="muted">' + esc(lt('type')) + '</td><td>' + esc(f.mime || '') + '</td></tr>'
        + '<tr><td class="muted">' + esc(lt('size')) + '</td><td>' + fmtSize(f.size) + '</td></tr>'
        + '<tr><td class="muted">' + esc(lt('uploaded')) + '</td><td>' + esc(fmtDate(f.created_at)) + '</td></tr>'
        + (f.owner_name ? '<tr><td class="muted">' + esc(lt('owner')) + '</td><td>' + esc(f.owner_name) + '</td></tr>' : '')
        + '</table>';
      if (isOwner && f.shared_with && f.shared_with.length) {
        h += '<p style="margin:10px 0 4px"><strong>' + esc(lt('sharedWith')) + ':</strong> '
          + f.shared_with.map((u) => esc(u.name) + ' <a href="#" onclick="__ST__.unshare(' + f.id + ',' + u.id + ');return false" title="' + esc(lt('unshare')) + '">✕</a>').join(', ') + '</p>';
      }
      h += '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px">'
        + '<a class="btn btn-primary" href="' + esc(f.download_url) + '">' + esc(lt('download')) + '</a>';
      if (isOwner && !ro) {
        if (!inTrash) {
          h += '<button type="button" class="btn" onclick="__ST__.act(\'rename\',' + f.id + ')">' + esc(lt('rename')) + '</button>'
            + '<button type="button" class="btn" onclick="__ST__.act(\'move\',' + f.id + ')">' + esc(lt('move')) + '</button>'
            + '<button type="button" class="btn" onclick="__ST__.act(\'star\',' + f.id + ')">' + esc(f.starred ? lt('unstar') : lt('star')) + '</button>'
            + '<button type="button" class="btn" onclick="__ST__.act(\'share\',' + f.id + ')">' + esc(lt('share')) + '</button>'
            + '<button type="button" class="btn" onclick="__ST__.act(\'trash\',' + f.id + ')">' + esc(lt('trashIt')) + '</button>';
        } else {
          h += '<button type="button" class="btn" onclick="__ST__.act(\'restore\',' + f.id + ')">' + esc(lt('restore')) + '</button>'
            + '<button type="button" class="btn" onclick="__ST__.act(\'delete\',' + f.id + ')">' + esc(lt('deleteForever')) + '</button>';
        }
      }
      h += '<button type="button" class="btn btn-ghost" onclick="closeModal()">' + esc(lt('close')) + '</button></div>';
      openModal(h);
      if (f.kind === 'text') {
        const box = document.querySelector('#st-textprev');
        try {
          const r = await fetch(f.preview_url, { credentials: 'same-origin' });
          const txt = await r.text();
          if (box) box.innerHTML = '<pre style="white-space:pre-wrap;max-height:300px;overflow:auto;background:var(--surface-muted,#F8FAFF);padding:10px;border-radius:10px">' + esc(txt.slice(0, 20000)) + '</pre>';
        } catch (e) { if (box) box.textContent = lt('previewNA'); }
      }
    }
    function openNewFolder() {
      openModal('<h3 style="margin-top:0">' + esc(lt('newFolder')) + '</h3>'
        + '<label>' + esc(lt('folderName')) + '<input id="st-newfolder" class="st-input" type="text" maxlength="200"></label>'
        + '<div style="display:flex;gap:8px;margin-top:12px"><button type="button" class="btn btn-primary" onclick="__ST__.createFolder()">' + esc(lt('create')) + '</button>'
        + '<button type="button" class="btn btn-outline" onclick="closeModal()">' + esc(lt('cancel')) + '</button></div>');
      setTimeout(() => { const i = document.querySelector('#st-newfolder'); if (i) i.focus(); }, 50);
    }
    function openFolderMenu(id) {
      const f = S.folders.find((x) => x.id === id);
      if (!f) return;
      openModal('<h3 style="margin-top:0">' + esc(f.name) + '</h3>'
        + '<div style="display:flex;gap:8px;flex-wrap:wrap">'
        + '<button type="button" class="btn" onclick="__ST__.actFolder(\'rename\',' + f.id + ')">' + esc(lt('rename')) + '</button>'
        + '<button type="button" class="btn" onclick="__ST__.actFolder(\'move\',' + f.id + ')">' + esc(lt('move')) + '</button>'
        + '<button type="button" class="btn" onclick="__ST__.actFolder(\'delete\',' + f.id + ')">' + esc(lt('deleteForever')) + '</button>'
        + '<button type="button" class="btn btn-ghost" onclick="closeModal()">' + esc(lt('close')) + '</button></div>');
    }
    async function openShare(id) {
      let f;
      try { f = (await api('/api/v2/storage/files/' + id)).file; } catch (e) { toast(e.message); return; }
      if (S.friends === null) {
        try { S.friends = (await api('/api/friends')).friends || []; } catch (e) { S.friends = []; }
      }
      if (!S.friends.length) { openModal('<p>' + esc(lt('noFriends')) + '</p><button type="button" class="btn" onclick="closeModal()">' + esc(lt('close')) + '</button>'); return; }
      const opts = S.friends.map((u) => '<option value="' + u.id + '">' + esc(u.name) + '</option>').join('');
      openModal('<h3 style="margin-top:0">' + esc(lt('shareTitle')) + '</h3>'
        + '<div class="st-share-box">'
        + '<div><span class="muted">' + esc(lt('sharePreview')) + ':</span><br><strong>' + esc(f.name) + '</strong> <span class="muted">(' + fmtSize(f.size) + ')</span></div>'
        + '<div style="margin-top:8px"><span class="muted">' + esc(lt('shareWith')) + ':</span><br><strong id="st-share-friend">' + esc(S.friends[0].name) + '</strong></div>'
        + '<p class="muted" style="font-size:.85rem;margin:8px 0 0">' + esc(lt('share')) + ' — ' + esc(lt('preview')) + ': ' + esc(lt('download')) + '</p></div>'
        + '<label style="display:block;margin-top:12px">' + esc(lt('pickFriend')) + '<select id="st-share-friend-sel" class="st-select">' + opts + '</select></label>'
        + '<div style="display:flex;gap:8px;margin-top:12px"><button type="button" class="btn btn-primary" onclick="__ST__.shareConfirm(' + f.id + ')">' + esc(lt('shareConfirm')) + '</button>'
        + '<button type="button" class="btn btn-outline" onclick="closeModal()">' + esc(lt('cancel')) + '</button></div>');
      document.querySelector('#st-share-friend-sel').addEventListener('change', (e) => {
        const u = S.friends.find((x) => String(x.id) === e.target.value);
        const el = document.querySelector('#st-share-friend');
        if (u && el) el.textContent = u.name;
      });
    }

    /* ---- actions exposed to inline onclick handlers in modals ---- */
    /* Image-thumb fallback: if a stored image cannot load, swap the <img>
       for the image-type SVG (same tile, same tint) instead of a broken icon. */
    S.imgFallback = function (el) {
      if (!el || !el.parentNode) return;
      const holder = document.createElement('span');
      holder.innerHTML = typeSvg('image', 20);
      el.replaceWith(holder.firstChild);
    };
    S.act = async function (kind, id) {
      try {
        if (kind === 'rename') {
          const cur = (S.files.find((x) => x.id === id) || {}).name || '';
          openModal('<h3 style="margin-top:0">' + esc(lt('rename')) + '</h3>'
            + '<label>' + esc(lt('newName')) + '<input id="st-rename" class="st-input" type="text" maxlength="200" value="' + esc(cur) + '"></label>'
            + '<div style="display:flex;gap:8px;margin-top:12px"><button type="button" class="btn btn-primary" onclick="__ST__.doRename(' + id + ')">' + esc(lt('save')) + '</button>'
            + '<button type="button" class="btn btn-outline" onclick="closeModal()">' + esc(lt('cancel')) + '</button></div>');
          return;
        }
        if (kind === 'move') {
          const fd = await api('/api/v2/storage/folders?limit=200');
          const opts = '<option value="">' + esc(lt('root')) + '</option>' + (fd.items || []).map((f) => '<option value="' + f.id + '">' + esc(f.name) + '</option>').join('');
          openModal('<h3 style="margin-top:0">' + esc(lt('moveTo')) + '</h3>'
            + '<select id="st-move-to" class="st-select">' + opts + '</select>'
            + '<div style="display:flex;gap:8px;margin-top:12px"><button type="button" class="btn btn-primary" onclick="__ST__.doMove(' + id + ')">' + esc(lt('move')) + '</button>'
            + '<button type="button" class="btn btn-outline" onclick="closeModal()">' + esc(lt('cancel')) + '</button></div>');
          return;
        }
        if (kind === 'share') { openShare(id); return; }
        if (kind === 'star') { await api('/api/v2/storage/files/' + id + '/star', { method: 'POST', body: '{}' }); }
        else if (kind === 'trash') { await api('/api/v2/storage/files/' + id + '/trash', { method: 'POST', body: '{}' }); toast(lt('trashed')); }
        else if (kind === 'restore') { await api('/api/v2/storage/files/' + id + '/restore', { method: 'POST', body: '{}' }); toast(lt('restored')); }
        else if (kind === 'delete') {
          if (!window.confirm(lt('confirmDel'))) return;
          await api('/api/v2/storage/files/' + id, { method: 'DELETE' }); toast(lt('deleted'));
        }
        closeModal(); loadView(); refreshUsage();
      } catch (e) { toast(e.message); }
    };
    S.doRename = async function (id) {
      const v = (document.querySelector('#st-rename') || {}).value || '';
      try {
        await api('/api/v2/storage/files/' + id, { method: 'PUT', body: JSON.stringify({ name: v }) });
        toast(lt('renamed')); closeModal(); loadView();
      } catch (e) { toast(e.message); }
    };
    S.doMove = async function (id) {
      const sel = document.querySelector('#st-move-to');
      const v = sel && sel.value !== '' ? Number(sel.value) : null;
      try {
        await api('/api/v2/storage/files/' + id + '/move', { method: 'POST', body: JSON.stringify({ folder_id: v }) });
        toast(lt('moved')); closeModal(); loadView();
      } catch (e) { toast(e.message); }
    };
    S.shareConfirm = async function (id) {
      const sel = document.querySelector('#st-share-friend-sel');
      const uid = sel ? Number(sel.value) : 0;
      try {
        await api('/api/v2/storage/files/' + id + '/share', { method: 'POST', body: JSON.stringify({ user_id: uid }) });
        toast(lt('shareDone')); closeModal(); loadView();
      } catch (e) { toast(e.message); }
    };
    S.unshare = async function (fid, uid) {
      try {
        await api('/api/v2/storage/files/' + fid + '/share/' + uid, { method: 'DELETE' });
        toast(lt('unshared')); closeModal(); openDetails(fid);
      } catch (e) { toast(e.message); }
    };
    S.createFolder = async function () {
      const v = (document.querySelector('#st-newfolder') || {}).value || '';
      try {
        await api('/api/v2/storage/folders', { method: 'POST', body: JSON.stringify({ name: v, parent_id: S.view === 'drive' ? S.folderId : null }) });
        toast(lt('folderCreated')); closeModal(); loadView();
      } catch (e) { toast(e.message); }
    };
    S.actFolder = async function (kind, id) {
      try {
        if (kind === 'rename') {
          const cur = (S.folders.find((x) => x.id === id) || {}).name || '';
          openModal('<h3 style="margin-top:0">' + esc(lt('rename')) + '</h3>'
            + '<label>' + esc(lt('newName')) + '<input id="st-rename-f" class="st-input" type="text" maxlength="200" value="' + esc(cur) + '"></label>'
            + '<div style="display:flex;gap:8px;margin-top:12px"><button type="button" class="btn btn-primary" onclick="__ST__.doRenameFolder(' + id + ')">' + esc(lt('save')) + '</button>'
            + '<button type="button" class="btn btn-outline" onclick="closeModal()">' + esc(lt('cancel')) + '</button></div>');
          return;
        }
        if (kind === 'move') {
          const fd = await api('/api/v2/storage/folders?limit=200');
          const opts = '<option value="">' + esc(lt('root')) + '</option>' + (fd.items || []).filter((f) => f.id !== id).map((f) => '<option value="' + f.id + '">' + esc(f.name) + '</option>').join('');
          openModal('<h3 style="margin-top:0">' + esc(lt('moveTo')) + '</h3>'
            + '<select id="st-move-folder-to" class="st-select">' + opts + '</select>'
            + '<div style="display:flex;gap:8px;margin-top:12px"><button type="button" class="btn btn-primary" onclick="__ST__.doMoveFolder(' + id + ')">' + esc(lt('move')) + '</button>'
            + '<button type="button" class="btn btn-outline" onclick="closeModal()">' + esc(lt('cancel')) + '</button></div>');
          return;
        }
        if (kind === 'delete') {
          if (!window.confirm(lt('confirmDelFolder'))) return;
          await api('/api/v2/storage/folders/' + id, { method: 'DELETE' });
          toast(lt('deleted')); closeModal(); loadView();
        }
      } catch (e) { toast(e.message); }
    };
    S.doRenameFolder = async function (id) {
      const v = (document.querySelector('#st-rename-f') || {}).value || '';
      try {
        await api('/api/v2/storage/folders/' + id, { method: 'PUT', body: JSON.stringify({ name: v }) });
        toast(lt('renamed')); closeModal(); loadView();
      } catch (e) { toast(e.message); }
    };
    S.doMoveFolder = async function (id) {
      const sel = document.querySelector('#st-move-folder-to');
      const v = sel && sel.value !== '' ? Number(sel.value) : null;
      try {
        await api('/api/v2/storage/folders/' + id + '/move', { method: 'POST', body: JSON.stringify({ parent_id: v }) });
        toast(lt('moved')); closeModal(); loadView();
      } catch (e) { toast(e.message); }
    };

    await loadUsage();
    renderShell();
    await loadView();
  }
};
