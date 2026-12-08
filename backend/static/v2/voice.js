'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["voice"] = {
  group_bn: "সহকারী", group_en: "Assistant",
  title_bn: "ভয়েস ও AI সহকারী", title_en: "Voice & AI Assistant", icon: "🎙",
  render: async function () {
    const L = {
      bn: { t: "ভয়েস ও AI সহকারী", sub: "মুখে বলুন বা লিখুন — AI উত্তর দেবে। ভয়েস শুধু আপনার ডিভাইসেই চলে; ওয়েক ওয়ার্ড শুধু এই পাতা খোলা থাকলে কাজ করে।",
        talk: "ভয়েসে বলুন", stop: "থামুন", lang: "ভয়েসের ভাষা", send: "পাঠান", typePh: "এখানে লিখুন…",
        heard: "শোনা গেল", notSupported: "এই ব্রাউজারে ভয়েস ইনপুট চলে না — লিখে বলুন। ভয়েস শুধু আপনার ডিভাইসেই চলে, কোনো রেকর্ডিং সার্ভারে যায় না।",
        listening: "শুনছি…", settings: "AI সেটিংস", replyLang: "উত্তরের ভাষা", voiceOn: "ভয়েস উত্তর চালু",
        detail: "উত্তরের বিস্তার", short: "সংক্ষিপ্ত", normal: "সাধারণ", detailed: "বিস্তারিত", save: "সংরক্ষণ করুন",
        groups: "AI যেসব গ্রুপে কাজ করবে (শুধু দেখা যাবে)", groupsNote: "বদলাতে গ্রুপ পাতায় যান — AI শুধু আপনার নাম দেওয়া গ্রুপেই কাজ করে।",
        history: "কথোপকথনের ইতিহাস", search: "খুঁজুন", filterIntent: "সব ধরন",
        briefing: "ব্রিফিং", getBriefing: "সকালের ব্রিফিং", getEvening: "সন্ধ্যার হিসাব", emergency: "জরুরি সাহায্য",
        emergencyNote: "জরুরি হলে ৯৯৯-এ কল করুন। বিস্তারিত জরুরি যোগাযোগ নিরাপত্তা পাতায়।",
        aiReply: "AI-এর উত্তর", empty: "কোনো তথ্য নেই।",
        prefs: "ভয়েস পছন্দ", rate: "বলার গতি", vlang: "ভয়েসের ভাষা", handsFree: "হ্যান্ডস-ফ্রি মোড (পাতা খোলা থাকলে নিজে শুনবে ও পড়ে শোনাবে)",
        wake: "ওয়েক ওয়ার্ড (যেমন: হেই বন্ধু) — শুধু এই পাতা খোলা থাকলে কাজ করে, ব্যাকগ্রাউন্ডে নয়",
        notes: "ভয়েস নোট / ভয়েসমেইল / কলের নোট", noteTitle: "শিরোনাম", noteText: "লেখা (ব্রাউজার শুনে লিখবে বা আপনি টাইপ করবেন)",
        kind: "ধরন", add: "যোগ করুন", extract: "কাজে বদলান (প্রিভিউ)", del: "মুছুন",
        memory: "আমার স্মৃতি (আপনি যা সেভ করতে বলেছেন)", factKey: "বিষয়", factVal: "তথ্য",
        summarize: "সারাংশ (পেস্ট করা লেখা)", sumPh: "চ্যাট বা কলের লেখা এখানে পেস্ট করুন…", sumChat: "চ্যাটের সারাংশ", sumCall: "কলের সারাংশ",
        mailSum: "ইমেইলের সারাংশ", getMailSum: "ইনবক্সের সারাংশ দেখুন",
        draft: "উত্তরের খসড়া (আপনার সুরে)", origPh: "মূল মেসেজ/ইমেইল…", tone: "সুর", makeDraft: "খসড়া বানান",
        translate: "অনুবাদ (ছোট শব্দকোষ — সব শব্দ অনুবাদ হবে না)", trPh: "বাংলা বা English লিখুন…", trBtn: "অনুবাদ করুন",
        notif: "নোটিফিকেশন ছাঁকনি", keyword: "শব্দ", priority: "অগ্রাধিকার", quiet: "চুপ সময় (HH:MM–HH:MM)",
        devices: "আমার ডিভাইস", devName: "ডিভাইসের নাম",
        offline: "অফলাইন", getPack: "অফলাইন প্যাক নিন", queue: "অফলাইনে করা কাজের সারি", syncNow: "এখন সিঙ্ক করুন",
        showTools: "অফলাইন টুল দেখুন", worksOff: "অফলাইনে চলে", needsNet: "ইন্টারনেট লাগে",
        queueAdd: "সারিতে যোগ করুন", queueAct: "কাজ (যেমন reminder)", queueText: "লেখা",
        kb: "ব্যক্তিগত জ্ঞানভান্ডার", kbTitle: "শিরোনাম", kbBody: "তথ্য", kbTags: "ট্যাগ",
        followups: "ফলো-আপ", who: "কে", promise: "প্রতিশ্রুতি", due: "তারিখ", done: "শেষ",
        diary: "ভয়েস ডায়েরি", mood: "মেজাজ", diarySum: "সপ্তাহের সারাংশ",
        schedule: "ভয়েসে সময়সূচি", schedPh: "যেমন: আগামীকাল বিকেল ৪টায় ডাক্তার",
        vsearch: "মুখে খোঁজা (সব জায়গায়)", commands: "ভয়েস কমান্ড", cmdPh: "যেমন: remind me to call mother tomorrow 9am",
        shortcuts: "শর্টকাট", phrase: "বাক্য", action: "কাজ",
        screened: "স্ক্রিন করা কল (হাতে লেখা লগ)", caller: "কে ফোন করেছে", reason: "কারণ", verdict: "সিদ্ধান্ত",
        previewNote: "প্রিভিউ: অনুমোদন ছাড়া কিছু হবে না — AI পাতায় গিয়ে অনুমোদন দিন।",
        upload: "অডিও ফাইল আপলোড (WAV/MP3/OGG/M4A, ২০ MB পর্যন্ত — সার্ভার নিজে লেখায় বদলাতে পারে না)" },
      en: { t: "Voice & AI Assistant", sub: "Speak or type — the AI will answer. Voice runs only on your device; the wake word only works while this page is open.",
        talk: "Speak", stop: "Stop", lang: "Voice language", send: "Send", typePh: "Type here…",
        heard: "Heard", notSupported: "Voice input is not supported in this browser — type instead. Voice runs only on your device; no recording is sent to any server.",
        listening: "Listening…", settings: "AI settings", replyLang: "Reply language", voiceOn: "Voice replies on",
        detail: "Reply detail", short: "Short", normal: "Normal", detailed: "Detailed", save: "Save",
        groups: "Groups the AI may work in (read-only)", groupsNote: "Change it on the Groups page — the AI only works in groups you named.",
        history: "Conversation history", search: "Search", filterIntent: "All intents",
        briefing: "Briefing", getBriefing: "Morning briefing", getEvening: "Evening recap", emergency: "Emergency help",
        emergencyNote: "In an emergency call 999. Full emergency contacts are on the Safety page.",
        aiReply: "AI reply", empty: "No data yet.",
        prefs: "Voice preferences", rate: "Speaking speed", vlang: "Voice language", handsFree: "Hands-free mode (listens & reads aloud while this page is open)",
        wake: "Wake word (e.g. hey friend) — only while this page is open, never in the background",
        notes: "Voice notes / voicemail / call notes", noteTitle: "Title", noteText: "Text (browser hears it, or type it)",
        kind: "Type", add: "Add", extract: "Turn into tasks (preview)", del: "Delete",
        memory: "My memory (only what you asked to save)", factKey: "Topic", factVal: "Fact",
        summarize: "Summarise (pasted text)", sumPh: "Paste chat or call text here…", sumChat: "Chat summary", sumCall: "Call summary",
        mailSum: "Email summary", getMailSum: "Show inbox summary",
        draft: "Draft reply (in your tone)", origPh: "Original message/email…", tone: "Tone", makeDraft: "Make draft",
        translate: "Translate (small dictionary — not every word will translate)", trPh: "Write Bangla or English…", trBtn: "Translate",
        notif: "Notification filter", keyword: "Keyword", priority: "Priority", quiet: "Quiet hours (HH:MM–HH:MM)",
        devices: "My devices", devName: "Device name",
        offline: "Offline", getPack: "Get offline pack", queue: "Offline queue", syncNow: "Sync now",
        showTools: "Show offline tools", worksOff: "Works offline", needsNet: "Needs internet",
        queueAdd: "Queue an action", queueAct: "Action (e.g. reminder)", queueText: "Text",
        kb: "Personal knowledge base", kbTitle: "Title", kbBody: "Fact", kbTags: "Tags",
        followups: "Follow-ups", who: "Who", promise: "Promise", due: "Due date", done: "Done",
        diary: "Voice diary", mood: "Mood", diarySum: "Week summary",
        schedule: "Voice scheduling", schedPh: "e.g. doctor tomorrow 4pm",
        vsearch: "Voice search (everywhere)", commands: "Voice commands", cmdPh: "e.g. remind me to call mother tomorrow 9am",
        shortcuts: "Shortcuts", phrase: "Phrase", action: "Action",
        screened: "Screened calls (manual log)", caller: "Caller", reason: "Reason", verdict: "Verdict",
        previewNote: "Preview: nothing happens without approval — approve it on the AI page.",
        upload: "Upload audio (WAV/MP3/OGG/M4A, up to 20 MB — the server cannot transcribe it itself)" }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;

    const K = window.__CARDKIT__ || null;
    const ckTile = (ic, tint, letter) => K ? K.tile(ic, tint, letter) : '<span class="crd-tile tint-' + (tint || 'slate') + '">' + esc(letter || '?') + '</span>';
    const ckChip = (t, kind) => K ? K.chip(t, kind) : '<span class="chip chip-' + (kind || 'neutral') + '">' + esc(t) + '</span>';
    const ckEmpty = (ic, text, cta, tint) => K ? K.empty(ic, text, cta, tint) : '<div class="crd-empty"><p>' + esc(text) + '</p>' + (cta || '') + '</div>';
    const ckHead = (ic, title, sub, count, tint) => K ? K.cardHead(ic, title, sub, count, tint) : '<div class="crd-head"><div class="crd-head-text"><h3 class="crd-title">' + esc(title) + '</h3>' + (sub ? '<div class="crd-sub">' + esc(sub) + '</div>' : '') + '</div>' + (count !== undefined && count !== null && count !== '' ? '<div class="crd-head-side"><span class="badge">' + esc(count) + '</span></div>' : '') + '</div>';
    const ckStat = (n, label, fmt, pre, suf) => K ? K.stat(n, label, fmt, pre, suf) : '<div class="crd-stat"><b>' + esc(String(n)) + '</b><span>' + esc(label) + '</span></div>';
    const ckRow = (inner, btns, ic, tint) => '<div class="crd-row">' + (ic ? ckTile(ic, tint || 'slate') : '') + '<div class="crd-row-main">' + inner + '</div>' + (btns ? '<div class="crd-row-side">' + btns + '</div>' : '') + '</div>';
    const crdOpen = (ic, title, sub, count, tint) => '<div class="crd">' + ckHead(ic, title, sub, count, tint) + '<div class="crd-body">';
    const crdClose = '</div></div>';
    const view = document.getElementById('view');
    let recog = null, listening = false, handsFreeRecog = null;
    function speak(text, prefs) {
      if (!window.speechSynthesis || !prefs) return;
      const u = new SpeechSynthesisUtterance(text);
      u.lang = prefs.voice_lang || 'bn-BD';
      u.rate = prefs.speech_rate || 1;
      window.speechSynthesis.speak(u);
    }
    async function load() {
      view.innerHTML = '<h1>' + esc(lt('t')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p><p class="empty">' + esc(t('loading')) + '</p>';
      const [settings, prefs, groups, hist, notes, memory, kb, followups, diary, devices, rules, shortcuts, commands] = await Promise.all([
        api('/api/v2/voice/settings'), api('/api/v2/voice/prefs'), api('/api/v2/voice/groups'),
        api('/api/v2/voice/history'), api('/api/v2/voice/notes'), api('/api/v2/voice/memory'),
        api('/api/v2/voice/kb'), api('/api/v2/voice/followups'), api('/api/v2/voice/diary'),
        api('/api/v2/voice/devices'), api('/api/v2/voice/notif-rules'),
        api('/api/v2/voice/shortcuts'), api('/api/v2/voice/commands')
      ]);
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      const s = settings.settings, p = prefs.prefs;
      let html = '<h1>' + esc(lt('t')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>'
        + '<div class="crd-stats">' + ckStat(notes.notes.length, lt('notes'), 'en') + ckStat(memory.memory.length, lt('memory'), 'en') + ckStat(hist.history.length, lt('history'), 'en') + ckStat(devices.devices.length, lt('devices'), 'en') + '</div>';
      // Talk / send
      html += crdOpen('mic', lt('talk'), null, null, 'teal') + ''
        + '<div class="field-row"><div class="field"><label>' + esc(lt('lang')) + '</label><select id="voice-lang"><option value="bn-BD">বাংলা (bn-BD)</option><option value="en-US">English (en-US)</option></select></div></div>'
        + (SR ? '<button class="btn btn-primary" id="btn-talk">' + esc(lt('talk')) + '</button> <span id="voice-status" class="muted"></span>'
          : '<p class="error-box">' + esc(lt('notSupported')) + '</p>')
        + '<div class="field" style="margin-top:12px"><label>' + esc(lt('typePh')) + '</label><textarea id="voice-text"></textarea></div>'
        + '<button class="btn btn-primary" id="btn-send">' + esc(lt('send')) + '</button> '
        + '<button class="btn btn-sm btn-outline" id="btn-cmd">' + esc(lt('commands')) + '</button>'
        + '<div id="voice-reply" style="margin-top:12px"></div>' + crdClose;
      // Briefings
      html += crdOpen('sun', lt('briefing'), null, null, 'amber') + '<button class="btn btn-sm btn-primary" id="btn-briefing">' + esc(lt('getBriefing')) + '</button> <button class="btn btn-sm btn-outline" id="btn-evening">' + esc(lt('getEvening')) + '</button><pre id="briefing-out" style="white-space:pre-wrap"></pre>' + crdClose;
      html += crdOpen('alert', lt('emergency'), null, null, 'rose') + '<p>' + esc(lt('emergencyNote')) + '</p><p><a class="btn btn-danger" href="tel:999">999 — ' + esc(LANG === 'bn' ? 'কল করুন' : 'Call') + '</a> <a class="btn btn-sm btn-outline" href="#/v2/safety">' + esc(LANG === 'bn' ? 'জরুরি যোগাযোগ' : 'Emergency contacts') + '</a></p>' + crdClose;
      // Settings + prefs
      html += crdOpen('settings', lt('settings'), null, null, 'slate') + '<form id="set-form">'
        + '<div class="field"><label>' + esc(lt('replyLang')) + '</label><select name="reply_lang"><option value="bn"' + (s.reply_lang === 'bn' ? ' selected' : '') + '>বাংলা</option><option value="en"' + (s.reply_lang === 'en' ? ' selected' : '') + '>English</option></select></div>'
        + '<div class="field"><label>' + esc(lt('detail')) + '</label><select name="detail_level">'
        + ['short', 'normal', 'detailed'].map((d) => '<option value="' + d + '"' + (s.detail_level === d ? ' selected' : '') + '>' + esc(lt(d)) + '</option>').join('') + '</select></div>'
        + '<label class="switch"><input type="checkbox" name="voice_enabled"' + (s.voice_enabled ? ' checked' : '') + '><span class="switch-track" aria-hidden="true"></span><span class="switch-label">' + esc(lt('voiceOn')) + '</span></label>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form>' + crdClose;
      html += crdOpen('sliders', lt('prefs'), null, null, 'teal') + '<form id="prefs-form">'
        + '<div class="field"><label>' + esc(lt('rate')) + ' (0.5–2)</label><input name="speech_rate" type="number" step="0.1" min="0.5" max="2" value="' + esc(String(p.speech_rate)) + '"></div>'
        + '<div class="field"><label>' + esc(lt('vlang')) + '</label><select name="voice_lang">' + ['bn-BD', 'en-US', 'bn-IN', 'en-GB'].map((v) => '<option value="' + v + '"' + (p.voice_lang === v ? ' selected' : '') + '>' + esc(v) + '</option>').join('') + '</select></div>'
        + '<div class="field"><label>' + esc(lt('wake')) + '</label><input name="wake_word" maxlength="50" value="' + esc(p.wake_word || '') + '" placeholder="হেই বন্ধু"></div>'
        + '<label class="switch"><input type="checkbox" name="hands_free"' + (p.hands_free ? ' checked' : '') + '><span class="switch-track" aria-hidden="true"></span><span class="switch-label">' + esc(lt('handsFree')) + '</span></label>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('save')) + '</button></form>' + crdClose;
      // Notes
      html += crdOpen('mic', lt('notes'), null, notes.notes.length, 'sky') + '<form id="note-form"><div class="field-row">'
        + '<div class="field"><label>' + esc(lt('kind')) + '</label><select name="kind"><option value="note">note</option><option value="voicemail">voicemail</option><option value="call">call</option></select></div>'
        + '<div class="field"><label>' + esc(lt('noteTitle')) + '</label><input name="title" maxlength="200"></div></div>'
        + '<div class="field"><label>' + esc(lt('noteText')) + '</label><textarea name="transcript" required></textarea></div>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('add')) + '</button></form>'
        + '<p class="muted">' + esc(lt('upload')) + '</p><div class="file-picker"><input type="file" id="note-audio" accept="audio/*"><label class="btn btn-outline" for="note-audio">📎 ' + esc(lt('upload').split('(')[0].trim()) + '</label><span class="file-picker-name">' + esc(LANG === 'bn' ? 'কোনো ফাইল বেছে নেওয়া হয়নি' : 'No file chosen') + '</span></div> <button class="btn btn-sm btn-primary" id="btn-upload">' + esc(lt('upload').split('(')[0]) + '</button>'
        + '<div id="notes-out">' + (notes.notes.length ? notes.notes.map((n) => ckRow('<div class="crd-row-t">' + esc(n.title || n.kind) + '</div><div class="crd-row-s">' + esc((n.transcript || '').slice(0, 120)) + '</div><div class="crd-chips">' + ckChip(n.kind, 'info') + '</div>', '<button class="btn btn-sm btn-outline" data-extract="' + n.id + '">' + esc(lt('extract')) + '</button> <button class="btn btn-sm btn-danger" data-del-note="' + n.id + '">' + esc(lt('del')) + '</button>', 'doc', 'sky')).join('') : ckEmpty('doc', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" data-empty-focus="#note-form input[name=title]">' + esc(lt('add')) + '</button>', 'sky')) + '</div><div id="extract-out"></div>' + crdClose;
      // Memory
      html += crdOpen('book', lt('memory'), null, memory.memory.length, 'amber') + '<form id="mem-form"><div class="field-row">'
        + '<div class="field"><label>' + esc(lt('factKey')) + '</label><input name="fact_key" required maxlength="200"></div>'
        + '<div class="field"><label>' + esc(lt('factVal')) + '</label><input name="fact_value" required maxlength="1000"></div></div>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('add')) + '</button></form>'
        + (memory.memory.length ? memory.memory.map((m) => ckRow('<div class="crd-row-t">' + esc(m.fact_key) + '</div><div class="crd-row-s">' + esc(m.fact_value) + '</div>', '<button class="btn btn-sm btn-danger" data-del-mem="' + m.id + '">' + esc(lt('del')) + '</button>', 'star', 'amber')).join('') : ckEmpty('star', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" data-empty-focus="#mem-form input[name=fact_key]">' + esc(lt('add')) + '</button>', 'amber')) + crdClose;
      // Summarise + mail summary + draft + translate
      html += crdOpen('doc', lt('summarize'), null, null, 'slate') + '<div class="field"><label>' + esc(lt('sumPh')) + '</label><textarea id="sum-text" placeholder="' + esc(lt('sumPh')) + '"></textarea></div>'
        + '<button class="btn btn-sm btn-primary" id="btn-sum-chat">' + esc(lt('sumChat')) + '</button> <button class="btn btn-sm btn-outline" id="btn-sum-call">' + esc(lt('sumCall')) + '</button> <button class="btn btn-sm btn-outline" id="btn-mail-sum">' + esc(lt('getMailSum')) + '</button><div id="sum-out"></div>' + crdClose;
      html += crdOpen('edit', lt('draft'), null, null, 'sky') + '<div class="field"><label>' + esc(lt('origPh')) + '</label><textarea id="draft-orig" placeholder="' + esc(lt('origPh')) + '"></textarea></div>'
        + '<div class="field"><label>' + esc(lt('tone')) + '</label><select id="draft-tone"><option value="friendly">friendly</option><option value="formal">formal</option><option value="family">family</option><option value="boss">boss</option></select></div>'
        + '<button class="btn btn-sm btn-primary" id="btn-draft">' + esc(lt('makeDraft')) + '</button><div id="draft-out"></div>' + crdClose;
      html += crdOpen('globe', lt('translate'), null, null, 'teal') + '<div class="field"><label>' + esc(lt('trPh')) + '</label><textarea id="tr-text" placeholder="' + esc(lt('trPh')) + '"></textarea></div>'
        + '<button class="btn btn-sm btn-primary" id="btn-tr">' + esc(lt('trBtn')) + '</button><div id="tr-out"></div>' + crdClose;
      // Notif rules + devices + offline
      html += crdOpen('bell', lt('notif'), null, rules.rules.length, 'amber') + '<form id="notif-form"><div class="field-row">'
        + '<div class="field"><label>' + esc(lt('keyword')) + '</label><input name="keyword" required maxlength="100"></div>'
        + '<div class="field"><label>' + esc(lt('priority')) + '</label><select name="priority"><option value="urgent">urgent</option><option value="important">important</option><option value="later">later</option></select></div></div>'
        + '<div class="field"><label>' + esc(lt('quiet')) + '</label><div class="form-row" style="margin-bottom:0"><input name="quiet_start" placeholder="22:00" style="flex:0 1 110px"><span class="muted">–</span><input name="quiet_end" placeholder="07:00" style="flex:0 1 110px"></div></div>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('add')) + '</button></form>'
        + (rules.rules.length ? rules.rules.map((r) => ckRow('<div class="crd-row-t">' + esc(r.keyword) + '</div><div class="crd-row-s">' + (r.quiet_start ? esc(r.quiet_start) + ' – ' + esc(r.quiet_end) : '') + '</div><div class="crd-chips">' + ckChip(r.priority, r.priority === 'urgent' ? 'danger' : r.priority === 'important' ? 'warn' : 'neutral') + '</div>', '<button class="btn btn-sm btn-danger" data-del-notif="' + r.id + '">' + esc(lt('del')) + '</button>', 'bell', 'amber')).join('') : ckEmpty('bell', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" data-empty-focus="#notif-form input[name=keyword]">' + esc(lt('add')) + '</button>', 'amber')) + crdClose;
      html += crdOpen('phone', lt('devices'), null, devices.devices.length, 'slate') + '<form id="dev-form"><div class="field-row">'
        + '<div class="field"><label>' + esc(lt('devName')) + '</label><input name="name" required maxlength="100"></div>'
        + '<div class="field"><label>' + esc(lt('kind')) + '</label><select name="kind"><option value="phone">phone</option><option value="laptop">laptop</option><option value="tablet">tablet</option><option value="watch">watch</option></select></div></div>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('add')) + '</button></form>'
        + (devices.devices.length ? devices.devices.map((d) => ckRow('<div class="crd-row-t">' + esc(d.name) + '</div><div class="crd-chips">' + ckChip(d.kind, 'info') + '</div>', '<button class="btn btn-sm btn-danger" data-del-dev="' + d.id + '">' + esc(lt('del')) + '</button>', 'phone', 'slate')).join('') : ckEmpty('phone', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" data-empty-focus="#dev-form input[name=name]">' + esc(lt('add')) + '</button>', 'slate')) + crdClose;
      html += crdOpen('cloud', lt('offline'), null, null, 'stone') + '<button class="btn btn-sm btn-outline" id="btn-tools">' + esc(lt('showTools')) + '</button> <button class="btn btn-sm btn-outline" id="btn-pack">' + esc(lt('getPack')) + '</button> <button class="btn btn-sm btn-primary" id="btn-sync">' + esc(lt('syncNow')) + '</button> <span id="tools-out" class="muted"></span><div id="tools-detail"></div><div class="field-row"><div class="field"><select id="off-act"><option value="reminder">' + esc(LANG === 'bn' ? 'রিমাইন্ডার' : 'reminder') + '</option><option value="note">' + esc(LANG === 'bn' ? 'নোট' : 'note') + '</option></select></div><div class="field"><input id="off-text" placeholder="' + esc(lt('queueText')) + '"></div><button class="btn btn-sm btn-primary" id="btn-queue">' + esc(lt('queueAdd')) + '</button></div><pre id="pack-out" style="white-space:pre-wrap"></pre>' + crdClose;
      // KB
      html += crdOpen('book', lt('kb'), null, kb.kb.length, 'green') + '<form id="kb-form"><div class="field-row">'
        + '<div class="field"><label>' + esc(lt('kbTitle')) + '</label><input name="title" required maxlength="200"></div>'
        + '<div class="field"><label>' + esc(lt('kbTags')) + '</label><input name="tags" maxlength="200"></div></div>'
        + '<div class="field"><label>' + esc(lt('kbBody')) + '</label><textarea name="body"></textarea></div>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('add')) + '</button></form>'
        + '<div class="field"><input id="kb-q" placeholder="' + esc(lt('search')) + '"></div><button class="btn btn-sm btn-primary" id="btn-kb-search">' + esc(lt('search')) + '</button><div id="kb-out">'
        + (kb.kb.length ? kb.kb.map((k) => ckRow('<div class="crd-row-t">' + esc(k.title) + '</div><div class="crd-row-s">' + esc((k.body || '').slice(0, 120)) + '</div>', '<button class="btn btn-sm btn-danger" data-del-kb="' + k.id + '">' + esc(lt('del')) + '</button>', 'book', 'green')).join('') : ckEmpty('book', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" data-empty-focus="#kb-form input[name=title]">' + esc(lt('add')) + '</button>', 'green')) + '</div>' + crdClose;
      // Followups
      html += crdOpen('checkCircle', lt('followups'), null, followups.followups.length, 'teal') + '<form id="fu-form"><div class="field-row">'
        + '<div class="field"><label>' + esc(lt('who')) + '</label><input name="who" required maxlength="200"></div>'
        + '<div class="field"><label>' + esc(lt('promise')) + '</label><input name="promise" required maxlength="500"></div>'
        + '<div class="field"><label>' + esc(lt('due')) + '</label><input name="due_date" type="date"></div></div>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('add')) + '</button></form>'
        + (followups.followups.length ? followups.followups.map((f) => ckRow('<div class="crd-row-t">' + esc(f.who) + ' — ' + esc(f.promise) + '</div><div class="crd-row-s">' + esc(f.due_date || '') + '</div><div class="crd-chips">' + ckChip(f.status, f.status === 'done' ? 'ok' : 'warn') + '</div>', '', 'checkCircle', 'teal')).join('') : ckEmpty('checkCircle', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" data-empty-focus="#fu-form input[name=who]">' + esc(lt('add')) + '</button>', 'teal')) + crdClose;
      // Diary
      html += crdOpen('heart', lt('diary'), null, diary.diary.length, 'rose') + '<form id="diary-form"><div class="field-row">'
        + '<div class="field"><label>' + esc(lt('mood')) + '</label><input name="mood" maxlength="50"></div>'
        + '<div class="field"><label>' + esc(lt('due')) + '</label><input name="entry_date" type="date"></div></div>'
        + '<div class="field"><textarea name="text" required></textarea></div>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('add')) + '</button></form> <button class="btn btn-sm btn-outline" id="btn-diary-sum">' + esc(lt('diarySum')) + '</button><div id="diary-out">'
        + (diary.diary.length ? diary.diary.map((d) => ckRow('<div class="crd-row-t">' + esc(d.entry_date) + '</div><div class="crd-row-s">' + esc(d.text.slice(0, 120)) + '</div><div class="crd-chips">' + (d.mood ? ckChip(d.mood, 'info') : '') + '</div>', '', 'heart', 'rose')).join('') : ckEmpty('heart', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" data-empty-focus="#diary-form textarea">' + esc(lt('add')) + '</button>', 'rose')) + '</div>' + crdClose;
      // Schedule + voice search + commands + shortcuts
      html += crdOpen('calendar', lt('schedule'), null, null, 'sky') + '<div class="field"><label>' + esc(lt('schedPh')) + '</label><input id="sched-text" placeholder="' + esc(lt('schedPh')) + '"></div> '
        + '<button class="btn btn-sm btn-primary" id="btn-sched">' + esc(lt('send')) + '</button><div id="sched-out"></div>' + crdClose;
      html += crdOpen('search', lt('vsearch'), null, null, 'slate') + '<div class="field"><label>' + esc(lt('search')) + '</label><input id="vs-q" placeholder="' + esc(lt('search')) + '"></div> '
        + '<button class="btn btn-sm btn-primary" id="btn-vs">' + esc(lt('search')) + '</button><div id="vs-out"></div>' + crdClose;
      html += crdOpen('zap', lt('commands'), null, commands.commands.length, 'amber') + '<input id="cmd-text" placeholder="' + esc(lt('cmdPh')) + '" style="width:100%"> '
        + '<button class="btn btn-sm btn-primary" id="btn-cmd-run">' + esc(lt('send')) + '</button><div id="cmd-out"></div>'
        + (commands.commands.length ? commands.commands.slice(0, 5).map((c) => ckRow('<div class="crd-row-t">' + esc(c.text) + '</div><div class="crd-row-s">' + esc(c.created_at) + '</div><div class="crd-chips">' + ckChip(c.intent, 'info') + '</div>', '', 'zap', 'amber')).join('') : '')
        + '<form id="sc-form" style="margin-top:8px"><div class="field-row"><div class="field"><label>' + esc(lt('phrase')) + '</label><input name="phrase" required maxlength="200"></div>'
        + '<div class="field"><label>' + esc(lt('action')) + '</label><select name="action"><option value="briefing">briefing</option><option value="reminder">reminder</option><option value="search">search</option><option value="note">note</option></select></div></div>'
        + '<button class="btn btn-primary btn-sm" type="submit">' + esc(lt('add')) + '</button></form>'
        + (shortcuts.shortcuts.length ? shortcuts.shortcuts.map((x) => ckRow('<div class="crd-row-t">"' + esc(x.phrase) + '"</div><div class="crd-chips">' + ckChip(x.action, 'info') + '</div>', '<button class="btn btn-sm btn-danger" data-del-sc="' + x.id + '">' + esc(lt('del')) + '</button>', 'zap', 'amber')).join('') : '') + crdClose;
      // Groups + history (v2 kept)
      html += crdOpen('users', lt('groups'), null, groups.groups.length, 'green') + '<p class="muted">' + esc(lt('groupsNote')) + '</p>'
        + (groups.groups.length ? groups.groups.map((g) => ckRow('<div class="crd-row-t">' + esc(g.name) + '</div><div class="crd-chips">' + ckChip('AI', g.ai_allowed ? 'ok' : 'neutral') + '</div>', '', 'users', 'green')).join('') : ckEmpty('users', lt('empty'), '', 'green')) + crdClose;
      html += crdOpen('clock', lt('history'), null, hist.history.length, 'slate') + ''
        + '<div class="field-row"><div class="field"><input id="hist-q" placeholder="' + esc(lt('search')) + '"></div>'
        + '<div class="field"><select id="hist-intent"><option value="">' + esc(lt('filterIntent')) + '</option>'
        + hist.intents.map((i) => '<option value="' + esc(i) + '">' + esc(i) + '</option>').join('') + '</select></div></div>'
        + '<button class="btn btn-sm btn-primary" id="btn-hist">' + esc(lt('search')) + '</button><div id="hist-out"></div>' + crdClose;
      view.innerHTML = html;
      if (!view.dataset.emptyFocusBound) {
        view.dataset.emptyFocusBound = '1';
        view.addEventListener('click', (e) => {
          const b = e.target.closest('[data-empty-focus]');
          if (!b) return;
          const t = document.querySelector(b.getAttribute('data-empty-focus'));
          if (t) { t.scrollIntoView({ block: 'center' }); t.focus(); }
        });
      }
      const renderHist = (items) => {
        document.getElementById('hist-out').innerHTML = items.length
          ? items.map((hh) => ckRow('<div class="crd-row-t">' + esc(hh.message) + '</div><div class="crd-row-s">' + esc(hh.reply) + '</div><div class="crd-chips">' + ckChip(hh.intent, 'info') + '</div><div class="crd-row-s">' + esc(fmtDate(hh.created_at)) + '</div>', '', 'clock', 'slate')).join('')
          : ckEmpty('clock', lt('empty'), '', 'slate');
      };
      renderHist(hist.history);
      const showReply = (d) => {
        let out = '<h4>' + esc(lt('aiReply')) + '</h4><p>' + esc(d.reply || d.result || '').replace(/\n/g, '<br>') + '</p>';
        if (d.preview) out += '<p class="muted">' + esc(lt('previewNote')) + ' ' + esc(d.preview.summary) + '</p>';
        document.getElementById('voice-reply').innerHTML = out;
        if (s.voice_enabled && d.reply) speak(d.reply, p);
      };
      document.getElementById('btn-hist').onclick = async () => {
        const q = document.getElementById('hist-q').value.trim();
        const intent = document.getElementById('hist-intent').value;
        const d = await api('/api/v2/voice/history?q=' + encodeURIComponent(q) + (intent ? '&intent=' + encodeURIComponent(intent) : ''));
        renderHist(d.history);
      };
      const sendMsg = async (msg) => {
        const d = await api('/api/ai/chat', { method: 'POST', body: JSON.stringify({ message: msg }) });
        showReply(d);
      };
      document.getElementById('btn-send').onclick = async () => {
        const msg = document.getElementById('voice-text').value.trim();
        if (msg) sendMsg(msg);
      };
      document.getElementById('btn-cmd').onclick = async () => {
        const msg = document.getElementById('voice-text').value.trim();
        if (!msg) return;
        const d = await api('/api/v2/voice/commands/run', { method: 'POST', body: JSON.stringify({ text: msg }) });
        showReply(d);
      };
      document.getElementById('btn-briefing').onclick = async () => {
        const d = await api('/api/v2/voice/briefing');
        document.getElementById('briefing-out').textContent = d.briefing;
        if (s.voice_enabled) speak(d.briefing, p);
      };
      document.getElementById('btn-evening').onclick = async () => {
        const d = await api('/api/v2/voice/briefing?kind=evening');
        document.getElementById('briefing-out').textContent = d.briefing;
      };
      document.getElementById('set-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try { await api('/api/v2/voice/settings', { method: 'PUT', body: JSON.stringify({ reply_lang: fd.get('reply_lang'), detail_level: fd.get('detail_level'), voice_enabled: !!fd.get('voice_enabled') }) }); toast(lt('save')); }
        catch (err) { toast(err.message); }
      });
      document.getElementById('prefs-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try { await api('/api/v2/voice/prefs', { method: 'PUT', body: JSON.stringify({ speech_rate: parseFloat(fd.get('speech_rate')) || 1, voice_lang: fd.get('voice_lang'), hands_free: !!fd.get('hands_free'), wake_word: fd.get('wake_word') }) }); toast(lt('save')); load(); }
        catch (err) { toast(err.message); }
      });
      const bindForm = (id, path, method, build) => {
        const f = document.getElementById(id);
        if (!f) return;
        f.addEventListener('submit', async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try { await api(path, { method: method || 'POST', body: JSON.stringify(build(fd)) }); toast(lt('save')); load(); }
          catch (err) { toast(err.message); }
        });
      };
      bindForm('note-form', '/api/v2/voice/notes', 'POST', (fd) => ({ kind: fd.get('kind'), title: fd.get('title'), transcript: fd.get('transcript') }));
      bindForm('mem-form', '/api/v2/voice/memory', 'POST', (fd) => ({ fact_key: fd.get('fact_key'), fact_value: fd.get('fact_value') }));
      bindForm('notif-form', '/api/v2/voice/notif-rules', 'POST', (fd) => ({ keyword: fd.get('keyword'), priority: fd.get('priority'), quiet_start: fd.get('quiet_start'), quiet_end: fd.get('quiet_end') }));
      bindForm('dev-form', '/api/v2/voice/devices', 'POST', (fd) => ({ name: fd.get('name'), kind: fd.get('kind') }));
      bindForm('kb-form', '/api/v2/voice/kb', 'POST', (fd) => ({ title: fd.get('title'), body: fd.get('body'), tags: fd.get('tags') }));
      bindForm('fu-form', '/api/v2/voice/followups', 'POST', (fd) => ({ who: fd.get('who'), promise: fd.get('promise'), due_date: fd.get('due_date') || null }));
      bindForm('diary-form', '/api/v2/voice/diary', 'POST', (fd) => ({ text: fd.get('text'), mood: fd.get('mood'), entry_date: fd.get('entry_date') || null }));
      bindForm('sc-form', '/api/v2/voice/shortcuts', 'POST', (fd) => ({ phrase: fd.get('phrase'), action: fd.get('action'), payload: {} }));
      const delBind = (attr, path) => {
        view.querySelectorAll('[' + attr + ']').forEach((b) => { b.onclick = async () => {
          if (!confirm(lt('del') + '?')) return;
          await api(path + b.getAttribute(attr), { method: 'DELETE' }); load();
        }; });
      };
      delBind('data-del-note', '/api/v2/voice/notes/');
      delBind('data-del-mem', '/api/v2/voice/memory/');
      delBind('data-del-notif', '/api/v2/voice/notif-rules/');
      delBind('data-del-dev', '/api/v2/voice/devices/');
      delBind('data-del-kb', '/api/v2/voice/kb/');
      delBind('data-del-sc', '/api/v2/voice/shortcuts/');
      view.querySelectorAll('[data-extract]').forEach((b) => { b.onclick = async () => {
        const d = await api('/api/v2/voice/notes/' + b.dataset.extract + '/extract', { method: 'POST', body: '{}' });
        document.getElementById('extract-out').innerHTML = '<p>' + esc(d.items.map((i) => i.title).join(', ')) + '</p><p class="muted">' + esc(lt('previewNote')) + ' ' + esc(d.preview.summary) + '</p>';
      }; });
      document.getElementById('note-audio').addEventListener('change', (e) => {
        const f = e.target.files[0];
        const nm = document.querySelector('.file-picker-name');
        if (nm) { nm.textContent = f ? f.name : (LANG === 'bn' ? 'কোনো ফাইল বেছে নেওয়া হয়নি' : 'No file chosen'); nm.classList.toggle('has-file', !!f); }
      });
      document.getElementById('btn-upload').onclick = async () => {
        const f = document.getElementById('note-audio').files[0];
        if (!f) { toast(lt('upload')); return; }
        const fd = new FormData();
        fd.append('audio', f);
        fd.append('kind', 'voicemail');
        fd.append('title', f.name);
        try { await apiForm('/api/v2/voice/notes/upload', fd); toast(lt('save')); load(); }
        catch (err) { toast(err.message); }
      };
      document.getElementById('btn-sum-chat').onclick = async () => {
        const text = document.getElementById('sum-text').value.trim();
        if (!text) return;
        const d = await api('/api/v2/voice/summarize-chat', { method: 'POST', body: JSON.stringify({ text: text }) });
        document.getElementById('sum-out').innerHTML = '<p>' + esc(d.summary) + '</p>' + (d.actions.length ? '<p class="muted">' + esc(d.actions.join(' | ')) + '</p>' : '');
      };
      document.getElementById('btn-sum-call').onclick = async () => {
        const text = document.getElementById('sum-text').value.trim();
        if (!text) return;
        const d = await api('/api/v2/voice/summarize-call', { method: 'POST', body: JSON.stringify({ text: text }) });
        document.getElementById('sum-out').innerHTML = '<p>' + esc(d.summary) + '</p>';
      };
      document.getElementById('btn-mail-sum').onclick = async () => {
        const d = await api('/api/v2/voice/mail-summary');
        document.getElementById('sum-out').innerHTML = '<p>' + esc(d.summary) + '</p>' + d.items.map((i) => ckRow('<div class="crd-row-t">' + esc(i.subject) + '</div><div class="crd-row-s">' + esc(i.summary) + '</div>', '', 'doc', 'slate')).join('');
      };
      document.getElementById('btn-draft').onclick = async () => {
        const orig = document.getElementById('draft-orig').value.trim();
        if (!orig) return;
        const d = await api('/api/v2/voice/draft-reply', { method: 'POST', body: JSON.stringify({ original: orig, tone: document.getElementById('draft-tone').value }) });
        document.getElementById('draft-out').innerHTML = '<p>' + esc(d.draft).replace(/\n/g, '<br>') + '</p>';
      };
      document.getElementById('btn-tr').onclick = async () => {
        const text = document.getElementById('tr-text').value.trim();
        if (!text) return;
        const d = await api('/api/v2/voice/translate', { method: 'POST', body: JSON.stringify({ text: text, direction: 'auto' }) });
        document.getElementById('tr-out').innerHTML = '<p>' + esc(d.translation) + '</p><p class="muted">' + esc(d.note_en || '') + '</p>';
      };
      // Offline tools — shows what works offline vs what still needs internet (467)
      document.getElementById('btn-tools').onclick = async () => {
        try {
          const d = await api('/api/v2/voice/offline-tools');
          document.getElementById('tools-out').textContent = LANG === 'bn' ? ('সারিতে: ' + (d.queued_actions ?? 0)) : ('Queued: ' + (d.queued_actions ?? 0));
          document.getElementById('tools-detail').innerHTML = '<div class="crd-band"><h2>' + esc(lt('worksOff')) + '</h2></div><div class="crd-chips">' + (d.works_offline || []).map((x) => ckChip(x, 'ok')).join('') + '</div><div class="crd-band"><h2>' + esc(lt('needsNet')) + '</h2></div><div class="crd-chips">' + (d.needs_internet || []).map((x) => ckChip(x, 'warn')).join('') + '</div>';
        } catch (e) { toast(e.message); }
      };
      document.getElementById('btn-pack').onclick = async () => {
        const d = await api('/api/v2/voice/offline-pack');
        const pk = d.pack || {};
        document.getElementById('pack-out').innerHTML = '<div class="crd-stats">' + ckStat((pk.reminders || []).length, lt('queue'), 'en') + ckStat((pk.notes || []).length, lt('notes'), 'en') + ckStat((pk.kb || []).length, lt('kb'), 'en') + ckStat((pk.followups || []).length, lt('followups'), 'en') + '</div><p class="muted">' + esc(pk.generated_at || '') + '</p>';
      };
      document.getElementById('btn-queue').onclick = async () => {
        const action = document.getElementById('off-act').value.trim();
        const text = document.getElementById('off-text').value.trim();
        if (!action || !text) { toast(lt('queueAct')); return; }
        const d = await api('/api/v2/voice/offline-queue', { method: 'POST', body: JSON.stringify({ action: action, text: text }) });
        toast(lt('queueAdd') + ' — ' + (d.queued ? d.queued.status : ''));
      };
      document.getElementById('btn-sync').onclick = async () => {
        const d = await api('/api/v2/voice/offline-queue', { method: 'POST', body: JSON.stringify({ sync: true }) });
        toast('synced: ' + d.applied);
      };
      document.getElementById('btn-kb-search').onclick = async () => {
        const q = document.getElementById('kb-q').value.trim();
        if (!q) return;
        const d = await api('/api/v2/voice/kb/search?q=' + encodeURIComponent(q));
        document.getElementById('kb-out').innerHTML = d.kb.length ? d.kb.map((k) => ckRow('<div class="crd-row-t">' + esc(k.title) + '</div><div class="crd-row-s">' + esc((k.body || '').slice(0, 120)) + '</div>', '', 'book', 'green')).join('') : ckEmpty('book', lt('empty'), '', 'green');
      };
      document.getElementById('btn-diary-sum').onclick = async () => {
        const d = await api('/api/v2/voice/diary/summary');
        document.getElementById('diary-out').innerHTML = '<p>' + esc(d.summary || '') + '</p><div class="crd-chips">' + Object.keys(d.moods || {}).map((m) => ckChip(m + ' \u00d7 ' + d.moods[m], 'info')).join('') + '</div>';
      };
      document.getElementById('btn-sched').onclick = async () => {
        const text = document.getElementById('sched-text').value.trim();
        if (!text) return;
        try {
          const d = await api('/api/v2/voice/schedule-event', { method: 'POST', body: JSON.stringify({ text: text }) });
          document.getElementById('sched-out').innerHTML = '<p>' + esc(d.preview.summary) + '</p><p class="muted">' + esc(lt('previewNote')) + (d.conflict ? ' ⚠ ' + esc(d.conflict.title) : '') + '</p>';
        } catch (err) { document.getElementById('sched-out').textContent = err.message; }
      };
      document.getElementById('btn-vs').onclick = async () => {
        const q = document.getElementById('vs-q').value.trim();
        if (!q) return;
        const d = await api('/api/v2/voice/search?q=' + encodeURIComponent(q));
        let out = '';
        Object.keys(d.results).forEach((k) => { out += '<div class="crd-band"><h2>' + esc(k) + '</h2><span class="badge">' + esc(String(d.results[k].length)) + '</span></div>' + d.results[k].map((x) => ckRow('<div class="crd-row-t">' + esc(x.title || x.body || x.text || x.transcript || '') + '</div>', '', 'search', 'slate')).join(''); });
        document.getElementById('vs-out').innerHTML = out || ckEmpty('search', lt('empty'), '', 'slate');
      };
      document.getElementById('btn-cmd-run').onclick = async () => {
        const text = document.getElementById('cmd-text').value.trim();
        if (!text) return;
        const d = await api('/api/v2/voice/commands/run', { method: 'POST', body: JSON.stringify({ text: text }) });
        let out = '<p>' + esc(d.result || '') + '</p>';
        if (d.preview) out += '<p class="muted">' + esc(lt('previewNote')) + ' ' + esc(d.preview.summary) + '</p>';
        document.getElementById('cmd-out').innerHTML = out;
      };
      // Speech recognition (talk button + hands-free + wake word, page-only)
      const btnTalk = document.getElementById('btn-talk');
      const startRecog = (continuous, onText) => {
        const r = new SR();
        r.lang = document.getElementById('voice-lang').value;
        r.interimResults = false;
        r.continuous = !!continuous;
        r.onresult = (ev) => {
          const text = ev.results[ev.results.length - 1][0].transcript;
          onText(text);
        };
        r.onerror = () => {};
        r.start();
        return r;
      };
      if (btnTalk && SR) {
        btnTalk.onclick = () => {
          if (listening) { try { recog.stop(); } catch (e) {} return; }
          recog = startRecog(false, (text) => {
            document.getElementById('voice-text').value = text;
            document.getElementById('voice-status').textContent = lt('heard') + ': ' + text;
          });
          recog.onend = () => { listening = false; btnTalk.textContent = lt('talk'); };
          listening = true;
          btnTalk.textContent = lt('stop');
          document.getElementById('voice-status').textContent = lt('listening');
        };
      }
      // Hands-free: continuous listen while the page is open; if a wake
      // word is set, only act when the transcript contains it.
      if (p.hands_free && SR) {
        const wake = (p.wake_word || '').trim().toLowerCase();
        const loop = () => {
          try {
            handsFreeRecog = startRecog(true, (text) => {
              if (wake && !text.toLowerCase().includes(wake)) return;
              document.getElementById('voice-text').value = text;
              sendMsg(text);
            });
            handsFreeRecog.onend = () => { setTimeout(loop, 1000); };
          } catch (e) {}
        };
        loop();
      }
    }
    await load();
  }
};
