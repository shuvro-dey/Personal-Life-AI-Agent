'use strict';
window.V2PAGES = window.V2PAGES || {};
window.V2PAGES["content"] = {
  group_bn: "সোশ্যাল মিডিয়া", group_en: "Social Media",
  title_bn: "কনটেন্ট ও সোশ্যাল মিডিয়া", title_en: "Content & Social Media", icon: "✍",
  render: async function () {
    const L = {
      bn: {
        title: "কনটেন্ট ও সোশ্যাল মিডিয়া", sub: "পোস্ট শিডিউল, স্টোরি খসড়া, ধারণা, হ্যাশট্যাগ ও আপনার নিজের পোস্টের হিসাব।",
        noAuto: "⚠️ শিডিউলার নিজে থেকে কিছু পোস্ট করে না। সময় হলেও পোস্ট হবে না — আপনাকেই “এখনই পোস্ট করুন” চাপতে হবে।",
        analytics: "আমার পোস্টের হিসাব", posts: "পোস্ট", likes: "লাইক পেয়েছেন", comments: "মন্তব্য পেয়েছেন", avg: "গড় লাইক",
        oldPosts: "৯০ দিনের পুরনো পোস্ট (পর্যালোচনা করুন)", noPosts: "এখনো কোনো পোস্ট নেই।",
        sched: "শিডিউল করা পোস্ট", body: "পোস্টের লেখা", when: "কখন (YYYY-MM-DD HH:MM)", audience: "কারা দেখবে",
        pub: "সবাই", fr: "বন্ধুরা", me: "শুধু আমি", scheduleBtn: "শিডিউল করুন", postNow: "এখনই পোস্ট করুন",
        del: "মুছুন", cancel: "বাতিল", scheduled: "শিডিউল করা", posted: "পোস্ট হয়েছে", cancelled: "বাতিল",
        stories: "স্টোরি খসড়া", storyText: "স্টোরির লেখা", storyKind: "ধরন", text: "লেখা", photo: "ছবি",
        imageUrl: "ছবির লিংক (আপলোড করা ছবির URL)", saveDraft: "খসড়া সংরক্ষণ করুন",
        storyNote: "স্টোরি শুধু খসড়া হিসেবে সংরক্ষণ হয় — এখান থেকে সরাসরি পোস্ট হয় না।",
        topics: "আমার বিষয়", topicPh: "বিষয় লিখুন, যেমন: ফুটবল", add: "যোগ করুন",
        ideas: "কনটেন্ট ধারণা", genIdeas: "ধারণা বানান", ideaNote: "টেমপ্লেট থেকে বানানো ধারণা — ট্রেন্ডিং ডেটা নয়।",
        hashtags: "হ্যাশট্যাগ পরামর্শ", hashNote: "আগে থেকে সাজানো তালিকা — লাইভ ট্রেন্ডিং ডেটা নয়।", getHash: "হ্যাশট্যাগ দেখুন",
        captions: "ক্যাপশন লেখক", capTopic: "বিষয় (যেমন: ফুটবল)", getCap: "ক্যাপশন বানান",
        capNote: "টেমপ্লেট ক্যাপশন — নিজের মতো সাজিয়ে নিন।",
        saved: "সংরক্ষণ হয়েছে", deleted: "মুছে ফেলা হয়েছে", published: "পোস্ট প্রকাশ হয়েছে",
        confirmDel: "মুছে ফেলবেন?", empty: "এখনো কিছু নেই।", loading: "লোড হচ্ছে…"
      },
      en: {
        title: "Content & Social Media", sub: "Post scheduler, story drafts, ideas, hashtags and analytics of your own posts.",
        noAuto: "⚠️ The scheduler never posts on its own. Even when the time comes, nothing is published — you must press “Post now”.",
        analytics: "My post analytics", posts: "Posts", likes: "Likes received", comments: "Comments received", avg: "Avg likes",
        oldPosts: "Posts older than 90 days (review them)", noPosts: "No posts yet.",
        sched: "Scheduled posts", body: "Post text", when: "When (YYYY-MM-DD HH:MM)", audience: "Who can see",
        pub: "Public", fr: "Friends", me: "Only me", scheduleBtn: "Schedule", postNow: "Post now",
        del: "Delete", cancel: "Cancel", scheduled: "Scheduled", posted: "Posted", cancelled: "Cancelled",
        stories: "Story drafts", storyText: "Story text", storyKind: "Type", text: "Text", photo: "Photo",
        imageUrl: "Image link (URL of an uploaded photo)", saveDraft: "Save draft",
        storyNote: "Stories are saved as drafts only — nothing is posted from here.",
        topics: "My topics", topicPh: "Enter a topic, e.g. football", add: "Add",
        ideas: "Content ideas", genIdeas: "Generate ideas", ideaNote: "Template-based ideas — not trending data.",
        hashtags: "Hashtag suggestions", hashNote: "Curated list — not live trending data.", getHash: "Show hashtags",
        captions: "Caption writer", capTopic: "Topic (e.g. football)", getCap: "Write captions",
        capNote: "Template captions — edit them to make them yours.",
        saved: "Saved", deleted: "Deleted", published: "Post published",
        confirmDel: "Delete this?", empty: "Nothing here yet.", loading: "Loading…"
      }
    };
    const lt = (k) => (L[LANG] || L.en)[k] || k;

    const K = window.__CARDKIT__ || null;
    const ckTile = (ic, tint, letter) => K ? K.tile(ic, tint, letter) : '<span class="crd-tile tint-' + (tint || 'slate') + '">' + esc(letter || '?') + '</span>';
    const ckChip = (t, kind) => K ? K.chip(t, kind) : '<span class="chip chip-' + (kind || 'neutral') + '">' + esc(t) + '</span>';
    const ckEmpty = (ic, text, cta, tint) => K ? K.empty(ic, text, cta, tint) : '<div class="crd-empty"><p>' + esc(text) + '</p>' + (cta || '') + '</div>';
    const ckHead = (ic, title, sub, count, tint) => K ? K.cardHead(ic, title, sub, count, tint) : '<div class="crd-head"><div class="crd-head-text"><h3 class="crd-title">' + esc(title) + '</h3>' + (sub ? '<div class="crd-sub">' + esc(sub) + '</div>' : '') + '</div>' + (count !== undefined && count !== null && count !== '' ? '<div class="crd-head-side"><span class="badge">' + esc(count) + '</span></div>' : '') + '</div>';
    const ckStat = (n, label, fmt, pre, suf) => K ? K.stat(n, label, fmt, pre, suf) : '<div class="crd-stat"><b>' + esc(String(n)) + '</b><span>' + esc(label) + '</span></div>';
    const row = (inner, btns, ic, tint) => '<div class="crd-row">' + (ic ? ckTile(ic, tint || 'slate') : '') + '<div class="crd-row-main">' + inner + '</div>' + (btns ? '<div class="crd-row-side">' + btns + '</div>' : '') + '</div>';
    const crdOpen = (ic, title, sub, count, tint) => '<div class="crd">' + ckHead(ic, title, sub, count, tint) + '<div class="crd-body">';
    const crdClose = '</div></div>';
    const view = document.querySelector('#view');
    view.innerHTML = '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>'
      + '<div class="crd"><div class="crd-body" style="display:flex;gap:12px;align-items:flex-start;padding-top:16px"><span class="crd-ico tint-amber">' + (K ? K.icon('alert', 21) : '') + '</span><p style="margin:0;line-height:1.55">' + esc(lt('noAuto')) + '</p></div></div><p class="empty">' + esc(lt('loading')) + '</p>';
    try {
      const [an, sched, stories, topics, ideas] = await Promise.all([
        api('/api/v2/content/analytics'),
        api('/api/v2/content/scheduled'),
        api('/api/v2/content/stories'),
        api('/api/v2/content/topics'),
        api('/api/v2/content/ideas')
      ]);
      let html = '<h1>' + esc(lt('title')) + '</h1><p class="muted">' + esc(lt('sub')) + '</p>'
        + '<div class="crd"><div class="crd-body" style="display:flex;gap:12px;align-items:flex-start;padding-top:16px"><span class="crd-ico tint-amber">' + (K ? K.icon('alert', 21) : '') + '</span><p style="margin:0;line-height:1.55">' + esc(lt('noAuto')) + '</p></div></div>';

      html += crdOpen('chart', lt('analytics'), null, an.total_posts, 'amber')
        + '<div class="crd-stats">' + ckStat(an.total_posts, lt('posts'), 'en') + ckStat(an.likes_received, lt('likes'), 'en') + ckStat(an.comments_received, lt('comments'), 'en') + '<div class="crd-stat"><b>' + esc(String(an.avg_likes)) + '</b><span>' + esc(lt('avg')) + '</span></div></div>'
        + '<p class="muted">' + esc(an.note_bn && LANG === 'bn' ? an.note_bn : an.note_en) + '</p>';
      if (an.old_posts && an.old_posts.length) {
        html += '<div class="crd-band"><h2>' + esc(lt('oldPosts')) + '</h2><span class="badge">' + esc(String(an.old_posts.length)) + '</span></div>';
        an.old_posts.forEach((p) => {
          html += row('<div class="crd-row-t">' + esc(String(p.body).slice(0, 120)) + '</div><div class="crd-row-s">' + esc(fmtDate(p.created_at)) + '</div><div class="crd-chips">' + ckChip('♥ ' + p.likes, 'info') + ckChip('💬 ' + p.comments, 'info') + '</div>', '', 'doc', 'amber');
        });
      } else if (!an.total_posts) {
        html += ckEmpty('chart', lt('noPosts'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'c-body\').focus()">' + esc(lt('add')) + '</button>', 'amber');
      }
      html += crdClose;

      html += crdOpen('calendar', lt('sched'), null, (sched.items || []).length, 'sky')
        + '<div class="field"><label>' + esc(lt('body')) + '</label><textarea id="c-body"></textarea></div>'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('when')) + '</label>'
        + '<input id="c-when" placeholder="2026-12-05 09:00"></div>'
        + '<div class="field"><label>' + esc(lt('audience')) + '</label><select id="c-aud">'
        + '<option value="public">' + esc(lt('pub')) + '</option><option value="friends">' + esc(lt('fr')) + '</option>'
        + '<option value="only_me">' + esc(lt('me')) + '</option></select></div></div>'
        + '<button class="btn btn-primary" id="c-sched-btn">' + esc(lt('scheduleBtn')) + '</button>'
        + '<div id="c-sched-list" style="margin-top:16px"></div>' + crdClose;

      html += crdOpen('camera', lt('stories'), lt('storyNote'), (stories.items || []).length, 'rose')
        + '<div class="field"><label>' + esc(lt('storyText')) + '</label><textarea id="c-story-text"></textarea></div>'
        + '<div class="field-row"><div class="field"><label>' + esc(lt('storyKind')) + '</label><select id="c-story-kind">'
        + '<option value="text">' + esc(lt('text')) + '</option><option value="photo">' + esc(lt('photo')) + '</option></select></div>'
        + '<div class="field"><label>' + esc(lt('imageUrl')) + '</label><input id="c-story-img" placeholder="/uploads/..."></div></div>'
        + '<button class="btn btn-primary" id="c-story-btn">' + esc(lt('saveDraft')) + '</button>'
        + '<div id="c-story-list" style="margin-top:16px"></div>' + crdClose;

      html += crdOpen('tag', lt('topics'), null, (topics.items || []).length, 'teal')
        + '<div class="field-row"><div class="field"><input id="c-topic" placeholder="' + esc(lt('topicPh')) + '"></div>'
        + '<button class="btn btn-primary" id="c-topic-btn">' + esc(lt('add')) + '</button></div>'
        + '<div id="c-topic-list" class="chip-row"></div>' + crdClose;

      html += crdOpen('spark', lt('ideas'), lt('ideaNote'), (ideas.items || []).length, 'amber')
        + '<div class="field-row"><div class="field"><input id="c-idea-topic" placeholder="' + esc(lt('capTopic')) + '"></div>'
        + '<button class="btn btn-primary" id="c-idea-btn">' + esc(lt('genIdeas')) + '</button></div>'
        + '<div id="c-idea-list"></div>' + crdClose;

      html += crdOpen('tag', lt('hashtags'), lt('hashNote'), null, 'gold')
        + '<div class="field-row"><div class="field"><input id="c-hash-topic" placeholder="' + esc(lt('capTopic')) + '"></div>'
        + '<button class="btn btn-primary" id="c-hash-btn">' + esc(lt('getHash')) + '</button></div>'
        + '<div id="c-hash-out" class="chip-row"></div>' + crdClose;

      html += crdOpen('edit', lt('captions'), lt('capNote'), null, 'slate')
        + '<div class="field-row"><div class="field"><input id="c-cap-topic" placeholder="' + esc(lt('capTopic')) + '"></div>'
        + '<button class="btn btn-primary" id="c-cap-btn">' + esc(lt('getCap')) + '</button></div>'
        + '<div id="c-cap-out"></div>' + crdClose;

      view.innerHTML = html;

      const renderSched = (items) => {
        const el = document.querySelector('#c-sched-list');
        if (!items.length) { el.innerHTML = ckEmpty('calendar', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'c-body\').focus()">' + esc(lt('add')) + '</button>', 'sky'); return; }
        el.innerHTML = items.map((s) => row('<div class="crd-row-t">' + esc(s.body) + '</div><div class="crd-row-s">' + esc(fmtDate(s.scheduled_for)) + '</div><div class="crd-chips">' + ckChip(lt(s.status), s.status === 'scheduled' ? 'info' : s.status === 'posted' ? 'ok' : 'neutral') + '</div>', s.status === 'scheduled' ? '<button class="btn btn-sm btn-primary" data-postnow="' + s.id + '">' + esc(lt('postNow')) + '</button> <button class="btn btn-sm btn-danger" data-delsched="' + s.id + '">' + esc(lt('del')) + '</button>' : '', 'calendar', 'sky')).join('');
      };
      const renderStories = (items) => {
        const el = document.querySelector('#c-story-list');
        if (!items.length) { el.innerHTML = ckEmpty('camera', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'c-story-text\').focus()">' + esc(lt('add')) + '</button>', 'rose'); return; }
        el.innerHTML = items.map((s) => row('<div class="crd-row-t">' + esc(s.text) + '</div><div class="crd-row-s">' + esc(fmtDate(s.created_at)) + '</div><div class="crd-chips">' + ckChip(s.kind, 'info') + '</div>' + (s.image_url ? '<img src="' + esc(s.image_url) + '" style="max-width:160px;border-radius:8px;margin-top:6px">' : ''), '<button class="btn btn-sm btn-danger" data-delstory="' + s.id + '">' + esc(lt('del')) + '</button>', 'camera', 'rose')).join('');
      };
      const renderTopics = (items) => {
        const el = document.querySelector('#c-topic-list');
        el.innerHTML = items.map((tp) => '<span class="chip">' + esc(tp.topic)
          + ' <a href="#" data-deltopic="' + tp.id + '" style="color:var(--danger)">✕</a></span>').join('')
          || ckEmpty('tag', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'c-topic\').focus()">' + esc(lt('add')) + '</button>', 'teal');
      };
      const renderIdeas = (items) => {
        const el = document.querySelector('#c-idea-list');
        if (!items.length) { el.innerHTML = ckEmpty('spark', lt('empty'), '<button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById(\'c-idea-topic\').focus()">' + esc(lt('add')) + '</button>', 'amber'); return; }
        el.innerHTML = items.map((i) => row('<div class="crd-row-t">' + esc(i.idea) + '</div><div class="crd-row-s">' + esc(i.topic) + '</div><div class="crd-chips">' + ckChip(i.kind, 'info') + '</div>', '<button class="btn btn-sm btn-danger" data-delidea="' + i.id + '">' + esc(lt('del')) + '</button>', 'spark', 'amber')).join('');
      };
      renderSched(sched.items || []); renderStories(stories.items || []);
      renderTopics(topics.items || []); renderIdeas(ideas.items || []);

      document.querySelector('#c-sched-btn').onclick = async () => {
        try {
          const d = await api('/api/v2/content/scheduled', { method: 'POST', body: JSON.stringify({
            body: document.querySelector('#c-body').value,
            scheduled_for: document.querySelector('#c-when').value,
            audience: document.querySelector('#c-aud').value }) });
          toast(lt('saved')); renderSched((await api('/api/v2/content/scheduled')).items || []);
          document.querySelector('#c-body').value = ''; document.querySelector('#c-when').value = '';
        } catch (e) { toast(e.message); }
      };
      document.querySelector('#c-story-btn').onclick = async () => {
        try {
          await api('/api/v2/content/stories', { method: 'POST', body: JSON.stringify({
            text: document.querySelector('#c-story-text').value,
            kind: document.querySelector('#c-story-kind').value,
            image_url: document.querySelector('#c-story-img').value }) });
          toast(lt('saved')); renderStories((await api('/api/v2/content/stories')).items || []);
          document.querySelector('#c-story-text').value = '';
        } catch (e) { toast(e.message); }
      };
      document.querySelector('#c-topic-btn').onclick = async () => {
        try {
          await api('/api/v2/content/topics', { method: 'POST', body: JSON.stringify({ topic: document.querySelector('#c-topic').value }) });
          toast(lt('saved')); renderTopics((await api('/api/v2/content/topics')).items || []);
          document.querySelector('#c-topic').value = '';
        } catch (e) { toast(e.message); }
      };
      document.querySelector('#c-idea-btn').onclick = async () => {
        try {
          const d = await api('/api/v2/content/ideas', { method: 'POST', body: JSON.stringify({ topic: document.querySelector('#c-idea-topic').value }) });
          toast(lt('saved')); renderIdeas((await api('/api/v2/content/ideas')).items || []);
        } catch (e) { toast(e.message); }
      };
      document.querySelector('#c-hash-btn').onclick = async () => {
        try {
          const d = await api('/api/v2/content/hashtags?topic=' + encodeURIComponent(document.querySelector('#c-hash-topic').value));
          document.querySelector('#c-hash-out').innerHTML = (d.hashtags || []).map((h) => '<span class="chip">' + esc(h) + '</span>').join('')
            + '<p class="muted">' + esc(d.note_en) + '</p>';
        } catch (e) { toast(e.message); }
      };
      document.querySelector('#c-cap-btn').onclick = async () => {
        try {
          const d = await api('/api/v2/content/caption', { method: 'POST', body: JSON.stringify({ topic: document.querySelector('#c-cap-topic').value }) });
          document.querySelector('#c-cap-out').innerHTML = (d.captions || []).map((c) => row('<div class="crd-row-t">' + esc(c) + '</div>', '', 'edit', 'slate')).join('');
        } catch (e) { toast(e.message); }
      };
      view.onclick = async (e) => {
        const pn = e.target.closest('[data-postnow]');
        const ds = e.target.closest('[data-delsched]');
        const dst = e.target.closest('[data-delstory]');
        const dt = e.target.closest('[data-deltopic]');
        const di = e.target.closest('[data-delidea]');
        try {
          if (pn) {
            if (!confirm(lt('postNow') + '?')) return;
            await api('/api/v2/content/scheduled/' + pn.dataset.postnow + '/post-now', { method: 'POST', body: '{}' });
            toast(lt('published')); renderSched((await api('/api/v2/content/scheduled')).items || []);
          } else if (ds) {
            if (!confirm(lt('confirmDel'))) return;
            await api('/api/v2/content/scheduled/' + ds.dataset.delsched, { method: 'DELETE' });
            toast(lt('deleted')); renderSched((await api('/api/v2/content/scheduled')).items || []);
          } else if (dst) {
            if (!confirm(lt('confirmDel'))) return;
            await api('/api/v2/content/stories/' + dst.dataset.delstory, { method: 'DELETE' });
            toast(lt('deleted')); renderStories((await api('/api/v2/content/stories')).items || []);
          } else if (dt) {
            e.preventDefault();
            await api('/api/v2/content/topics/' + dt.dataset.deltopic, { method: 'DELETE' });
            renderTopics((await api('/api/v2/content/topics')).items || []);
          } else if (di) {
            if (!confirm(lt('confirmDel'))) return;
            await api('/api/v2/content/ideas/' + di.dataset.delidea, { method: 'DELETE' });
            toast(lt('deleted')); renderIdeas((await api('/api/v2/content/ideas')).items || []);
          }
        } catch (err) { toast(err.message); }
      };
      async function loadV3() {
        const L3 = {
          bn: { v3: "আরও — মন্তব্য, শুভেচ্ছা, গ্রুপ, ইনবক্স ও ব্যবসা", comments: "মন্তব্যের উত্তর (আপনার পোস্টের আসল মন্তব্য সহ)", commenter: "মন্তব্যকারী", commentText: "মন্তব্য", addComment: "মন্তব্য যোগ করুন", draft: "খসড়া লিখুন", reply: "উত্তর পাঠান (অনুমোদিত)", fromPosts: "আমার পোস্টের মন্তব্য দেখুন",
            greetings: "জন্মদিন ও শুভেচ্ছা পোস্ট", friend: "বন্ধুর নাম", occasion: "উপলক্ষ", date: "তারিখ", note: "নোট", upcoming: "আসন্ন শুভেচ্ছা", schedule: "শিডিউল করুন", when: "কখন (YYYY-MM-DD HH:MM)",
            groups: "গ্রুপ ও কমিউনিটি", groupId: "গ্রুপ ID", rule: "নিয়ম", topic: "আলোচনার বিষয়", flagReason: "ফ্ল্যাগের কারণ", addRule: "নিয়ম যোগ করুন", addTopic: "বিষয় যোগ করুন",
            inbox: "ইনবক্স বার্তার খসড়া উত্তর", sender: "প্রেরক", msg: "বার্তা", kind: "ধরন", stranger: "অপরিচিত",
            fact: "ভুয়া খবর যাচাই (স্থানীয় তালিকা — লাইভ ফ্যাক্ট-চেক নয়)", claim: "খবর/দাবি", source: "উৎসের নাম", check: "যাচাই করুন",
            live: "লাইভ ভিডিও পরিকল্পনা", liveTitle: "লাইভের শিরোনাম", liveDate: "তারিখ", liveTime: "সময় HH:MM", announce: "ঘোষণা শিডিউল করুন",
            usage: "সোশ্যাল মিডিয়া ব্যবহার (নিজে লেখা সময়)", app: "অ্যাপ", minutes: "মিনিট", log: "লগ করুন", report: "সপ্তাহের রিপোর্ট", limit: "দৈনিক সীমা (মিনিট)",
            biz: "ব্যবসায়িক পেজ", customer: "গ্রাহক", bizMsg: "বার্তা", bizReport: "সাপ্তাহিক সাড়ার রিপোর্ট",
            memes: "মিম ও মজার কনটেন্ট", memeTopic: "বিষয়", gen: "বানান",
            events: "অনলাইন অনুষ্ঠান", evTitle: "অনুষ্ঠানের নাম", venue: "স্থান", invite: "আমন্ত্রণের খসড়া", thanks: "ধন্যবাদ পোস্ট",
            copy: "কপিরাইট ও উৎস যাচাই", item: "জিনিসের নাম", licence: "লাইসেন্স (যেমন: CC0, নিজের কাজ)", checkCopy: "যাচাই করুন",
            subs: "ভিডিও সাবটাইটেল (আপনার লেখা ট্রান্সক্রিপ্ট থেকে SRT)", videoTitle: "ভিডিওর শিরোনাম", transcript: "ট্রান্সক্রিপ্ট লিখুন", makeSrt: "SRT বানান",
            collab: "কোলাব পরিকল্পনা", partner: "সহযোগী", collabTitle: "শিরোনাম",
            blogs: "ব্লগ লেখা", blogTopic: "বিষয়", points: "মূল পয়েন্ট (কমা দিয়ে)", genBlog: "ব্লগের খসড়া বানান",
            pods: "পডকাস্ট পরিকল্পনা", podTopic: "বিষয়", guest: "অতিথি", genPod: "স্ক্রিপ্ট বানান",
            rep: "অনলাইন খ্যাতি", platform: "প্ল্যাটফর্ম", mention: "উল্লেখ", profile: "প্রোফাইল", handle: "হ্যান্ডেল", bio: "বায়ো",
            earn: "সোশ্যাল মিডিয়া আয়", month: "মাস (YYYY-MM)", amount: "আয়", expense: "খরচ", earnReport: "মাসের হিসাব",
            alerts: "সতর্কবার্তা ও শিডিউল করা কাজ", jobs: "শিডিউলার জব", cancel: "বাতিল", del: "মুছুন", save: "সংরক্ষণ করুন", empty: "এখনো কিছু নেই।", saved: "সংরক্ষণ হয়েছে",
            crosspost: "ক্রস-পোস্ট (৫ প্ল্যাটফর্মের খসড়া)", format: "ফরম্যাট করুন", followers: "ফলোয়ার ট্র্যাকার", logFol: "লগ করুন", report: "রিপোর্ট",
            trending: "ট্রেন্ডিং (লাইভ কিনা সত্যি করে দেখাবে)", ranked: "র‍্যাঙ্ক করা হ্যাশট্যাগ", publish: "প্রকাশ করুন",
            approve: "অনুমোদন (শিডিউল)", schedFor: "কখন (YYYY-MM-DD HH:MM)", text: "লেখা", hashtagsLbl: "হ্যাশট্যাগ",
            extNote: "⚠️ বাইরের প্ল্যাটফর্মে (ফেসবুক/ইনস্টাগ্রাম) এই অ্যাপ থেকে সরাসরি পোস্ট/বার্তা পাঠানো যায় না — খসড়া এখানে বানিয়ে অনুমোদনের পর সেখানে কপি করে ব্যবহার করুন।",
            manNote: "ব্যবহারের সময় আপনি নিজে লিখেছেন — ফোনের স্ক্রিন-টাইম ডেটা এই অ্যাপ পায় না।" },
          en: { v3: "More — comments, greetings, groups, inbox & business", comments: "Comment replies (incl. real comments on your posts)", commenter: "Commenter", commentText: "Comment", addComment: "Add comment", draft: "Write draft", reply: "Send reply (approved)", fromPosts: "Show comments on my posts",
            greetings: "Birthday & greeting posts", friend: "Friend's name", occasion: "Occasion", date: "Date", note: "Note", upcoming: "Upcoming greetings", schedule: "Schedule", when: "When (YYYY-MM-DD HH:MM)",
            groups: "Groups & community", groupId: "Group ID", rule: "Rule", topic: "Discussion topic", flagReason: "Flag reason", addRule: "Add rule", addTopic: "Add topic",
            inbox: "Inbox draft replies", sender: "Sender", msg: "Message", kind: "Type", stranger: "Stranger",
            fact: "Fake-news check (local checklist — not a live fact-check)", claim: "News / claim", source: "Source name", check: "Check",
            live: "Live video planning", liveTitle: "Live title", liveDate: "Date", liveTime: "Time HH:MM", announce: "Schedule announcement",
            usage: "Social media usage (minutes you log)", app: "App", minutes: "Minutes", log: "Log", report: "Weekly report", limit: "Daily limit (minutes)",
            biz: "Business page", customer: "Customer", bizMsg: "Message", bizReport: "Weekly response report",
            memes: "Memes & fun content", memeTopic: "Topic", gen: "Generate",
            events: "Online events", evTitle: "Event name", venue: "Venue", invite: "Invitation draft", thanks: "Thank-you post",
            copy: "Copyright & source check", item: "Item name", licence: "Licence (e.g. CC0, own work)", checkCopy: "Check",
            subs: "Video subtitles (SRT from your typed transcript)", videoTitle: "Video title", transcript: "Type the transcript", makeSrt: "Make SRT",
            collab: "Collab planner", partner: "Partner", collabTitle: "Title",
            blogs: "Blog writing", blogTopic: "Topic", points: "Key points (comma separated)", genBlog: "Draft blog",
            pods: "Podcast planning", podTopic: "Topic", guest: "Guest", genPod: "Make script",
            rep: "Online reputation", platform: "Platform", mention: "Mention", profile: "Profile", handle: "Handle", bio: "Bio",
            earn: "Social media earnings", month: "Month (YYYY-MM)", amount: "Income", expense: "Expense", earnReport: "Monthly report",
            alerts: "Alerts & scheduled jobs", jobs: "Scheduler jobs", cancel: "Cancel", del: "Delete", save: "Save", empty: "Nothing here yet.", saved: "Saved",
            crosspost: "Cross-post (drafts for 5 platforms)", format: "Format", followers: "Follower tracker", logFol: "Log", report: "Report",
            trending: "Trending (honest about live vs fallback)", ranked: "Ranked hashtags", publish: "Publish",
            approve: "Approve (schedule)", schedFor: "Scheduled for (YYYY-MM-DD HH:MM)", text: "Text", hashtagsLbl: "Hashtags",
            extNote: "⚠️ This app cannot post/message directly to external platforms (Facebook/Instagram) — drafts are made here and, after your approval, you copy them there.",
            manNote: "Usage minutes are logged by you — this app cannot read the phone's screen-time data." }
        };
        const t3 = (k) => (L3[LANG] || L3.en)[k] || k;
        const v3 = document.createElement('div');
        v3.id = 'v3';
        view.appendChild(v3);
        const SEC_ICON = { comments: ['message', 'sky'], greet: ['gift', 'rose'], groups: ['users', 'teal'], inbox: ['mail', 'sky'], fact: ['shield', 'amber'], live: ['video', 'rose'], usage: ['clock', 'slate'], biz: ['briefcase', 'gold'], meme: ['spark', 'amber'], events: ['calendar', 'teal'], copy: ['doc', 'slate'], subs: ['video', 'sky'], collab: ['users', 'green'], blog: ['edit', 'slate'], cross: ['send', 'sky'], fol: ['trend', 'teal'], trend: ['trend', 'amber'], pod: ['mic', 'teal'], rep: ['star', 'gold'], earn: ['money', 'gold'], alerts: ['bell', 'rose'] };
        const sec = (id, title, inner) => { const m = SEC_ICON[id] || ['info', 'slate']; return '<div class="crd" id="v3-' + id + '">' + ckHead(m[0], title, null, null, m[1]) + '<div class="crd-body">' + inner + '</div></div>'; };
        const fld = (label, inner) => '<div class="field"><label>' + esc(label) + '</label>' + inner + '</div>';
        const inp = (id, ph) => '<input id="' + id + '" placeholder="' + esc(ph || '') + '">';
        const ta = (id, ph) => '<textarea id="' + id + '" placeholder="' + esc(ph || '') + '"></textarea>';
        const btn = (id, label, cls) => '<button class="btn ' + (cls || 'btn-primary') + '" id="' + id + '">' + esc(label) + '</button>';
        let html = '<div class="crd"><div class="crd-body" style="display:flex;gap:12px;align-items:flex-start;padding-top:16px"><span class="crd-ico tint-amber">' + (K ? K.icon('alert', 21) : '') + '</span><div><h2 style="margin:0 0 4px">' + esc(t3('v3')) + '</h2><p class="muted" style="margin:0;line-height:1.55">' + esc(t3('extNote')) + '</p></div></div></div>';
        html += sec('comments', t3('comments'),
          '<div class="field-row">' + fld(t3('commenter'), inp('v3-cm-who')) + fld(t3('commentText'), inp('v3-cm-text')) + '</div>' + btn('v3-cm-add', t3('addComment')) + ' ' + btn('v3-cm-posts', t3('fromPosts'), 'btn-sm btn-outline') + '<div id="v3-cm-list" style="margin-top:12px"></div>');
        html += sec('greet', t3('greetings'),
          '<div class="form-grid form-grid-3">' + fld(t3('friend'), inp('v3-gr-name')) + fld(t3('occasion'), '<select id="v3-gr-occ"><option value="birthday">Birthday</option><option value="anniversary">Anniversary</option><option value="job">Job</option><option value="wedding">Wedding</option><option value="other">Other</option></select>') + fld(t3('date'), inp('v3-gr-date', '2026-12-20')) + '</div>' + btn('v3-gr-add', t3('save')) + ' ' + btn('v3-gr-up', t3('upcoming'), 'btn-sm btn-outline') + '<div id="v3-gr-list" style="margin-top:12px"></div>');
        html += sec('groups', t3('groups'),
          '<p class="muted">WhatsApp groups are never read here — only your in-app groups.</p>'
          + fld(t3('groupId'), inp('v3-gp-id', '1')) + '<div class="field-row">' + fld(t3('rule'), inp('v3-gp-rule')) + fld(t3('topic'), inp('v3-gp-topic')) + '</div>' + btn('v3-gp-rule-add', t3('addRule')) + ' ' + btn('v3-gp-topic-add', t3('addTopic'), 'btn-sm btn-outline') + '<div id="v3-gp-list" style="margin-top:12px"></div>');
        html += sec('inbox', t3('inbox'),
          '<div class="field-row">' + fld(t3('sender'), inp('v3-ib-who')) + fld(t3('kind'), '<select id="v3-ib-kind"><option value="personal">Personal</option><option value="business">Business</option><option value="urgent">Urgent</option><option value="other">Other</option></select>') + '</div>' + fld(t3('msg'), ta('v3-ib-body')) + '<label class="switch"><input type="checkbox" id="v3-ib-str"><span class="switch-track" aria-hidden="true"></span><span class="switch-label">' + esc(t3('stranger')) + '</span></label><br>' + btn('v3-ib-add', t3('save')) + '<div id="v3-ib-list" style="margin-top:12px"></div>');
        html += sec('fact', t3('fact'),
          fld(t3('claim'), ta('v3-fc-claim')) + '<div class="field-row">' + fld(t3('source'), inp('v3-fc-src')) + fld(t3('date'), inp('v3-fc-date', '2026-12-01')) + '</div>' + btn('v3-fc-add', t3('check')) + '<div id="v3-fc-out" style="margin-top:12px"></div>');
        html += sec('live', t3('live'),
          '<div class="form-grid form-grid-3">' + fld(t3('liveTitle'), inp('v3-lv-title')) + fld(t3('liveDate'), inp('v3-lv-date', '2026-12-10')) + fld(t3('liveTime'), inp('v3-lv-time', '20:00')) + '</div>' + btn('v3-lv-add', t3('save')) + '<div id="v3-lv-list" style="margin-top:12px"></div>');
        html += sec('usage', t3('usage') + ' — ' + t3('manNote'),
          '<div class="form-grid form-grid-3">' + fld(t3('app'), inp('v3-us-app', 'Facebook')) + fld(t3('minutes'), inp('v3-us-min', '45')) + fld(t3('limit'), inp('v3-us-lim', '60')) + '</div>' + btn('v3-us-add', t3('log')) + ' ' + btn('v3-us-rep', t3('report'), 'btn-sm btn-outline') + '<div id="v3-us-out" style="margin-top:12px"></div>');
        html += sec('biz', t3('biz'),
          '<div class="field-row">' + fld(t3('customer'), inp('v3-bz-who')) + fld(t3('kind'), '<select id="v3-bz-kind"><option value="question">Question</option><option value="review">Review</option><option value="complaint">Complaint</option><option value="order">Order</option></select>') + '</div>' + fld(t3('bizMsg'), ta('v3-bz-msg')) + btn('v3-bz-add', t3('save')) + ' ' + btn('v3-bz-rep', t3('bizReport'), 'btn-sm btn-outline') + '<div id="v3-bz-list" style="margin-top:12px"></div>');
        html += sec('meme', t3('memes'),
          fld(t3('memeTopic'), inp('v3-mm-topic')) + btn('v3-mm-add', t3('gen')) + '<div id="v3-mm-list" style="margin-top:12px"></div>');
        html += sec('events', t3('events'),
          '<div class="form-grid form-grid-3">' + fld(t3('evTitle'), inp('v3-ev-title')) + fld(t3('date'), inp('v3-ev-date', '2026-12-15')) + fld(t3('venue'), inp('v3-ev-venue')) + '</div>' + btn('v3-ev-add', t3('save')) + '<div id="v3-ev-list" style="margin-top:12px"></div>');
        html += sec('copy', t3('copy'),
          '<div class="field-row">' + fld(t3('item'), inp('v3-cp-item')) + fld(t3('licence'), inp('v3-cp-lic', 'CC0')) + '</div>' + btn('v3-cp-add', t3('checkCopy')) + '<div id="v3-cp-list" style="margin-top:12px"></div>');
        html += sec('subs', t3('subs'),
          fld(t3('videoTitle'), inp('v3-sb-title')) + fld(t3('transcript'), ta('v3-sb-text')) + btn('v3-sb-add', t3('makeSrt')) + '<div id="v3-sb-out" style="margin-top:12px"></div>');
        html += sec('collab', t3('collab'),
          '<div class="form-grid form-grid-3">' + fld(t3('partner'), inp('v3-cl-partner')) + fld(t3('collabTitle'), inp('v3-cl-title')) + fld(t3('date'), inp('v3-cl-date', '2026-12-20')) + '</div>' + btn('v3-cl-add', t3('save')) + '<div id="v3-cl-list" style="margin-top:12px"></div>');
        html += sec('blog', t3('blogs'),
          fld(t3('blogTopic'), inp('v3-bg-topic')) + fld(t3('points'), inp('v3-bg-points')) + btn('v3-bg-add', t3('genBlog')) + '<div id="v3-bg-list" style="margin-top:12px"></div>');
        html += sec('cross', t3('crosspost'),
          '<p class="muted">' + esc(t3('extNote')) + '</p>' + fld(t3('text'), ta('v3-xp-text')) + fld(t3('hashtagsLbl'), inp('v3-xp-hash', '#football #dhaka')) + btn('v3-xp-fmt', t3('format')) + ' ' + btn('v3-xp-list', t3('draft'), 'btn-sm btn-outline') + '<div id="v3-xp-out" style="margin-top:12px"></div>');
        html += sec('fol', t3('followers'),
          '<div class="form-grid form-grid-3">' + fld(t3('platform'), '<select id="v3-fo-plat"><option>instagram</option><option>facebook</option><option>threads</option><option>youtube</option><option>tiktok</option></select>') + fld(t3('followers'), inp('v3-fo-count', '100')) + fld(t3('date'), inp('v3-fo-date', '2026-11-30')) + '</div>' + btn('v3-fo-add', t3('logFol')) + ' ' + btn('v3-fo-rep', t3('report'), 'btn-sm btn-outline') + '<div id="v3-fo-out" style="margin-top:12px"></div>');
        html += sec('trend', t3('trending'),
          fld(t3('topic'), inp('v3-tr-topic', 'football')) + btn('v3-tr-go', t3('check')) + ' ' + btn('v3-tr-rank', t3('ranked'), 'btn-sm btn-outline') + '<div id="v3-tr-out" style="margin-top:12px"></div>');
        html += sec('pod', t3('pods'),
          '<div class="field-row">' + fld(t3('podTopic'), inp('v3-pd-topic')) + fld(t3('guest'), inp('v3-pd-guest')) + '</div>' + btn('v3-pd-add', t3('genPod')) + '<div id="v3-pd-list" style="margin-top:12px"></div>');
        html += sec('rep', t3('rep'),
          '<div class="field-row">' + fld(t3('platform'), inp('v3-rp-plat', 'Facebook')) + fld(t3('mention'), inp('v3-rp-mention')) + '</div>' + btn('v3-rp-add', t3('save')) + ' ' + btn('v3-rp-prof', t3('profile'), 'btn-sm btn-outline') + '<div id="v3-rp-list" style="margin-top:12px"></div>');
        html += sec('earn', t3('earn'),
          '<div class="form-grid form-grid-4">' + fld(t3('platform'), inp('v3-er-plat', 'YouTube')) + fld(t3('month'), inp('v3-er-month', '2026-11')) + fld(t3('amount'), inp('v3-er-amt', '5000')) + fld(t3('expense'), inp('v3-er-exp', '1000')) + '</div>' + btn('v3-er-add', t3('save')) + ' ' + btn('v3-er-rep', t3('earnReport'), 'btn-sm btn-outline') + '<div id="v3-er-out" style="margin-top:12px"></div>');
        html += sec('alerts', t3('alerts'), '<div id="v3-al-list"></div><div id="v3-jb-list" style="margin-top:12px"></div>');
        v3.innerHTML = html;
        const val = (id) => document.querySelector('#' + id).value;
        const listHtml = (items, fmt) => items.length ? items.map(fmt).join('') : ckEmpty('info', t3('empty'), '', 'slate');
        const refresh = async () => {
          try {
            const cm = await api('/api/v2/content/comments');
            document.querySelector('#v3-cm-list').innerHTML = listHtml(cm.items || [], (c) => row('<div class="crd-row-t">' + esc(c.comment_text) + '</div><div class="crd-row-s">' + esc(c.commenter || '') + ' · ' + esc(c.kind) + (c.flagged ? ' · ⚠️' : '') + ' · ' + esc(c.status) + '</div>' + (c.reply_draft ? '<div class="crd-row-s">✍ ' + esc(c.reply_draft) + '</div>' : ''), '<button class="btn btn-sm btn-outline" data-v3cmdraft="' + c.id + '">' + esc(t3('draft')) + '</button> <button class="btn btn-sm btn-primary" data-v3cmreply="' + c.id + '">' + esc(t3('reply')) + '</button> <button class="btn btn-sm btn-danger" data-v3del="comments/' + c.id + '">✕</button>', 'message', 'sky'));
            const gr = await api('/api/v2/content/greetings');
            document.querySelector('#v3-gr-list').innerHTML = listHtml(gr.items || [], (g) => row('<div class="crd-row-t">' + esc(g.friend_name) + ' — ' + esc(g.occasion) + ' · ' + esc(g.occ_date) + '</div><div class="crd-row-s">' + esc(g.draft || '') + '</div>', '<button class="btn btn-sm btn-danger" data-v3del="greetings/' + g.id + '">✕</button>', 'gift', 'rose'));
            const ib = await api('/api/v2/content/inbox');
            document.querySelector('#v3-ib-list').innerHTML = listHtml(ib.items || [], (m) => row('<div class="crd-row-t">' + esc(m.sender) + ' — ' + esc(m.body.slice(0, 100)) + '</div><div class="crd-row-s">' + esc(m.kind) + ' · ' + esc(m.status) + '</div>' + (m.draft_reply ? '<div class="crd-row-s">✍ ' + esc(m.draft_reply) + '</div>' : ''), '<button class="btn btn-sm btn-outline" data-v3ibdraft="' + m.id + '">' + esc(t3('draft')) + '</button> <button class="btn btn-sm btn-danger" data-v3del="inbox/' + m.id + '">✕</button>', 'mail', 'sky'));
            const lv = await api('/api/v2/content/live');
            document.querySelector('#v3-lv-list').innerHTML = listHtml(lv.items || [], (p) => row('<div class="crd-row-t">' + esc(p.title) + '</div><div class="crd-row-s">' + esc(p.live_date) + ' ' + esc(p.live_time || '') + ' · ' + esc(p.status) + '</div>', '<button class="btn btn-sm btn-danger" data-v3del="live/' + p.id + '">✕</button>', 'video', 'rose'));
            const bz = await api('/api/v2/content/business');
            document.querySelector('#v3-bz-list').innerHTML = listHtml(bz.items || [], (b) => row('<div class="crd-row-t">' + esc(b.customer) + ' — ' + esc(b.message.slice(0, 100)) + '</div><div class="crd-row-s">' + esc(b.kind) + ' · ' + esc(b.status) + '</div>' + (b.draft_reply ? '<div class="crd-row-s">✍ ' + esc(b.draft_reply) + '</div>' : ''), '<button class="btn btn-sm btn-outline" data-v3bzdraft="' + b.id + '">' + esc(t3('draft')) + '</button> <button class="btn btn-sm btn-danger" data-v3del="business/' + b.id + '">✕</button>', 'briefcase', 'gold'));
            const mm = await api('/api/v2/content/memes');
            document.querySelector('#v3-mm-list').innerHTML = listHtml(mm.items || [], (m) => row('<div class="crd-row-t">' + esc(m.caption) + '</div><div class="crd-row-s">' + esc(m.topic) + '</div>', '<button class="btn btn-sm btn-danger" data-v3del="memes/' + m.id + '">✕</button>', 'spark', 'amber'));
            const ev = await api('/api/v2/content/events');
            document.querySelector('#v3-ev-list').innerHTML = listHtml(ev.items || [], (e) => row('<div class="crd-row-t">' + esc(e.title) + '</div><div class="crd-row-s">' + esc(e.event_date) + ' · ' + esc(e.venue || '') + ' · ' + e.guests + ' guests</div>', '<button class="btn btn-sm btn-outline" data-v3evinvite="' + e.id + '">' + esc(t3('invite')) + '</button> <button class="btn btn-sm btn-danger" data-v3del="events/' + e.id + '">✕</button>', 'calendar', 'teal'));
            const cp = await api('/api/v2/content/copyright');
            document.querySelector('#v3-cp-list').innerHTML = listHtml(cp.items || [], (c) => row('<div class="crd-row-t">' + esc(c.item_name) + ' — ' + esc(c.verdict) + '</div><div class="crd-row-s">' + esc(c.notes || '') + '</div>', '<button class="btn btn-sm btn-danger" data-v3del="copyright/' + c.id + '">✕</button>', 'doc', 'slate'));
            const cl = await api('/api/v2/content/collabs');
            document.querySelector('#v3-cl-list').innerHTML = listHtml(cl.items || [], (c) => row('<div class="crd-row-t">' + esc(c.title) + ' — ' + esc(c.partner) + '</div><div class="crd-row-s">' + esc(c.plan_text || '') + '</div>', '<button class="btn btn-sm btn-danger" data-v3del="collabs/' + c.id + '">✕</button>', 'users', 'green'));
            const bg = await api('/api/v2/content/blogs');
            document.querySelector('#v3-bg-list').innerHTML = listHtml(bg.items || [], (b) => row('<div class="crd-row-t">' + esc(b.title) + '</div><div class="crd-row-s">' + esc(b.topic) + ' · ' + esc(b.status) + '</div>', (b.status !== 'published' ? '<button class="btn btn-sm btn-primary" data-v3bgpub="' + b.id + '">' + esc(t3('publish')) + '</button> ' : '') + '<button class="btn btn-sm btn-danger" data-v3del="blogs/' + b.id + '">✕</button>', 'edit', 'slate'));
            const pd = await api('/api/v2/content/podcasts');
            document.querySelector('#v3-pd-list').innerHTML = listHtml(pd.items || [], (p) => row('<div class="crd-row-t">' + esc(p.title) + '</div><div class="crd-row-s">' + esc(p.topic) + ' · ' + esc(p.status) + '</div>', '<button class="btn btn-sm btn-danger" data-v3del="podcasts/' + p.id + '">✕</button>', 'mic', 'teal'));
            const rp = await api('/api/v2/content/reputation');
            document.querySelector('#v3-rp-list').innerHTML = listHtml(rp.items || [], (r) => row('<div class="crd-row-t">' + esc(r.platform) + ' — ' + esc(r.mention.slice(0, 100)) + '</div><div class="crd-row-s">' + esc(r.kind) + ' · ' + esc(r.status) + '</div>', '<button class="btn btn-sm btn-outline" data-v3rpdraft="' + r.id + '">' + esc(t3('draft')) + '</button> <button class="btn btn-sm btn-danger" data-v3del="reputation/' + r.id + '">✕</button>', 'star', 'gold'));
            const al = await api('/api/v2/content/alerts');
            document.querySelector('#v3-al-list').innerHTML = listHtml(al.items || [], (a) => row('<div class="crd-row-t">' + esc(a.title) + '</div><div class="crd-row-s">' + esc(a.body || '') + ' · ' + esc(fmtDate(a.created_at)) + '</div>', '', 'bell', 'rose'));
            const jb = await api('/api/v2/content/jobs');
            document.querySelector('#v3-jb-list').innerHTML = '<h3>' + esc(t3('jobs')) + '</h3>' + listHtml(jb.items || [], (j) => row('<div class="crd-row-t">' + esc(String(j.kind || '').replace(/_/g, ' ')) + ' — ' + esc(j.run_at) + '</div><div class="crd-row-s">' + esc(j.status) + ' · ' + esc(j.repeat || '') + '</div>', (j.status === 'pending' ? '<button class="btn btn-sm btn-danger" data-v3job="' + j.id + '">' + esc(t3('cancel')) + '</button>' : ''), 'clock', 'sky'));
          } catch (e) { toast(e.message); }
        };
        const post = async (path, body) => { await api(path, { method: 'POST', body: JSON.stringify(body || {}) }); toast(t3('saved')); refresh(); };
        document.querySelector('#v3-cm-add').onclick = () => post('/api/v2/content/comments', { commenter: val('v3-cm-who'), comment_text: val('v3-cm-text') }).catch((e) => toast(e.message));
        document.querySelector('#v3-cm-posts').onclick = async () => { try { const d = await api('/api/v2/content/comments/from-posts'); document.querySelector('#v3-cm-list').innerHTML = listHtml(d.items || [], (c) => row('<div class="crd-row-t">' + esc(c.body) + '</div><div class="crd-row-s">' + esc(c.commenter || '') + ' · ' + esc(c.kind) + '</div>', '', 'message', 'sky')); } catch (e) { toast(e.message); } };
        document.querySelector('#v3-gr-add').onclick = () => post('/api/v2/content/greetings', { friend_name: val('v3-gr-name'), occasion: val('v3-gr-occ'), occ_date: val('v3-gr-date') }).catch((e) => toast(e.message));
        document.querySelector('#v3-gr-up').onclick = async () => { try { const d = await api('/api/v2/content/greetings/upcoming'); document.querySelector('#v3-gr-list').innerHTML = listHtml(d.items || [], (g) => row('<div class="crd-row-t">' + esc(g.friend_name) + ' — ' + esc(g.occasion) + '</div><div class="crd-row-s">' + esc(g.next_date || g.occ_date) + ' · ' + g.days_left + ' days</div>', '', 'gift', 'rose')); } catch (e) { toast(e.message); } };
        document.querySelector('#v3-gp-rule-add').onclick = () => post('/api/v2/content/groups/' + encodeURIComponent(val('v3-gp-id')) + '/rules', { rule_text: val('v3-gp-rule') }).catch((e) => toast(e.message));
        document.querySelector('#v3-gp-topic-add').onclick = () => post('/api/v2/content/groups/' + encodeURIComponent(val('v3-gp-id')) + '/topics', { topic: val('v3-gp-topic') }).catch((e) => toast(e.message));
        document.querySelector('#v3-ib-add').onclick = () => post('/api/v2/content/inbox', { sender: val('v3-ib-who'), body: val('v3-ib-body'), kind: val('v3-ib-kind'), is_stranger: document.querySelector('#v3-ib-str').checked }).catch((e) => toast(e.message));
        document.querySelector('#v3-fc-add').onclick = async () => { try { const d = await api('/api/v2/content/factcheck', { method: 'POST', body: JSON.stringify({ claim: val('v3-fc-claim'), source_name: val('v3-fc-src'), claim_date: val('v3-fc-date') }) }); document.querySelector('#v3-fc-out').innerHTML = '<p><b>' + esc(d.item.verdict) + '</b> — ' + esc(d.item.reasons) + '</p><p class="muted">' + esc(d.note_en) + '</p>'; } catch (e) { toast(e.message); } };
        document.querySelector('#v3-lv-add').onclick = () => post('/api/v2/content/live', { title: val('v3-lv-title'), live_date: val('v3-lv-date'), live_time: val('v3-lv-time') }).catch((e) => toast(e.message));
        document.querySelector('#v3-us-add').onclick = async () => { try { await api('/api/v2/content/usage', { method: 'POST', body: JSON.stringify({ app: val('v3-us-app'), minutes: Number(val('v3-us-min')) }) }); if (val('v3-us-lim')) await api('/api/v2/content/usage/limits', { method: 'POST', body: JSON.stringify({ app: val('v3-us-app'), daily_limit: Number(val('v3-us-lim')) }) }); toast(t3('saved')); } catch (e) { toast(e.message); } };
        document.querySelector('#v3-us-rep').onclick = async () => { try { const d = await api('/api/v2/content/usage/report'); document.querySelector('#v3-us-out').innerHTML = '<p>Total (7d): <b>' + d.total_minutes + ' min</b> · Top app: ' + esc(d.top_app || '—') + '</p>' + (d.by_app || []).map((a) => '<p>' + esc(a.app) + ': ' + a.minutes + ' min</p>').join(''); } catch (e) { toast(e.message); } };
        document.querySelector('#v3-bz-add').onclick = () => post('/api/v2/content/business', { customer: val('v3-bz-who'), kind: val('v3-bz-kind'), message: val('v3-bz-msg') }).catch((e) => toast(e.message));
        document.querySelector('#v3-bz-rep').onclick = async () => { try { const d = await api('/api/v2/content/business/report'); document.querySelector('#v3-bz-list').innerHTML = '<p>' + esc(JSON.stringify(d.by_kind)) + ' · Unreplied complaints: ' + d.unreplied_complaints + '</p>'; } catch (e) { toast(e.message); } };
        document.querySelector('#v3-mm-add').onclick = () => post('/api/v2/content/memes', { topic: val('v3-mm-topic') }).catch((e) => toast(e.message));
        document.querySelector('#v3-ev-add').onclick = () => post('/api/v2/content/events', { title: val('v3-ev-title'), event_date: val('v3-ev-date'), venue: val('v3-ev-venue') }).catch((e) => toast(e.message));
        document.querySelector('#v3-cp-add').onclick = () => post('/api/v2/content/copyright', { item_name: val('v3-cp-item'), licence: val('v3-cp-lic') }).catch((e) => toast(e.message));
        document.querySelector('#v3-sb-add').onclick = async () => { try { const d = await api('/api/v2/content/subtitles', { method: 'POST', body: JSON.stringify({ video_title: val('v3-sb-title'), transcript: val('v3-sb-text') }) }); document.querySelector('#v3-sb-out').innerHTML = '<pre>' + esc(d.item.srt) + '</pre><p class="muted">' + esc(d.note_en) + '</p>'; } catch (e) { toast(e.message); } };
        document.querySelector('#v3-cl-add').onclick = () => post('/api/v2/content/collabs', { partner: val('v3-cl-partner'), title: val('v3-cl-title'), plan_date: val('v3-cl-date') }).catch((e) => toast(e.message));
        document.querySelector('#v3-bg-add').onclick = () => post('/api/v2/content/blogs', { topic: val('v3-bg-topic'), points: val('v3-bg-points') }).catch((e) => toast(e.message));
        // Cross-post: format one text into 5 platform drafts, then approve (schedule) or delete
        const renderXpDrafts = (drafts) => {
          document.querySelector('#v3-xp-out').innerHTML = (drafts || []).length ? (drafts || []).map((d) => row('<div class="crd-row-t"><b>' + esc(d.platform) + '</b> — ' + esc(d.status || 'draft') + '</div><div class="crd-row-s">' + esc((d.body || '').slice(0, 200)) + '</div><div class="crd-chips">' + ckChip(d.status || 'draft', d.status === 'approved' ? 'ok' : 'info') + '</div>', (d.status !== 'approved' ? '<button class="btn btn-sm btn-primary" data-v3xpappr="' + d.id + '">' + esc(t3('approve')) + '</button> ' : '') + '<button class="btn btn-sm btn-danger" data-v3xpdel="' + d.id + '">✕</button>', 'send', 'sky')).join('') : ckEmpty('send', t3('empty'), '', 'sky');
          document.querySelectorAll('[data-v3xpappr]').forEach((b) => b.onclick = async () => {
            const when = prompt(t3('schedFor'), '2026-12-02 09:00');
            if (!when) return;
            try { await api('/api/v2/content/crosspost/drafts/' + b.dataset.v3xpappr + '/approve', { method: 'POST', body: JSON.stringify({ scheduled_for: when }) }); toast(t3('saved')); loadXpDrafts(); } catch (e) { toast(e.message); }
          });
          document.querySelectorAll('[data-v3xpdel]').forEach((b) => b.onclick = async () => { if (!confirm(t3('del') + '?')) return; try { await api('/api/v2/content/crosspost/drafts/' + b.dataset.v3xpdel, { method: 'DELETE' }); loadXpDrafts(); } catch (e) { toast(e.message); } });
        };
        const loadXpDrafts = async () => { try { const d = await api('/api/v2/content/crosspost/drafts'); renderXpDrafts(d.drafts || d.items || []); } catch (e) { toast(e.message); } };
        document.querySelector('#v3-xp-fmt').onclick = async () => {
          try { const d = await api('/api/v2/content/crosspost/format', { method: 'POST', body: JSON.stringify({ text: val('v3-xp-text'), hashtags: val('v3-xp-hash') }) }); renderXpDrafts(d.drafts || d.items || []); } catch (e) { toast(e.message); }
        };
        document.querySelector('#v3-xp-list').onclick = loadXpDrafts;
        // Followers: log a count, then report growth
        document.querySelector('#v3-fo-add').onclick = async () => {
          try { await api('/api/v2/content/followers/log', { method: 'POST', body: JSON.stringify({ platform: val('v3-fo-plat'), followers: Number(val('v3-fo-count')), logged_date: val('v3-fo-date') }) }); toast(t3('saved')); } catch (e) { toast(e.message); }
        };
        document.querySelector('#v3-fo-rep').onclick = async () => {
          try {
            const d = await api('/api/v2/content/followers/report');
            const per = d.per_platform || {};
            document.querySelector('#v3-fo-out').innerHTML = Object.keys(per).map((p) => '<p><b>' + esc(p) + '</b>: +' + esc(String(per[p].growth)) + ' (' + esc(String(per[p].growth_pct)) + '%)' + (per[p].best_post ? ' · ' + esc(t3('best') || 'best') + ': ' + esc(per[p].best_post) : '') + '</p>').join('') + '<p class="muted">' + esc((d.tips || []).join(' ')) + '</p>';
          } catch (e) { toast(e.message); }
        };
        // Trending: honest about live vs fallback
        document.querySelector('#v3-tr-go').onclick = async () => {
          try {
            const d = await api('/api/v2/content/trending?topic=' + encodeURIComponent(val('v3-tr-topic')));
            const tags = d.trending || d.fallback_hashtags || d.hashtags || [];
            document.querySelector('#v3-tr-out').innerHTML = '<p><b>' + (d.live_available ? (LANG === 'bn' ? 'লাইভ ডেটা' : 'Live data') : (LANG === 'bn' ? 'লাইভ ডেটা নেই — ফলব্যাক তালিকা' : 'No live data — fallback list')) + '</b></p>' + (tags.length ? tags.map((x) => '<span class="chip">' + esc(typeof x === 'string' ? x : (x.hashtag || x.topic || JSON.stringify(x))) + '</span>').join(' ') : ckEmpty('trend', t3('empty'), '', 'amber'));
          } catch (e) { toast(e.message); }
        };
        document.querySelector('#v3-tr-rank').onclick = async () => {
          try {
            const d = await api('/api/v2/content/hashtags/ranked');
            document.querySelector('#v3-tr-out').innerHTML = (d.ranked || []).map((r) => '<p><b>' + esc(r.hashtag) + '</b> — ' + esc(String(r.uses)) + ' ' + (LANG === 'bn' ? 'বার' : 'uses') + '</p>').join('') || ckEmpty('trend', t3('empty'), '', 'amber');
          } catch (e) { toast(e.message); }
        };
        document.querySelector('#v3-pd-add').onclick = () => post('/api/v2/content/podcasts', { topic: val('v3-pd-topic'), guest: val('v3-pd-guest') }).catch((e) => toast(e.message));
        document.querySelector('#v3-rp-add').onclick = () => post('/api/v2/content/reputation', { platform: val('v3-rp-plat'), mention: val('v3-rp-mention') }).catch((e) => toast(e.message));
        document.querySelector('#v3-rp-prof').onclick = async () => { try { const d = await api('/api/v2/content/profiles'); document.querySelector('#v3-rp-list').innerHTML = '<p>Bios consistent: ' + d.bios_consistent + '</p>' + listHtml(d.items || [], (p) => row('<div class="crd-row-t">' + esc(p.platform) + ' — ' + esc(p.handle) + '</div><div class="crd-row-s">' + esc(p.bio) + '</div>', '', 'star', 'gold')); } catch (e) { toast(e.message); } };
        document.querySelector('#v3-er-add').onclick = () => post('/api/v2/content/earnings', { platform: val('v3-er-plat'), month: val('v3-er-month'), amount: Number(val('v3-er-amt')), expense: Number(val('v3-er-exp')) }).catch((e) => toast(e.message));
        document.querySelector('#v3-er-rep').onclick = async () => { try { const d = await api('/api/v2/content/earnings/report?month=' + encodeURIComponent(val('v3-er-month'))); document.querySelector('#v3-er-out').innerHTML = '<p>Income: <b>' + d.total_income + '</b> · Expense: ' + d.total_expense + ' · Profit: <b>' + d.profit + '</b></p>'; } catch (e) { toast(e.message); } };
        v3.addEventListener('click', async (e) => {
          try {
            const del = e.target.closest('[data-v3del]');
            const cd = e.target.closest('[data-v3cmdraft]');
            const cr = e.target.closest('[data-v3cmreply]');
            const ib = e.target.closest('[data-v3ibdraft]');
            const bz = e.target.closest('[data-v3bzdraft]');
            const rp = e.target.closest('[data-v3rpdraft]');
            const ev = e.target.closest('[data-v3evinvite]');
            const jb = e.target.closest('[data-v3job]');
            const bgpub = e.target.closest('[data-v3bgpub]');
            if (del) { if (!confirm(t3('del') + '?')) return; await api('/api/v2/content/' + del.dataset.v3del, { method: 'DELETE' }); toast(t3('saved')); refresh(); }
            else if (bgpub) { await api('/api/v2/content/blogs/' + bgpub.dataset.v3bgpub + '/publish', { method: 'POST', body: '{}' }); toast(t3('saved')); refresh(); }
            else if (cd) { await api('/api/v2/content/comments/' + cd.dataset.v3cmdraft + '/draft', { method: 'POST', body: '{}' }); refresh(); }
            else if (cr) { const d = await api('/api/v2/content/comments/' + cr.dataset.v3cmreply + '/draft', { method: 'POST', body: '{}' }); const reply = prompt('Reply:', d.draft || ''); if (reply) { await api('/api/v2/content/comments/' + cr.dataset.v3cmreply + '/reply', { method: 'POST', body: JSON.stringify({ reply }) }); refresh(); } }
            else if (ib) { await api('/api/v2/content/inbox/' + ib.dataset.v3ibdraft + '/draft', { method: 'POST', body: '{}' }); refresh(); }
            else if (bz) { await api('/api/v2/content/business/' + bz.dataset.v3bzdraft + '/draft', { method: 'POST', body: '{}' }); refresh(); }
            else if (rp) { const d = await api('/api/v2/content/reputation/' + rp.dataset.v3rpdraft + '/draft', { method: 'POST', body: '{}' }); toast(d.draft); refresh(); }
            else if (ev) { const d = await api('/api/v2/content/events/' + ev.dataset.v3evinvite + '/invite', { method: 'POST', body: '{}' }); toast(d.draft); }
            else if (jb) { await api('/api/v2/content/jobs/' + jb.dataset.v3job, { method: 'DELETE' }); toast(t3('saved')); refresh(); }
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
