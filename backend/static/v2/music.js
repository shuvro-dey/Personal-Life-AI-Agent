'use strict';
/* Music (feature 631) — your own songs, played offline.
   Files live on this device (uploads/music/) and are served by the local
   server, so saved songs play with NO internet. There is no ready-made
   song library — you upload your own music files (copyright + zero-API).

   Beat-reactive visuals: one AudioContext + AnalyserNode on the single
   <audio> element drives (a) a frequency-bar canvas, (b) a bass-driven
   glow aura behind the cover, (c) a background gradient that breathes
   with the beat. AudioContext is created/resumed inside the play gesture
   (autoplay policy). Player state lives on window.__MUSIC__ so the song
   keeps playing if you leave the page and come back. */
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["music"] = {
  group_bn: "বিনোদন", group_en: "Entertainment",
  title_bn: "মিউজিক", title_en: "Music", icon: "🎵",
  render: async function () {
    const L = {
      bn: {
        title: "মিউজিক", sub: "আপনার প্রিয় গান সেভ করুন — ইন্টারনেট ছাড়াই শুনুন।",
        offline: "অফলাইনেই চলবে: গানগুলো আপনার নিজের ডিভাইসে সংরক্ষিত থাকে, তাই ইন্টারনেট না থাকলেও সেভ করা গান বাজবে। কোনো রেডিমেড গানের তালিকা নেই — নিজের গানের ফাইল আপলোড করুন।",
        upload: "গান আপলোড করুন", uploadNote: "MP3 / WAV / OGG / M4A — প্রতিটি ফাইল সর্বোচ্চ ৫০ MB। শুধু আপনার নিজের গান।",
        songTitle: "গানের নাম", artist: "শিল্পী", album: "অ্যালবাম", chooseFile: "ফাইল বেছে নিন",
        uploading: "আপলোড হচ্ছে…", uploaded: "গান সংরক্ষণ হয়েছে", deleted: "গান মুছে ফেলা হয়েছে",
        search: "গান খুঁজুন…", all: "সব গান", fav: "প্রিয়", recent: "সাম্প্রতিক", most: "সবচেয়ে শোনা",
        none: "এখনো কোনো গান নেই — উপরে থেকে আপনার প্রথম গানটি আপলোড করুন।",
        noneSearch: "এই নামে কোনো গান পাওয়া যায়নি।",
        playlists: "প্লেলিস্ট", newPlaylist: "নতুন প্লেলিস্টের নাম", create: "তৈরি করুন",
        noPlaylists: "এখনো কোনো প্লেলিস্ট নেই — উপরে নাম লিখে তৈরি করুন।",
        playlistEmpty: "এই প্লেলিস্টে এখনো কোনো গান নেই।", addToPlaylist: "প্লেলিস্টে যোগ করুন",
        added: "প্লেলিস্টে যোগ হয়েছে", removed: "প্লেলিস্ট থেকে সরানো হয়েছে",
        plays: "বার শোনা হয়েছে", unknown: "অজানা শিল্পী", noTitle: "নাম ছাড়া গান",
        nowPlaying: "এখন বাজছে", paused: "থামানো আছে", expand: "বড় করে দেখুন", close: "বন্ধ করুন",
        shuffle: "এলোমেলো", repeat: "পুনরাবৃত্তি", repeatOne: "একটিই বারবার", repeatAll: "সব বারবার",
        volume: "ভলিউম", confirmDel: "এই গানটি মুছে ফেলবেন? ফাইলটিও মুছে যাবে।",
        del: "মুছুন", cancel: "বাতিল", loading: "লোড হচ্ছে…", live: "লাইভ ভিজ্যুয়ালাইজার — বিটের সাথে আলো জ্বলছে",
        favOn: "প্রিয় থেকে সরান", favOff: "প্রিয় করুন",
        emptyNow: "এখনো কিছু বাজছে না", emptyHint: "নিচের তালিকা থেকে একটি গান বেছে শুনতে শুরু করুন।",
        discover: "আবিষ্কার করুন", discoverSub: "আপনার নিজের লাইব্রেরি থেকে — সাম্প্রতিক ও সবচেয়ে বেশি শোনা গান।",
        popular: "জনপ্রিয় গান", popularEmpty: "একটি গান শুনুন — আপনার চার্ট এখানে দেখা যাবে।"
      },
      en: {
        title: "Music", sub: "Save your favourite songs — listen even without internet.",
        offline: "Plays offline: songs are stored on your own device, so saved songs play with no internet. There is no ready-made song library — upload your own music files.",
        upload: "Upload a song", uploadNote: "MP3 / WAV / OGG / M4A — max 50 MB per file. Only your own songs.",
        songTitle: "Song title", artist: "Artist", album: "Album", chooseFile: "Choose file",
        uploading: "Uploading…", uploaded: "Song saved", deleted: "Song deleted",
        search: "Search songs…", all: "All songs", fav: "Favourites", recent: "Recently played", most: "Most played",
        none: "No songs yet — upload your first song above.",
        noneSearch: "No song matches that name.",
        playlists: "Playlists", newPlaylist: "New playlist name", create: "Create",
        noPlaylists: "No playlists yet — type a name above and create one.",
        playlistEmpty: "No songs in this playlist yet.", addToPlaylist: "Add to playlist",
        added: "Added to playlist", removed: "Removed from playlist",
        plays: "plays", unknown: "Unknown artist", noTitle: "Untitled song",
        nowPlaying: "Now playing", paused: "Paused", expand: "Full screen", close: "Close",
        shuffle: "Shuffle", repeat: "Repeat", repeatOne: "Repeat one", repeatAll: "Repeat all",
        volume: "Volume", confirmDel: "Delete this song? The file will be deleted too.",
        del: "Delete", cancel: "Cancel", loading: "Loading…", live: "Live visualizer — lights pulse with the beat",
        favOn: "Remove from favourites", favOff: "Add to favourites",
        emptyNow: "Nothing playing yet", emptyHint: "Pick a song from the list below to start listening.",
        discover: "Discover", discoverSub: "Fresh from your own library — your recent and most-played songs.",
        popular: "Popular tracks", popularEmpty: "Play a song and your chart will appear here."
      }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;
    const view = document.querySelector('#view');
    /* music-only styles (kept in this module so styles.css stays untouched) */
    if (!document.querySelector('#mu-style')) {
      const st = document.createElement('style');
      st.id = 'mu-style';
      st.textContent = '.mu-cover{display:flex;align-items:center;justify-content:center;color:#fff;font-weight:800;border-radius:12px;flex:0 0 auto;box-shadow:0 6px 18px rgba(0,0,0,.25);position:relative;overflow:hidden}'
        + '.mu-cover-note{position:absolute;right:-9%;bottom:-24%;transform:rotate(-8deg);pointer-events:none}'
        + '.mu-cover-init{position:relative;z-index:1;text-shadow:0 1px 8px rgba(0,0,0,.35)}'
        + '.mu-cover-empty{box-shadow:inset 0 0 0 1px rgba(255,255,255,.28),0 6px 18px rgba(0,0,0,.25)}'
        + '.mu-cover-empty svg{position:relative;z-index:1}'
        + '.mu-row.playing{background:var(--surface-muted,rgba(37,99,235,.08));border-radius:10px}'
        + '.mu-row.playing{background:var(--surface-muted,rgba(37,99,235,.08));border-radius:10px}'
        + '.mu-cover-slot:empty{display:none}'
        + '@media (max-width:560px){.mu-row{flex-wrap:wrap}.mu-row .grow{flex:1 1 calc(100% - 64px)}}'
        + '.mu-shuffle.active,.mu-repeat.active{background:var(--accent,#2563EB);color:#fff;border-color:var(--accent,#2563EB)}'
        + '.mu-seek,.mu-vol{accent-color:var(--accent,#2563EB)}'
        /* --- premium 3D dark-glass theme (music page only, 2026-12-03) --- */
        + '.mu-play-btn{width:56px;height:56px;border-radius:50%;font-size:20px;padding:0;display:inline-flex;align-items:center;justify-content:center;flex:0 0 auto}'
        + '.mu-page{position:relative;border-radius:28px;padding:22px;overflow:hidden;background:radial-gradient(900px 480px at 85% -10%,rgba(168,85,247,.45),transparent 60%),radial-gradient(700px 420px at -10% 30%,rgba(236,72,153,.32),transparent 60%),radial-gradient(800px 500px at 50% 115%,rgba(59,7,100,.8),transparent 65%),linear-gradient(160deg,#12081F,#0B0713 55%,#160A2E);border:1px solid rgba(255,255,255,.10);box-shadow:0 30px 60px rgba(0,0,0,.45)}'
        + '.mu-page h1{color:#fff;font-size:34px;letter-spacing:-.5px}'
        + '.mu-page h2{color:#fff}'
        + '.mu-page .muted{color:rgba(255,255,255,.62)}'
        + '.mu-page .card{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);border-radius:20px;backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);box-shadow:0 18px 40px rgba(0,0,0,.35),inset 0 1px 0 rgba(255,255,255,.10)}'
        + '.mu-page .card-ai{background:linear-gradient(135deg,rgba(168,85,247,.22),rgba(236,72,153,.14));border-color:rgba(216,180,254,.25)}'
        + '.mu-page .card-ai p{color:#EDE9FE}'
        + '.mu-page .tabs{background:rgba(0,0,0,.35);border-color:rgba(255,255,255,.12)}'
        + '.mu-page .field input{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.16);color:#fff;border-radius:12px}'
        + '.mu-page .field input::placeholder{color:rgba(255,255,255,.42)}'
        + '.mu-page .field label{color:rgba(255,255,255,.75)}'
        + '.mu-page .row-actions label{color:rgba(255,255,255,.8)}'
        + '.mu-page #mu-search.mu-pill-input,.mu-page #mu-pl-name.mu-pill-input{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.16);color:#fff}'
        + '.mu-page #mu-search.mu-pill-input::placeholder,.mu-page #mu-pl-name.mu-pill-input::placeholder{color:rgba(255,255,255,.42)}'
        + '.mu-page #mu-search.mu-pill-input:focus,.mu-page #mu-pl-name.mu-pill-input:focus{border-color:#C084FC;background:rgba(255,255,255,.12);box-shadow:0 0 0 3px rgba(168,85,247,.35)}'
        + '.mu-page .mu-search-wrap .mu-search-ico{color:rgba(255,255,255,.55)}'
        + '.mu-page .btn{background:rgba(255,255,255,.10);border:1px solid rgba(255,255,255,.16);color:#fff;border-radius:999px}'
        + '.mu-page .btn:hover{background:rgba(255,255,255,.18)}'
        + '.mu-page .btn-primary{background:linear-gradient(135deg,#8B5CF6,#D946EF);border:none;color:#fff;box-shadow:0 10px 24px rgba(168,85,247,.45)}'
        + '.mu-page .btn-outline{background:transparent;border:1px solid rgba(216,180,254,.45);color:#E9D5FF}'
        + '.mu-page .btn-danger{background:rgba(239,68,68,.85);border:none;color:#fff}'
        + '.mu-page .tabs .tab{background:rgba(255,255,255,.07);color:rgba(255,255,255,.75);border:1px solid rgba(255,255,255,.10)}'
        + '.mu-page .tabs .tab.active{background:linear-gradient(135deg,#8B5CF6,#D946EF);color:#fff;border:none;box-shadow:0 8px 20px rgba(168,85,247,.4)}'
        + '.mu-page .list-item{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);border-radius:16px;transition:transform .18s ease,background .18s ease,box-shadow .18s ease}'
        + '.mu-page .list-item:hover{background:rgba(255,255,255,.09);transform:translateY(-2px);box-shadow:0 12px 28px rgba(0,0,0,.35)}'
        + '.mu-page .list-item strong{color:#fff}'
        + '.mu-page .list-item .muted{color:rgba(255,255,255,.6)}'
        + '.mu-page .empty{color:rgba(255,255,255,.55)}'
        + '.mu-page .file-picker-name{color:rgba(255,255,255,.55)}'
        + '.mu-page .file-picker-name.has-file{color:#F0ABFC}'
        + '.mu-page .mu-empty{border-color:rgba(216,180,254,.3);background:rgba(255,255,255,.04);color:rgba(255,255,255,.65)}'
        + '.mu-page .mu-empty-ico{background:rgba(168,85,247,.25)}'
        + '.mu-page .mu-row.playing{background:linear-gradient(90deg,rgba(168,85,247,.30),rgba(236,72,153,.16));border-color:rgba(216,180,254,.35)}'
        + '.mu-page .mu-shuffle.active,.mu-page .mu-repeat.active{background:linear-gradient(135deg,#8B5CF6,#EC4899);color:#fff;border-color:transparent}'
        + '.mu-page .mu-seek,.mu-page .mu-vol{accent-color:#E879F9}'
        + '.mu-page .mu-cover{box-shadow:0 10px 24px rgba(0,0,0,.45)}'
        + '.mu-eyebrow{font-size:12px;letter-spacing:2px;text-transform:uppercase;color:#D8B4FE;font-weight:700;margin:0 0 4px}'
        + '.mu-hero{display:flex;gap:24px;align-items:center;flex-wrap:wrap;position:relative}'
        + '.mu-hero-info{flex:1;min-width:240px}'
        + '.mu-now-title-big{font-size:30px;line-height:1.15}'
        + '.mu-vinyl{position:relative;flex:0 0 auto}'
        + '.mu-vinyl-disc{border-radius:50%;position:relative;box-shadow:0 24px 48px rgba(0,0,0,.55),0 0 0 1px rgba(255,255,255,.08),0 0 60px rgba(168,85,247,.35);background:repeating-radial-gradient(circle at 50% 50%,#0A0A0F 0 2px,#1B1B24 2px 4px);animation:mu-spin 9s linear infinite;animation-play-state:paused}'
        + '.mu-vinyl-disc.spinning{animation-play-state:running}'
        + '.mu-vinyl-label{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);border-radius:50%;display:flex;align-items:center;justify-content:center;color:#fff;font-weight:800;box-shadow:0 0 0 3px rgba(0,0,0,.35),inset 0 0 0 1px rgba(255,255,255,.25);text-shadow:0 1px 8px rgba(0,0,0,.35)}'
        + '.mu-vinyl-hole{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);border-radius:50%;background:#0B0713;box-shadow:0 0 0 2px rgba(255,255,255,.35)}'
        + '.mu-tonearm{position:absolute;top:-4px;right:-2px;width:62px;height:9px;border-radius:6px;background:linear-gradient(90deg,#F3F4F6,#9CA3AF);transform:rotate(-34deg);transform-origin:88% 50%;transition:transform .6s ease;box-shadow:0 4px 10px rgba(0,0,0,.5);z-index:2}'
        + '.mu-tonearm.on{transform:rotate(6deg)}'
        + '@keyframes mu-spin{to{transform:rotate(360deg)}}'
        + '.mu-disc-scroll{display:flex;gap:14px;overflow-x:auto;padding:6px 2px 10px;scrollbar-width:thin}'
        + '.mu-disc-card{flex:0 0 172px;border-radius:18px;padding:12px;background:linear-gradient(160deg,rgba(255,255,255,.10),rgba(255,255,255,.03));border:1px solid rgba(255,255,255,.12);cursor:pointer;transition:transform .18s ease,box-shadow .18s ease}'
        + '.mu-disc-card:hover{transform:translateY(-4px) scale(1.02);box-shadow:0 16px 32px rgba(0,0,0,.45)}'
        + '.mu-disc-card strong{display:block;color:#fff;margin-top:10px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
        + '.mu-disc-card small{display:block;color:rgba(255,255,255,.6)}'
        + '.mu-disc-play{margin-top:10px;display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:700;color:#F0ABFC}'
        + '.mu-rank{font-size:26px;font-weight:800;min-width:42px;text-align:center;background:linear-gradient(135deg,#C084FC,#F472B6);-webkit-background-clip:text;background-clip:text;color:transparent}'
        + '.mu-pop-row .mu-fav{color:#F0ABFC}'
        + '#mu-full .btn-primary{background:linear-gradient(135deg,#8B5CF6,#EC4899);border:none;color:#fff;box-shadow:0 10px 24px rgba(168,85,247,.45)}'
        + '#mu-full .btn{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2);color:#fff}'
        + '#mu-full .mu-shuffle.active,#mu-full .mu-repeat.active{background:linear-gradient(135deg,#8B5CF6,#EC4899);color:#fff;border-color:transparent}'
        + '#mu-full .mu-seek{accent-color:#E879F9}';
      document.head.appendChild(st);
    }

    /* ---- persistent player state (survives leaving the page) ---- */
    const S = window.__MUSIC__ = window.__MUSIC__ || {
      audio: null, ctx: null, analyser: null, source: null,
      queue: [], qi: -1, current: null, shuffle: false, repeat: 'off',
      raf: 0, vizRunning: false
    };
    if (!S.audio) {
      S.audio = new Audio();
      S.audio.preload = 'metadata';
    }
    const audio = S.audio;

    const fmtTime = (s) => {
      if (!isFinite(s) || s == null) return '--:--';
      s = Math.max(0, Math.floor(s));
      return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
    };
    /* Designed unknown-art cover: no uploaded art exists for a user's own
       files, so the cover is honestly a placeholder — a per-title gradient
       from a tasteful earth/slate/plum/olive palette (never a rainbow, never
       blue-filled), a faint music-note watermark and the track initials.
       It must never be mistaken for real album art. */
    const GRADS = [
      ['#57534E', '#A8A29E'], ['#44403C', '#78716C'], ['#365314', '#65A30D'],
      ['#422006', '#A16207'], ['#431407', '#C2410C'], ['#3B0764', '#6B21A8'],
      ['#334155', '#64748B'], ['#1C1917', '#44403C'], ['#14532D', '#15803D'],
      ['#78350F', '#B45309'], ['#3F3F46', '#71717A'], ['#0C0A09', '#57534E']
    ];
    const gradFor = (str) => {
      let h = 0; const s = String(str || '?');
      for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
      return GRADS[h % GRADS.length];
    };
    const initials = (str) => {
      const w = String(str || '?').trim().split(/\s+/).filter(Boolean);
      return (w[0] || '?').slice(0, 1).toUpperCase() + (w[1] ? w[1].slice(0, 1).toUpperCase() : '');
    };
    const NOTE_PATHS = '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>';
    const coverHtml = (t, size) => {
      const g = gradFor(t.title || t.artist || '?');
      const ns = Math.round(size * 0.92);
      return '<div class="mu-cover" style="width:' + size + 'px;height:' + size + 'px;'
        + 'background:radial-gradient(circle at 28% 18%,rgba(255,255,255,.22),transparent 55%),linear-gradient(135deg,' + g[0] + ',' + g[1] + ');'
        + 'font-size:' + Math.round(size * 0.32) + 'px">'
        + '<svg class="mu-cover-note" width="' + ns + '" height="' + ns + '" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,.30)" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + NOTE_PATHS + '</svg>'
        + '<span class="mu-cover-init">' + esc(initials(t.title)) + '</span></div>';
    };
    /* Empty-player cover: same placeholder language, note large and centred,
       no initials — nothing is playing, so no track identity is implied. */
    const emptyCoverHtml = (size) => {
      const ns = Math.round(size * 0.55);
      return '<div class="mu-cover mu-cover-empty" style="width:' + size + 'px;height:' + size + 'px;'
        + 'background:radial-gradient(circle at 30% 20%,rgba(255,255,255,.20),transparent 55%),linear-gradient(135deg,#57534E,#A8A29E)">'
        + '<svg width="' + ns + '" height="' + ns + '" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,.75)" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + NOTE_PATHS + '</svg></div>';
    };
    /* Vinyl hero cover: a grooved record disc whose centre label carries the
       same honest placeholder gradient + initials as the square covers.
       The disc spins only while audio is actually playing (syncPlayer
       toggles .spinning); the tonearm swings in with it. */
    const vinylHtml = (t, size) => {
      const g = gradFor(t.title || t.artist || '?');
      const label = Math.round(size * 0.34);
      const hole = Math.max(8, Math.round(size * 0.045));
      return '<div class="mu-vinyl" style="width:' + size + 'px;height:' + size + 'px">'
        + '<div class="mu-vinyl-disc" style="width:' + size + 'px;height:' + size + 'px">'
        + '<div class="mu-vinyl-label" style="width:' + label + 'px;height:' + label + 'px;'
        + 'background:radial-gradient(circle at 30% 25%,rgba(255,255,255,.25),transparent 55%),linear-gradient(135deg,' + g[0] + ',' + g[1] + ');'
        + 'font-size:' + Math.round(label * 0.32) + 'px">' + esc(initials(t.title)) + '</div>'
        + '<div class="mu-vinyl-hole" style="width:' + hole + 'px;height:' + hole + 'px"></div></div>'
        + '<div class="mu-tonearm"></div></div>';
    };
    const emptyVinylHtml = (size) => {
      const label = Math.round(size * 0.34);
      const ns = Math.round(label * 0.55);
      return '<div class="mu-vinyl" style="width:' + size + 'px;height:' + size + 'px">'
        + '<div class="mu-vinyl-disc" style="width:' + size + 'px;height:' + size + 'px">'
        + '<div class="mu-vinyl-label" style="width:' + label + 'px;height:' + label + 'px;'
        + 'background:radial-gradient(circle at 30% 25%,rgba(255,255,255,.20),transparent 55%),linear-gradient(135deg,#57534E,#A8A29E)">'
        + '<svg width="' + ns + '" height="' + ns + '" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,.75)" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + NOTE_PATHS + '</svg></div>'
        + '<div class="mu-vinyl-hole" style="width:' + Math.max(8, Math.round(size * 0.045)) + 'px;height:' + Math.max(8, Math.round(size * 0.045)) + 'px"></div></div>'
        + '<div class="mu-tonearm"></div></div>';
    };
    /* Idle visualizer: gentle STATIC bars (deterministic, low, muted) shown
       only when nothing is playing — never animated, never a fake "live" show. */
    const drawIdleViz = () => {
      const heights = [0.16, 0.30, 0.22, 0.40, 0.28, 0.50, 0.36, 0.58, 0.42, 0.32, 0.48, 0.26, 0.38, 0.20, 0.34, 0.46, 0.28, 0.18, 0.42, 0.24, 0.36, 0.54, 0.30, 0.22];
      ['#mu-bars', '#mu-bars-full'].forEach((sel) => {
        const cv = document.querySelector(sel);
        if (!cv) return;
        const c2 = cv.getContext('2d');
        const W = cv.width, H = cv.height;
        c2.clearRect(0, 0, W, H);
        const n = heights.length, bw = W / n;
        for (let i = 0; i < n; i++) {
          const h = Math.max(3, heights[i] * H * 0.7);
          c2.fillStyle = (i % 6 === 2) ? 'rgba(216,180,254,.55)' : 'rgba(148,163,184,.45)';
          c2.fillRect(i * bw + 2, H - h, bw - 4, h);
        }
      });
    };

    view.innerHTML = '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>'
      + '<div class="card card-ai"><p style="margin:0">📶 ' + esc(lt('offline')) + '</p></div>'
      + '<p class="empty">' + esc(lt('loading')) + '</p>';

    let tracks = [], playlists = [];
    try {
      const d = await api('/api/v2/music/tracks?limit=200');
      tracks = d.items || [];
      playlists = (await api('/api/v2/music/playlists')).items || [];
    } catch (e) { view.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; return; }

    /* ---- audio graph: created once, resumed on the play gesture ---- */
    const ensureGraph = () => {
      if (!S.ctx) {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) return false;
        S.ctx = new AC();
        S.source = S.ctx.createMediaElementSource(audio);
        S.analyser = S.ctx.createAnalyser();
        S.analyser.fftSize = 256;
        S.analyser.smoothingTimeConstant = 0.82;
        S.source.connect(S.analyser);
        S.analyser.connect(S.ctx.destination);
        /* test hook: lets automated checks prove the analyser hears audio */
        window.__musicViz = { analyser: S.analyser, audio: audio, ctx: S.ctx };
      }
      if (S.ctx.state === 'suspended') S.ctx.resume();
      return true;
    };

    /* ---- visualizer: bars + bass glow + breathing background ---- */
    const drawViz = () => {
      const bars = document.querySelector('#mu-bars');
      const barsFull = document.querySelector('#mu-bars-full');
      const glow = document.querySelector('#mu-glow');
      const glowFull = document.querySelector('#mu-glow-full');
      const stage = document.querySelector('#mu-stage');
      const stageFull = document.querySelector('#mu-stage-full');
      if (!S.analyser || audio.paused) { S.vizRunning = false; return; }
      const freq = new Uint8Array(S.analyser.frequencyBinCount);
      S.analyser.getByteFrequencyData(freq);
      /* bass = lowest ~10 bins (≈ 20–250 Hz) — the beat lives here */
      let bass = 0; for (let i = 0; i < 10; i++) bass += freq[i];
      bass = Math.min(1, (bass / 10) / 200);
      const beat = 0.35 + 0.65 * bass;
      [bars, barsFull].forEach((cv) => {
        if (!cv) return;
        const ctx2 = cv.getContext('2d');
        const W = cv.width, H = cv.height;
        ctx2.clearRect(0, 0, W, H);
        const n = 48, bw = W / n;
        for (let i = 0; i < n; i++) {
          const v = freq[Math.floor(i * freq.length / n)] / 255;
          const h = Math.max(2, v * H);
          const g2 = ctx2.createLinearGradient(0, H, 0, H - h);
          g2.addColorStop(0, '#C084FC'); g2.addColorStop(1, '#EC4899');
          ctx2.fillStyle = g2;
          ctx2.fillRect(i * bw + 1, H - h, bw - 2, h);
        }
      });
      [glow, glowFull].forEach((g) => {
        if (!g) return;
        g.style.opacity = String(0.35 + 0.65 * bass);
        g.style.transform = 'translate(-50%,-50%) scale(' + (0.9 + 0.45 * bass).toFixed(3) + ')';
      });
      [stage, stageFull].forEach((st) => {
        if (!st) return;
        st.style.setProperty('--beat', beat.toFixed(3));
      });
      S.raf = requestAnimationFrame(drawViz);
    };
    const startViz = () => { if (!S.vizRunning && !audio.paused) { S.vizRunning = true; drawViz(); } };

    /* ---- playback ---- */
    const syncPlayer = () => {
      const t = S.current;
      document.querySelectorAll('.mu-now-title').forEach((el) => { el.textContent = t ? (t.title || lt('noTitle')) : lt('emptyNow'); });
      document.querySelectorAll('.mu-now-artist').forEach((el) => { el.textContent = t ? (t.artist || lt('unknown')) : lt('emptyHint'); });
      document.querySelectorAll('.mu-play-btn').forEach((b) => { b.textContent = audio.paused ? '▶' : '⏸'; });
      document.querySelectorAll('.mu-state').forEach((el) => { el.textContent = t ? (audio.paused ? lt('paused') : lt('nowPlaying')) : ''; });
      document.querySelectorAll('.mu-cover-slot').forEach((slot) => {
        const sz = slot.dataset.size ? Number(slot.dataset.size) : 56;
        slot.innerHTML = slot.dataset.vinyl
          ? (t ? vinylHtml(t, sz) : emptyVinylHtml(sz))
          : (t ? coverHtml(t, sz) : emptyCoverHtml(sz));
      });
      document.querySelectorAll('.mu-vinyl-disc').forEach((d) => d.classList.toggle('spinning', !!(t && !audio.paused)));
      document.querySelectorAll('.mu-tonearm').forEach((a) => a.classList.toggle('on', !!(t && !audio.paused)));
      if (!t) drawIdleViz();
      document.querySelectorAll('.mu-shuffle').forEach((b) => b.classList.toggle('active', S.shuffle));
      document.querySelectorAll('.mu-repeat').forEach((b) => {
        b.classList.toggle('active', S.repeat !== 'off');
        b.textContent = S.repeat === 'one' ? '🔂' : S.repeat === 'all' ? '🔁' : '↻';
        b.title = S.repeat === 'one' ? lt('repeatOne') : S.repeat === 'all' ? lt('repeatAll') : lt('repeat');
      });
      document.querySelectorAll('.mu-row').forEach((row) => {
        row.classList.toggle('playing', !!(t && Number(row.dataset.id) === t.id));
      });
    };
    const playTrack = async (track, queue) => {
      if (queue) { S.queue = queue; S.qi = queue.findIndex((x) => x.id === track.id); }
      S.current = track;
      ensureGraph();
      audio.src = track.stream_url;
      try { await audio.play(); } catch (e) { toast(e.message); }
      startViz();
      syncPlayer();
      try { await api('/api/v2/music/tracks/' + track.id + '/played', { method: 'POST', body: '{}' }); track.play_count = (track.play_count || 0) + 1; renderList(); renderCharts(); } catch (e) { /* play-count is best-effort */ }
    };
    const playNext = (dir) => {
      if (!S.queue.length || !S.current) return;
      if (S.shuffle) {
        let n; do { n = Math.floor(Math.random() * S.queue.length); } while (S.queue.length > 1 && n === S.qi);
        S.qi = n;
      } else {
        S.qi = (S.qi + dir + S.queue.length) % S.queue.length;
      }
      playTrack(S.queue[S.qi]);
    };
    /* audio listeners: register ONCE on the persistent element (render may run again) */
    if (!S.listeners) {
      S.listeners = true;
      audio.addEventListener('ended', () => {
        if (S.repeat === 'one') { audio.currentTime = 0; audio.play(); return; }
        if (S.repeat === 'all' || S.qi < S.queue.length - 1) playNext(1);
        else { audio.pause(); syncPlayer(); }
      });
      audio.addEventListener('play', () => { startViz(); syncPlayer(); });
      audio.addEventListener('pause', () => { syncPlayer(); });
      audio.addEventListener('loadedmetadata', async () => {
        document.querySelectorAll('.mu-total').forEach((el) => { el.textContent = fmtTime(audio.duration); });
        document.querySelectorAll('.mu-seek').forEach((el) => { el.max = Math.floor(audio.duration || 0); });
        if (S.current && (S.current.duration == null) && isFinite(audio.duration)) {
          try { await api('/api/v2/music/tracks/' + S.current.id + '/meta', { method: 'POST', body: JSON.stringify({ duration: audio.duration }) }); S.current.duration = audio.duration; } catch (e) { /* best-effort */ }
        }
      });
      audio.addEventListener('timeupdate', () => {
        document.querySelectorAll('.mu-cur').forEach((el) => { el.textContent = fmtTime(audio.currentTime); });
        document.querySelectorAll('.mu-seek').forEach((el) => { if (document.activeElement !== el) el.value = Math.floor(audio.currentTime || 0); });
      });
    }

    /* ---- page html ---- */
    let html = '<div class="mu-page"><h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>'
      + '<div class="card card-ai"><p style="margin:0">📶 ' + esc(lt('offline')) + '</p></div>';

    html += '<div class="card"><h2>' + esc(lt('upload')) + '</h2><p class="muted">' + esc(lt('uploadNote')) + '</p>'
      + '<div class="field-row"><div class="field"><label>' + esc(lt('songTitle')) + '</label><input id="mu-up-title"></div>'
      + '<div class="field"><label>' + esc(lt('artist')) + '</label><input id="mu-up-artist"></div>'
      + '<div class="field"><label>' + esc(lt('album')) + '</label><input id="mu-up-album"></div></div>'
      + '<div class="file-picker"><input id="mu-up-file" type="file" accept="audio/*,.mp3,.wav,.ogg,.m4a"><label class="btn btn-outline" for="mu-up-file">📎 ' + esc(lt('chooseFile')) + '</label><span class="file-picker-name" id="mu-up-file-name">কোনো ফাইল বেছে নেওয়া হয়নি</span></div>'
      + '<button class="btn btn-primary" id="mu-upload-btn">' + esc(lt('upload')) + '</button></div>';

    /* now-playing hero stage (beat-reactive vinyl + neon waveform) */
    html += '<div class="card" id="mu-stage" style="--beat:0.35;position:relative;overflow:hidden">'
      + '<div id="mu-glow" style="position:absolute;left:50%;top:42%;width:460px;height:460px;pointer-events:none;'
      + 'background:radial-gradient(circle,rgba(192,132,252,.55),rgba(217,70,239,.35) 45%,transparent 70%);'
      + 'transform:translate(-50%,-50%) scale(0.9);opacity:.4;filter:blur(10px);transition:transform .12s linear,opacity .12s linear"></div>'
      + '<div class="mu-hero">'
      + '<div class="mu-cover-slot" data-size="200" data-vinyl="1"></div>'
      + '<div class="mu-hero-info"><p class="mu-eyebrow">' + esc(lt('nowPlaying')) + '</p>'
      + '<h2 class="mu-now-title mu-now-title-big" style="margin:0">' + esc(lt('emptyNow')) + '</h2><p class="muted mu-now-artist">' + esc(lt('emptyHint')) + '</p>'
      + '<p class="muted"><span class="mu-state"></span> · <span class="mu-cur">--:--</span> / <span class="mu-total">--:--</span></p>'
      + '<input type="range" class="mu-seek" min="0" max="0" value="0" style="width:100%" aria-label="seek">'
      + '<div class="row-actions" style="margin-top:8px">'
      + '<button class="btn mu-prev">⏮</button><button class="btn btn-primary mu-play-btn">▶</button><button class="btn mu-next">⏭</button>'
      + '<button class="btn mu-shuffle" title="' + esc(lt('shuffle')) + '">🔀</button>'
      + '<button class="btn mu-repeat" title="' + esc(lt('repeat')) + '">↻</button>'
      + '<label style="display:inline-flex;align-items:center;gap:6px">' + esc(lt('volume')) + ' <input type="range" class="mu-vol" min="0" max="1" step="0.05" value="0.9" style="width:90px"></label>'
      + '<button class="btn btn-sm btn-outline mu-expand">' + esc(lt('expand')) + ' ⛶</button>'
      + '</div></div></div>'
      + '<canvas id="mu-bars" width="640" height="72" style="position:relative;width:100%;height:72px;margin-top:14px;border-radius:10px;background:rgba(0,0,0,.35);border:1px solid rgba(255,255,255,.08)"></canvas>'
      + '<p class="muted" style="position:relative;margin:6px 0 0">✨ ' + esc(lt('live')) + '</p></div>';

    /* Discover — recent + most-played from the user's own library (no fake songs) */
    html += '<div class="card"><h2 style="margin-bottom:2px">' + esc(lt('discover')) + '</h2><p class="muted">' + esc(lt('discoverSub')) + '</p>'
      + '<div class="mu-disc-scroll" id="mu-discover-list"></div></div>';

    /* Ranked popular tracks — real play counts only */
    html += '<div class="card"><h2 style="margin-bottom:10px">' + esc(lt('popular')) + '</h2><div id="mu-popular-list"></div></div>';

    html += '<div class="card"><h2>' + esc(lt('all')) + '</h2>'
      + '<div class="field mu-search-wrap"><svg class="mu-search-ico" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.8-3.8"/></svg><input id="mu-search" class="mu-pill-input" placeholder="' + esc(lt('search')) + '"></div>'
      + '<div class="tabs" style="margin:10px 0">'
      + '<button class="tab active" data-tab="all">' + esc(lt('all')) + '</button>'
      + '<button class="tab" data-tab="fav">★ ' + esc(lt('fav')) + '</button>'
      + '<button class="tab" data-tab="recent">' + esc(lt('recent')) + '</button>'
      + '<button class="tab" data-tab="most">' + esc(lt('most')) + '</button></div>'
      + '<div id="mu-list"></div></div>';

    html += '<div class="card"><h2>' + esc(lt('playlists')) + '</h2>'
      + '<div class="field-row"><div class="field"><input id="mu-pl-name" class="mu-pill-input" placeholder="' + esc(lt('newPlaylist')) + '"></div>'
      + '<button class="btn btn-primary" id="mu-pl-create">' + esc(lt('create')) + '</button></div>'
      + '<div id="mu-pl-list"></div></div>';

    /* close .mu-page — the full-screen overlay must stay OUTSIDE it, or the
       page's backdrop-filter would trap its position:fixed layout */
    html += '</div>';

    /* full-screen player overlay */
    html += '<div id="mu-full" hidden style="position:fixed;inset:0;z-index:200;flex-direction:column;align-items:center;justify-content:center;gap:14px;padding:24px;'
      + 'background:radial-gradient(circle at 50% 28%,rgba(168,85,247,.45),transparent 55%),radial-gradient(circle at 82% 88%,rgba(236,72,153,.35),transparent 50%),linear-gradient(160deg,#150A26,#0B0713 60%,#1A0B2E);color:#fff">'
      + '<div id="mu-stage-full" style="--beat:0.35;position:relative;display:flex;flex-direction:column;align-items:center;gap:10px">'
      + '<div id="mu-glow-full" style="position:absolute;left:50%;top:38%;width:560px;height:560px;pointer-events:none;'
      + 'background:radial-gradient(circle,rgba(192,132,252,.6),rgba(217,70,239,.4) 45%,transparent 70%);'
      + 'transform:translate(-50%,-50%) scale(0.9);opacity:.4;filter:blur(12px);transition:transform .12s linear,opacity .12s linear"></div>'
      + '<div class="mu-cover-slot" data-size="220" data-vinyl="1" style="position:relative"></div>'
      + '<h2 class="mu-now-title" style="position:relative;margin:0;text-align:center">' + esc(lt('emptyNow')) + '</h2>'
      + '<p class="mu-now-artist" style="position:relative;opacity:.85;margin:0">' + esc(lt('emptyHint')) + '</p>'
      + '<p style="position:relative;opacity:.75;margin:0"><span class="mu-state"></span> · <span class="mu-cur">--:--</span> / <span class="mu-total">--:--</span></p></div>'
      + '<canvas id="mu-bars-full" width="640" height="110" style="width:min(640px,92vw);height:110px;border-radius:12px;background:rgba(255,255,255,.06)"></canvas>'
      + '<input type="range" class="mu-seek" min="0" max="0" value="0" style="width:min(640px,92vw)" aria-label="seek">'
      + '<div class="row-actions" style="justify-content:center">'
      + '<button class="btn mu-prev">⏮</button><button class="btn btn-primary mu-play-btn">▶</button><button class="btn mu-next">⏭</button>'
      + '<button class="btn mu-shuffle" title="' + esc(lt('shuffle')) + '">🔀</button>'
      + '<button class="btn mu-repeat" title="' + esc(lt('repeat')) + '">↻</button></div>'
      + '<button class="btn" id="mu-full-close">✕ ' + esc(lt('close')) + '</button></div>';

    view.innerHTML = html;
    /* full-screen overlay: hidden attribute vs flex display — keep display none until opened */
    document.querySelector('#mu-full').style.display = 'none';

    /* ---- library ---- */
    let tab = 'all';
    const visibleTracks = () => {
      const q = (document.querySelector('#mu-search').value || '').trim().toLowerCase();
      let list = tracks.slice();
      if (tab === 'fav') list = list.filter((t) => t.favorite);
      else if (tab === 'recent') list = list.filter((t) => t.last_played).sort((a, b) => String(b.last_played).localeCompare(String(a.last_played)));
      else if (tab === 'most') list = list.slice().sort((a, b) => (b.play_count || 0) - (a.play_count || 0));
      if (q) list = list.filter((t) => ((t.title || '') + ' ' + (t.artist || '') + ' ' + (t.album || '')).toLowerCase().includes(q));
      return list;
    };
    /* shared favourite toggle (library rows + ranked list) */
    const toggleFav = async (id) => {
      try {
        const d = await api('/api/v2/music/tracks/' + id + '/favorite', { method: 'POST', body: '{}' });
        const t = tracks.find((x) => x.id === d.track.id);
        if (t) t.favorite = d.track.favorite;
        renderList(); renderCharts();
      } catch (err) { toast(err.message); }
    };
    const renderList = () => {
      const el = document.querySelector('#mu-list');
      const list = visibleTracks();
      if (!list.length) { el.innerHTML = '<p class="empty">' + esc(tracks.length ? lt('noneSearch') : lt('none')) + '</p>'; return; }
      el.innerHTML = list.map((t) => '<div class="list-item mu-row" data-id="' + t.id + '">'
        + '<div style="flex:0 0 auto">' + coverHtml(t, 48) + '</div>'
        + '<div class="grow"><strong>' + esc(t.title || lt('noTitle')) + '</strong>'
        + '<br><small class="muted">' + esc(t.artist || lt('unknown')) + (t.album ? ' · ' + esc(t.album) : '')
        + ' · ' + fmtTime(t.duration) + ' · ' + (t.play_count || 0) + ' ' + esc(lt('plays')) + '</small></div>'
        + '<button class="btn btn-sm mu-fav" data-id="' + t.id + '" title="' + esc(t.favorite ? lt('favOn') : lt('favOff')) + '">' + (t.favorite ? '★' : '☆') + '</button>'
        + '<button class="btn btn-sm btn-primary mu-play" data-id="' + t.id + '">▶</button>'
        + '<button class="btn btn-sm mu-addpl" data-id="' + t.id + '">＋</button>'
        + '<button class="btn btn-sm btn-danger mu-del" data-id="' + t.id + '">' + esc(lt('del')) + '</button></div>').join('');
      syncPlayer();
    };
    const renderPlaylists = () => {
      const el = document.querySelector('#mu-pl-list');
      if (!playlists.length) { el.innerHTML = '<div class="mu-empty"><span class="mu-empty-ico" aria-hidden="true">🎵</span><p>' + esc(lt('noPlaylists')) + '</p></div>'; return; }
      el.innerHTML = playlists.map((p) => '<div class="list-item"><div class="grow"><strong>' + esc(p.name) + '</strong>'
        + '<br><small class="muted">' + (p.track_count || 0) + ' ' + esc(lt('all')) + '</small></div>'
        + '<button class="btn btn-sm mu-pl-open" data-id="' + p.id + '">' + esc(lt('playlists')) + '</button>'
        + '<button class="btn btn-sm btn-danger mu-pl-del" data-id="' + p.id + '">' + esc(lt('del')) + '</button></div>'
        + '<div id="mu-pl-' + p.id + '" style="width:100%"></div>').join('');
    };
    /* Discover strip + ranked Popular chart — built ONLY from the user's own
       uploaded songs (recent + most-played). No fake songs, no invented
       artists: an empty library shows the honest empty state. */
    const renderDiscover = () => {
      const el = document.querySelector('#mu-discover-list');
      if (!el) return;
      const recent = tracks.filter((t) => t.last_played).slice().sort((a, b) => String(b.last_played).localeCompare(String(a.last_played)));
      const most = tracks.slice().sort((a, b) => (b.play_count || 0) - (a.play_count || 0)).filter((t) => (t.play_count || 0) > 0);
      const seen = new Set(); const picks = [];
      recent.concat(most).forEach((t) => { if (!seen.has(t.id) && picks.length < 6) { seen.add(t.id); picks.push(t); } });
      if (!picks.length) { el.innerHTML = '<p class="empty">' + esc(lt('none')) + '</p>'; return; }
      el.innerHTML = picks.map((t) => '<div class="mu-disc-card" data-id="' + t.id + '">'
        + coverHtml(t, 144)
        + '<strong>' + esc(t.title || lt('noTitle')) + '</strong>'
        + '<small>' + esc(t.artist || lt('unknown')) + ' · ' + (t.play_count || 0) + ' ' + esc(lt('plays')) + '</small>'
        + '<span class="mu-disc-play">▶ ' + esc(lt('nowPlaying')) + '</span></div>').join('');
    };
    const renderPopular = () => {
      const el = document.querySelector('#mu-popular-list');
      if (!el) return;
      const top = tracks.slice().sort((a, b) => (b.play_count || 0) - (a.play_count || 0)).filter((t) => (t.play_count || 0) > 0).slice(0, 5);
      if (!top.length) { el.innerHTML = '<p class="empty">' + esc(lt('popularEmpty')) + '</p>'; return; }
      el.innerHTML = top.map((t, i) => '<div class="list-item mu-row mu-pop-row" data-id="' + t.id + '">'
        + '<div class="mu-rank">' + String(i + 1).padStart(2, '0') + '</div>'
        + '<div style="flex:0 0 auto">' + coverHtml(t, 48) + '</div>'
        + '<div class="grow"><strong>' + esc(t.title || lt('noTitle')) + '</strong>'
        + '<br><small class="muted">' + esc(t.artist || lt('unknown')) + (t.album ? ' · ' + esc(t.album) : '')
        + ' · ' + fmtTime(t.duration) + ' · ' + (t.play_count || 0) + ' ' + esc(lt('plays')) + '</small></div>'
        + '<button class="btn btn-sm mu-fav" data-id="' + t.id + '" title="' + esc(t.favorite ? lt('favOn') : lt('favOff')) + '">' + (t.favorite ? '★' : '☆') + '</button>'
        + '<button class="btn btn-sm btn-primary mu-play" data-id="' + t.id + '">▶</button></div>').join('');
      syncPlayer();
    };
    const renderCharts = () => { renderDiscover(); renderPopular(); };
    renderList(); renderPlaylists(); renderCharts();
    /* always sync: with nothing playing this fills the empty vinyl cover
       + idle visualizer instead of leaving the hero slot blank */
    syncPlayer();
    if (!audio.paused) startViz();

    /* ---- events ---- */
    document.querySelector('#mu-up-file').addEventListener('change', (e) => {
      const f = e.target.files[0];
      const nm = document.querySelector('#mu-up-file-name');
      if (nm) { nm.textContent = f ? f.name : 'কোনো ফাইল বেছে নেওয়া হয়নি'; nm.classList.toggle('has-file', !!f); }
    });
    document.querySelector('#mu-search').addEventListener('input', renderList);
    document.querySelectorAll('.tab[data-tab]').forEach((tb) => {
      tb.onclick = () => {
        document.querySelectorAll('.tab[data-tab]').forEach((x) => x.classList.remove('active'));
        tb.classList.add('active'); tab = tb.dataset.tab; renderList();
      };
    });
    document.querySelector('#mu-upload-btn').onclick = async () => {
      try {
        const f = document.querySelector('#mu-up-file').files[0];
        if (!f) { toast(lt('chooseFile')); return; }
        const btn = document.querySelector('#mu-upload-btn');
        btn.disabled = true; btn.textContent = lt('uploading');
        const fd = new FormData();
        fd.append('file', f);
        fd.append('title', document.querySelector('#mu-up-title').value || '');
        fd.append('artist', document.querySelector('#mu-up-artist').value || '');
        fd.append('album', document.querySelector('#mu-up-album').value || '');
        const d = await apiForm('/api/v2/music/upload', fd);
        tracks.unshift(d.track);
        toast(lt('uploaded')); renderList(); renderCharts();
        document.querySelector('#mu-up-title').value = '';
        document.querySelector('#mu-up-artist').value = '';
        document.querySelector('#mu-up-album').value = '';
        document.querySelector('#mu-up-file').value = '';
        const nm = document.querySelector('#mu-up-file-name');
        if (nm) { nm.textContent = 'কোনো ফাইল বেছে নেওয়া হয়নি'; nm.classList.remove('has-file'); }
      } catch (e) { toast(e.message); }
      finally { const b = document.querySelector('#mu-upload-btn'); b.disabled = false; b.textContent = lt('upload'); }
    };
    document.querySelector('#mu-pl-create').onclick = async () => {
      try {
        const name = document.querySelector('#mu-pl-name').value.trim();
        if (!name) return;
        const d = await api('/api/v2/music/playlists', { method: 'POST', body: JSON.stringify({ name }) });
        playlists.unshift(Object.assign(d.playlist, { track_count: 0 }));
        document.querySelector('#mu-pl-name').value = '';
        toast(lt('added')); renderPlaylists();
      } catch (e) { toast(e.message); }
    };
    const bindPlayerControls = (root) => {
      root.querySelectorAll('.mu-play-btn').forEach((b) => {
        b.onclick = async () => {
          if (!S.current) {
            const list = visibleTracks();
            if (!list.length) return;
            await playTrack(list[0], list);
            return;
          }
          ensureGraph();
          if (audio.paused) { try { await audio.play(); } catch (e) { toast(e.message); } }
          else audio.pause();
          syncPlayer();
        };
      });
      root.querySelectorAll('.mu-prev').forEach((b) => { b.onclick = () => playNext(-1); });
      root.querySelectorAll('.mu-next').forEach((b) => { b.onclick = () => playNext(1); });
      root.querySelectorAll('.mu-shuffle').forEach((b) => { b.onclick = () => { S.shuffle = !S.shuffle; syncPlayer(); }; });
      root.querySelectorAll('.mu-repeat').forEach((b) => {
        b.onclick = () => { S.repeat = S.repeat === 'off' ? 'all' : S.repeat === 'all' ? 'one' : 'off'; syncPlayer(); };
      });
      root.querySelectorAll('.mu-seek').forEach((el) => {
        el.addEventListener('input', () => { if (isFinite(audio.duration)) audio.currentTime = Number(el.value); });
      });
      root.querySelectorAll('.mu-vol').forEach((el) => {
        el.addEventListener('input', () => { audio.volume = Number(el.value); });
      });
    };
    bindPlayerControls(view);
    document.querySelector('.mu-expand').onclick = () => {
      const ov = document.querySelector('#mu-full');
      ov.hidden = false; ov.style.display = 'flex'; syncPlayer();
    };
    document.querySelector('#mu-full-close').onclick = () => {
      const ov = document.querySelector('#mu-full');
      ov.hidden = true; ov.style.display = 'none';
    };
    /* list delegation */
    document.querySelector('#mu-list').addEventListener('click', async (e) => {
      const playBtn = e.target.closest('.mu-play');
      const favBtn = e.target.closest('.mu-fav');
      const delBtn = e.target.closest('.mu-del');
      const addBtn = e.target.closest('.mu-addpl');
      if (playBtn) {
        const t = tracks.find((x) => x.id === Number(playBtn.dataset.id));
        if (t) await playTrack(t, visibleTracks());
      } else if (favBtn) {
        await toggleFav(Number(favBtn.dataset.id));
      } else if (delBtn) {
        if (!confirm(lt('confirmDel'))) return;
        try {
          await api('/api/v2/music/tracks/' + delBtn.dataset.id, { method: 'DELETE' });
          const id = Number(delBtn.dataset.id);
          tracks = tracks.filter((x) => x.id !== id);
          if (S.current && S.current.id === id) { audio.pause(); audio.removeAttribute('src'); S.current = null; S.queue = []; S.qi = -1; }
          toast(lt('deleted')); renderList(); renderCharts(); syncPlayer();
        } catch (err) { toast(err.message); }
      } else if (addBtn) {
        const tid = Number(addBtn.dataset.id);
        if (!playlists.length) { toast(lt('playlists')); return; }
        const names = playlists.map((p, i) => (i + 1) + '. ' + p.name).join('\n');
        const pick = prompt(lt('addToPlaylist') + ':\n' + names + '\n(1–' + playlists.length + ')');
        const idx = Number(pick) - 1;
        if (!playlists[idx]) return;
        try {
          await api('/api/v2/music/playlists/' + playlists[idx].id + '/tracks', { method: 'POST', body: JSON.stringify({ track_id: tid }) });
          playlists[idx].track_count = (playlists[idx].track_count || 0) + 1;
          toast(lt('added')); renderPlaylists();
        } catch (err) { toast(err.message); }
      }
    });
    /* Discover cards + ranked list delegation */
    document.querySelector('#mu-discover-list').addEventListener('click', async (e) => {
      const card = e.target.closest('.mu-disc-card');
      if (!card) return;
      const t = tracks.find((x) => x.id === Number(card.dataset.id));
      if (t) await playTrack(t, visibleTracks());
    });
    document.querySelector('#mu-popular-list').addEventListener('click', async (e) => {
      const playBtn = e.target.closest('.mu-play');
      const favBtn = e.target.closest('.mu-fav');
      if (playBtn) {
        const t = tracks.find((x) => x.id === Number(playBtn.dataset.id));
        if (t) await playTrack(t, visibleTracks());
      } else if (favBtn) {
        await toggleFav(Number(favBtn.dataset.id));
      }
    });
    /* playlist delegation */
    document.querySelector('#mu-pl-list').addEventListener('click', async (e) => {
      const openBtn = e.target.closest('.mu-pl-open');
      const delBtn = e.target.closest('.mu-pl-del');
      const playBtn = e.target.closest('.mu-pl-play');
      const rmBtn = e.target.closest('.mu-pl-rm');
      if (openBtn) {
        const pid = openBtn.dataset.id;
        const box = document.querySelector('#mu-pl-' + pid);
        if (box.dataset.open === '1') { box.innerHTML = ''; box.dataset.open = ''; return; }
        try {
          const d = await api('/api/v2/music/playlists/' + pid);
          const pl = d.playlist;
          box.dataset.open = '1';
          box.innerHTML = (pl.tracks || []).length ? pl.tracks.map((t) => '<div class="list-item mu-row" data-id="' + t.id + '">'
            + '<div style="flex:0 0 auto">' + coverHtml(t, 40) + '</div>'
            + '<div class="grow"><strong>' + esc(t.title || lt('noTitle')) + '</strong><br><small class="muted">' + esc(t.artist || lt('unknown')) + ' · ' + fmtTime(t.duration) + '</small></div>'
            + '<button class="btn btn-sm btn-primary mu-pl-play" data-id="' + t.id + '" data-pl="' + pid + '">▶</button>'
            + '<button class="btn btn-sm btn-danger mu-pl-rm" data-id="' + t.id + '" data-pl="' + pid + '">' + esc(lt('del')) + '</button></div>').join('')
            : '<p class="empty">' + esc(lt('playlistEmpty')) + '</p>';
        } catch (err) { toast(err.message); }
      } else if (delBtn) {
        if (!confirm(lt('confirmDel'))) return;
        try {
          await api('/api/v2/music/playlists/' + delBtn.dataset.id, { method: 'DELETE' });
          playlists = playlists.filter((p) => p.id !== Number(delBtn.dataset.id));
          renderPlaylists();
        } catch (err) { toast(err.message); }
      } else if (playBtn) {
        try {
          const d = await api('/api/v2/music/playlists/' + playBtn.dataset.pl);
          const list = d.playlist.tracks || [];
          const t = list.find((x) => x.id === Number(playBtn.dataset.id));
          if (t) await playTrack(t, list);
        } catch (err) { toast(err.message); }
      } else if (rmBtn) {
        try {
          await api('/api/v2/music/playlists/' + rmBtn.dataset.pl + '/tracks/' + rmBtn.dataset.id, { method: 'DELETE' });
          toast(lt('removed'));
          const box = document.querySelector('#mu-pl-' + rmBtn.dataset.pl);
          if (box) { box.dataset.open = ''; }
          const p = playlists.find((x) => x.id === Number(rmBtn.dataset.pl));
          if (p) p.track_count = Math.max(0, (p.track_count || 1) - 1);
          renderPlaylists();
        } catch (err) { toast(err.message); }
      }
    });
    /* stop the visualizer loop when leaving the page */
    window.addEventListener('hashchange', () => { if (S.raf) cancelAnimationFrame(S.raf); S.vizRunning = false; }, { once: true });
  }
};
