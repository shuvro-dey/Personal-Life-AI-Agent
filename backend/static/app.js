/* Shuvro — Personal Life AI Agent + Social (Phase 1 MVP)
   Vanilla JS SPA. Calls ONLY the endpoints in API_CONTRACT.md.
   No external URLs, no frameworks. Bengali + English i18n. */
'use strict';

/* ================= i18n ================= */
const I18N = {
  bn: {
    skip:'মূল বিষয়ে যান', appName:'পার্সোনাল লাইফ AI অ্যাসিস্ট্যান্ট', appTag:'AI পার্সোনাল লাইফ অ্যাসিস্ট্যান্ট',
    searchLabel:'মানুষ খুঁজুন', searchPh:'মানুষ খুঁজুন…',
    aiCardTitle:'আপনার AI সহকারী', aiCardText:'বাংলা বা ইংরেজিতে জিজ্ঞেস করুন। আপনার অনুমোদন ছাড়া কিছুই পাঠানো বা পোস্ট করা হয় না।',
    askAi:'AI-কে জিজ্ঞেস করুন', phase2Title:'Phase 3-এ আসছে', phase2Text:'বাকি ফিচারগুলোর জন্য লাইভ বাইরের সেবা, অফিসিয়াল ডেটা বা GPU ট্রেনিং লাগে — সেগুলো সৎভাবে তালিকায় আছে, ভান করা হয়নি।',
    seeAllFeatures:'৬৩৩টি ফিচার দেখুন', sidebarFoot:'চিরকাল ফ্রি। কোনো পেইড API নেই। আপনার ডেটা আপনারই।',
    navDashboard:'ড্যাশবোর্ড', navFeed:'ফিড', navVideos:'ভিডিও', navMusic:'মিউজিক', navStorage:'স্টোরেজ', navMap:'মানচিত্র', navZerotouch:'সকালের ব্রিফিং', navFriends:'বন্ধু', navGroups:'গ্রুপ',
    navMessages:'মেসেজ', navEmail:'ইমেইল', navBlc:'বিএলসি', navAi:'AI সহকারী', navProfile:'প্রোফাইল', navSettings:'সেটিংস', navAudit:'অডিট লগ', navFeatures:'ফিচার', navApps:'সব অ্যাপ',
    email:'ইমেইল', emailSub:'আপনার আসল মেইলবক্স — Gmail/Outlook/Yahoo। AI পড়ে, বুঝে, খসড়া বানায়; পাঠানোর আগে আপনি অনুমোদন দেন।',
    emailConnect:'ইমেইল কানেক্ট করুন', emailProvider:'প্রদানকারী', emailAddress:'ইমেইল ঠিকানা', emailAppPw:'অ্যাপ পাসওয়ার্ড (১৬ অক্ষর)', emailAppPwHelp:'এটা আপনার সাধারণ পাসওয়ার্ড নয়! Gmail: Google Account → Security → 2-Step Verification চালু → App passwords → Mail-এর জন্য বানান। যেকোনো সময় বাতিল করা যায়।',
    emailPoll:'কত মিনিট পর পর চেক করবে', emailConnectBtn:'কানেক্ট করুন', emailDisconnect:'সংযোগ বিচ্ছিন্ন করুন',
    emailInbox:'ইনবক্স', emailSync:'এখনই সিঙ্ক করুন', emailNoMail:'এখনো কোনো মেইল নেই। সিঙ্ক করুন।', emailReply:'উত্তরের খসড়া', emailCompose:'নতুন মেইল লিখুন', emailTo:'প্রাপক', emailSubject:'বিষয়', emailBody:'মেইল লিখুন', emailMakePreview:'খসড়া বানান — অনুমতির জন্য', emailSendNote:'এই মেইলটি এখনই পাঠানো হবে না। প্রথমে খসড়াটা দেখবেন, অনুমোদন দিলেই পাঠানো হবে।',
    emailRules:'অটোমেশন নিয়ম', emailRulesSub:'নতুন মেইল এলে AI নিজে যা করবে — তবে পাঠানো বা কিছু করার আগে আপনার অনুমোদন লাগবেই।', emailRuleName:'নিয়মের নাম', emailMatchSender:'প্রেরক (যদি থাকে)', emailMatchSubject:'বিষয়ে থাকলে', emailMatchBody:'মেইলের কথায় থাকলে', emailAction:'তখন কী করবে', emailActionReminder:'রিমাইন্ডার বানাবে (অনুমতি নিয়ে)', emailActionDraft:'উত্তরের খসড়া বানাবে (অনুমতি নিয়ে)', emailActionStar:'তারকা দেবে', emailRuleAdd:'নিয়ম যোগ করুন', emailRuleNone:'এখনো কোনো নিয়ম নেই।',
    emailPending:'অনুমোদনের অপেক্ষায়', emailPendingSub:'অটোমেশন বা আপনার খসড়া থেকে তৈরি — অনুমোদন দিলেই কাজ হবে, না দিলে কিছুই হবে না।', emailPendingNone:'অনুমোদনের অপেক্ষায় কিছু নেই।',
    emailSyncing:'সিঙ্ক হচ্ছে…', emailConnectedOk:'কানেক্ট হয়েছে!', emailBack:'ইনবক্সে ফিরুন', emailAttachments:'সংযুক্তি',
    emailTriageAssignment:'অ্যাসাইনমেন্ট', emailTriageBill:'বিল', emailTriageOtp:'OTP — শেয়ার করবেন না', emailTriageInterview:'ইন্টারভিউ', emailTriageOffer:'অফার', emailTriageDeadline:'ডেডলাইন', emailTriageGeneral:'সাধারণ',
    emailActionMakeAssignment:'অ্যাসাইনমেন্ট বানাও (অনুমোদন সাপেক্ষে)', emailMakeAssignment:'অ্যাসাইনমেন্ট বানাও', emailMakingAssignment:'অ্যাসাইনমেন্ট বানানো হচ্ছে…',
    emailAssignReady:'অ্যাসাইনমেন্ট তৈরি — অনুমোদনের অপেক্ষায়', emailAssignSent:'পাঠানো হয়েছে', emailAssignFailed:'অ্যাসাইনমেন্ট তৈরি হয়নি',
    emailDocsLinkOnly:'এই মেইলে শুধু Google Docs লিংক আছে, ফাইল নেই — লিংকের ফাইল পড়া যায় না',
    emailAttUnsupported:'ফাইলের ধরন সমর্থিত নয় — শুধু PDF, Word, TXT বা Markdown পড়া যায়', emailAttUnreadable:'ফাইলটি পড়া যায়নি', emailAttTooLarge:'ফাইলটি অনেক বড় (সর্বোচ্চ ১০ MB)',
    emailAttSaved:'সংরক্ষিত', emailAttNotSaved:'সংরক্ষিত হয়নি',
    emailAssignTopic:'বিষয়', emailAssignFiles:'সংযুক্ত ফাইল', emailReviewIt:'রিভিউ করো', emailAutoSend:'অটোমেটিক পাঠিয়ে দাও', emailSentList:'পাঠানো হয়েছে',
    emailComposeAttach:'ফাইল সংযুক্ত করুন (PDF, Word, TXT, Markdown)',
    emailVoiceBanner:'আপনার অ্যাসাইনমেন্ট তৈরি। শুনতে চাপুন।', emailVoicePlay:'শুনুন',
    emailViewQueue:'অনুমোদনের তালিকা দেখুন',
    emailDraftUnavailable:'এই খসড়ার পুরো লেখা এখানে দেখা যাচ্ছে না — অনুমোদন দিলে সার্ভারে থাকা খসড়াটিই পাঠানো হবে।',
    emailReviewEditNote:'লেখা বদলালে অনুমোদনের সময় নতুন খসড়া বানানো হবে, আর আগের খসড়াটি বাতিল হবে।',
    emailApproveSend:'অনুমোদন করুন ও পাঠান', emailDownloadWord:'Word ডাউনলোড', emailDownloadPdf:'PDF ডাউনলোড',
    blc:'বিএলসি', blcSub:'ড্যাফোডিল BLC — কোর্স, ডেডলাইন, নোটিশ ও ফোরাম। AI পড়ে ও খসড়া বানায়; পোস্ট বা পাঠানোর আগে আপনি অনুমোদন দেন।',
    blcConnect:'বিএলসি কানেক্ট করুন', blcConnectNote:'আপনার BLC ইউজারনেম ও পাসওয়ার্ড শুধু এই মেশিনে এনক্রিপ্ট করে রাখা হয়, আর শুধু ব্রাউজারে যেভাবে BLC-তে সাইন ইন করেন সেভাবেই ব্যবহার হয়।',
    blcUsername:'বিএলসি ইউজারনেম', blcPassword:'বিএলসি পাসওয়ার্ড', blcPoll:'কত মিনিট পর পর চেক করবে', blcConnectBtn:'কানেক্ট করুন', blcDisconnect:'সংযোগ বিচ্ছিন্ন করুন',
    blcAccount:'সংযুক্ত BLC অ্যাকাউন্ট', blcSync:'এখনই সিঙ্ক করুন', blcSyncing:'সিঙ্ক হচ্ছে…', blcConnectedOk:'কানেক্ট হয়েছে!', blcLastSync:'শেষ সিঙ্ক', blcSyncDone:'সিঙ্ক হয়েছে',
    blcCourses:'কোর্স', blcDeadlines:'ডেডলাইন', blcNotices:'নোটিশ', blcNoCourses:'কোনো কোর্স পাওয়া যায়নি। সিঙ্ক করুন।', blcNoDeadlines:'কোনো ডেডলাইন নেই।', blcNoNotices:'কোনো নোটিশ নেই।', blcNoAccount:'এখনো BLC কানেক্ট করা হয়নি। উপরে কানেক্ট করুন।',
    blcDue:'জমা দিতে হবে', blcReadBrief:'ব্রিফ পড়ুন', blcBrief:'অ্যাসাইনমেন্ট ব্রিফ', blcAttachments:'সংযুক্তি', blcMakeAssignment:'অ্যাসাইনমেন্ট বানাও', blcMakingAssignment:'অ্যাসাইনমেন্ট বানানো হচ্ছে…',
    blcAssignReady:'অ্যাসাইনমেন্ট তৈরি — অনুমোদনের অপেক্ষায়', blcAssignFailed:'অ্যাসাইনমেন্ট তৈরি হয়নি', blcViewQueue:'অনুমোদনের তালিকা দেখুন',
    blcForums:'ফোরাম', blcViewForum:'ফোরাম দেখুন', blcOpenCourse:'BLC-তে কোর্সটি খুলুন', blcDiscussions:'আলোচনা', blcNoDiscussions:'কোনো আলোচনা নেই।', blcReplies:'উত্তর', blcLastPost:'শেষ পোস্ট',
    blcBackToCourses:'কোর্সে ফিরুন', blcBackToForum:'ফোরামে ফিরুন', blcDraftReply:'উত্তরের খসড়া বানাও', blcDraftReplyTo:'এই পোস্টের উত্তর বানাও', blcDraftingReply:'খসড়া বানানো হচ্ছে…',
    blcDraftReady:'খসড়া তৈরি — অনুমোদনের অপেক্ষায়', blcDraftReadonly:'এই খসড়ার লেখা এখানে বদলানো যায় না — অনুমোদনের তালিকায় গিয়ে অনুমোদন বা বাতিল করুন।',
    blcPending:'অনুমোদনের অপেক্ষায়', blcPendingSub:'BLC ফোরামের উত্তর ও অ্যাসাইনমেন্ট — অনুমোদন দিলেই কাজ হবে, না দিলে কিছুই হবে না।', blcPendingNone:'অনুমোদনের অপেক্ষায় কিছু নেই।',
    blcApprovePost:'অনুমোদন করুন ও পোস্ট করুন', blcApproveMark:'অনুমোদন করুন', blcDownloadNote:'খসড়া তৈরি — Word/PDF ডাউনলোড করে নিজে BLC-তে জমা দিন। অনুমোদনে কিছুই পোস্ট বা জমা হয় না।', blcApproveDownload:'অনুমোদন করুন (ডাউনলোডের জন্য)', blcPostWarning:'সতর্কতা: অনুমোদন দিলে এই উত্তরটি BLC-তে আপনার নামে পোস্ট হবে।',
    blcAssignNote:'ফাইলগুলো তৈরি আছে — অনুমোদন দিলে শুধু সম্পন্ন হিসেবে চিহ্নিত হবে, আর কিছু পাঠানো হবে না।',
    blcTopic:'বিষয়', blcHandled:'সম্পন্ন হয়েছে', blcForumReply:'ফোরামে উত্তর', blcAssignment:'অ্যাসাইনমেন্ট', blcPostedBy:'লিখেছেন', blcYou:'আপনি', blcOpenBlc:'BLC-তে খুলুন',
    appsTitle:'সব অ্যাপ', appsSub:'দৈনন্দিন জীবনের সব কাজ — এক জায়গায়।', appsCoverage:'৬৩৩টি ফিচার — ৫৯৪টি পুরোপুরি কাজ করে, ৩৯টি আংশিক (লাইভ অংশ বাকি)', appsEmpty:'এখনো কোনো অ্যাপ নেই।',
    dashboard:'ড্যাশবোর্ড', dashboardSub:'আজকের দিন, আপনার কাজ ও খরচ — এক নজরে।',
    feed:'ফিড', feedSub:'বন্ধুদের পোস্ট ও আপনার পোস্ট।', profile:'প্রোফাইল', friends:'বন্ধু', groups:'গ্রুপ',
    messages:'মেসেজ', videos:'ভিডিও', ai:'AI সহকারী', aiSub:'বাংলা বা ইংরেজিতে লিখুন। কাজের আগে প্রিভিউ দেখে অনুমোদন দিন।',
    settings:'সেটিংস', audit:'অডিট লগ', auditSub:'AI আপনার হয়ে যা করেছে, তার সম্পূর্ণ রেকর্ড।', features:'ফিচার ব্লুপ্রিন্ট',
    featuresSub:'FINAL সংস্করণে ৬৩৩টি ফিচারই কাজ করে — ৫৯৪টি পুরোপুরি, ৩৯টি আংশিক (স্থানীয় অংশ কাজ করে, লাইভ অংশ Phase 3)।',
    partialTitle:'আংশিক ফিচার — লাইভ অংশ Phase 3-এ', partialText:'৬৩৩টি ফিচারেরই স্থানীয় সংস্করণ কাজ করে। ৩৯টি আংশিক: সেগুলোর লাইভ অংশের (লাইভ সেবা, অফিসিয়াল ডেটা বা ডিভাইস ফিচার) জন্য Phase 3 লাগবে। প্রতিটি FEATURE-COVERAGE.md-তে ফিচার আইডি ধরে সৎভাবে তালিকায় আছে — ভান করা হয়নি।', fullyWorking:'পুরোপুরি কাজ করে', partialBadge:'আংশিক', featuresNote:'৬৩৩টি ফিচারেরই স্থানীয় সংস্করণ কাজ করে; ৩৯টি আংশিক — ফিচার আইডি ধরে তালিকা FEATURE-COVERAGE.md-তে আছে।',
    login:'লগইন', register:'রেজিস্টার', logout:'লগআউট',
    loginTitle:'স্বাগতম', loginSub:'আপনার অ্যাকাউন্টে লগইন করুন।',
    registerTitle:'অ্যাকাউন্ট খুলুন', registerSub:'ফ্রি। কোনো পেমেন্ট লাগবে না।',
    name:'নাম', email:'ইমেইল', password:'পাসওয়ার্ড', passwordHint:'কমপক্ষে ৮ অক্ষর।',
    noAccount:'অ্যাকাউন্ট নেই? রেজিস্টার করুন', hasAccount:'অ্যাকাউন্ট আছে? লগইন করুন',
    loggingIn:'লগইন হচ্ছে…', registering:'অ্যাকাউন্ট তৈরি হচ্ছে…',
    captchaTitle:'আপনি মানুষ কি না যাচাই করা হচ্ছে', captchaSub:'সাইন আপ শেষ করতে নিচের যাচাইটি সম্পন্ন করুন।',
    captchaVerifying:'যাচাই করা হচ্ছে…', captchaPlaceholder:'ছবিতে দেখা অক্ষরগুলো লিখুন',
    captchaMathPlaceholder:'উত্তর লিখুন', captchaRefresh:'নতুন ছবি', captchaVerify:'যাচাই করুন',
    captchaMathLink:'অক্ষর পড়তে পারছেন না? গণিতের প্রশ্ন দিন', captchaImageLink:'ছবির চ্যালেঞ্জে ফিরে যান',
    captchaCancel:'বাতিল', captchaVerifyingBtn:'যাচাই হচ্ছে…', captchaMathQ:'নিচের অঙ্কটির উত্তর দিন',
    tasksToday:'আজকের কাজ', reminders:'রিমাইন্ডার', expenses30:'খরচ (৩০ দিন)', friendsCount:'বন্ধু', groupsCount:'গ্রুপ', postsCount:'পোস্ট', videosCount:'ভিডিও',
    addReminder:'রিমাইন্ডার যোগ করুন', reminderTitle:'শিরোনাম', dueAt:'সময় (ঐচ্ছিক)', add:'যোগ করুন',
    reminderArmed:'রিমাইন্ডার সেট হয়েছে — {time} সময়ে জানানো হবে।', reminderArmedNoTime:'রিমাইন্ডার সেট হয়েছে — কোনো সময় দেওয়া হয়নি, তাই এটি সময়মতো বাজবে না।', reminderDueNote:'অ্যাপ বা ব্রাউজার বন্ধ থাকলে কিছু বাজবে না — এটি লোকাল অ্যাপ, পুশ সেবা নেই। বন্ধ থাকা সময়ে মিস হওয়া রিমাইন্ডার পরের বার খুললে দেখাবে ও বলবে।', reminderVoice:'রিমাইন্ডার: {title}', reminderDueListen:'শুনুন', reminderDueDismiss:'বন্ধ করুন',
    addExpense:'খরচ যোগ করুন', amount:'টাকা', category:'ক্যাটাগরি', expenseTitle:'কীসের খরচ',
    total30:'মোট (৩০ দিন)', markDone:'সম্পন্ন', del:'মুছুন', noReminders:'কোনো রিমাইন্ডার নেই।', noExpenses:'কোনো খরচ যোগ করা হয়নি।', noTasks:'আজ কোনো কাজ নেই।',
    whatsNew:'নতুন কী ভাবছেন?', post:'পোস্ট করুন', posting:'পোস্ট হচ্ছে…', audiencePublic:'সবাই', audienceFriends:'শুধু বন্ধু', audienceOnlyMe:'শুধু আমি',
    addPhoto:'ছবি যোগ করুন', like:'লাইক', liked:'লাইক করা', comment:'কমেন্ট', save:'সেভ', saved:'সেভ করা', share:'শেয়ার',
    react:'রিয়্যাক্ট', reactLike:'লাইক', reactLove:'ভালোবাসা', reactCare:'যত্ন', reactHaha:'হাসি', reactSalam:'সালাম', reactDhonnobad:'ধন্যবাদ', reactionsTotal:'টি প্রতিক্রিয়া',
    writeComment:'কমেন্ট লিখুন…', edit:'এডিট', deletePost:'পোস্ট মুছুন', confirmDelete:'এই পোস্টটি মুছে ফেলতে চান?', noPosts:'এখনো কোনো পোস্ট নেই। প্রথম পোস্টটি আপনিই করুন।',
    editPost:'পোস্ট এডিট করুন', saveChanges:'পরিবর্তন সেভ করুন', cancel:'বাতিল',
    searchPeople:'মানুষ খুঁজুন', searchPeoplePh:'নাম লিখুন…', noResults:'কিছু পাওয়া যায়নি।',
    myFriends:'আমার বন্ধুরা', requests:'রিকোয়েস্ট', incoming:'আসা রিকোয়েস্ট', outgoing:'পাঠানো রিকোয়েস্ট',
    accept:'গ্রহণ করুন', reject:'প্রত্যাখ্যান', sendRequest:'বন্ধুত্বের রিকোয়েস্ট পাঠান', requestSent:'রিকোয়েস্ট পাঠানো হয়েছে।',
    noFriends:'এখনো কোনো বন্ধু নেই।', noRequests:'কোনো রিকোয়েস্ট নেই।', viewProfile:'প্রোফাইল দেখুন',
    createGroup:'গ্রুপ তৈরি করুন', groupName:'গ্রুপের নাম', groupDesc:'বর্ণনা (ঐচ্ছিক)', join:'যোগ দিন', leave:'ছেড়ে দিন', joined:'যোগ দিয়েছেন', members:'সদস্য',
    aiAllowed:'AI-কে এই গ্রুপে কাজ করতে দিন', aiAllowedHint:'শুধু এই সুইচ অন থাকা গ্রুপেই AI পড়তে ও কাজ করতে পারে। ডিফল্ট: বন্ধ। আপনার লিখিত অনুমতি ছাড়া AI কোনো গ্রুপে ঢোকে না।',
    groupPosts:'গ্রুপের পোস্ট', postInGroup:'এই গ্রুপে পোস্ট করুন', noGroups:'এখনো কোনো গ্রুপ নেই।', createFirstGroup:'প্রথম গ্রুপটি তৈরি করুন।',
    conversations:'কথোপকথন', selectChat:'বাম থেকে একটি কথোপকথন বেছে নিন।', typeMessage:'মেসেজ লিখুন…', send:'পাঠান', noConversations:'এখনো কোনো কথোপকথন নেই। বন্ধুদের খুঁজে মেসেজ পাঠান।',
    messageYourself:'নিজেকে মেসেজ করুন', notesToSelf:'নিজের জন্য নোট', youTag:'আপনি',
    startChat:'মেসেজ পাঠান', uploadVideo:'ভিডিও আপলোড করুন', videoTitle:'ভিডিওর শিরোনাম (ঐচ্ছিক)', chooseVideo:'ভিডিও ফাইল বেছে নিন (MP4/WebM/MOV, সর্বোচ্চ ১০০ MB)',
    upload:'আপলোড', uploading:'আপলোড হচ্ছে…', dropVideo:'ভিডিওটি এখানে ছাড়ুন', dropBrowse:'অথবা ক্লিক করে ফাইল বেছে নিন', removeFile:'সরান', noVideos:'এখনো কোনো ভিডিও নেই।', watch:'দেখুন', reels:'রিলস',
    askPlaceholder:'AI-কে কিছু জিজ্ঞেস করুন… যেমন: “আগামীকাল সকাল ৯টায় আমাকে পড়ার কথা মনে করিয়ে দাও”',
    tryAsk:'চেষ্টা করে দেখুন:', try1:'ঢাকায় আজকের আবহাওয়া কেমন?', try2:'জাতীয় জরুরি নম্বর কী?', try3:'গত ৩০ দিনে মোট কত খরচ হয়েছে?', try4:'কক্সবাজার কোথায়?', removeSuggestion:'পরামর্শটি সরান', showSuggestionsAgain:'পরামর্শগুলো আবার দেখাও',
    previewTitle:'অনুমোদনের আগে দেখে নিন', previewNote:'AI এই কাজটি করতে চায়। অনুমোদন না দিলে কিছুই হবে না।',
    approve:'অনুমোদন করুন', editPreview:'এডিট করুন', rejectPreview:'বাতিল করুন', approved:'অনুমোদিত — কাজটি সম্পন্ন হয়েছে।', rejected:'বাতিল করা হয়েছে। কিছুই করা হয়নি।',
    history:'আগের কথোপকথন', noHistory:'এখনো AI-এর সঙ্গে কথা হয়নি।', sending:'পাঠানো হচ্ছে…', deleteChat:'মুছুন', clearHistory:'সব ইতিহাস মুছুন', confirmClearHistory:'AI-এর সঙ্গে আপনার সব কথোপকথন মুছে ফেলতে চান? এই কাজটি ফেরানো যায় না।', historyCleared:'ইতিহাস মুছে ফেলা হয়েছে।',
    aiMic:'ভয়েসে বলুন', aiMicListening:'শুনছি…', aiMicNotSupported:'এই ব্রাউজারে ভয়েস ইনপুট সমর্থিত নয়', aiMicDenied:'মাইক্রোফোনের অনুমতি দেওয়া হয়নি — ব্রাউজারের ঠিকানা বারে মাইকের অনুমতি দিন', aiMicUnavailable:'ভয়েস পরিষেবা এখন উপলব্ধ নয় — আবার চেষ্টা করুন', aiCopy:'কপি করুন', aiCopied:'কপি হয়েছে', aiLike:'ভালো উত্তর', aiDislike:'খারাপ উত্তর', aiMore:'আরও',
    language:'ভাষা', theme:'থিম', themeLight:'হালকা', themeDark:'অন্ধকার', location:'লোকেশন', locationOn:'লোকেশন চালু', locationHint:'শুধু আপনার অনুরোধে জায়গা খুঁজতে ব্যবহার হয়। ট্র্যাকিং হয় না।',
    dataExport:'আপনার ডেটা ডাউনলোড', exportBtn:'JSON ডাউনলোড করুন', exportHint:'আপনার নিজের সব ডেটার কপি পাবেন।',
    deleteAccount:'অ্যাকাউন্ট মুছে ফেলুন', deleteHint:'আপনার অ্যাকাউন্ট ও সব ডেটা স্থায়ীভাবে মুছে যাবে।', deleteBtn:'অ্যাকাউন্ট মুছুন',
    confirmDeleteAccount:'আপনার অ্যাকাউন্ট মুছতে আপনার পাসওয়ার্ড দিন। এই কাজটি ফেরানো যায় না।',
    saveSettings:'সেটিংস সেভ করুন', settingsSaved:'সেটিংস সেভ হয়েছে।',
    block:'ব্লক করুন', report:'রিপোর্ট করুন', reportReason:'কারণ লিখুন', reportSent:'রিপোর্ট পাঠানো হয়েছে।',
    savedPosts:'সেভ করা পোস্ট', bio:'বায়ো', bioPh:'নিজের সম্পর্কে লিখুন…', changePhoto:'ছবি বদলান', changeCover:'কভার বদলান',
    hometown:'হোমটাউন', currentCity:'বর্তমান শহর', school:'স্কুল', college:'কলেজ', university:'ইউনিভার্সিটি', workplace:'কর্মস্থল', relationship:'সম্পর্কের অবস্থা', hobbies:'শখ',
    intro:'পরিচিতি', editDetails:'বিস্তারিত এডিট করুন', addDetails:'বিস্তারিত যোগ করুন', worksAt:'কাজ করেন', studiedAt:'পড়াশোনা করেছেন', livesIn:'থাকেন', fromHometown:'হোমটাউন', noDetails:'এখনো কিছু যোগ করা হয়নি', editProfile:'প্রোফাইল এডিট করুন', hobbiesPh:'শখগুলো কমা দিয়ে লিখুন…',
    uploadingPhoto:'আপলোড হচ্ছে…', photoUpdated:'ছবি আপডেট হয়েছে।', coverUpdated:'কভার আপডেট হয়েছে।',
    coverPhotos:'কভার ছবি', coverPhoto:'কভার ছবি', addCoverPhoto:'ছবি যোগ করুন', replaceCoverPhoto:'বদলান', removeCoverPhoto:'সরান', confirmRemoveCover:'এই কভার ছবিটি সরাতে চান?', coverSlidesHint:'সর্বোচ্চ ৩টি ছবি — প্রতি ৫ সেকেন্ডে ডান থেকে বামে স্লাইড হবে।', prevPhoto:'আগের ছবি', nextPhoto:'পরের ছবি', coverEmpty:'এখনো কভার ছবি নেই',
    phase1Working:'কাজ করছে', phase2Planned:'ভবিষ্যতের ধারণা (৬৩৩ ফিচারের বাইরে)', phase2Badge:'ভবিষ্যতে',
    notBuiltNote:'এই ফিচারটি এখনো তৈরি হয়নি। এটি ক্লিক করলে কাজ করবে না — তাই বোতামটি বন্ধ রাখা হয়েছে।',
    notifications:'নোটিফিকেশন', noNotifications:'কোনো নতুন নোটিফিকেশন নেই।',
    errorGeneric:'কিছু একটা ভুল হয়েছে। আবার চেষ্টা করুন।', errorAuth:'লগইন করতে হবে।', errorNetwork:'নেটওয়ার্কে সমস্যা। সংযোগ দেখে আবার চেষ্টা করুন।',
    loading:'লোড হচ্ছে…', back:'ফিরে যান', close:'বন্ধ করুন', viewAll:'সব দেখুন',
    source:'সূত্র', draftLabel:'খসড়া', intentLabel:'ধরন',
    catAccount:'অ্যাকাউন্ট ও প্রোফাইল', catSocial:'সোশ্যাল', catAi:'AI সহকারী', catDaily:'দৈনন্দিন জীবন', catSafety:'নিরাপত্তা ও গোপনীয়তা', catFuture:'ভবিষ্যতের ধারণা (৬৩৩-এর বাইরে)',
    savedLabel:'সেভ করা', myPosts:'আমার পোস্ট', allPosts:'সব পোস্ট',
    blockConfirm:'এই ব্যবহারকারীকে ব্লক করতে চান?', blocked:'ব্লক করা হয়েছে।',
    emptySearch:'খুঁজতে উপরে নাম লিখুন।', memberSince:'সদস্য', posts:'পোস্ট',
    assignmentDraft:'অ্যাসাইনমেন্টের খসড়া', translateDraft:'অনুবাদের খসড়া',
    emailAuto:'ইমেইল অটোমেশন', calSync:'ক্যালেন্ডার সিঙ্ক', payments:'পেমেন্ট ও বিল', emailAutoDesc:'ইমেইল পড়ে কাজ বানানো', calSyncDesc:'গুগল/অন্য ক্যালেন্ডারের সঙ্গে সিঙ্ক', paymentsDesc:'বিল পেমেন্ট ও টাকা পাঠানো',
    comingSoon:'ভবিষ্যতের ধারণা', featureCount:'মোট ৬৩৩টি ফিচারের মধ্যে', searchFeatures:'ফিচার খুঁজুন',
    workingNow:'এখন কাজ করছে', planned:'পরিকল্পিত',
    aiWhitelistTitle:'AI কোন গ্রুপে কাজ করতে পারে?', aiWhitelistText:'AI শুধু সেই গ্রুপেই কাজ করে, যেখানে আপনি নিজে “AI-কে কাজ করতে দিন” চালু করেছেন। কোনো গ্রুপে ডিফল্টভাবে AI ঢোকে না। শিক্ষকের অ্যাসাইনমেন্টের মতো কাজ শুধু আপনার নাম দেওয়া গ্রুপেই হয়।',
    newPost:'নতুন পোস্ট', feedEmptyHint:'বন্ধু যোগ করলে তাদের পোস্ট এখানে দেখা যাবে।',
    videoSizeHint:'MP4, WebM বা MOV — সর্বোচ্চ ১০০ MB।', photoSizeHint:'PNG, JPEG, GIF বা WebP — সর্বোচ্চ ৫ MB।',
    myVideos:'আমার ভিডিও', allVideos:'সব ভিডিও', deleteVideo:'ভিডিও মুছুন', confirmDeleteVideo:'এই ভিডিওটি মুছে ফেলতে চান?',
    orContinue:'অথবা', sessionExpired:'সেশন শেষ হয়েছে। আবার লগইন করুন।',
    notifEnable:'ডেস্কটপ নোটিফিকেশন চালু করুন', notifEnabled:'ডেস্কটপ নোটিফিকেশন চালু আছে', notifBlocked:'ব্রাউজারে নোটিফিকেশন বন্ধ করা আছে — ব্রাউজারের সেটিংস থেকে অনুমতি দিন', notifUnsupported:'এই ব্রাউজারে ডেস্কটপ নোটিফিকেশন সমর্থিত নয়',
    notifDesktopNote:'অ্যাপ খোলা থাকলে নতুন নোটিফিকেশন ডেস্কটপে, বেল আইকনে ও ভয়েসে জানানো হবে।',
    notifPhoneNote:'সৎ সীমা: এটি আপনার PC-তে localhost-এ চলা অ্যাপ, কোনো পুশ সার্ভিস নেই — তাই ফোনের স্ক্রিনে পুশ নোটিফিকেশন পাঠানো সম্ভব নয়। ডেস্কটপ + ইন-অ্যাপ বেল + ভয়েসই সর্বোচ্চ।',
    checkNow:'এখনই চেক করুন', syncDone:'সিঙ্ক সম্পন্ন', analysisTitle:'AI বিশ্লেষণ', teacherQuestion:'আমি কি অ্যাসাইনমেন্টটি করবো?',
    blcUpcoming:'আসন্ন কাজ', blcPresentation:'প্রেজেন্টেশন', blcAssessment:'অ্যাসেসমেন্ট / কুইজ', blcTextTask:'লেখার কাজ',
    greetingHello:'স্বাগতম'
  },
  en: {
    skip:'Skip to content', appName:'Personal Life AI Assistant', appTag:'AI Personal Life Assistant',
    searchLabel:'Search people', searchPh:'Search people…',
    aiCardTitle:'Your AI assistant', aiCardText:'Ask in Bengali or English. Nothing is sent or posted without your approval.',
    askAi:'Ask the AI', phase2Title:'Coming in Phase 3', phase2Text:'The remaining features need live external services, official data or GPU training — they are listed honestly, not faked.',
    seeAllFeatures:'See all 633 features', sidebarFoot:'Free forever. No paid API. Your data stays yours.',
    navDashboard:'Dashboard', navFeed:'Feed', navVideos:'Videos', navMusic:'Music', navStorage:'Storage', navMap:'Map', navZerotouch:'Morning briefing', navFriends:'Friends', navGroups:'Groups',
    navMessages:'Messages', navEmail:'Email', navBlc:'BLC', navAi:'AI Assistant', navProfile:'Profile', navSettings:'Settings', navAudit:'Audit Log', navFeatures:'Features', navApps:'All Apps',
    email:'Email', emailSub:'Your real mailbox — Gmail/Outlook/Yahoo. The AI reads, understands and drafts; nothing is sent before you approve.',
    emailConnect:'Connect your email', emailProvider:'Provider', emailAddress:'Email address', emailAppPw:'App password (16 letters)', emailAppPwHelp:'This is NOT your normal password! Gmail: Google Account → Security → turn on 2-Step Verification → App passwords → create one for Mail. You can revoke it any time.',
    emailPoll:'Check every (minutes)', emailConnectBtn:'Connect', emailDisconnect:'Disconnect',
    emailInbox:'Inbox', emailSync:'Sync now', emailNoMail:'No mail yet. Sync to fetch.', emailReply:'Draft a reply', emailCompose:'Write new mail', emailTo:'To', emailSubject:'Subject', emailBody:'Write your mail', emailMakePreview:'Make a draft — for approval', emailSendNote:'This mail will NOT be sent now. You will see the draft first; it is sent only after you approve.',
    emailRules:'Automation rules', emailRulesSub:'What the AI does when new mail arrives — but sending or acting always needs your approval first.', emailRuleName:'Rule name', emailMatchSender:'From sender (if any)', emailMatchSubject:'Subject contains', emailMatchBody:'Mail text contains', emailAction:'Then do', emailActionReminder:'Create a reminder (with approval)', emailActionDraft:'Draft a reply (with approval)', emailActionStar:'Star it', emailRuleAdd:'Add rule', emailRuleNone:'No rules yet.',
    emailPending:'Waiting for approval', emailPendingSub:'Created by automation or your drafts — approved means it happens, otherwise nothing happens.', emailPendingNone:'Nothing waiting for approval.',
    emailSyncing:'Syncing…', emailConnectedOk:'Connected!', emailBack:'Back to inbox', emailAttachments:'Attachments',
    emailTriageAssignment:'Assignment', emailTriageBill:'Bill', emailTriageOtp:'OTP — never share', emailTriageInterview:'Interview', emailTriageOffer:'Offer', emailTriageDeadline:'Deadline', emailTriageGeneral:'General',
    emailActionMakeAssignment:'Make assignment (with approval)', emailMakeAssignment:'Make assignment', emailMakingAssignment:'Preparing assignment…',
    emailAssignReady:'Assignment ready — waiting for approval', emailAssignSent:'Sent', emailAssignFailed:'Assignment not made',
    emailDocsLinkOnly:'This mail only has a Google Docs link, no file — a linked file cannot be read',
    emailAttUnsupported:'File type not supported — only PDF, Word, TXT or Markdown can be read', emailAttUnreadable:'The file could not be read', emailAttTooLarge:'File too large (max 10 MB)',
    emailAttSaved:'saved', emailAttNotSaved:'not saved',
    emailAssignTopic:'Topic', emailAssignFiles:'Attached files', emailReviewIt:'Review it', emailAutoSend:'Send automatically', emailSentList:'Sent',
    emailComposeAttach:'Attach files (PDF, Word, TXT, Markdown)',
    emailVoiceBanner:'Your assignment is ready. Tap to listen.', emailVoicePlay:'Listen',
    emailViewQueue:'View approval queue',
    emailDraftUnavailable:'The full text of this draft is not shown here — approving sends the draft stored on the server.',
    emailReviewEditNote:'If you change the text, approving creates a new draft and discards the old one.',
    emailApproveSend:'Approve and send', emailDownloadWord:'Download Word', emailDownloadPdf:'Download PDF',
    blc:'BLC', blcSub:'Daffodil BLC — courses, deadlines, notices and forums. The AI reads and drafts; nothing is posted or sent before you approve.',
    blcConnect:'Connect BLC', blcConnectNote:'Your BLC username and password are stored encrypted on this machine only, and used only to sign in to BLC the same way you sign in in the browser.',
    blcUsername:'BLC username', blcPassword:'BLC password', blcPoll:'Check every (minutes)', blcConnectBtn:'Connect', blcDisconnect:'Disconnect',
    blcAccount:'Connected BLC account', blcSync:'Sync now', blcSyncing:'Syncing…', blcConnectedOk:'Connected!', blcLastSync:'Last sync', blcSyncDone:'Synced',
    blcCourses:'Courses', blcDeadlines:'Deadlines', blcNotices:'Notices', blcNoCourses:'No courses found. Sync to fetch.', blcNoDeadlines:'No deadlines.', blcNoNotices:'No notices.', blcNoAccount:'BLC is not connected yet. Connect above.',
    blcDue:'Due', blcReadBrief:'Read brief', blcBrief:'Assignment brief', blcAttachments:'Attachments', blcMakeAssignment:'Make assignment', blcMakingAssignment:'Preparing assignment…',
    blcAssignReady:'Assignment ready — waiting for approval', blcAssignFailed:'Assignment not made', blcViewQueue:'View approval queue',
    blcForums:'Forums', blcViewForum:'View forum', blcOpenCourse:'Open course in BLC', blcDiscussions:'Discussions', blcNoDiscussions:'No discussions.', blcReplies:'replies', blcLastPost:'Last post',
    blcBackToCourses:'Back to courses', blcBackToForum:'Back to forum', blcDraftReply:'Draft a reply', blcDraftReplyTo:'Draft a reply to this post', blcDraftingReply:'Drafting reply…',
    blcDraftReady:'Draft ready — waiting for approval', blcDraftReadonly:'This draft cannot be edited here — approve or reject it in the approval queue below.',
    blcPending:'Waiting for approval', blcPendingSub:'BLC forum replies and assignments — approved means it happens, otherwise nothing happens.', blcPendingNone:'Nothing waiting for approval.',
    blcApprovePost:'Approve and post', blcApproveMark:'Approve', blcDownloadNote:'Draft ready — download the Word/PDF and submit it on BLC yourself. Approving posts and submits nothing.', blcApproveDownload:'Approve (download only)', blcPostWarning:'Warning: approving posts this reply to BLC under your name.',
    blcAssignNote:'The files are already built — approving only marks this as handled, nothing else is sent.',
    blcTopic:'Topic', blcHandled:'Handled', blcForumReply:'Forum reply', blcAssignment:'Assignment', blcPostedBy:'Posted by', blcYou:'You', blcOpenBlc:'Open in BLC',
    appsTitle:'All Apps', appsSub:'Everything for daily life — in one place.', appsCoverage:'633 features — 594 fully working, 39 partial (live half remaining)', appsEmpty:'No apps yet.',
    dashboard:'Dashboard', dashboardSub:'Today, your tasks and spending — at a glance.',
    feed:'Feed', feedSub:'Posts from friends and you.', profile:'Profile', friends:'Friends', groups:'Groups',
    messages:'Messages', videos:'Videos', ai:'AI Assistant', aiSub:'Write in Bengali or English. Review the preview before any action is approved.',
    settings:'Settings', audit:'Audit Log', auditSub:'A full record of everything the AI did for you.', features:'Feature Blueprint',
    featuresSub:'All 633 features work in the FINAL version — 594 fully, 39 partial (local half works, live half is Phase 3).',
    partialTitle:'Partial features — live half in Phase 3', partialText:'All 633 features have a working local version. 39 are partial: their live half (a live service, official data, or a device feature) is Phase 3. Each one is listed honestly per feature ID in FEATURE-COVERAGE.md — never faked.', fullyWorking:'fully working', partialBadge:'partial', featuresNote:'All 633 features have a working local version; 39 are partial — see FEATURE-COVERAGE.md for the per-ID list.',
    login:'Log in', register:'Register', logout:'Log out',
    loginTitle:'Welcome back', loginSub:'Log in to your account.',
    registerTitle:'Create an account', registerSub:'Free. No payment needed.',
    name:'Name', email:'Email', password:'Password', passwordHint:'At least 8 characters.',
    noAccount:'No account? Register', hasAccount:'Have an account? Log in',
    loggingIn:'Logging in…', registering:'Creating account…',
    captchaTitle:'Verifying you are human', captchaSub:'Complete the check below to finish signing up.',
    captchaVerifying:'Verifying…', captchaPlaceholder:'Type the characters you see',
    captchaMathPlaceholder:'Type your answer', captchaRefresh:'New image', captchaVerify:'Verify',
    captchaMathLink:"Can't read the letters? Get a math question", captchaImageLink:'Back to the image challenge',
    captchaCancel:'Cancel', captchaVerifyingBtn:'Verifying…', captchaMathQ:'Solve this sum',
    tasksToday:'Tasks today', reminders:'Reminders', expenses30:'Spending (30 days)', friendsCount:'Friends', groupsCount:'Groups', postsCount:'Posts', videosCount:'Videos',
    addReminder:'Add a reminder', reminderTitle:'Title', dueAt:'Due time (optional)', add:'Add',
    reminderArmed:'Reminder set — you will be notified at {time}.', reminderArmedNoTime:'Reminder set — no due time given, so it will not ring at a set time.', reminderDueNote:'While the app or browser is closed nothing can ring — this is a local app with no push service. Reminders missed while closed will appear and be spoken on the next open.', reminderVoice:'Reminder: {title}', reminderDueListen:'Listen', reminderDueDismiss:'Dismiss',
    addExpense:'Add an expense', amount:'Amount (৳)', category:'Category', expenseTitle:'What was it for',
    total30:'Total (30 days)', markDone:'Mark done', del:'Delete', noReminders:'No reminders yet.', noExpenses:'No expenses added yet.', noTasks:'No tasks today.',
    whatsNew:"What's on your mind?", post:'Post', posting:'Posting…', audiencePublic:'Public', audienceFriends:'Friends only', audienceOnlyMe:'Only me',
    addPhoto:'Add photo', like:'Like', liked:'Liked', comment:'Comment', save:'Save', saved:'Saved', share:'Share',
    react:'React', reactLike:'Like', reactLove:'Love', reactCare:'Care', reactHaha:'Haha', reactSalam:'Salam', reactDhonnobad:'Thanks', reactionsTotal:'reactions',
    writeComment:'Write a comment…', edit:'Edit', deletePost:'Delete post', confirmDelete:'Delete this post?', noPosts:'No posts yet. Make the first one.',
    editPost:'Edit post', saveChanges:'Save changes', cancel:'Cancel',
    searchPeople:'Search people', searchPeoplePh:'Type a name…', noResults:'Nothing found.',
    myFriends:'My friends', requests:'Requests', incoming:'Incoming requests', outgoing:'Sent requests',
    accept:'Accept', reject:'Decline', sendRequest:'Send friend request', requestSent:'Request sent.',
    noFriends:'No friends yet.', noRequests:'No requests.', viewProfile:'View profile',
    createGroup:'Create a group', groupName:'Group name', groupDesc:'Description (optional)', join:'Join', leave:'Leave', joined:'Joined', members:'members',
    aiAllowed:'Allow AI to work in this group', aiAllowedHint:'The AI can only read and act in groups where you switched this on. Default: off. The AI never enters a group without your written permission.',
    groupPosts:'Group posts', postInGroup:'Post in this group', noGroups:'No groups yet.', createFirstGroup:'Create the first group.',
    conversations:'Conversations', selectChat:'Choose a conversation on the left.', typeMessage:'Type a message…', send:'Send', noConversations:'No conversations yet. Find friends and message them.',
    messageYourself:'Message yourself', notesToSelf:'Notes to self', youTag:'You',
    startChat:'Message', uploadVideo:'Upload a video', videoTitle:'Video title (optional)', chooseVideo:'Choose a video file (MP4/WebM/MOV, up to 100 MB)',
    upload:'Upload', uploading:'Uploading…', dropVideo:'Drop your video here', dropBrowse:'or click to browse files', removeFile:'Remove', noVideos:'No videos yet.', watch:'Watch', reels:'Reels',
    askPlaceholder:'Ask the AI anything… e.g. “Remind me to study tomorrow at 9am”',
    tryAsk:'Try asking:', try1:'What is the weather in Dhaka today?', try2:'What is the national emergency number?', try3:'How much did I spend in the last 30 days?', try4:'Where is Cox’s Bazar?', removeSuggestion:'Remove suggestion', showSuggestionsAgain:'Show suggestions again',
    previewTitle:'Review before approving', previewNote:'The AI wants to do this. Nothing happens unless you approve.',
    approve:'Approve', editPreview:'Edit', rejectPreview:'Reject', approved:'Approved — the action is done.', rejected:'Rejected. Nothing was done.',
    history:'Past conversations', noHistory:'You have not talked to the AI yet.', sending:'Sending…', deleteChat:'Delete', clearHistory:'Clear all history', confirmClearHistory:'Delete all your conversations with the AI? This cannot be undone.', historyCleared:'History cleared.',
    aiMic:'Speak', aiMicListening:'Listening…', aiMicNotSupported:'Voice input is not supported in this browser', aiMicDenied:'Microphone permission was not given — allow the microphone in the browser address bar', aiMicUnavailable:'The voice service is unavailable right now — please try again', aiCopy:'Copy', aiCopied:'Copied', aiLike:'Good answer', aiDislike:'Bad answer', aiMore:'More',
    language:'Language', theme:'Theme', themeLight:'Light', themeDark:'Dark', location:'Location', locationOn:'Location enabled', locationHint:'Used only when you ask to find a place. No tracking.',
    dataExport:'Download your data', exportBtn:'Download JSON', exportHint:'Get a copy of all your own data.',
    deleteAccount:'Delete account', deleteHint:'Your account and all your data will be permanently deleted.', deleteBtn:'Delete account',
    confirmDeleteAccount:'Enter your password to delete your account. This cannot be undone.',
    saveSettings:'Save settings', settingsSaved:'Settings saved.',
    block:'Block', report:'Report', reportReason:'Write the reason', reportSent:'Report sent.',
    savedPosts:'Saved posts', bio:'Bio', bioPh:'Write about yourself…', changePhoto:'Change photo', changeCover:'Change cover',
    hometown:'Hometown', currentCity:'Current city', school:'School', college:'College', university:'University', workplace:'Workplace', relationship:'Relationship', hobbies:'Hobbies',
    intro:'Intro', editDetails:'Edit details', addDetails:'Add details', worksAt:'Works at', studiedAt:'Studied at', livesIn:'Lives in', fromHometown:'From', noDetails:'Nothing added yet', editProfile:'Edit profile', hobbiesPh:'Write hobbies separated by commas…',
    uploadingPhoto:'Uploading…', photoUpdated:'Photo updated.', coverUpdated:'Cover updated.',
    coverPhotos:'Cover photos', coverPhoto:'Cover photo', addCoverPhoto:'Add photo', replaceCoverPhoto:'Replace', removeCoverPhoto:'Remove', confirmRemoveCover:'Remove this cover photo?', coverSlidesHint:'Up to 3 photos — they slide right to left every 5 seconds.', prevPhoto:'Previous photo', nextPhoto:'Next photo', coverEmpty:'No cover photo yet',
    phase1Working:'Working', phase2Planned:'Future idea (outside the 633)', phase2Badge:'Future',
    notBuiltNote:'This feature is not built yet. The button is disabled because clicking it would do nothing.',
    notifications:'Notifications', noNotifications:'No new notifications.',
    errorGeneric:'Something went wrong. Please try again.', errorAuth:'You need to log in.', errorNetwork:'Network problem. Check your connection and try again.',
    loading:'Loading…', back:'Back', close:'Close', viewAll:'View all',
    source:'Source', draftLabel:'Draft', intentLabel:'Type',
    catAccount:'Account & Profile', catSocial:'Social', catAi:'AI Assistant', catDaily:'Daily Life', catSafety:'Safety & Privacy', catFuture:'Future ideas (outside the 633)',
    savedLabel:'Saved', myPosts:'My posts', allPosts:'All posts',
    blockConfirm:'Block this user?', blocked:'User blocked.',
    emptySearch:'Type a name above to search.', memberSince:'Member', posts:'Posts',
    assignmentDraft:'Assignment draft', translateDraft:'Translation draft',
    emailAuto:'Email automation', calSync:'Calendar sync', payments:'Payments & bills', emailAutoDesc:'Turn emails into tasks', calSyncDesc:'Sync with Google / other calendars', paymentsDesc:'Pay bills and send money',
    comingSoon:'Future idea', featureCount:'Out of 633 features', searchFeatures:'Search features',
    workingNow:'Working now', planned:'Planned',
    aiWhitelistTitle:'Which groups can the AI work in?', aiWhitelistText:'The AI works only in groups where you personally switched on “Allow AI to work in this group”. No group has AI by default. Work like a teacher’s assignment is done only in the group you named.',
    newPost:'New post', feedEmptyHint:'Add friends and their posts will appear here.',
    videoSizeHint:'MP4, WebM or MOV — up to 100 MB.', photoSizeHint:'PNG, JPEG, GIF or WebP — up to 5 MB.',
    myVideos:'My videos', allVideos:'All videos', deleteVideo:'Delete video', confirmDeleteVideo:'Delete this video?',
    orContinue:'or', sessionExpired:'Your session expired. Please log in again.',
    notifEnable:'Enable desktop notifications', notifEnabled:'Desktop notifications are on', notifBlocked:'Notifications are blocked in this browser — allow them in the browser site settings', notifUnsupported:'Desktop notifications are not supported in this browser',
    notifDesktopNote:'While the app is open, new notifications arrive on the desktop, in the bell, and by voice.',
    notifPhoneNote:'Honest limit: this app runs on your PC at localhost with no push service, so phone-screen push notifications are not possible. Desktop + in-app bell + voice is the maximum.',
    checkNow:'Check now', syncDone:'Sync complete', analysisTitle:'AI analysis', teacherQuestion:'Shall I do this assignment?',
    blcUpcoming:'Upcoming', blcPresentation:'Presentation', blcAssessment:'Assessment / quiz', blcTextTask:'Text task',
    greetingHello:'Welcome'
  }
};

/* ================= State ================= */
let LANG = localStorage.getItem('shuvro-lang') || 'bn';
let THEME = localStorage.getItem('shuvro-theme') || 'light';
let currentUser = null;
let csrfToken = null;
let reminderArmedNote = null; // one-shot armed confirmation shown on the dashboard after a reminder is created
let currentRoute = '';
let notifCount = 0;

const $ = (s, el) => (el || document).querySelector(s);
const $$ = (s, el) => Array.from((el || document).querySelectorAll(s));
const t = (k) => (I18N[LANG] && I18N[LANG][k]) || I18N.en[k] || k;
const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmtDate = (d) => { if (!d) return ''; try { return new Date(d).toLocaleString(LANG === 'bn' ? 'bn-BD' : 'en-GB', {dateStyle:'medium', timeStyle:'short'}); } catch (e) { return String(d); } };
/* Videos page: human file size + media duration (m:ss). */
const fmtSize = (n) => { n = Number(n) || 0; if (n < 1024) return n + ' B'; if (n < 1048576) return (n / 1024).toFixed(n < 10240 ? 1 : 0) + ' KB'; return (n / 1048576).toFixed(1) + ' MB'; };
const fmtDur = (s) => { s = Math.round(Number(s) || 0); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
/* Initials avatar tint: deterministic 0–5 from the author's name. */
const avaTint = (name) => { let h = 0; const s = String(name || '?'); for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0; return h % 6; };
const avaInitials = (name) => { const w = String(name || '?').trim().split(/\s+/).filter(Boolean); return ((w[0] || '?')[0] + (w[1] ? w[1][0] : '')).toUpperCase(); };
const fmtMoney = (n) => '৳' + Number(n || 0).toLocaleString(LANG === 'bn' ? 'bn-BD' : 'en-GB');

/* ================= Per-user branding (demo-eve) =================
   Logged in, the app is "{Name} AI Personal Life Assistant" (BN:
   "{Name} AI পার্সোনাল লাইফ অ্যাসিস্ট্যান্ট") in the title, header,
   greetings and voice lines. Logged out it is the generic
   "Personal Life AI Assistant" — no person's name is hard-coded. */
function userDisplayName() { return (currentUser && String(currentUser.name || '').trim()) || ''; }
function brandTag() { return LANG === 'bn' ? 'AI পার্সোনাল লাইফ অ্যাসিস্ট্যান্ট' : 'AI Personal Life Assistant'; }
function brandName() { return userDisplayName() || (LANG === 'bn' ? 'পার্সোনাল লাইফ AI অ্যাসিস্ট্যান্ট' : 'Personal Life AI Assistant'); }
function brandFull() { const n = userDisplayName(); return n ? (n + ' ' + brandTag()) : brandName(); }
function applyBranding() {
  /* AIVERSE is the app/model brand; logged in, the header personalises
     to "{Name} AI Personal Life Assistant" beside the AIVERSE mark. */
  document.title = userDisplayName() ? (brandFull() + ' · AIVERSE') : ('AIVERSE — ' + brandName());
  $$('[data-brand-name]').forEach((el) => { el.textContent = userDisplayName() ? brandFull() : 'AIVERSE'; });
  $$('[data-brand-tag]').forEach((el) => { el.textContent = userDisplayName() ? 'AIVERSE' : brandName(); });
  $$('.brand-mark').forEach((el) => {
    if (window.AIVERSE) { el.classList.add('av-brand-mark'); el.innerHTML = window.AIVERSE.logoSvg(false); }
    else { const n = userDisplayName(); el.textContent = n ? n.charAt(0).toUpperCase() : '✦'; }
  });
  const sb = $('.sidebar-card-title'); if (sb && userDisplayName()) sb.textContent = brandFull();
}
window.__brandFull = brandFull;
window.__brandName = brandName;

/* ================= Card system (Batch E2) ================= */
/* Shared .crd helpers — same null-safe pattern as batches A–E1. If
   cardkit.js ever failed to load, the fallback markup keeps the page
   working with the same classes. */
const CK = window.__CARDKIT__ || null;
const ckTile = (ic, tint, letter) => CK ? CK.tile(ic, tint, letter) : '<span class="crd-tile tint-' + (tint || 'slate') + '">' + esc(letter || '?') + '</span>';
const ckChip = (tx, kind) => CK ? CK.chip(tx, kind) : '<span class="chip chip-' + (kind || 'neutral') + '">' + esc(tx) + '</span>';
const ckEmpty = (ic, text, cta, tint) => CK ? CK.empty(ic, text, cta, tint) : '<div class="crd-empty"><p>' + esc(text) + '</p>' + (cta || '') + '</div>';
const ckHead = (ic, title, sub, count, tint) => CK ? CK.cardHead(ic, title, sub, count, tint) : '<div class="crd-head"><div class="crd-head-text"><h3 class="crd-title">' + esc(title) + '</h3>' + (sub ? '<div class="crd-sub">' + esc(sub) + '</div>' : '') + '</div>' + (count !== undefined && count !== null && count !== '' ? '<div class="crd-head-side"><span class="badge">' + esc(count) + '</span></div>' : '') + '</div>';
const ckStat = (n, label, fmt, pre, suf) => CK ? CK.stat(n, label, fmt, pre, suf) : '<div class="crd-stat"><b>' + esc(String(n)) + '</b><span>' + esc(label) + '</span></div>';
const ckBar = (pct, kind) => CK ? CK.bar(pct, kind) : '<div class="crd-bar"><i style="width:' + Math.max(0, Math.min(100, Number(pct) || 0)) + '%" class="' + (kind || '') + '"></i></div>';
const ckRow = (inner, btns, ic, tint) => '<div class="crd-row">' + (ic ? ckTile(ic, tint || 'slate') : '') + '<div class="crd-row-main">' + inner + '</div>' + (btns ? '<div class="crd-row-side">' + btns + '</div>' : '') + '</div>';
const crdOpen = (ic, title, sub, count, tint) => '<div class="crd">' + ckHead(ic, title, sub, count, tint) + '<div class="crd-body">';
const crdClose = '</div></div>';
/* Emoji tile (for module icons / audit labels, which are emoji, not
   cardkit icon names): a .crd-tile with the emoji as its text. */
const ckEmojiTile = (emoji, tint) => '<span class="crd-tile tint-' + (tint || 'slate') + '" style="font-size:19px">' + esc(emoji || '?') + '</span>';

/* ================= API client (contract only) ================= */
async function api(path, opts) {
  opts = opts || {};
  const headers = Object.assign({'Content-Type': 'application/json'}, opts.headers || {});
  if (opts.method && opts.method !== 'GET' && csrfToken) headers['X-CSRF-Token'] = csrfToken;
  let res;
  try {
    res = await fetch(path, Object.assign({}, opts, {headers, credentials: 'same-origin'}));
  } catch (e) { throw new Error(t('errorNetwork')); }
  let data = {};
  try { data = await res.json(); } catch (e) { data = {}; }
  if (res.status === 401) {
    currentUser = null;
    csrfToken = null; // session is gone, so is its CSRF token (v3.1: tokens are session-bound)
    localStorage.removeItem('shuvro-logged-in'); // no session: stop the boot probes until the next login
    if (!location.hash.startsWith('#/login') && !location.hash.startsWith('#/register') && !location.hash.startsWith('#/verify')) {
      toast(t('sessionExpired'));
      location.hash = '#/login';
    }
    throw new Error(t('errorAuth'));
  }
  if (!res.ok || data.ok === false) throw new Error(data.error || t('errorGeneric'));
  return data;
}
async function apiForm(path, formData) {
  const headers = {};
  if (csrfToken) headers['X-CSRF-Token'] = csrfToken;
  let res;
  try { res = await fetch(path, {method: 'POST', body: formData, headers, credentials: 'same-origin'}); }
  catch (e) { throw new Error(t('errorNetwork')); }
  let data = {};
  try { data = await res.json(); } catch (e) { data = {}; }
  if (res.status === 401) { currentUser = null; csrfToken = null; localStorage.removeItem('shuvro-logged-in'); location.hash = '#/login'; throw new Error(t('errorAuth')); }
  if (!res.ok || data.ok === false) throw new Error(data.error || t('errorGeneric'));
  return data;
}
/* CSRF tokens are bound to the login session (v3.1): an unauthenticated
   GET /api/csrf returns 401 and mints nothing, so a token fetched before
   login is never reused. ensureCsrf() re-fetches whenever there is no
   token (e.g. right after login/register); pass force=true after an
   auth-state change to drop a stale token from a previous session. */
/* A 401 fetch logs a "Failed to load resource" console error that no
   catch can swallow — so the two boot probes (/api/csrf, /api/auth/me)
   must not be issued while logged out at all. The session cookie is
   HttpOnly (JS cannot read it), so a localStorage hint left by a
   successful login gates the probes: no hint means no fetch, and any
   401 clears the hint. The hint never decides auth — the server
   still does; it only decides whether to probe. (Edge case: a live
   session cookie with no hint — e.g. localStorage cleared — shows
   the login page once; logging in again restores the hint.) */
async function ensureCsrf(force) {
  if (csrfToken && !force) return;
  if (!localStorage.getItem('shuvro-logged-in')) return;
  try {
    const r = await fetch('/api/csrf', {credentials: 'same-origin'});
    if (!r.ok) { csrfToken = null; localStorage.removeItem('shuvro-logged-in'); return; }
    const d = await r.json();
    csrfToken = d.csrf_token || d.csrfToken || null;
  } catch (e) { csrfToken = null; }
}
async function loadMe() {
  if (!localStorage.getItem('shuvro-logged-in')) { currentUser = null; return null; }
  try { const d = await api('/api/auth/me'); currentUser = d.user; return currentUser; }
  catch (e) { currentUser = null; return null; }
}

/* ================= UI helpers ================= */
function toast(msg) {
  const stack = $('#toasts');
  const el = document.createElement('div');
  el.className = 'toast'; el.textContent = msg;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 3600);
}
function showError(container, msg) {
  if (!container) return;
  container.innerHTML = '<div class="error-box">' + esc(msg) + '</div>';
}
function openModal(html) {
  const root = $('#modal-root');
  root.innerHTML = '<div class="modal" role="dialog" aria-modal="true">' + html + '</div>';
  root.hidden = false;
  root.onclick = (e) => { if (e.target === root) closeModal(); };
}
function closeModal() { const root = $('#modal-root'); root.hidden = true; root.innerHTML = ''; if (window.__onModalClose) { const f = window.__onModalClose; window.__onModalClose = null; f(); } }
function applyI18n() {
  document.documentElement.lang = LANG === 'bn' ? 'bn' : 'en';
  $$('[data-i18n]').forEach((el) => { el.textContent = t(el.getAttribute('data-i18n')); });
  $$('[data-i18n-ph]').forEach((el) => { el.setAttribute('placeholder', t(el.getAttribute('data-i18n-ph'))); });
  $('#lang-toggle').textContent = LANG === 'bn' ? 'EN' : 'বাং';
  applyBranding();
  renderNav();
}
function applyTheme() {
  document.documentElement.setAttribute('data-theme', THEME);
  localStorage.setItem('shuvro-theme', THEME);
}
function avatarHtml(user, size) {
  const name = (user && (user.name || user.author_name)) || '?';
  const photo = (user && (user.photo_url || user.author_photo)) || '';
  const cls = size === 'sm' ? 'person-ava' : 'person-ava';
  if (photo) return '<img class="' + cls + '" src="' + esc(photo) + '" alt="' + esc(name) + '">';
  return '<span class="' + cls + '" aria-hidden="true">' + esc(name.trim().charAt(0).toUpperCase() || '?') + '</span>';
}
function updateHeaderUser() {
  const img = $('#avatar-img'), fb = $('#avatar-fallback');
  if (currentUser && currentUser.photo_url) { img.src = currentUser.photo_url; img.hidden = false; img.alt = currentUser.name || ''; fb.hidden = true; }
  else { img.hidden = true; fb.hidden = false; fb.textContent = (currentUser && currentUser.name ? currentUser.name.charAt(0).toUpperCase() : '?'); }
  $('#topbar').style.display = currentUser ? '' : 'none';
  $('#sidebar').style.display = currentUser ? '' : 'none';
  $('#bottomnav').style.display = '';
  applyBranding();
}

/* ================= Navigation ================= */
const NAV = [
  {route: '#/dashboard', key: 'navDashboard', ico: '▦'},
  {route: '#/feed', key: 'navFeed', ico: '▤'},
  {route: '#/videos', key: 'navVideos', ico: '▶'},
  {route: '#/v2/music', key: 'navMusic', ico: '♪'},
  {route: '#/v2/storage', key: 'navStorage', ico: '▩'},
  {route: '#/v2/map', key: 'navMap', ico: '🗺'},
  {route: '#/zerotouch', key: 'navZerotouch', ico: '☀'},
  {route: '#/friends', key: 'navFriends', ico: '◉'},
  {route: '#/groups', key: 'navGroups', ico: '▣'},
  {route: '#/messages', key: 'navMessages', ico: '✉'},
  {route: '#/email', key: 'navEmail', ico: '@'},
  {route: '#/blc', key: 'navBlc', ico: '🎓'},
  {route: '#/ai', key: 'navAi', ico: '✦'},
  {route: '#/profile', key: 'navProfile', ico: '●'},
  {route: '#/settings', key: 'navSettings', ico: '⚙'},
  {route: '#/audit', key: 'navAudit', ico: '☰'},
  {route: '#/features', key: 'navFeatures', ico: '✓'},
  {route: '#/apps', key: 'navApps', ico: '▦'}
];
function renderNav() {
  const hash = location.hash || '#/dashboard';
  $('#main-nav').innerHTML = NAV.map((n) => {
    const active = hash === n.route || (n.route === '#/dashboard' && (hash === '#/' || hash === ''));
    const badge = n.route === '#/friends' && notifCount > 0 ? '<span class="nav-badge">' + notifCount + '</span>' : '';
    return '<a class="nav-item' + (active ? ' active' : '') + '" href="' + n.route + '"><span class="nav-ico" aria-hidden="true">' + n.ico + '</span><span>' + esc(t(n.key)) + '</span>' + badge + '</a>';
  }).join('');
  const mobile = NAV.slice(0, 5).concat([{route: '#/ai', key: 'navAi', ico: '✦'}]);
  $('#bottomnav').innerHTML = mobile.map((n) => {
    const active = hash === n.route;
    return '<a href="' + n.route + '" class="' + (active ? 'active' : '') + '"><span class="nav-ico" aria-hidden="true">' + n.ico + '</span>' + esc(t(n.key)) + '</a>';
  }).join('');
}
let notifUnreadCount = 0;
async function refreshNotifCount() {
  if (!currentUser) return;
  try {
    const d = await api('/api/friends/requests');
    const n = (d.incoming || []).length;
    notifCount = n; // friends nav badge: friend requests only (unchanged)
    try {
      const nd = await api('/api/notifications');
      notifUnreadCount = nd.unread_count || 0;
      processNotifications(nd.notifications || []);
    } catch (e) { notifUnreadCount = 0; }
    /* Bell dot = friend requests + unread notifications (combined total). */
    const total = n + notifUnreadCount;
    $('#notif-dot').hidden = total === 0;
    renderNav();
    checkAssignmentAnnouncements();
  } catch (e) { /* notifications are best-effort; the page still works */ }
}

/* ================= Router ================= */
const ROUTES = {
  '/dashboard': renderDashboard, '/feed': renderFeed, '/profile': renderProfile,
  '/friends': renderFriends, '/groups': renderGroups, '/messages': renderMessages,
  '/videos': renderVideos, '/ai': renderAi, '/email': renderEmail, '/blc': renderBlc, '/settings': renderSettings,
  '/audit': renderAudit,
  '/login': () => (window.AIVERSE ? window.AIVERSE.renderLogin() : renderLogin()),
  '/register': () => (window.AIVERSE ? window.AIVERSE.renderRegister() : renderRegister()),
  '/verify': () => (window.AIVERSE ? window.AIVERSE.renderVerify() : renderLogin()),
  '/features': renderFeatures, '/apps': renderApps,
  '/zerotouch': () => renderV2Page('zerotouch', [])
};
/* ================= v2 modules (loaded on demand) ================= */
window.V2PAGES = window.V2PAGES || {};
const _v2Loaded = {};
function loadV2Script(slug) {
  if (_v2Loaded[slug]) return _v2Loaded[slug];
  _v2Loaded[slug] = new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = '/static/v2/' + slug + '.js';
    s.onload = () => resolve(window.V2PAGES[slug] || null);
    s.onerror = () => reject(new Error(t('errorGeneric')));
    document.head.appendChild(s);
  });
  return _v2Loaded[slug];
}
async function renderV2Page(slug, parts) {
  const view = $('#view');
  const page = await loadV2Script(slug);
  if (!page || typeof page.render !== 'function') {
    view.innerHTML = '<div class="error-box">' + esc(t('errorGeneric')) + '</div>';
    return;
  }
  await page.render(parts);
}
async function renderApps() {
  const view = $('#view');
  view.innerHTML = '<div class="page-head"><h1>' + esc(t('appsTitle')) + '</h1><p>' + esc(t('appsSub')) + '</p></div><p><span class="badge badge-phase1">' + esc(t('appsCoverage')) + '</span></p><p class="empty">' + esc(t('loading')) + '</p>';
  const d = await api('/api/v2');
  const mods = d.modules || [];
  if (!mods.length) { view.innerHTML = '<div class="page-head"><h1>' + esc(t('appsTitle')) + '</h1><p>' + esc(t('appsSub')) + '</p></div>' + ckEmpty('grid', t('appsEmpty'), '', 'blue'); return; }
  const groups = {};
  mods.forEach((m) => {
    const g = LANG === 'bn' ? (m.group_bn || m.group_en) : (m.group_en || m.group_bn);
    (groups[g] = groups[g] || []).push(m);
  });
  // One continuous 2-column card grid (not one grid per category): ~14
  // of 20 categories hold a single module, so per-category grids read
  // as an endless single column with 60% empty width. Categories are
  // kept as a label on each card, in the same sorted order — nothing is
  // removed or reordered, only the layout is flattened.
  // Stat strip: real counts from this same /api/v2 response only.
  const totalFeatures = mods.reduce((s, m) => s + (m.features || []).length, 0);
  let html = '<div class="page-head"><h1>' + esc(t('appsTitle')) + '</h1><p>' + esc(t('appsSub')) + '</p></div>'
    + '<p><span class="badge badge-phase1">' + esc(t('appsCoverage')) + '</span></p>'
    + '<div class="crd-stats" style="margin-bottom:16px">' + ckStat(mods.length, LANG === 'bn' ? 'অ্যাপ' : 'Apps') + ckStat(totalFeatures, LANG === 'bn' ? 'ফিচার' : 'Features') + ckStat(Object.keys(groups).length, LANG === 'bn' ? 'ক্যাটাগরি' : 'Categories') + '</div>'
    + '<div class="crd-grid">';
  Object.keys(groups).sort().forEach((g) => {
    groups[g].forEach((m) => {
      const title = LANG === 'bn' ? (m.title_bn || m.title_en) : (m.title_en || m.title_bn);
      const n = (m.features || []).length;
      html += '<a class="crd crd-tool" style="text-decoration:none;color:inherit" href="#/v2/' + esc(m.slug) + '">'
        + '<span class="crd-tile tint-blue" style="width:44px;height:44px;font-size:22px">' + esc(m.icon || '▦') + '</span>'
        + '<span class="muted" style="font-size:12px;font-weight:700;letter-spacing:.04em">' + esc(g) + '</span>'
        + '<h4>' + esc(title) + '</h4>'
        + '<span class="badge">' + esc(String(n)) + ' ' + esc(LANG === 'bn' ? 'টি ফিচার' : 'features') + '</span></a>';
    });
  });
  html += '</div>';
  view.innerHTML = html;
}
const PUBLIC_ROUTES = ['/login', '/register', '/verify'];
window.addEventListener('hashchange', route);
async function route() {
  stopCoverSlideshow(); // a profile slideshow never outlives its view
  stopEmailPoll(); // the #/email 30s refresh never outlives its view
  stopBlcPoll(); // the #/blc 30s queue refresh never outlives its view
  const raw = (location.hash || '#/dashboard').replace(/^#/, '');
  const parts = raw.split('/').filter(Boolean);
  const path = '/' + (parts[0] || 'dashboard');
  currentRoute = path;
  closeModal();
  const view = $('#view');
  view.className = 'view' + (['/messages', '/features', '/dashboard', '/videos'].includes(path) ? ' view-wide' : '');
  view.dataset.route = path;
  if (!PUBLIC_ROUTES.includes(path) && !currentUser) {
    await loadMe();
    if (!currentUser) { location.hash = '#/login'; return; }
  }
  updateHeaderUser();
  renderNav();
  window.scrollTo(0, 0);
  if (parts[0] === 'v2' && parts[1]) {
    view.innerHTML = '<p class="empty">' + esc(t('loading')) + '</p>';
    try { await renderV2Page(parts[1], parts.slice(2)); }
    catch (e) { view.innerHTML = '<div class="error-box">' + esc(e.message || t('errorGeneric')) + '</div>'; }
    applyI18n();
    updateHeaderUser();
    return;
  }
  const fn = ROUTES[path] || renderDashboard;
  view.innerHTML = '<p class="empty">' + esc(t('loading')) + '</p>';
  try { await fn(parts.slice(1)); }
  catch (e) { view.innerHTML = '<div class="error-box">' + esc(e.message || t('errorGeneric')) + '</div>'; }
  applyI18n();
  updateHeaderUser();
}

/* ================= Auth ================= */
function authShell(titleKey, subKey, inner) {
  return '<div class="auth-wrap"><div class="auth-card">'
    + '<a class="brand" href="#/dashboard"><span class="brand-mark" aria-hidden="true">✦</span><span class="brand-text"><strong>' + esc(brandName()) + '</strong><small>' + esc(brandTag()) + '</small></span></a>'
    + '<h1>' + esc(t(titleKey)) + '</h1><p class="muted">' + esc(t(subKey)) + '</p>'
    + '<div class="auth-error"></div>' + inner + '</div></div>';
}
async function renderLogin() {
  $('#view').innerHTML = authShell('loginTitle', 'loginSub',
    '<form id="login-form">'
    + '<div class="field"><label for="login-email">' + esc(t('email')) + '</label><input id="login-email" type="email" required autocomplete="email"></div>'
    + '<div class="field"><label for="login-password">' + esc(t('password')) + '</label><input id="login-password" type="password" required autocomplete="current-password"></div>'
    + '<button class="btn btn-primary btn-block" type="submit">' + esc(t('login')) + '</button></form>'
    + '<p class="auth-alt">' + esc(t('noAccount')) + ' — <a href="#/register">' + esc(t('register')) + '</a></p>');
  $('#login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button[type=submit]');
    btn.disabled = true; btn.textContent = t('loggingIn');
    try {
      await ensureCsrf();
      const d = await api('/api/auth/login', {method: 'POST', body: JSON.stringify({email: $('#login-email').value.trim(), password: $('#login-password').value})});
      currentUser = d.user;
      localStorage.setItem('shuvro-logged-in', '1'); // boot probes may run again (see ensureCsrf)
      csrfToken = d.csrf_token || d.csrfToken || null; // session-bound token from login
      if (!csrfToken) await ensureCsrf(true);
      if (currentUser.lang) { LANG = currentUser.lang; localStorage.setItem('shuvro-lang', LANG); }
      if (currentUser.theme) { THEME = currentUser.theme; applyTheme(); }
      applyI18n(); updateHeaderUser(); refreshNotifCount();
      startReminderDuePoll(); startNotificationPoll();
      location.hash = '#/dashboard';
    } catch (err) {
      showError($('.auth-error'), err.message);
      btn.disabled = false; btn.textContent = t('login');
    }
  });
}
async function renderRegister() {
  $('#view').innerHTML = authShell('registerTitle', 'registerSub',
    '<form id="register-form">'
    + '<div class="field"><label for="reg-name">' + esc(t('name')) + '</label><input id="reg-name" type="text" required autocomplete="name"></div>'
    + '<div class="field"><label for="reg-email">' + esc(t('email')) + '</label><input id="reg-email" type="email" required autocomplete="email"></div>'
    + '<div class="field"><label for="reg-password">' + esc(t('password')) + '</label><input id="reg-password" type="password" required minlength="8" autocomplete="new-password"><p class="hint">' + esc(t('passwordHint')) + '</p></div>'
    + '<button class="btn btn-primary btn-block" type="submit">' + esc(t('register')) + '</button></form>'
    + '<p class="auth-alt">' + esc(t('hasAccount')) + ' — <a href="#/login">' + esc(t('login')) + '</a></p>');
  $('#register-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button[type=submit]');
    btn.disabled = true; btn.textContent = t('registering');
    // Signup CAPTCHA (self-hosted, captcha.py): the account is only
    // created after the human check in the modal succeeds.
    openCaptchaModal({
      name: $('#reg-name').value.trim(),
      email: $('#reg-email').value.trim(),
      password: $('#reg-password').value,
      lang: LANG
    }, btn);
  });
}
/* ---- Signup CAPTCHA modal ---- */
async function openCaptchaModal(reg, submitBtn) {
  const restoreBtn = () => { if (submitBtn) { submitBtn.disabled = false; submitBtn.textContent = t('register'); } };
  window.__onModalClose = restoreBtn; // fires on backdrop click / Escape / Cancel too
  openModal('<h2>' + esc(t('captchaTitle')) + '</h2><p class="muted">' + esc(t('captchaSub')) + '</p>'
    + '<div class="modal-error"></div><div id="captcha-stage"><p class="muted captcha-verifying">' + esc(t('captchaVerifying')) + '</p></div>');
  // Brief "verifying..." state first, like other apps, then the challenge.
  await new Promise((r) => setTimeout(r, 900));
  if ($('#modal-root').hidden) return; // user closed the modal meanwhile
  let kind = 'image';
  let challenge = null;
  const loadChallenge = async () => {
    const stage = $('#captcha-stage'); if (!stage) return;
    stage.innerHTML = '<p class="muted captcha-verifying">' + esc(t('captchaVerifying')) + '</p>';
    try {
      challenge = await api('/api/auth/captcha?type=' + kind);
    } catch (err) {
      showError($('.modal-error'), err.message);
      return;
    }
    const challengeHtml = challenge.type === 'math'
      ? '<p class="captcha-math-q">' + esc(t('captchaMathQ')) + '</p><div class="captcha-math">' + esc(challenge.question) + '</div>'
      : '<div class="captcha-img">' + challenge.svg + '</div>';
    stage.innerHTML = challengeHtml
      + '<div class="field"><label for="captcha-answer">' + esc(challenge.type === 'math' ? t('captchaMathPlaceholder') : t('captchaPlaceholder')) + '</label>'
      + '<input id="captcha-answer" type="text" autocomplete="off" autocapitalize="characters" spellcheck="false"></div>'
      + '<div class="captcha-actions"><button class="btn btn-primary" id="captcha-verify" type="button">' + esc(t('captchaVerify')) + '</button>'
      + '<button class="btn" id="captcha-refresh" type="button">' + esc(t('captchaRefresh')) + '</button>'
      + '<button class="btn" id="captcha-cancel" type="button">' + esc(t('captchaCancel')) + '</button></div>'
      + '<p class="auth-alt"><a href="#" id="captcha-switch">' + esc(kind === 'image' ? t('captchaMathLink') : t('captchaImageLink')) + '</a></p>';
    $('#captcha-answer').focus();
    $('#captcha-verify').addEventListener('click', submitWithCaptcha);
    $('#captcha-refresh').addEventListener('click', loadChallenge);
    $('#captcha-cancel').addEventListener('click', closeModal);
    $('#captcha-switch').addEventListener('click', (ev) => { ev.preventDefault(); kind = kind === 'image' ? 'math' : 'image'; loadChallenge(); });
    $('#captcha-answer').addEventListener('keydown', (ev) => { if (ev.key === 'Enter') { ev.preventDefault(); submitWithCaptcha(); } });
  };
  const submitWithCaptcha = async () => {
    const answer = ($('#captcha-answer') || {}).value || '';
    if (!answer.trim()) { showError($('.modal-error'), t('captchaPlaceholder')); return; }
    const verifyBtn = $('#captcha-verify');
    if (verifyBtn) { verifyBtn.disabled = true; verifyBtn.textContent = t('captchaVerifyingBtn'); }
    try {
      await ensureCsrf();
      const d = await api('/api/auth/register', {method: 'POST', body: JSON.stringify(Object.assign({}, reg, {captcha_id: challenge.challenge_id, captcha_answer: answer.trim()}))});
      window.__onModalClose = null; // success: do not restore the button
      currentUser = d.user;
      localStorage.setItem('shuvro-logged-in', '1'); // boot probes may run again (see ensureCsrf)
      csrfToken = d.csrf_token || d.csrfToken || null; // register logs in (v3.1) and returns its token
      if (!csrfToken) await ensureCsrf(true);
      closeModal();
      applyI18n(); updateHeaderUser(); refreshNotifCount();
      startReminderDuePoll(); startNotificationPoll();
      location.hash = '#/dashboard';
    } catch (err) {
      if (/captcha/i.test(err.message || '')) {
        // Wrong/expired answer: stay on the modal with a fresh challenge.
        showError($('.modal-error'), err.message);
        await loadChallenge();
      } else {
        window.__onModalClose = null;
        closeModal();
        showError($('.auth-error'), err.message);
        restoreBtn();
      }
    }
  };
  await loadChallenge();
}
async function doLogout() {
  try { await ensureCsrf(); await api('/api/auth/logout', {method: 'POST', body: '{}'}); } catch (e) { /* still log out locally */ }
  stopNotificationPoll(); stopReminderDuePoll();
  currentUser = null; csrfToken = null; localStorage.removeItem('shuvro-logged-in'); applyBranding(); location.hash = '#/login';
}

/* ================= Dashboard ================= */
async function renderDashboard() {
  const armedNote = reminderArmedNote; reminderArmedNote = null; // show once, on the render right after creation
  const view = $('#view');
  const [dash, reminders, expenses] = await Promise.all([
    api('/api/dashboard'),
    api('/api/reminders').catch(() => []),
    api('/api/expenses').catch(() => [])
  ]);
  const counts = dash.counts || {};
  const tasks = dash.tasks_today || [];
  const remList = Array.isArray(reminders) ? reminders : (reminders.reminders || []);
  const expList = Array.isArray(expenses) ? expenses : (expenses.expenses || []);
  /* Fresh account: no expenses, no tasks, no reminders, and every count
     still 0. Only then does the dashboard show the welcome state. */
  const isFresh = !expList.length && !tasks.length && !remList.length
    && !(counts.friends || 0) && !(counts.groups || 0) && !(counts.posts || 0) && !(counts.videos || 0);
  /* --- Spending visuals, computed here in the browser from the returned
     expense list only. No history exists for friends/groups/posts/videos,
     so those cards stay plain. Nothing here is invented: every number
     below is a sum of real expenses in expList. --- */
  const nowMs = Date.now();
  const dayMs = 86400000;
  const amtOf = (x) => Number(x && x.amount) || 0;
  const whenOf = (x) => { const d = new Date(x && x.created_at); return isNaN(d.getTime()) ? null : d; };
  const startOfToday = new Date(); startOfToday.setHours(0, 0, 0, 0);
  const days14 = []; for (let i = 13; i >= 0; i--) days14.push(new Date(startOfToday.getTime() - i * dayMs));
  const daily14 = days14.map((d0) => {
    const d1 = new Date(d0.getTime() + dayMs); let s = 0;
    expList.forEach((x) => { const d = whenOf(x); if (d && d >= d0 && d < d1) s += amtOf(x); });
    return s;
  });
  const maxDay = Math.max.apply(null, daily14.concat([0]));
  const total14 = daily14.reduce((s, v) => s + v, 0);
  const peakIdx = daily14.indexOf(maxDay);
  const shortDate = (d) => d.toLocaleDateString(LANG === 'bn' ? 'bn-BD' : 'en-GB', {day: 'numeric', month: 'short'});
  /* Trend vs the prior 30 days: only shown when the returned list
     demonstrably reaches back at least 60 days (oldest expense), so the
     prior-30d total is real coverage, not a partial window. Otherwise
     the chip is omitted entirely. */
  let trendPct = null;
  if (expList.length) {
    let oldest = null; let last30 = 0; let prior30 = 0;
    expList.forEach((x) => {
      const d = whenOf(x); if (!d) return;
      if (!oldest || d < oldest) oldest = d;
      if (d.getTime() >= nowMs - 30 * dayMs) last30 += amtOf(x);
      else if (d.getTime() >= nowMs - 60 * dayMs) prior30 += amtOf(x);
    });
    if (oldest && oldest.getTime() <= nowMs - 60 * dayMs && prior30 > 0) {
      const p = Math.round(((last30 - prior30) / prior30 * 100) * 10) / 10;
      if (p !== 0) trendPct = p;
    }
  }
  const trendChip = trendPct === null ? ''
    : '<span class="trend-chip' + (trendPct < 0 ? ' down' : '') + '">' + (trendPct >= 0 ? '↑ ' : '↓ ') + Math.abs(trendPct) + '%</span>';
  /* White sparkline of daily spend, last 14 days (hero card). Flat line
     at the bottom when every day is 0 — never invented values. */
  const sparkSvg = (() => {
    const W = 120, H = 38, pad = 2, base = H - 4;
    const pts = daily14.map((v, i) => [(pad + i / 13 * (W - 2 * pad)).toFixed(1), (maxDay > 0 ? base - (v / maxDay) * (H - 8) : base).toFixed(1)]);
    const line = pts.map((p) => p.join(',')).join(' ');
    const area = pad + ',' + base + ' ' + line + ' ' + (W - pad) + ',' + base;
    return '<span class="stat-spark"><svg viewBox="0 0 120 38" preserveAspectRatio="none" aria-hidden="true">'
      + '<polygon points="' + area + '" fill="rgba(255,255,255,.22)"/>'
      + '<polyline points="' + line + '" fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/></svg></span>';
  })();
  /* Overview area chart: last 14 days' spending, with a peak label on the
     biggest day. No expenses at all -> honest empty state, no fake chart. */
  const areaChart = (() => {
    if (!expList.length) return ckEmpty('trend', t('noExpenses'), '<button type="button" class="btn btn-primary" onclick="document.getElementById(\'de-title\').focus();document.getElementById(\'de-title\').scrollIntoView({block:\'center\'})">' + esc(t('addExpense')) + '</button>', 'blue');
    const W = 560, H = 220, L = 48, R = 12, T = 32, B = 28;
    const iw = W - L - R, ih = H - T - B;
    const ceil = maxDay > 0 ? maxDay * 1.15 : 1;
    const X = (i) => L + i / 13 * iw;
    const Y = (v) => T + ih - (v / ceil) * ih;
    const line = daily14.map((v, i) => X(i).toFixed(1) + ',' + Y(v).toFixed(1)).join(' ');
    const area = L + ',' + (T + ih) + ' ' + line + ' ' + (W - R) + ',' + (T + ih);
    let g = '';
    [0, 0.5, 1].forEach((f) => {
      const v = ceil * f; const y = Y(v);
      g += '<line x1="' + L + '" y1="' + y.toFixed(1) + '" x2="' + (W - R) + '" y2="' + y.toFixed(1) + '" stroke="var(--border)" stroke-width="1"/>'
        + '<text x="' + (L - 6) + '" y="' + (f === 0 ? (y - 3).toFixed(1) : (y + 4).toFixed(1)) + '" text-anchor="end" font-size="11" style="fill:var(--muted)">' + esc(fmtMoney(Math.round(v))) + '</text>';
    });
    /* Days with any spend in the window. Exactly one -> a single-day
       presentation (one prominent dot on that day, not a flat line with
       a spike at the end). Zero active days falls through to the flat
       line below, which is the honest picture for that window. */
    const activeDays = daily14.map((v, i) => (v > 0 ? i : -1)).filter((i) => i >= 0);
    let xl = '';
    days14.forEach((d, i) => {
      const hot = activeDays.length === 1 && i === activeDays[0];
      /* In single-day mode the bold day label sits right next to its even
         neighbour — skip that neighbour so the two never crowd — and
         clamp the hot label inside the frame (a day at the window edge
         would otherwise run off the SVG). Multi-day labels unchanged. */
      if (activeDays.length === 1 && i === activeDays[0] - 1) return;
      if (i % 2 === 0 || hot) {
        const lx = hot ? Math.min(Math.max(X(i), L + 20), W - R - 20) : X(i);
        xl += '<text x="' + lx.toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle" font-size="11"' + (hot ? ' font-weight="700" style="fill:var(--accent)"' : ' style="fill:var(--muted)"') + '>' + esc(shortDate(d)) + '</text>';
      }
    });
    if (activeDays.length === 1) {
      const i = activeDays[0];
      const label = fmtMoney(maxDay);
      const w = label.length * 7.5 + 18;
      const cx = Math.min(Math.max(X(i), L + w / 2), W - R - w / 2);
      const cy = Math.max(Y(maxDay) - 24, 4);
      const pill = '<g><rect x="' + (cx - w / 2).toFixed(1) + '" y="' + cy.toFixed(1) + '" width="' + w.toFixed(1) + '" height="20" rx="6" fill="#2563EB"/>'
        + '<text x="' + cx.toFixed(1) + '" y="' + (cy + 14).toFixed(1) + '" text-anchor="middle" font-size="11" font-weight="700" fill="#fff">' + esc(label) + '</text></g>';
      return '<svg class="area-svg" viewBox="0 0 560 220" role="img" aria-label="' + esc(t('expenses30')) + '">'
        + g
        + '<line x1="' + X(i).toFixed(1) + '" y1="' + T + '" x2="' + X(i).toFixed(1) + '" y2="' + (T + ih).toFixed(1) + '" stroke="var(--accent)" stroke-width="1.5" stroke-dasharray="5 5" opacity="0.45"/>'
        + '<circle cx="' + X(i).toFixed(1) + '" cy="' + Y(maxDay).toFixed(1) + '" r="13" fill="#2563EB" opacity="0.12"/>'
        + '<circle cx="' + X(i).toFixed(1) + '" cy="' + Y(maxDay).toFixed(1) + '" r="7" fill="#2563EB" stroke="#fff" stroke-width="2.5"/>'
        + pill + xl + '</svg>';
    }
    let dots = '';
    daily14.forEach((v, i) => {
      if (v > 0 && i !== peakIdx) dots += '<circle cx="' + X(i).toFixed(1) + '" cy="' + Y(v).toFixed(1) + '" r="3" fill="#fff" style="stroke:var(--accent)" stroke-width="2"/>';
    });
    let peak = '';
    if (maxDay > 0) {
      const label = fmtMoney(maxDay);
      const w = label.length * 7.5 + 18;
      const cx = Math.min(Math.max(X(peakIdx), L + w / 2), W - R - w / 2);
      const cy = Math.max(Y(maxDay) - 24, 4);
      peak = '<g><rect x="' + (cx - w / 2).toFixed(1) + '" y="' + cy.toFixed(1) + '" width="' + w.toFixed(1) + '" height="20" rx="6" fill="#2563EB"/>'
        + '<text x="' + cx.toFixed(1) + '" y="' + (cy + 14).toFixed(1) + '" text-anchor="middle" font-size="11" font-weight="700" fill="#fff">' + esc(label) + '</text></g>';
    }
    return '<svg class="area-svg" viewBox="0 0 560 220" role="img" aria-label="' + esc(t('expenses30')) + '">'
      + '<defs><linearGradient id="dashAreaGrad" x1="0" y1="0" x2="0" y2="1">'
      + '<stop offset="0%" stop-color="#2563EB" stop-opacity=".22"/><stop offset="100%" stop-color="#2563EB" stop-opacity=".02"/></linearGradient></defs>'
      + g + '<polygon points="' + area + '" fill="url(#dashAreaGrad)"/>'
      + '<polyline points="' + line + '" fill="none" style="stroke:var(--accent)" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>'
      + dots
      + (maxDay > 0 ? '<circle cx="' + X(peakIdx).toFixed(1) + '" cy="' + Y(maxDay).toFixed(1) + '" r="4.5" fill="#2563EB" stroke="#fff" stroke-width="2"/>' : '')
      + peak + xl + '</svg>';
  })();
  /* Donut: spend by category, last 30 days only. Top 4 + Other, in the
     reference's colours. Under 2 categories there is no donut, just the
     legend; no expenses -> honest empty state. */
  const donutBlock = (() => {
    if (!expList.length) return ckEmpty('chart', t('noExpenses'), '<button type="button" class="btn btn-primary" onclick="document.getElementById(\'de-title\').focus();document.getElementById(\'de-title\').scrollIntoView({block:\'center\'})">' + esc(t('addExpense')) + '</button>', 'blue');
    const totals = {}; const names = {};
    expList.forEach((x) => {
      const d = whenOf(x); if (!d || d.getTime() < nowMs - 30 * dayMs) return;
      const raw = String(x.category || 'general').trim() || 'general';
      const key = raw.toLowerCase();
      totals[key] = (totals[key] || 0) + amtOf(x);
      if (!names[key]) names[key] = raw;
    });
    const cats = Object.keys(totals).map((k) => ({name: names[k], total: totals[k]})).sort((a, b) => b.total - a.total);
    const total30 = cats.reduce((s, c) => s + c.total, 0);
    if (!cats.length || total30 <= 0) return ckEmpty('chart', t('noExpenses'), '<button type="button" class="btn btn-primary" onclick="document.getElementById(\'de-title\').focus();document.getElementById(\'de-title\').scrollIntoView({block:\'center\'})">' + esc(t('addExpense')) + '</button>', 'blue');
    const shown = cats.slice(0, 4);
    const rest = cats.slice(4).reduce((s, c) => s + c.total, 0);
    if (rest > 0) shown.push({name: LANG === 'bn' ? 'অন্যান্য' : 'Other', total: rest});
    const COLORS = ['#2563EB', '#22C55E', '#F59E0B', '#8B5CF6', '#64748B'];
    const legend = '<div class="legend">' + shown.map((c, i) =>
      '<div class="legend-row"><span class="dot" style="background:' + COLORS[i] + '"></span><span>' + esc(c.name) + '</span><b>' + Math.round(c.total / total30 * 100) + '%</b></div>').join('') + '</div>';
    if (shown.length < 2) return legend;
    let acc = 0;
    const stops = shown.map((c, i) => {
      const p = c.total / total30 * 100;
      const s = COLORS[i] + ' ' + acc.toFixed(1) + '% ' + (acc + p).toFixed(1) + '%'; acc += p; return s;
    }).join(', ');
    const centerFs = fmtMoney(total30).length > 9 ? 13 : 16;
    const center = '<span style="position:absolute;inset:24px;display:flex;flex-direction:column;align-items:center;justify-content:center;z-index:1;text-align:center;line-height:1.25"><b style="font-size:' + centerFs + 'px;color:var(--text)">' + esc(fmtMoney(total30)) + '</b><span style="font-size:11px;color:var(--muted)">' + esc(LANG === 'bn' ? '৩০ দিন' : '30 days') + '</span></span>';
    return '<div class="donut-flex"><div class="donut" style="background:conic-gradient(' + stops + ')" role="img" aria-label="' + esc(t('expenses30')) + '">' + center + '</div>' + legend + '</div>';
  })();
  const chartHead = LANG === 'bn' ? 'গত ১৪ দিনের খরচ' : 'Spending — last 14 days';
  const donutHead = LANG === 'bn' ? 'ক্যাটাগরি অনুযায়ী খরচ' : 'Spending by category';
  /* A count of 0 gets its honest one-liner (existing strings only) and a
     muted numeral, so four empty cards never read as four dead "0"s.
     Non-zero cards are count-up .crd-stat cells. */
  const statCard = (n, labelKey, emptyKey, iconName, tint) => {
    const v = n || 0;
    const ico = '<span class="dash-stat-ico tint-' + (tint || 'slate') + '">' + (CK ? CK.icon(iconName || 'info', 20) : '') + '</span>';
    if (v > 0) return '<div class="crd-stat dash-stat">' + ico + '<b><span data-count="' + v + '" data-count-fmt="' + (LANG === 'bn' ? 'bn' : 'en') + '">' + v + '</span></b><span>' + esc(t(labelKey)) + '</span></div>';
    return '<div class="crd-stat dash-stat dash-stat-empty">' + ico + '<b>0</b><span>' + esc(t(labelKey)) + '</span><span class="dash-stat-note">' + esc(t(emptyKey)) + '</span></div>';
  };
  /* Real calendar date for the page-head chip (today only, never invented). */
  const todayStr = new Date().toLocaleDateString(LANG === 'bn' ? 'bn-BD' : 'en-GB', {weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'});
  /* Fresh users get the welcome hero instead of the plain page head:
     the app's own welcome word + dashboard line, in the existing hero
     style (blue gradient, white text). Same strings, no new copy. */
  const headHtml = !isFresh
    ? '<div class="page-head dash-page-head"><div><p class="dash-greeting">' + esc(t('greetingHello')) + (userDisplayName() ? ', ' + esc(userDisplayName()) : '') + '</p><h1>' + esc(brandFull()) + '</h1><p>' + esc(t('dashboard')) + ' · ' + esc(t('dashboardSub')) + '</p></div><span class="dash-date-chip">' + esc(todayStr) + '</span></div>'
    : '<div class="stat stat-hero dash-welcome-hero"><span class="dash-welcome-star" aria-hidden="true">✦</span><h1>' + esc(t('greetingHello')) + (userDisplayName() ? ', ' + esc(userDisplayName()) : '') + '</h1><span class="dash-welcome-sub">' + esc(brandFull()) + ' · ' + esc(t('dashboardSub')) + '</span></div>';
  /* Getting-started shortcuts, fresh users only. Every destination
     already exists: the two forms on this page (focused + scrolled to),
     the AI page, and the profile page. Existing strings only. */
  const startBlock = !isFresh ? ''
    : '<div class="dash-grid dash-start-grid" style="margin-bottom:16px">'
    + '<section class="crd dash-start-card" style="margin-bottom:0">' + ckHead('money', t('addExpense'), t('noExpenses'), null, 'green') + '<div class="crd-foot"><button type="button" class="btn btn-primary" data-focus-target="de-title">' + esc(t('add')) + '</button></div></section>'
    + '<section class="crd dash-start-card" style="margin-bottom:0">' + ckHead('bell', t('addReminder'), t('noReminders'), null, 'amber') + '<div class="crd-foot"><button type="button" class="btn btn-primary" data-focus-target="dr-title">' + esc(t('add')) + '</button></div></section>'
    + '<section class="crd dash-start-card" style="margin-bottom:0">' + ckHead('spark', t('aiCardTitle'), t('aiCardText'), null, 'blue') + '<div class="crd-foot"><a class="btn btn-primary" href="#/ai">' + esc(t('askAi')) + '</a></div></section>'
    + '<section class="crd dash-start-card" style="margin-bottom:0">' + ckHead('user', t('profile'), t('bioPh'), null, 'slate') + '<div class="crd-foot"><a class="btn btn-primary" href="#/profile">' + esc(t('viewProfile')) + '</a></div></section>'
    + '</div>';
  view.innerHTML =
    '<div class="dash-redesign">' + headHtml + startBlock
    + '<div class="stat-grid">'
    + '<div class="stat stat-hero dash-hero-stat"><b>' + esc(fmtMoney(dash.expenses_total_30d || 0)) + '</b><span>' + esc(t('expenses30')) + '</span>' + (trendChip ? ' ' + trendChip : '') + sparkSvg + '</div>'
    + statCard(counts.friends, 'friendsCount', 'noFriends', 'users', 'blue')
    + statCard(counts.groups, 'groupsCount', 'noGroups', 'grid', 'slate')
    + statCard(counts.posts, 'postsCount', 'noPosts', 'doc', 'sky')
    + statCard(counts.videos, 'videosCount', 'noVideos', 'video', 'rose')
    + '</div>'
    + '<div class="chart-row">'
    + '<section class="crd dash-chart-card">' + ckHead('trend', chartHead, (LANG === 'bn' ? '১৪ দিনের মোট: ' : '14-day total: ') + fmtMoney(total14), null, 'blue') + '<div class="crd-body">' + areaChart + '</div></section>'
    + '<section class="crd dash-chart-card">' + ckHead('chart', donutHead, null, null, 'blue') + '<div class="crd-body">' + donutBlock + '</div></section>'
    + '</div>'
    + '<div id="zt-dash-briefing"></div>'
    + '<div class="dash-grid"><div>'
    + '<section class="crd dash-panel">' + ckHead('checkCircle', t('tasksToday'), null, tasks.length, 'green') + '<div class="crd-body">'
    + (tasks.length ? tasks.map((x) => ckRow('<div class="crd-row-t"><strong>' + esc(x.title || x.name || '') + '</strong></div><div class="crd-row-s">' + esc(fmtDate(x.due_at || x.created_at)) + '</div>', '', 'check', 'green')).join('') : ckEmpty('checkCircle', t('noTasks'), '', 'green'))
    + '</div></section>'
    + '<section class="crd dash-panel">' + ckHead('bell', t('addReminder'), null, remList.length, 'amber') + '<div class="crd-body"><div class="dash-error"></div>'
    + '<form id="dash-reminder-form" class="dash-form"><div class="field"><label for="dr-title">' + esc(t('reminderTitle')) + '</label><input id="dr-title" required></div>'
    + '<div class="field"><label for="dr-due">' + esc(t('dueAt')) + '</label><input id="dr-due" type="datetime-local"></div>'
    + '<button class="btn btn-primary" type="submit">' + esc(t('add')) + '</button></form>'
    + (armedNote ? '<p class="success-box" style="margin-top:10px">' + esc(armedNote) + '</p>' : '')
    + '<div class="divider"></div>'
    + (remList.length ? remList.slice(0, 6).map((r) => reminderRow(r)).join('') : ckEmpty('bell', t('noReminders'), '', 'amber'))
    + '<p class="muted" style="margin-top:10px">' + esc(t('reminderDueNote')) + '</p>'
    + '</div></section></div><div>'
    + '<section class="crd dash-panel">' + ckHead('money', t('addExpense'), null, expList.length, 'green') + '<div class="crd-body"><div class="dash-exp-error"></div>'
    + '<form id="dash-expense-form" class="dash-form"><div class="field"><label for="de-title">' + esc(t('expenseTitle')) + '</label><input id="de-title" required></div>'
    + '<div class="field-row"><div class="field"><label for="de-amount">' + esc(t('amount')) + '</label><input id="de-amount" type="number" min="0" step="0.01" required></div>'
    + '<div class="field"><label for="de-cat">' + esc(t('category')) + '</label><input id="de-cat" placeholder="food / transport / study"></div></div>'
    + '<button class="btn btn-primary" type="submit">' + esc(t('add')) + '</button></form>'
    + '<div class="divider"></div><p class="dash-total30"><strong>' + esc(t('total30')) + ': ' + esc(fmtMoney(dash.expenses_total_30d || 0)) + '</strong></p>'
    + (expList.length ? expList.slice(0, 6).map((x) => ckRow('<div class="crd-row-t"><strong>' + esc(x.title) + '</strong></div><div class="crd-row-s">' + esc(x.category || '') + ' · ' + esc(fmtDate(x.created_at)) + '</div>', '<b>' + esc(fmtMoney(x.amount)) + '</b>', 'money', 'green')).join('') : ckEmpty('money', t('noExpenses'), '<button type="button" class="btn btn-primary" onclick="document.getElementById(\'de-title\').focus();document.getElementById(\'de-title\').scrollIntoView({block:\'center\'})">' + esc(t('addExpense')) + '</button>', 'green'))
    + '</div></section>'
    + '<section class="crd card-ai dash-panel dash-ai-card">' + ckHead('spark', t('aiCardTitle'), t('aiCardText'), null, 'blue') + '<div class="crd-foot"><a class="btn btn-primary" href="#/ai">' + esc(t('askAi')) + '</a></div></section>'
    + '</div></div></div>';
  $('#dash-reminder-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await ensureCsrf();
      const rDue = ($('#dr-due').value || '').replace('T', ' ') || '';
      const created = await api('/api/reminders', {method: 'POST', body: JSON.stringify({title: $('#dr-title').value.trim(), due_at: rDue || undefined})});
      reminderArmedNote = (created.reminder && created.reminder.due_at) ? t('reminderArmed').replace('{time}', fmtDate(created.reminder.due_at)) : t('reminderArmedNoTime');
      route();
    } catch (err) { showError($('.dash-error'), err.message); }
  });
  /* Getting-started shortcuts (fresh users only): scroll to the matching
     form on this page and focus its first field. */
  $$('[data-focus-target]').forEach((b) => b.addEventListener('click', () => {
    const el = document.getElementById(b.getAttribute('data-focus-target'));
    if (el) { el.scrollIntoView({behavior: 'smooth', block: 'center'}); el.focus({preventScroll: true}); }
  }));
  $('#dash-expense-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await ensureCsrf();
      await api('/api/expenses', {method: 'POST', body: JSON.stringify({title: $('#de-title').value.trim(), amount: Number($('#de-amount').value), category: $('#de-cat').value.trim() || undefined})});
      route();
    } catch (err) { showError($('.dash-exp-error'), err.message); }
  });
  $$('[data-reminder-done]').forEach((b) => b.addEventListener('click', async () => {
    try { await ensureCsrf(); await api('/api/reminders/' + b.getAttribute('data-reminder-done') + '/done', {method: 'POST', body: '{}'}); route(); }
    catch (err) { toast(err.message); }
  }));
  $$('[data-reminder-del]').forEach((b) => b.addEventListener('click', async () => {
    try { await ensureCsrf(); await api('/api/reminders/' + b.getAttribute('data-reminder-del'), {method: 'DELETE'}); route(); }
    catch (err) { toast(err.message); }
  }));
  /* Zero-touch Feature 1: morning briefing card on the dashboard.
     Lazy-loads zerotouch.js on first dashboard visit; a load failure
     leaves the mount empty and the dashboard otherwise untouched. */
  const ztMount = document.getElementById('zt-dash-briefing');
  if (ztMount) {
    const ztGo = () => { if (window.ZEROTOUCH) window.ZEROTOUCH.renderBriefing(ztMount, {compact: true}); };
    if (window.ZEROTOUCH) ztGo();
    else loadV2Script('zerotouch').then(ztGo).catch(() => { /* briefing stays hidden; dashboard still works */ });
  }
}
function reminderRow(r) {
  return '<div class="crd-row' + (r.done ? ' done' : '') + '">' + ckTile('bell', r.done ? 'green' : 'amber')
    + '<div class="crd-row-main"' + (r.done ? ' style="opacity:.55;text-decoration:line-through"' : '') + '><div class="crd-row-t">' + esc(r.title) + '</div><div class="crd-row-s">' + esc(fmtDate(r.due_at)) + '</div></div>'
    + '<div class="crd-row-side"><span style="display:flex;gap:6px">'
    + (r.done ? '' : '<button class="btn btn-sm btn-outline" data-reminder-done="' + r.id + '">' + esc(t('markDone')) + '</button>')
    + '<button class="btn btn-sm btn-ghost" data-reminder-del="' + r.id + '">' + esc(t('del')) + '</button></span></div></div>';
}

/* ================= Feed ================= */
let feedTab = 'all';
async function renderFeed() {
  const view = $('#view');
  const posts = feedTab === 'saved' ? await api('/api/saved') : await api('/api/feed');
  const list = Array.isArray(posts) ? posts : (posts.posts || []);
  view.innerHTML =
    '<div class="page-head"><h1>' + esc(t('feed')) + '</h1><p>' + esc(t('feedSub')) + '</p></div>'
    + '<div class="tabs" role="tablist">'
    + '<button class="tab' + (feedTab === 'all' ? ' active' : '') + '" data-tab="all">' + esc(t('allPosts')) + '</button>'
    + '<button class="tab' + (feedTab === 'saved' ? ' active' : '') + '" data-tab="saved">' + esc(t('savedLabel')) + '</button></div>'
    + '<section class="crd composer">' + ckHead('edit', t('newPost'), t('whatsNew'), null, 'blue') + '<div class="crd-body"><form id="composer-form">'
    + '<div class="field"><label class="visually-hidden" for="composer-body">' + esc(t('whatsNew')) + '</label><textarea id="composer-body" placeholder="' + esc(t('whatsNew')) + '" required></textarea></div>'
    + '<div class="composer-actions"><select id="composer-audience" aria-label="Audience">'
    + '<option value="public">' + esc(t('audiencePublic')) + '</option><option value="friends">' + esc(t('audienceFriends')) + '</option><option value="only_me">' + esc(t('audienceOnlyMe')) + '</option></select>'
    + '<label class="btn btn-outline btn-sm" for="composer-file">' + esc(t('addPhoto')) + '</label><input id="composer-file" type="file" accept="image/png,image/jpeg,image/gif,image/webp" hidden>'
    + '<span class="muted" id="composer-filename"></span>'
    + '<button class="btn btn-primary" type="submit" style="margin-left:auto">' + esc(t('post')) + '</button></div>'
    + '<p class="hint">' + esc(t('photoSizeHint')) + '</p></form><div class="composer-error"></div></div></section>'
    + '<div id="feed-list">' + (list.length ? list.map(postCard).join('') : ckEmpty('edit', t('noPosts') + ' ' + t('feedEmptyHint'), '<button type="button" class="btn btn-primary" id="feed-compose-cta">' + esc(t('newPost')) + '</button>', 'blue')) + '</div>';
  $$('[data-tab]').forEach((b) => b.addEventListener('click', () => { feedTab = b.getAttribute('data-tab'); renderFeed(); }));
  const feedCta = $('#feed-compose-cta');
  if (feedCta) feedCta.addEventListener('click', () => { const c = $('#composer-body'); if (c) { c.focus(); c.scrollIntoView({block: 'center'}); } });
  $('#composer-file').addEventListener('change', (e) => { $('#composer-filename').textContent = e.target.files[0] ? e.target.files[0].name : ''; });
  $('#composer-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button[type=submit]');
    btn.disabled = true; btn.textContent = t('posting');
    try {
      await ensureCsrf();
      const file = $('#composer-file').files[0];
      if (file) {
        const fd = new FormData();
        fd.append('body', $('#composer-body').value.trim());
        fd.append('audience', $('#composer-audience').value);
        fd.append('file', file);
        await apiForm('/api/posts', fd);
      } else {
        await api('/api/posts', {method: 'POST', body: JSON.stringify({body: $('#composer-body').value.trim(), audience: $('#composer-audience').value})});
      }
      renderFeed();
    } catch (err) { showError($('.composer-error'), err.message); btn.disabled = false; btn.textContent = t('post'); }
  });
  bindPostActions(view);
}
/* ================= Reactions ================= */
/* Six custom-drawn inline-SVG line icons (hand-drawn clean style, blue
   gradient accent when active — NOT Facebook's yellow faces):
   Like = thumbs-up, Love = heart, Care = hands holding a heart,
   Haha = laughing face, Salam = raised hand, Dhonnobad = folded hands.
   Same six on posts, videos and photos (photos are posts with an image).
   One delegated click handler (registered in init) serves every bar, so
   bars re-rendered after a tap keep working without re-binding. */
const RX_SVG = (inner) => '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + inner + '</svg>';
const REACTION_DEFS = [
  {key: 'like', labelKey: 'reactLike', anim: 'pop', color: '#2563EB', tint: '#DBEAFE', svg: RX_SVG('<path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3H14z"/><path d="M7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"/>')},
  {key: 'love', labelKey: 'reactLove', anim: 'beat', color: '#E11D48', tint: '#FFE4E6', svg: RX_SVG('<path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/>')},
  {key: 'care', labelKey: 'reactCare', anim: 'pulse', color: '#D97706', tint: '#FEF3C7', svg: RX_SVG('<path d="M12 10.6c-1.7-1.5-4.2-.6-4.2 1.4 0 1.7 2 3 4.2 4.5 2.2-1.5 4.2-2.8 4.2-4.5 0-2-2.5-2.9-4.2-1.4z"/><path d="M3.5 13.5c2 2.6 5 4.3 8.5 4.3s6.5-1.7 8.5-4.3"/><path d="M5.5 17.8c1.6 1.2 4 2 6.5 2s4.9-.8 6.5-2"/>')},
  {key: 'haha', labelKey: 'reactHaha', anim: 'sparkle', color: '#CA8A04', tint: '#FEF9C3', svg: RX_SVG('<circle cx="12" cy="12" r="9"/><path d="M8 14s1.5 2.5 4 2.5 4-2.5 4-2.5"/><path d="M7.6 9.6c.8-.8 2-.8 2.8 0"/><path d="M13.6 9.6c.8-.8 2-.8 2.8 0"/><path d="M18.5 2.8l.5 1.2 1.2.5-1.2.5-.5 1.2-.5-1.2-1.2-.5 1.2-.5z"/>')},
  {key: 'salam', labelKey: 'reactSalam', anim: 'bow', color: '#059669', tint: '#D1FAE5', svg: RX_SVG('<path d="M8 12V6.5a1.5 1.5 0 0 1 3 0V11"/><path d="M11 11V5a1.5 1.5 0 0 1 3 0v6"/><path d="M14 11V6.5a1.5 1.5 0 0 1 3 0V13"/><path d="M8 12l-1.4-1.8a1.5 1.5 0 0 0-2.4 1.9l2.3 3.6c.9 2.2 2.5 3.3 5 3.3h.8a6 6 0 0 0 6-6v-2"/>')},
  {key: 'dhonnobad', labelKey: 'reactDhonnobad', anim: 'glow', color: '#7C3AED', tint: '#EDE9FE', svg: RX_SVG('<path d="M12 4.5v15"/><path d="M12 6.5C10 5 8 5.5 7.5 7.5L6 13.5c-.4 2.4.6 4.4 2 5.9l4 2.6"/><path d="M12 6.5c2-1.5 4-1 4.5 1L18 13.5c.4 2.4-.6 4.4-2 5.9l-4 2.6"/>')}
];
function reactionSummaryOrEmpty(s) {
  const counts = {like: 0, love: 0, care: 0, haha: 0, salam: 0, dhonnobad: 0};
  if (s && s.counts) Object.keys(counts).forEach((k) => { counts[k] = Number(s.counts[k]) || 0; });
  return {counts, total: (s && s.total) || Object.values(counts).reduce((a, b) => a + b, 0), my_reaction: (s && s.my_reaction) || null};
}
/* Facebook-style floating picker (god-level redesign): one compact React
   trigger per item; hover (desktop) or long-press (touch) floats the six
   reactions up in a row above it with a staggered spring rise, then each
   icon keeps a gentle out-of-phase bob. Quick tap on the trigger = Like
   (or remove the current reaction). The picker is one shared component —
   the same markup serves feed posts, profile posts, videos and photos. */
function reactionBarHtml(itemType, itemId, summary) {
  const s = reactionSummaryOrEmpty(summary);
  const mine = s.my_reaction ? REACTION_DEFS.find((d) => d.key === s.my_reaction) : null;
  const trigLabel = mine ? t(mine.labelKey) : t('react');
  const trigIc = mine ? mine.svg : REACTION_DEFS[0].svg;
  const picks = REACTION_DEFS.map((d, i) => {
    const n = s.counts[d.key];
    const active = s.my_reaction === d.key;
    return '<button type="button" class="rx-pick rx-' + d.key + (active ? ' active' : '') + '" style="--i:' + i + ';--rx-c:' + d.color + ';--rx-tint:' + d.tint + '" data-rx-type="' + esc(itemType) + '" data-rx-id="' + esc(String(itemId)) + '" data-rx="' + d.key + '" role="menuitem" aria-label="' + esc(t(d.labelKey)) + '" title="' + esc(t(d.labelKey)) + '"><span class="rx-pick-ic">' + d.svg + '</span>' + (n ? '<span class="rx-pick-count">' + n + '</span>' : '') + '<span class="rx-pick-tip">' + esc(t(d.labelKey)) + '</span></button>';
  }).join('');
  return '<div class="rx-bar" data-rx-bar="' + esc(itemType) + ':' + esc(String(itemId)) + '" data-rx-mine="' + esc(s.my_reaction || '') + '" role="group" aria-label="Reactions">'
    + '<div class="rx-wrap">'
    + '<button type="button" class="rx-trigger' + (mine ? ' active rx-' + mine.key : '') + '" style="' + (mine ? '--rx-c:' + mine.color + ';' : '') + '" data-rx-trigger data-rx-type="' + esc(itemType) + '" data-rx-id="' + esc(String(itemId)) + '" aria-haspopup="true" aria-expanded="false" title="' + esc(trigLabel) + '"><span class="rx-trigger-ic">' + trigIc + '</span><span class="rx-trigger-label">' + esc(trigLabel) + '</span>' + (s.total ? '<span class="rx-count">' + s.total + '</span>' : '') + '</button>'
    + '<div class="rx-picker" role="menu">' + picks + '</div>'
    + '</div>'
    + (s.total ? '<span class="rx-total">' + s.total + ' ' + esc(t('reactionsTotal')) + '</span>' : '')
    + '</div>';
}
async function sendReaction(itemType, itemId, reaction, animKey) {
  await ensureCsrf();
  const d = await api('/api/reactions', {method: 'POST', body: JSON.stringify({item_type: itemType, item_id: Number(itemId), reaction})});
  const bar = document.querySelector('[data-rx-bar="' + itemType + ':' + itemId + '"]');
  if (bar) {
    bar.outerHTML = reactionBarHtml(itemType, itemId, d.reactions);
    if (d.reactions && d.reactions.my_reaction) {
      const trig = document.querySelector('[data-rx-bar="' + itemType + ':' + itemId + '"] .rx-trigger');
      if (trig) { trig.classList.add('rx-anim-' + (animKey || 'pop')); setTimeout(() => trig.classList.remove('rx-anim-' + (animKey || 'pop')), 750); }
    }
  }
  return d;
}
async function onReactionClick(btn) {
  const itemType = btn.getAttribute('data-rx-type');
  const itemId = btn.getAttribute('data-rx-id');
  const reaction = btn.getAttribute('data-rx');
  const def = REACTION_DEFS.find((d) => d.key === reaction) || {};
  btn.disabled = true;
  try { await sendReaction(itemType, itemId, reaction, def.anim); }
  catch (err) { toast(err.message); }
  finally { btn.disabled = false; }
}
async function onReactionTriggerClick(btn) {
  const bar = btn.closest('[data-rx-bar]');
  const wrap = btn.closest('.rx-wrap');
  if (wrap && wrap.dataset.rxLp === '1') { delete wrap.dataset.rxLp; return; }
  closeRxPickers();
  const itemType = btn.getAttribute('data-rx-type');
  const itemId = btn.getAttribute('data-rx-id');
  const mine = bar ? bar.getAttribute('data-rx-mine') : '';
  const reaction = mine || 'like';
  const def = REACTION_DEFS.find((d) => d.key === reaction) || {};
  btn.disabled = true;
  try { await sendReaction(itemType, itemId, reaction, def.anim); }
  catch (err) { toast(err.message); }
  finally { btn.disabled = false; }
}
function openRxPicker(wrap) {
  if (!wrap) return;
  closeRxPickers(wrap);
  wrap.classList.add('open');
  const trig = wrap.querySelector('.rx-trigger');
  if (trig) trig.setAttribute('aria-expanded', 'true');
}
function closeRxPickers(except) {
  $$('.rx-wrap.open').forEach((w) => {
    if (w !== except) {
      w.classList.remove('open');
      delete w.dataset.rxLp;
      const trig = w.querySelector('.rx-trigger');
      if (trig) trig.setAttribute('aria-expanded', 'false');
    }
  });
}
function bindReactions() {
  let hoverTimer = null, leaveTimer = null, lpTimer = null;
  document.addEventListener('click', (e) => {
    const pick = e.target && e.target.closest ? e.target.closest('.rx-pick[data-rx]') : null;
    if (pick) { closeRxPickers(); onReactionClick(pick); return; }
    const trig = e.target && e.target.closest ? e.target.closest('[data-rx-trigger]') : null;
    if (trig) { onReactionTriggerClick(trig); return; }
    if (!e.target.closest || !e.target.closest('.rx-wrap')) closeRxPickers();
  });
  document.addEventListener('mouseover', (e) => {
    const wrap = e.target && e.target.closest ? e.target.closest('.rx-wrap') : null;
    if (!wrap) return;
    clearTimeout(leaveTimer);
    if (wrap.classList.contains('open')) return;
    clearTimeout(hoverTimer);
    hoverTimer = setTimeout(() => openRxPicker(wrap), 350);
  });
  document.addEventListener('mouseout', (e) => {
    const wrap = e.target && e.target.closest ? e.target.closest('.rx-wrap') : null;
    if (!wrap) return;
    if (wrap.contains(e.relatedTarget)) return;
    clearTimeout(hoverTimer);
    clearTimeout(leaveTimer);
    leaveTimer = setTimeout(() => closeRxPickers(), 450);
  });
  // Long-press (touch): hold ~450ms on the trigger to open the picker.
  // The following click is swallowed (wrap.dataset.rxLp) so a long-press
  // never also toggles the reaction.
  document.addEventListener('pointerdown', (e) => {
    const trig = e.target && e.target.closest ? e.target.closest('[data-rx-trigger]') : null;
    if (!trig) return;
    const wrap = trig.closest('.rx-wrap');
    const x0 = e.clientX, y0 = e.clientY;
    clearTimeout(lpTimer);
    lpTimer = setTimeout(() => {
      if (wrap) wrap.dataset.rxLp = '1';
      openRxPicker(wrap);
    }, 450);
    const cancel = (ev) => {
      if (ev.type === 'pointermove' && Math.hypot(ev.clientX - x0, ev.clientY - y0) > 10) clearTimeout(lpTimer);
      if (ev.type === 'pointerup') clearTimeout(lpTimer);
      if (ev.type === 'pointerup' || ev.type === 'pointercancel') {
        document.removeEventListener('pointerup', cancel);
        document.removeEventListener('pointermove', cancel);
        document.removeEventListener('pointercancel', cancel);
      }
    };
    document.addEventListener('pointerup', cancel);
    document.addEventListener('pointermove', cancel);
    document.addEventListener('pointercancel', cancel);
  });
  document.addEventListener('contextmenu', (e) => {
    if (e.target && e.target.closest && e.target.closest('.rx-wrap')) e.preventDefault();
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') { closeRxPickers(); return; }
    const trig = e.target && e.target.closest ? e.target.closest('[data-rx-trigger]') : null;
    if (trig && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) {
      e.preventDefault();
      const wrap = trig.closest('.rx-wrap');
      openRxPicker(wrap);
      const first = wrap ? wrap.querySelector('.rx-pick') : null;
      if (first) first.focus();
    }
  });
}

function postCard(p) {
  const mine = currentUser && Number(p.user_id) === Number(currentUser.id);
  return '<article class="card crd" data-post-id="' + p.id + '">'
    + '<div class="post-head">' + avatarHtml({name: p.author_name, photo_url: p.author_photo})
    + '<div class="post-meta"><strong>' + esc(p.author_name || '') + '</strong><time>' + esc(fmtDate(p.created_at)) + '</time> · <span class="audience">' + esc(audienceLabel(p.audience)) + '</span></div>'
    + (mine ? '<button class="btn btn-sm btn-outline" data-post-edit="' + p.id + '">✎ ' + esc(t('edit')) + '</button><button class="btn btn-sm btn-outline" data-post-del="' + p.id + '">✕ ' + esc(t('del')) + '</button>' : '')
    + '</div>'
    + '<p class="post-body">' + esc(p.body || '') + '</p>'
    + (p.image_url ? '<img class="post-img" src="' + esc(p.image_url) + '" alt="">' : '')
    + reactionBarHtml('post', p.id, p.reactions)
    + '<div class="post-actions">'
    + '<button class="btn btn-sm btn-outline" data-post-comments="' + p.id + '">💬 ' + esc(t('comment')) + ' (' + (p.comments_count || 0) + ')</button>'
    + '<span style="align-self:center;color:var(--border-strong)" aria-hidden="true">│</span>'
    + '<button class="btn btn-sm btn-outline" data-post-save="' + p.id + '">🔖 ' + esc(t('save')) + '</button>'
    + '</div>'
    + '<div class="comments-box" id="comments-' + p.id + '" hidden></div>'
    + '</article>';
}
function audienceLabel(a) { return a === 'friends' ? t('audienceFriends') : a === 'only_me' ? t('audienceOnlyMe') : t('audiencePublic'); }
function bindPostActions(scope) {
  // Note: the old ♥ Like button is gone — the floating reaction picker
  // (bindReactions()) replaced the six-button row, and its clicks are
  // handled by the delegated handlers there. The legacy
  // /api/posts/:id/like endpoint still works server-side for old clients
  // and tests.
  $$('[data-post-save]', scope).forEach((b) => b.addEventListener('click', async () => {
    const id = b.getAttribute('data-post-save');
    try { await ensureCsrf(); await api('/api/posts/' + id + '/save', {method: 'POST', body: '{}'}); toast(t('saved')); }
    catch (err) { toast(err.message); }
  }));
  $$('[data-post-del]', scope).forEach((b) => b.addEventListener('click', async () => {
    if (!confirm(t('confirmDelete'))) return;
    try { await ensureCsrf(); await api('/api/posts/' + b.getAttribute('data-post-del'), {method: 'DELETE'}); renderFeed(); }
    catch (err) { toast(err.message); }
  }));
  $$('[data-post-edit]', scope).forEach((b) => b.addEventListener('click', async () => {
    const id = b.getAttribute('data-post-edit');
    const card = b.closest('[data-post-id]');
    const body = card ? card.querySelector('.post-body').textContent : '';
    openModal('<h2>' + esc(t('editPost')) + '</h2><div class="modal-error"></div>'
      + '<div class="field"><textarea id="edit-body">' + esc(body) + '</textarea></div>'
      + '<div class="field"><label>' + esc(t('audiencePublic')) + ' / ' + esc(t('audienceFriends')) + ' / ' + esc(t('audienceOnlyMe')) + '</label>'
      + '<select id="edit-audience"><option value="public">' + esc(t('audiencePublic')) + '</option><option value="friends">' + esc(t('audienceFriends')) + '</option><option value="only_me">' + esc(t('audienceOnlyMe')) + '</option></select></div>'
      + '<button class="btn btn-primary" id="edit-save">' + esc(t('saveChanges')) + '</button> <button class="btn btn-ghost" id="edit-cancel">' + esc(t('cancel')) + '</button>');
    $('#edit-cancel').addEventListener('click', closeModal);
    $('#edit-save').addEventListener('click', async () => {
      try {
        await ensureCsrf();
        await api('/api/posts/' + id, {method: 'PUT', body: JSON.stringify({body: $('#edit-body').value.trim(), audience: $('#edit-audience').value})});
        closeModal(); renderFeed();
      } catch (err) { showError($('.modal-error'), err.message); }
    });
  }));
  $$('[data-post-comments]', scope).forEach((b) => b.addEventListener('click', async () => {
    const id = b.getAttribute('data-post-comments');
    const box = $('#comments-' + id);
    if (!box.hidden) { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false; box.innerHTML = '<p class="muted">' + esc(t('loading')) + '</p>';
    try {
      const comments = await api('/api/posts/' + id + '/comments');
      const list = Array.isArray(comments) ? comments : (comments.comments || []);
      box.innerHTML = (list.length ? list.map((c) => '<div class="comment">' + avatarHtml({name: c.author_name}) + '<div class="comment-body"><strong>' + esc(c.author_name || '') + '</strong><br>' + esc(c.body || '') + '<br><small>' + esc(fmtDate(c.created_at)) + '</small></div></div>').join('') : '')
        + '<form class="comment-form" data-comment-form="' + id + '"><input required placeholder="' + esc(t('writeComment')) + '" aria-label="' + esc(t('writeComment')) + '"><button class="btn btn-primary btn-sm" type="submit">' + esc(t('send')) + '</button></form>';
      box.querySelector('[data-comment-form]').addEventListener('submit', async (e) => {
        e.preventDefault();
        const input = e.target.querySelector('input');
        try { await ensureCsrf(); await api('/api/posts/' + id + '/comments', {method: 'POST', body: JSON.stringify({body: input.value.trim()})}); b.click(); b.click(); }
        catch (err) { toast(err.message); }
      });
    } catch (err) { box.innerHTML = '<div class="error-box">' + esc(err.message) + '</div>'; }
  }));
}

/* ================= Profile ================= */
/* ---------- Profile cover slideshow (up to 3 photos, 5s, right-to-left) ----------
   One photo: static, no dots/arrows/timer. Two or three: the incoming photo
   enters from the right (translateX +101% -> 0) and the current one exits
   to the left (0 -> -101%). Auto-advance pauses while the pointer hovers
   the cover, so a photo never changes under the user's cursor. */
let coverSlideTimer = null;
let coverSlideIdx = 0;
let coverSlides = [];
const COVER_SLIDE_MS = 5000;
const COVER_ANIM_MS = 800;
function stopCoverSlideshow() {
  if (coverSlideTimer) { clearInterval(coverSlideTimer); coverSlideTimer = null; }
}
function startCoverSlideshow() {
  stopCoverSlideshow();
  if (coverSlides.length < 2) return;
  coverSlideTimer = setInterval(() => {
    if (!$('#cover-wrap') || document.hidden) return; // view gone / tab hidden: skip this tick
    coverGoTo(coverSlideIdx + 1, true);
  }, COVER_SLIDE_MS);
}
document.addEventListener('visibilitychange', () => {
  if (document.hidden) stopCoverSlideshow();
  else if (coverSlides.length > 1 && $('#cover-wrap')) startCoverSlideshow();
});
function coverCamBtn(camIco) {
  return '<button type="button" class="pf-cover-cam" data-cover-edit title="' + esc(t('changeCover')) + '">' + camIco + '</button>';
}
function coverSlidesHtml(covers, isOwner, camIco) {
  if (!covers.length) {
    return '<div class="cover" aria-hidden="true"></div>'
      + (isOwner ? coverCamBtn(camIco) : '');
  }
  const slides = covers.map((u, i) =>
    '<img class="cover-slide' + (i === 0 ? ' on' : '') + '" data-cover-idx="' + i + '" src="' + esc(u) + '" alt="">').join('');
  let controls = '';
  if (covers.length > 1) {
    const prevIco = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="m15 18-6-6 6-6"/></svg>';
    const nextIco = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>';
    controls = '<button type="button" class="cover-arrow prev" data-cover-prev aria-label="' + esc(t('prevPhoto')) + '">' + prevIco + '</button>'
      + '<button type="button" class="cover-arrow next" data-cover-next aria-label="' + esc(t('nextPhoto')) + '">' + nextIco + '</button>'
      + '<div class="cover-dots" role="tablist">' + covers.map((_, i) =>
        '<button type="button" class="cover-dot' + (i === 0 ? ' on' : '') + '" data-cover-dot="' + i + '" aria-label="' + esc(t('coverPhoto')) + ' ' + (i + 1) + '"></button>').join('') + '</div>';
  }
  return slides + controls + (isOwner ? coverCamBtn(camIco) : '');
}
function coverGoTo(next, animate) {
  const wrap = $('#cover-wrap');
  if (!wrap || coverSlides.length < 2) return;
  next = ((next % coverSlides.length) + coverSlides.length) % coverSlides.length;
  if (next === coverSlideIdx) return;
  const slides = wrap.querySelectorAll('.cover-slide');
  const cur = slides[coverSlideIdx];
  const nxt = slides[next];
  if (!cur || !nxt) return;
  if (animate === false) {
    slides.forEach((s, i) => { s.classList.toggle('on', i === next); s.classList.remove('out'); });
  } else {
    nxt.classList.remove('out', 'no-anim'); // parked at +101% (right), then animates to 0
    void nxt.offsetWidth; // reflow so the transition runs
    nxt.classList.add('on');
    cur.classList.remove('on');
    cur.classList.add('out'); // animates 0 -> -101% (exits left)
    setTimeout(() => {
      if (cur.classList.contains('on') || !cur.classList.contains('out')) return;
      cur.classList.add('no-anim'); // park back on the right without animating across
      cur.classList.remove('out');
      void cur.offsetWidth;
      cur.classList.remove('no-anim');
    }, COVER_ANIM_MS + 50);
  }
  coverSlideIdx = next;
  wrap.querySelectorAll('.cover-dot').forEach((d, i) => d.classList.toggle('on', i === next));
}
function paintCover(camIco) {
  const wrap = $('#cover-wrap');
  if (!wrap) return;
  stopCoverSlideshow();
  coverSlideIdx = 0;
  wrap.innerHTML = coverSlidesHtml(coverSlides, true, camIco);
  startCoverSlideshow();
}
function bindCoverWrap(camIco) {
  const wrap = $('#cover-wrap');
  if (!wrap) return;
  wrap.addEventListener('click', (e) => {
    const dot = e.target.closest('[data-cover-dot]');
    if (dot) { coverGoTo(parseInt(dot.getAttribute('data-cover-dot'), 10), true); startCoverSlideshow(); return; }
    if (e.target.closest('[data-cover-prev]')) { coverGoTo(coverSlideIdx - 1, true); startCoverSlideshow(); return; }
    if (e.target.closest('[data-cover-next]')) { coverGoTo(coverSlideIdx + 1, true); startCoverSlideshow(); return; }
    if (e.target.closest('[data-cover-edit]')) { openCoverEditor(); }
  });
  wrap.addEventListener('mouseenter', stopCoverSlideshow);
  wrap.addEventListener('mouseleave', () => { if (coverSlides.length > 1) startCoverSlideshow(); });
}
async function openCoverEditor() {
  const camIco = CK ? CK.icon('camera', 18) : '📷';
  const rows = [0, 1, 2].map((i) => {
    const u = coverSlides[i];
    return '<div class="cover-slot"><div class="cover-slot-thumb">' + (u ? '<img src="' + esc(u) + '" alt="">' : '<span class="muted">' + esc(t('coverEmpty')) + '</span>') + '</div>'
      + '<div class="cover-slot-meta"><strong>' + esc(t('coverPhoto')) + ' ' + (i + 1) + '</strong>'
      + '<div class="cover-slot-btns">'
      + '<button type="button" class="btn btn-outline btn-sm" data-cover-upload="' + (i + 1) + '">' + esc(u ? t('replaceCoverPhoto') : t('addCoverPhoto')) + '</button>'
      + (u ? '<button type="button" class="btn btn-ghost btn-sm" data-cover-remove="' + (i + 1) + '">' + esc(t('removeCoverPhoto')) + '</button>' : '')
      + '</div></div></div>';
  }).join('');
  openModal('<h2>' + esc(t('coverPhotos')) + '</h2><div class="modal-error"></div>'
    + '<p class="muted">' + esc(t('coverSlidesHint')) + '</p>'
    + rows + '<input id="cover-slot-input" type="file" accept="image/png,image/jpeg,image/gif,image/webp" hidden>'
    + '<div style="margin-top:12px;text-align:right"><button type="button" class="btn btn-primary" id="cover-editor-done">' + esc(t('close')) + '</button></div>');
  $('#cover-editor-done').addEventListener('click', closeModal);
  const fileInput = $('#cover-slot-input');
  fileInput.addEventListener('change', async () => {
    const file = fileInput.files[0];
    const slot = parseInt(fileInput.getAttribute('data-slot') || '1', 10);
    if (!file) return;
    const box = $('.modal-error');
    try {
      await ensureCsrf();
      const fd = new FormData();
      fd.append('file', file);
      fd.append('slot', String(slot));
      const d = await apiForm('/api/profile/cover', fd);
      coverSlides = (d.cover_urls || []).slice(0, 3);
      paintCover(camIco);
      toast(t('coverUpdated'));
      openCoverEditor(); // refresh the slot rows in place
    } catch (err) { showError(box, err.message); }
    fileInput.value = '';
  });
  document.querySelectorAll('[data-cover-upload]').forEach((b) => {
    b.addEventListener('click', () => {
      fileInput.setAttribute('data-slot', b.getAttribute('data-cover-upload'));
      fileInput.click();
    });
  });
  document.querySelectorAll('[data-cover-remove]').forEach((b) => {
    b.addEventListener('click', async () => {
      if (!confirm(t('confirmRemoveCover'))) return;
      const slot = b.getAttribute('data-cover-remove');
      const box = $('.modal-error');
      try {
        const d = await api('/api/profile/cover/' + slot, {method: 'DELETE'});
        coverSlides = (d.cover_urls || []).slice(0, 3);
        paintCover(camIco);
        toast(t('coverUpdated'));
        openCoverEditor(); // refresh the slot rows in place
      } catch (err) { showError(box, err.message); }
    });
  });
}

async function renderProfile(parts) {
  const view = $('#view');
  const id = parts && parts[0] ? parts[0] : null;
  const mine = !id || (currentUser && String(id) === String(currentUser.id));
  let prof;
  if (mine) prof = await api('/api/profile');
  else { const d = await api('/api/users/' + encodeURIComponent(id)); prof = d.user || d; }
  const isOwner = mine;
  stopCoverSlideshow();
  coverSlides = (Array.isArray(prof.cover_urls) && prof.cover_urls.length
    ? prof.cover_urls : (prof.cover_url ? [prof.cover_url] : [])).slice(0, 3);
  coverSlideIdx = 0;
  const camIco = CK ? CK.icon('camera', 18) : '📷';
  const penIco = CK ? CK.icon('edit', 14) : '✎';
  // Bio line: pencil icon sits right next to the bio (Facebook-style), never a big button.
  const bioHtml = prof.bio
    ? '<p class="pf-bio">' + esc(prof.bio) + (isOwner ? ' <button type="button" class="pf-bio-edit" id="edit-bio-btn" title="' + esc(t('editProfile')) + '">' + penIco + '</button>' : '') + '</p>'
    : (isOwner
      ? ckEmpty('edit', LANG === 'bn' ? 'এখনো বায়ো লেখা হয়নি' : 'No bio yet.', '<button type="button" class="btn btn-sm btn-primary" id="edit-bio-btn">' + penIco + ' ' + esc(t('edit')) + ' ' + esc(t('bio')) + '</button>', 'slate')
      : '<p class="muted">' + (LANG === 'bn' ? 'এখনো বায়ো লেখা হয়নি' : 'No bio yet.') + '</p>');
  // Intro (Facebook-style): education, hometown, work, hobbies — only filled rows show.
  const introRows = [];
  if (prof.workplace) introRows.push(['briefcase', esc(t('worksAt')) + ' ' + esc(prof.workplace)]);
  if (prof.university) introRows.push(['grad', esc(t('studiedAt')) + ' ' + esc(prof.university)]);
  if (prof.college) introRows.push(['grad', esc(t('studiedAt')) + ' ' + esc(prof.college)]);
  if (prof.school) introRows.push(['grad', esc(t('studiedAt')) + ' ' + esc(prof.school)]);
  if (prof.current_city) introRows.push(['home', esc(t('livesIn')) + ' ' + esc(prof.current_city)]);
  if (prof.hometown) introRows.push(['pin', esc(t('fromHometown')) + ' ' + esc(prof.hometown)]);
  if (prof.relationship_status) introRows.push(['heart', esc(prof.relationship_status)]);
  const hobbyList = (prof.hobbies || '').split(',').map((s) => s.trim()).filter(Boolean);
  const introHtml = (isOwner || introRows.length || hobbyList.length)
    ? '<section class="crd pf-intro">' + ckHead('user', t('intro'), null, null, 'blue') + '<div class="crd-body">'
      + (introRows.length || hobbyList.length
        ? introRows.map((r) => '<div class="pf-intro-row"><span class="pf-intro-ic">' + (CK ? CK.icon(r[0], 17) : '') + '</span><span>' + r[1] + '</span></div>').join('')
          + (hobbyList.length ? '<div class="pf-intro-row"><span class="pf-intro-ic">' + (CK ? CK.icon('target', 17) : '') + '</span><span class="pf-hobbies">' + hobbyList.map((h) => '<span class="pf-hobby-chip">' + esc(h) + '</span>').join('') + '</span></div>' : '')
          + (isOwner ? '<div style="margin-top:10px"><button type="button" class="btn btn-outline btn-sm" id="intro-edit-btn">' + penIco + ' ' + esc(t('editDetails')) + '</button></div>' : '')
        : (isOwner ? ckEmpty('edit', t('noDetails'), '<button type="button" class="btn btn-sm btn-primary" id="intro-add-btn">' + esc(t('addDetails')) + '</button>', 'slate') : ''))
      + '</div></section>'
    : '';
  view.innerHTML =
    '<div class="card crd pf-hero" style="padding:0;overflow:hidden"><div class="cover-wrap" id="cover-wrap">'
    + coverSlidesHtml(coverSlides, isOwner, camIco)
    + '</div><div class="profile-head" style="position:relative;z-index:2">'
    + '<span class="pf-ava-wrap">'
    + (prof.photo_url ? '<img class="profile-ava" style="margin-top:0" src="' + esc(prof.photo_url) + '" alt="' + esc(prof.name || '') + '">' : '<div class="profile-ava-fallback" style="margin-top:0" aria-hidden="true">' + esc((prof.name || '?').charAt(0).toUpperCase()) + '</div>')
    + (isOwner ? '<label class="pf-ava-cam" for="photo-input" title="' + esc(t('changePhoto')) + '">' + camIco + '</label><input id="photo-input" type="file" accept="image/png,image/jpeg,image/gif,image/webp" hidden>' : '')
    + '</span>'
    + '<h1 style="margin-top:12px">' + esc(prof.name || '') + '</h1>'
    + bioHtml
    + '<p class="muted">' + esc(prof.email || '') + '</p>'
    + (isOwner ? '<button type="button" class="btn btn-outline btn-sm pf-edit-btn" id="pf-edit-btn">' + penIco + ' ' + esc(t('editProfile')) + '</button><div class="profile-msg"></div>'
      : '<div class="profile-actions"><button class="btn btn-primary btn-sm" id="profile-msg-btn">' + esc(t('startChat')) + '</button>'
      + '<button class="btn btn-outline btn-sm" id="profile-friend-btn">' + esc(t('sendRequest')) + '</button>'
      + '<button class="btn btn-outline btn-sm" id="profile-block-btn">' + esc(t('block')) + '</button></div><div class="profile-msg"></div>')
    + '</div></div>'
    + introHtml
    + (isOwner ? '<section class="crd pf-posts">' + ckHead('doc', t('myPosts'), null, null, 'blue') + '<div class="crd-body"><div id="my-posts"><p class="muted">' + esc(t('loading')) + '</p></div></div></section>' : '');
  if (isOwner) {
    $('#photo-input').addEventListener('change', async (e) => { await uploadProfileImage(e.target.files[0], '/api/profile/photo', 'photoUpdated'); });
    bindCoverWrap(camIco);
    startCoverSlideshow();
    const openProfileEdit = () => {
      const fld = (id, label, val) => '<div class="field"><label for="' + id + '">' + esc(label) + '</label><input id="' + id + '" value="' + esc(val || '') + '"></div>';
      openModal('<h2>' + esc(t('editProfile')) + '</h2><div class="modal-error"></div>'
        + '<div class="field"><label for="bio-input">' + esc(t('bio')) + '</label><textarea id="bio-input">' + esc(prof.bio || '') + '</textarea></div>'
        + '<div class="field"><label for="name-input">' + esc(t('name')) + '</label><input id="name-input" value="' + esc(prof.name || '') + '"></div>'
        + '<div class="form-grid-2">'
        + fld('hometown-input', t('hometown'), prof.hometown)
        + fld('city-input', t('currentCity'), prof.current_city)
        + fld('school-input', t('school'), prof.school)
        + fld('college-input', t('college'), prof.college)
        + fld('university-input', t('university'), prof.university)
        + fld('workplace-input', t('workplace'), prof.workplace)
        + fld('relationship-input', t('relationship'), prof.relationship_status)
        + '</div>'
        + '<div class="field"><label for="hobbies-input">' + esc(t('hobbies')) + '</label><input id="hobbies-input" placeholder="' + esc(t('hobbiesPh')) + '" value="' + esc(prof.hobbies || '') + '"></div>'
        + '<button class="btn btn-primary" id="bio-save">' + esc(t('saveChanges')) + '</button> <button class="btn btn-ghost" id="bio-cancel">' + esc(t('cancel')) + '</button>');
      $('#bio-cancel').addEventListener('click', closeModal);
      $('#bio-save').addEventListener('click', async () => {
        try {
          await ensureCsrf();
          const body = {name: $('#name-input').value.trim(), bio: $('#bio-input').value.trim(),
            hometown: $('#hometown-input').value.trim(), current_city: $('#city-input').value.trim(),
            school: $('#school-input').value.trim(), college: $('#college-input').value.trim(),
            university: $('#university-input').value.trim(), workplace: $('#workplace-input').value.trim(),
            relationship_status: $('#relationship-input').value.trim(), hobbies: $('#hobbies-input').value.trim()};
          await api('/api/profile', {method: 'PUT', body: JSON.stringify(body)});
          currentUser = Object.assign({}, currentUser, {name: body.name});
          applyBranding(); updateHeaderUser();
          closeModal(); renderProfile([]);
        } catch (err) { showError($('.modal-error'), err.message); }
      });
    };
    $('#edit-bio-btn').addEventListener('click', openProfileEdit);
    const pfEditBtn = $('#pf-edit-btn');
    if (pfEditBtn) pfEditBtn.addEventListener('click', openProfileEdit);
    const introEditBtn = $('#intro-edit-btn');
    if (introEditBtn) introEditBtn.addEventListener('click', openProfileEdit);
    const introAddBtn = $('#intro-add-btn');
    if (introAddBtn) introAddBtn.addEventListener('click', openProfileEdit);
    try {
      const feed = await api('/api/feed');
      const list = (Array.isArray(feed) ? feed : (feed.posts || [])).filter((p) => Number(p.user_id) === Number(currentUser.id));
      $('#my-posts').innerHTML = list.length ? list.map(postCard).join('') : ckEmpty('edit', t('noPosts'), '<a class="btn btn-primary" href="#/feed">' + esc(t('newPost')) + '</a>', 'blue');
      bindPostActions($('#my-posts'));
    } catch (e) { $('#my-posts').innerHTML = '<p class="muted">' + esc(e.message) + '</p>'; }
  } else {
    $('#profile-msg-btn').addEventListener('click', () => { location.hash = '#/messages/' + prof.id; });
    $('#profile-friend-btn').addEventListener('click', async () => {
      try { await ensureCsrf(); await api('/api/friends/request', {method: 'POST', body: JSON.stringify({user_id: Number(prof.id)})}); toast(t('requestSent')); }
      catch (err) { toast(err.message); }
    });
    $('#profile-block-btn').addEventListener('click', async () => {
      if (!confirm(t('blockConfirm'))) return;
      try { await ensureCsrf(); await api('/api/users/block', {method: 'POST', body: JSON.stringify({user_id: Number(prof.id)})}); toast(t('blocked')); }
      catch (err) { toast(err.message); }
    });
  }
}
async function uploadProfileImage(file, endpoint, msgKey) {
  if (!file) return;
  const box = $('.profile-msg');
  box.innerHTML = '<p class="muted">' + esc(t('uploadingPhoto')) + '</p>';
  try {
    await ensureCsrf();
    const fd = new FormData(); fd.append('file', file);
    const d = await apiForm(endpoint, fd);
    if (d.photo_url) currentUser = Object.assign({}, currentUser, {photo_url: d.photo_url});
    updateHeaderUser();
    toast(t(msgKey)); route();
  } catch (err) { showError(box, err.message); }
}

/* ================= Friends ================= */
async function renderFriends() {
  const view = $('#view');
  view.classList.add('page-friends');
  const [friends, requests] = await Promise.all([api('/api/friends'), api('/api/friends/requests')]);
  const fl = Array.isArray(friends) ? friends : (friends.friends || []);
  const incoming = requests.incoming || [], outgoing = requests.outgoing || [];
  view.innerHTML =
    '<div class="page-head"><h1>' + esc(t('friends')) + '</h1><p>' + esc(t('searchPeople')) + '</p></div>'
    + '<div class="fr-hero"><div class="fr-stat fr-stat-hero"><b>' + fl.length + '</b><span>' + esc(t('myFriends')) + '</span></div><div class="fr-stat"><b>' + incoming.length + '</b><span>' + esc(t('incoming')) + '</span></div><div class="fr-stat"><b>' + outgoing.length + '</b><span>' + esc(t('outgoing')) + '</span></div></div>'
    + '<section class="crd fr-search">' + ckHead('search', t('searchPeople'), null, null, 'blue') + '<div class="crd-body"><form id="friend-search-form"><div class="field"><label for="friend-q">' + esc(t('searchPeople')) + '</label>'
    + '<div style="position:relative"><span style="position:absolute;left:14px;top:50%;transform:translateY(-50%);pointer-events:none;display:flex;color:var(--faint)" aria-hidden="true"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.8-3.8"/></svg></span><input id="friend-q" type="search" style="border-radius:999px;padding-left:44px" placeholder="' + esc(t('searchPeoplePh')) + '" autocomplete="off"></div></div></form><div id="friend-search-results">' + ckEmpty('search', LANG === 'bn' ? 'নাম টাইপ করুন — টাইপ করার সাথে সাথে মিলে যাওয়া মানুষ দেখাবে।' : 'Type a name — matching people appear as you type.', '', 'blue') + '</div></div></section>'
    + (incoming.length ? '<section class="crd fr-incoming">' + ckHead('users', t('incoming'), null, incoming.length, 'green') + '<div class="crd-body">'
      + incoming.map((u) => personRow(u, '<button class="btn btn-primary btn-sm" data-accept="' + u.id + '">' + esc(t('accept')) + '</button><button class="btn btn-outline btn-sm" data-reject="' + u.id + '">' + esc(t('reject')) + '</button>')).join('') + '</div></section>' : '')
    + (outgoing.length ? '<section class="crd fr-outgoing">' + ckHead('users', t('outgoing'), null, outgoing.length, 'slate') + '<div class="crd-body">' + outgoing.map((u) => personRow(u, '<span class="badge">' + esc(t('requestSent')) + '</span>')).join('') + '</div></section>' : '')
    + '<section class="crd fr-list">' + ckHead('users', t('myFriends'), null, fl.length, 'blue') + '<div class="crd-body">'
    + (fl.length ? fl.map((u) => personRow(u, '<a class="btn btn-outline btn-sm" href="#/profile/' + u.id + '">' + esc(t('viewProfile')) + '</a><a class="btn btn-primary btn-sm" href="#/messages/' + u.id + '">' + esc(t('startChat')) + '</a>')).join('') : ckEmpty('users', t('noFriends'), '<button type="button" class="btn btn-primary" id="find-friends-cta">' + esc(t('searchPeople')) + '</button>', 'blue'))
    + '</div></section>';
  const findCta = $('#find-friends-cta');
  if (findCta) findCta.addEventListener('click', () => { const q = $('#friend-q'); q.focus(); q.scrollIntoView({block: 'center'}); });
  let timer = null;
  $('#friend-q').addEventListener('input', () => {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const q = $('#friend-q').value.trim();
      const box = $('#friend-search-results');
      if (q.length < 1) { box.innerHTML = ckEmpty('search', LANG === 'bn' ? 'নাম টাইপ করুন — টাইপ করার সাথে সাথে মিলে যাওয়া মানুষ দেখাবে।' : 'Type a name — matching people appear as you type.', '', 'blue'); return; }
      try {
        const res = await api('/api/users/search?q=' + encodeURIComponent(q));
        const list = Array.isArray(res) ? res : (res.users || []);
        box.innerHTML = list.length ? list.map((u) => personRow(u, '<a class="btn btn-outline btn-sm" href="#/profile/' + u.id + '">' + esc(t('viewProfile')) + '</a><button class="btn btn-primary btn-sm" data-add-friend="' + u.id + '">' + esc(t('sendRequest')) + '</button>')).join('') : ckEmpty('search', t('noResults'), '', 'blue');
        $$('[data-add-friend]', box).forEach((b) => b.addEventListener('click', async () => {
          try { await ensureCsrf(); await api('/api/friends/request', {method: 'POST', body: JSON.stringify({user_id: Number(b.getAttribute('data-add-friend'))})}); toast(t('requestSent')); }
          catch (err) { toast(err.message); }
        }));
      } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    }, 300);
  });
  $$('[data-accept]').forEach((b) => b.addEventListener('click', async () => {
    try { await ensureCsrf(); await api('/api/friends/accept', {method: 'POST', body: JSON.stringify({user_id: Number(b.getAttribute('data-accept'))})}); refreshNotifCount(); renderFriends(); }
    catch (err) { toast(err.message); }
  }));
  $$('[data-reject]').forEach((b) => b.addEventListener('click', async () => {
    try { await ensureCsrf(); await api('/api/friends/reject', {method: 'POST', body: JSON.stringify({user_id: Number(b.getAttribute('data-reject'))})}); refreshNotifCount(); renderFriends(); }
    catch (err) { toast(err.message); }
  }));
}
function personRow(u, actions) {
  return '<div class="crd-row">' + avatarHtml(u) + '<div class="crd-row-main"><div class="crd-row-t">' + esc(u.name || '') + '</div>' + (u.email ? '<div class="crd-row-s">' + esc(u.email) + '</div>' : '') + '</div><div class="crd-row-side"><span style="display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end">' + (actions || '') + '</span></div></div>';
}

/* ================= Groups ================= */
async function renderGroups(parts) {
  const view = $('#view');
  view.classList.add('page-groups');
  const groups = await api('/api/groups');
  const list = Array.isArray(groups) ? groups : (groups.groups || []);
  const openId = parts && parts[0] ? parts[0] : null;
  const wt = t('aiWhitelistText');
  // Page subtitle keeps only the FIRST sentence as a one-line summary;
  // the full paragraph lives in the card below — no duplicated copy.
  const wtShort = (wt.match(/^[^।.]+[।.]/) || [wt])[0];
  view.innerHTML =
    '<div class="page-head"><h1>' + esc(t('groups')) + '</h1><p>' + esc(wtShort) + '</p></div>'
    + '<div class="grp-hero"><div class="grp-stat grp-stat-hero"><b>' + list.length + '</b><span>' + esc(t('groups')) + '</span></div><div class="grp-stat"><b>' + list.filter((g) => g.joined).length + '</b><span>' + esc(t('joined')) + '</span></div><div class="grp-stat"><b>' + list.filter((g) => g.ai_allowed).length + '</b><span>' + (LANG === 'bn' ? 'AI চালু' : 'AI enabled') + '</span></div></div>'
    + '<section class="crd grp-ai">' + ckHead('shield', t('aiWhitelistTitle'), null, null, 'blue') + '<div class="crd-body"><p style="margin:0">' + esc(t('aiWhitelistText')) + '</p></div></section>'
    + '<section class="crd grp-create">' + ckHead('plus', t('createGroup'), null, null, 'green') + '<div class="crd-body"><div class="group-error"></div>'
    + '<form id="group-form"><div class="field"><label for="g-name">' + esc(t('groupName')) + '</label><input id="g-name" required></div>'
    + '<div class="field"><label for="g-desc">' + esc(t('groupDesc')) + '</label><input id="g-desc"></div>'
    + '<label class="switch" style="display:flex;width:100%;margin-bottom:14px"><input type="checkbox" id="g-ai"><span class="switch-track" aria-hidden="true"></span><span class="switch-label"><strong>' + esc(t('aiAllowed')) + '</strong><br><small>' + esc(t('aiAllowedHint')) + '</small></span></label>'
    + '<button class="btn btn-primary" type="submit">' + esc(t('createGroup')) + '</button></form></div></section>'
    + '<section class="crd grp-list">' + ckHead('users', t('groups'), null, list.length, 'blue') + '<div class="crd-body"><div id="group-list">'
    + (list.length ? list.map(groupRow).join('') : ckEmpty('users', t('noGroups') + ' ' + t('createFirstGroup'), '<button type="button" class="btn btn-primary" id="create-group-cta">' + esc(t('createGroup')) + '</button>', 'blue'))
    + '</div></div></section>'
    + (openId ? '<section class="crd grp-detail" id="group-detail">' + ckHead('message', t('groupPosts'), null, null, 'blue') + '<div class="crd-body" id="group-detail-body"><p class="muted">' + esc(t('loading')) + '</p></div></section>' : '');
  const grpCta = $('#create-group-cta');
  if (grpCta) grpCta.addEventListener('click', () => { const n = $('#g-name'); n.focus(); n.scrollIntoView({block: 'center'}); });
  $('#group-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await ensureCsrf();
      await api('/api/groups', {method: 'POST', body: JSON.stringify({name: $('#g-name').value.trim(), description: $('#g-desc').value.trim() || undefined, ai_allowed: $('#g-ai').checked})});
      renderGroups([]);
    } catch (err) { showError($('.group-error'), err.message); }
  });
  $$('[data-group-join]').forEach((b) => b.addEventListener('click', async () => {
    try { await ensureCsrf(); await api('/api/groups/' + b.getAttribute('data-group-join') + '/join', {method: 'POST', body: '{}'}); renderGroups([]); }
    catch (err) { toast(err.message); }
  }));
  $$('[data-group-leave]').forEach((b) => b.addEventListener('click', async () => {
    try { await ensureCsrf(); await api('/api/groups/' + b.getAttribute('data-group-leave') + '/leave', {method: 'POST', body: '{}'}); renderGroups([]); }
    catch (err) { toast(err.message); }
  }));
  $$('[data-group-open]').forEach((b) => b.addEventListener('click', () => { location.hash = '#/groups/' + b.getAttribute('data-group-open'); }));
  if (openId) await renderGroupDetail(openId);
}
function groupRow(g) {
  return '<div class="crd-row grp-row' + (g.joined ? ' grp-joined' : '') + '">' + ckTile('users', 'blue', (g.name || '?').trim().charAt(0).toUpperCase())
    + '<div class="crd-row-main"><div class="crd-row-t">' + esc(g.name) + '</div>'
    + (g.description ? '<div class="crd-row-s">' + esc(g.description) + '</div>' : '')
    + '<div class="crd-row-s">' + (g.member_count || 0) + ' ' + esc(t('members')) + (g.joined ? ' · ' + esc(t('joined')) : '') + '</div>'
    + '<div class="crd-chips">' + (g.ai_allowed ? ckChip('AI ✓', 'info') : ckChip('AI —', 'neutral')) + (g.joined ? ckChip(t('joined'), 'ok') : '') + '</div>'
    + (g.ai_allowed ? '' : '<div class="crd-row-s" style="margin-top:6px">' + esc(t('aiAllowedHint')) + '</div>')
    + '</div><div class="crd-row-side"><span style="display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end"><button class="btn btn-outline btn-sm" data-group-open="' + g.id + '">' + esc(t('groupPosts')) + '</button>'
    + (g.joined ? '<button class="btn btn-ghost btn-sm" data-group-leave="' + g.id + '">' + esc(t('leave')) + '</button>' : '<button class="btn btn-primary btn-sm" data-group-join="' + g.id + '">' + esc(t('join')) + '</button>')
    + '</span></div></div>';
}
async function renderGroupDetail(id) {
  const box = $('#group-detail-body') || $('#group-detail');
  try {
    const posts = await api('/api/groups/' + id + '/posts');
    const list = Array.isArray(posts) ? posts : (posts.posts || []);
    box.innerHTML = '<div class="group-post-error"></div>'
      + '<form id="group-post-form"><div class="field"><textarea id="gp-body" placeholder="' + esc(t('whatsNew')) + '" required></textarea></div>'
      + '<button class="btn btn-primary btn-sm" type="submit">' + esc(t('postInGroup')) + '</button></form><div class="divider"></div>'
      + (list.length ? list.map(postCard).join('') : ckEmpty('message', t('noPosts'), '', 'blue'));
    bindPostActions(box);
    $('#group-post-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try { await ensureCsrf(); await api('/api/groups/' + id + '/posts', {method: 'POST', body: JSON.stringify({body: $('#gp-body').value.trim()})}); renderGroupDetail(id); }
      catch (err) { showError($('.group-post-error'), err.message); }
    });
  } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
}

/* ================= Messages ================= */
let activeChatUser = null;
/* One conv-row renderer for both the page load and the post-send refresh:
   designed .crd-row (avatar + name + last message); the active chat
   keeps its blue inset bar via inline style (no styles.css change). */
function convItemHtml(c, targetId) {
  const active = targetId && String(c.user_id) === String(targetId);
  // A conversation with yourself (notes-to-self) shows a "You" tag.
  const isSelf = Number(c.user_id) === Number(currentUser.id);
  return '<a class="crd-row' + (active ? ' conv-active' : '') + '" style="text-decoration:none;color:inherit" href="#/messages/' + c.user_id + '"' + (active ? ' style="text-decoration:none;color:inherit;background:var(--surface);box-shadow:inset 3px 0 0 var(--accent)"' : '') + '>'
    + avatarHtml({name: c.name, photo_url: c.photo_url})
    + '<div class="crd-row-main"><div class="crd-row-t">' + esc(c.name || '') + (isSelf ? ' <span class="muted">· ' + esc(t('youTag')) + '</span>' : '') + '</div><div class="crd-row-s">' + esc(c.last_message || '') + '</div></div></a>';
}
function convEmptyHtml(newMsgLabel) {
  return ckEmpty('message', t('noConversations'), '<button type="button" class="btn btn-primary btn-sm no-conv-cta">' + esc(newMsgLabel) + '</button>', 'blue');
}
async function renderMessages(parts) {
  const view = $('#view');
  const convs = await api('/api/conversations');
  const list = Array.isArray(convs) ? convs : (convs.conversations || []);
  const targetId = parts && parts[0] ? parts[0] : null;
  const newMsgLabel = LANG === 'bn' ? 'নতুন মেসেজ' : 'New message';
  // Compose: pick a friend (or search any user) and open the existing chat.
  async function openComposePicker() {
    openModal('<h2>' + esc(newMsgLabel) + '</h2>'
      + '<div class="field"><label for="nm-q">' + esc(t('searchPeople')) + '</label><input id="nm-q" placeholder="' + esc(t('searchPeoplePh')) + '" autocomplete="off"></div>'
      + '<div id="nm-list"><p class="muted">' + esc(t('loading')) + '</p></div>');
    const box = $('#nm-list');
    const pick = (id) => { closeModal(); location.hash = '#/messages/' + id; };
    const showUsers = (users) => {
      box.innerHTML = users.length ? users.map((u) => {
        // The row for yourself offers self-messaging (notes to self).
        const selfRow = Number(u.id) === Number(currentUser.id);
        const label = selfRow ? t('messageYourself') : t('startChat');
        return personRow(u, '<button class="btn btn-primary btn-sm" data-nm="' + u.id + '">' + esc(label) + '</button>');
      }).join('') : '<p class="muted">' + esc(t('noResults')) + '</p>';
      $$('[data-nm]', box).forEach((b) => b.addEventListener('click', () => pick(b.getAttribute('data-nm'))));
    };
    const showFriends = async () => {
      try {
        const friends = await api('/api/friends');
        const list0 = Array.isArray(friends) ? friends : (friends.friends || []);
        // Self-messaging (notes to self) is always offered first, even
        // with no friends: the row carries your own name + photo and the
        // "Notes to self" subtitle in place of an email address.
        const selfRow = {id: currentUser.id, name: currentUser.name, email: t('notesToSelf'), photo_url: currentUser.photo_url};
        showUsers([selfRow].concat(list0.filter((f) => Number(f.id) !== Number(currentUser.id))));
      }
      catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
    };
    await showFriends();
    let timer = null;
    $('#nm-q').addEventListener('input', () => {
      clearTimeout(timer);
      timer = setTimeout(async () => {
        const q = $('#nm-q').value.trim();
        if (!q) { await showFriends(); return; }
        try {
          const res = await api('/api/users/search?q=' + encodeURIComponent(q));
          showUsers(Array.isArray(res) ? res : (res.users || []));
        } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
      }, 300);
    });
  }
  view.innerHTML =
    '<div class="page-head"><h1>' + esc(t('messages')) + '</h1><p>' + esc(brandFull()) + '</p></div>'
    + '<div class="msg-layout"><div class="conv-list" id="conv-list">'
    + '<div style="padding:12px;border-bottom:1px solid var(--border)"><button class="btn btn-primary btn-sm" id="new-msg-btn" style="width:100%">✉ ' + esc(newMsgLabel) + '</button></div>'
    + (list.length ? list.map((c) => convItemHtml(c, targetId)).join('') : convEmptyHtml(newMsgLabel))
    + '</div><div class="chat" id="chat-pane">'
    + (targetId ? '<div class="chat-head">' + esc(t('loading')) + '</div><div class="chat-log"></div>' : '<div class="chat-log"><div style="margin:auto;width:100%;max-width:420px">' + ckEmpty('message', t('selectChat'), '<button type="button" class="btn btn-primary btn-sm no-conv-cta">' + esc(newMsgLabel) + '</button>', 'blue') + '</div></div>')
    + '</div></div>';
  $('#new-msg-btn').addEventListener('click', openComposePicker);
  $$('.no-conv-cta').forEach((b) => b.addEventListener('click', openComposePicker));
  if (!targetId) return;
  const pane = $('#chat-pane');
  let other = list.find((c) => String(c.user_id) === String(targetId));
  if (!other) {
    try { other = await api('/api/users/' + encodeURIComponent(targetId)); } catch (e) { other = {id: targetId, name: ''}; }
  }
  activeChatUser = other;
  // A thread with yourself is your notes-to-self space: say so in the head.
  const selfThread = String(targetId) === String(currentUser.id);
  pane.innerHTML = '<div class="chat-head">' + avatarHtml(other) + '<a href="#/profile/' + esc(String(targetId)) + '">' + esc(other.name || '') + '</a>' + (selfThread ? ' <span class="muted">· ' + esc(t('notesToSelf')) + '</span>' : '') + '</div>'
    + '<div class="chat-log" id="chat-log"><p class="muted">' + esc(t('loading')) + '</p></div>'
    + '<form class="chat-input" id="chat-form"><input id="chat-text" required placeholder="' + esc(t('typeMessage')) + '" autocomplete="off"><button class="btn btn-primary" type="submit">' + esc(t('send')) + '</button></form>';
  const loadMsgs = async () => {
    try {
      const msgs = await api('/api/messages?user_id=' + encodeURIComponent(targetId));
      const mlist = Array.isArray(msgs) ? msgs : (msgs.messages || []);
      const log = $('#chat-log');
      log.innerHTML = mlist.length ? mlist.map((m) => '<div class="bubble ' + (Number(m.from_id) === Number(currentUser.id) ? 'me' : 'them') + '">' + esc(m.body || '') + '<time>' + esc(fmtDate(m.created_at)) + '</time></div>').join('') : '<div style="margin:auto;width:100%;max-width:420px">' + ckEmpty('mail', t('typeMessage'), '', 'blue') + '</div>';
      log.scrollTop = log.scrollHeight;
    } catch (e) { $('#chat-log').innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
  };
  // Refresh just the conversation list (keeps the compose button) so a
  // first message to someone new shows up on the left immediately.
  const refreshConvList = async () => {
    try {
      const c2 = await api('/api/conversations');
      const l2 = Array.isArray(c2) ? c2 : (c2.conversations || []);
      const cl = $('#conv-list');
      if (!cl) return;
      cl.innerHTML = '<div style="padding:12px;border-bottom:1px solid var(--border)"><button class="btn btn-primary btn-sm" id="new-msg-btn" style="width:100%">✉ ' + esc(newMsgLabel) + '</button></div>'
        + (l2.length ? l2.map((c) => convItemHtml(c, targetId)).join('') : convEmptyHtml(newMsgLabel));
      $('#new-msg-btn').addEventListener('click', openComposePicker);
      $$('.no-conv-cta', cl).forEach((b) => b.addEventListener('click', openComposePicker));
    } catch (e) { /* list stays as-is; chat itself already worked */ }
  };
  await loadMsgs();
  $('#chat-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const input = $('#chat-text');
    const body = input.value.trim();
    if (!body) return;
    input.value = '';
    try { await ensureCsrf(); await api('/api/messages', {method: 'POST', body: JSON.stringify({to_user_id: Number(targetId), body})}); loadMsgs(); refreshConvList(); }
    catch (err) { toast(err.message); input.value = body; }
  });
}

/* ================= Videos ================= */
/* God-level redesign (2026-12-03): hero drag-and-drop upload zone with
   file preview + real XHR progress, floating-label title, premium tab
   pills with counts, deep video cards (duration badge, play overlay,
   author avatar) and an elevated empty state. Behaviour is unchanged:
   same endpoints, same ids (#video-form, #v-title, #v-file,
   #v-upload-cta, [data-vtab], [data-video-del]), same confirm flow. */
let videoTab = 'all';
async function renderVideos() {
  const view = $('#view');
  const videos = await api('/api/videos');
  const list = Array.isArray(videos) ? videos : (videos.videos || []);
  const mine = list.filter((v) => Number(v.user_id) === Number(currentUser.id));
  const shown = videoTab === 'mine' ? mine : list;
  view.innerHTML =
    '<div class="page-head"><h1>' + esc(t('videos')) + '</h1><p>' + esc(t('videoSizeHint')) + '</p></div>'
    + '<section class="crd vid-hero" id="v-hero">' + ckHead('video', t('uploadVideo'), t('videoSizeHint'), list.length, 'rose')
    + '<div class="crd-body"><div class="video-error"></div>'
    + '<form id="video-form" novalidate>'
    + '<div class="vid-drop" id="v-drop" tabindex="0" role="button" aria-label="' + esc(t('chooseVideo')) + '">'
    + '<input id="v-file" type="file" accept="video/mp4,video/webm,video/quicktime,.mp4,.webm,.mov" required aria-hidden="true" tabindex="-1">'
    + '<span class="vid-drop-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V5m0 0-4.5 4.5M12 5l4.5 4.5"/><path d="M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/></svg></span>'
    + '<span class="vid-drop-title">' + esc(t('dropVideo')) + '</span>'
    + '<span class="vid-drop-sub">' + esc(t('dropBrowse')) + '</span>'
    + '<span class="vid-chips" aria-hidden="true"><span class="vid-chip">MP4</span><span class="vid-chip">WebM</span><span class="vid-chip">MOV</span><span class="vid-chip">100 MB</span></span>'
    + '</div>'
    + '<div class="vid-preview" id="v-preview" hidden>'
    + '<video id="v-preview-media" muted playsinline preload="metadata"></video>'
    + '<div class="vid-preview-meta"><strong id="v-file-name"></strong><small id="v-preview-info"></small></div>'
    + '<button type="button" class="vid-preview-x" id="v-file-remove" aria-label="' + esc(t('removeFile')) + '">✕</button>'
    + '</div>'
    + '<div class="vid-float"><input id="v-title" placeholder=" " autocomplete="off"><label for="v-title">🎬 ' + esc(t('videoTitle')) + '</label></div>'
    + '<div class="vid-progress" id="v-progress" hidden><i></i><span>0%</span></div>'
    + '<button class="btn btn-primary vid-upload-btn" type="submit">' + esc(t('upload')) + '</button></form></div></section>'
    + '<div class="tabs vid-tabs"><button class="tab' + (videoTab === 'all' ? ' active' : '') + '" data-vtab="all">' + esc(t('allVideos')) + ' <span class="vid-count">' + list.length + '</span></button>'
    + '<button class="tab' + (videoTab === 'mine' ? ' active' : '') + '" data-vtab="mine">' + esc(t('myVideos')) + ' <span class="vid-count">' + mine.length + '</span></button></div>'
    + '<div class="video-grid">' + (shown.length ? shown.map(videoCard).join('') : '<div class="vid-empty"><div class="vid-empty-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="13" height="12" rx="3"/><path d="M15 10.5 22 7v10l-7-3.5"/></svg></div><h3>' + esc(t('noVideos')) + '</h3><p>' + esc(t('videoSizeHint')) + '</p><button type="button" class="btn btn-primary" id="v-upload-cta">⬆ ' + esc(t('uploadVideo')) + '</button></div>') + '</div>';
  $$('[data-vtab]').forEach((b) => b.addEventListener('click', () => { videoTab = b.getAttribute('data-vtab'); renderVideos(); }));
  /* --- drag-and-drop + file preview --- */
  const vFile = $('#v-file'), drop = $('#v-drop'), preview = $('#v-preview'), pvMedia = $('#v-preview-media');
  let pvUrl = null;
  const clearFile = () => {
    vFile.value = '';
    if (pvUrl) { URL.revokeObjectURL(pvUrl); pvUrl = null; }
    pvMedia.removeAttribute('src'); pvMedia.load();
    preview.hidden = true;
  };
  const onFileChosen = (f) => {
    if (!f) { clearFile(); return; }
    if (pvUrl) URL.revokeObjectURL(pvUrl);
    pvUrl = URL.createObjectURL(f);
    pvMedia.src = pvUrl;
    $('#v-file-name').textContent = f.name;
    $('#v-preview-info').textContent = fmtSize(f.size);
    pvMedia.onloadedmetadata = () => { $('#v-preview-info').textContent = fmtSize(f.size) + ' · ' + fmtDur(pvMedia.duration); };
    preview.hidden = false;
  };
  if (vFile) vFile.addEventListener('change', () => onFileChosen(vFile.files[0]));
  if (drop) {
    drop.addEventListener('click', (e) => { if (e.target.closest('#v-file-remove')) return; vFile.click(); });
    drop.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); vFile.click(); } });
    ['dragenter', 'dragover'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add('dragover'); }));
    ['dragleave', 'drop'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove('dragover'); }));
    drop.addEventListener('drop', (e) => {
      const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (!f) return;
      const dt = new DataTransfer();
      dt.items.add(f);
      vFile.files = dt.files;
      onFileChosen(f);
    });
  }
  const vRemove = $('#v-file-remove');
  if (vRemove) vRemove.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); clearFile(); });
  const vCta = $('#v-upload-cta');
  if (vCta) vCta.addEventListener('click', () => { const h = $('#v-hero'); if (h) h.scrollIntoView({block: 'start'}); const ti = $('#v-title'); if (ti) ti.focus(); });
  /* --- upload with real progress (XHR; same endpoint + CSRF as apiForm) --- */
  $('#video-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button[type=submit]');
    const file = $('#v-file').files[0];
    if (!file) { showError($('.video-error'), t('chooseVideo')); return; }
    btn.disabled = true; btn.textContent = t('uploading');
    const prog = $('#v-progress'), bar = prog.querySelector('i'), pct = prog.querySelector('span');
    prog.hidden = false; bar.style.width = '0%'; pct.textContent = '0%';
    try {
      await ensureCsrf();
      const fd = new FormData();
      fd.append('file', file);
      if ($('#v-title').value.trim()) fd.append('title', $('#v-title').value.trim());
      await new Promise((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        xhr.open('POST', '/api/videos', true);
        xhr.withCredentials = true;
        if (csrfToken) xhr.setRequestHeader('X-CSRF-Token', csrfToken);
        xhr.upload.onprogress = (ev) => {
          if (!ev.lengthComputable) return;
          const p = Math.round((ev.loaded / ev.total) * 100);
          bar.style.width = p + '%'; pct.textContent = p + '%';
        };
        xhr.onload = () => {
          let data = {};
          try { data = JSON.parse(xhr.responseText || '{}'); } catch (err) { data = {}; }
          if (xhr.status === 401) { currentUser = null; csrfToken = null; localStorage.removeItem('shuvro-logged-in'); location.hash = '#/login'; reject(new Error(t('errorAuth'))); return; }
          if (xhr.status < 200 || xhr.status >= 300 || data.ok === false) { reject(new Error(data.error || t('errorGeneric'))); return; }
          resolve(data);
        };
        xhr.onerror = () => reject(new Error(t('errorNetwork')));
        xhr.send(fd);
      });
      renderVideos();
    } catch (err) { showError($('.video-error'), err.message); btn.disabled = false; btn.textContent = t('upload'); prog.hidden = true; }
  });
  $$('[data-video-del]').forEach((b) => b.addEventListener('click', async () => {
    if (!confirm(t('confirmDeleteVideo'))) return;
    try { await ensureCsrf(); await api('/api/videos/' + b.getAttribute('data-video-del'), {method: 'DELETE'}); renderVideos(); }
    catch (err) { toast(err.message); }
  }));
  /* --- card media: duration badge + play overlay --- */
  $$('.video-card').forEach((card) => {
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
}
function videoCard(v) {
  const mine = currentUser && Number(v.user_id) === Number(currentUser.id);
  const src = v.url || ('/api/videos/' + v.id + '/file');
  const name = v.author_name || '';
  return '<article class="video-card"><div class="video-media"><video src="' + esc(src) + '" controls preload="metadata" playsinline></video>'
    + '<span class="video-dur" hidden></span>'
    + '<button type="button" class="video-play" aria-label="' + esc(t('watch')) + '"><svg class="ic-play" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.5v13l11-6.5z"/></svg><svg class="ic-pause" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></svg></button></div>'
    + '<div class="video-card-body"><strong>' + esc(v.title || t('videos')) + '</strong>'
    + '<div class="video-author"><span class="video-ava t' + avaTint(name) + '" aria-hidden="true">' + esc(avaInitials(name)) + '</span><span class="video-author-meta"><span class="video-author-name">' + esc(name) + '</span><small>' + esc(fmtDate(v.created_at)) + '</small></span></div>'
    + reactionBarHtml('video', v.id, v.reactions)
    + (mine ? '<div class="row-actions"><button class="btn btn-ghost btn-sm" data-video-del="' + v.id + '">' + esc(t('deleteVideo')) + '</button></div>' : '')
    + '</div></article>';
}

/* ================= AI chat ================= */
let aiLog = [];
/* ---------- AI Assistant: self-drawn inline SVG icons + robot mascot ----------
   Original artwork drawn for the #/ai page (reference-look, never copied).
   No raster images are used anywhere on the AI page. */
const AI_ICONS = {
  weather: '<svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true"><circle cx="9" cy="8.5" r="4" fill="#FBBF24"/><g stroke="#F59E0B" stroke-width="1.6" stroke-linecap="round"><line x1="9" y1="1" x2="9" y2="3"/><line x1="1.5" y1="8.5" x2="3.5" y2="8.5"/><line x1="14.5" y1="8.5" x2="16.5" y2="8.5"/><line x1="3.6" y1="3.1" x2="5" y2="4.5"/><line x1="13" y1="12.6" x2="14.4" y2="14"/></g><circle cx="9.5" cy="17" r="3.2" fill="#7DB9F8"/><circle cx="14.5" cy="15.5" r="3.8" fill="#7DB9F8"/><circle cx="18.5" cy="17.5" r="2.8" fill="#7DB9F8"/><rect x="6.5" y="16" width="15" height="4.6" rx="2.3" fill="#7DB9F8"/></svg>',
  siren: '<svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true"><path d="M6 14a6 6 0 0 1 12 0v1.5H6Z" fill="#EF4444"/><rect x="3.5" y="15.5" width="17" height="4" rx="2" fill="#B91C1C"/><circle cx="12" cy="5.5" r="2" fill="#FCA5A5"/><g stroke="#F87171" stroke-width="1.8" stroke-linecap="round"><line x1="5" y1="4" x2="6.8" y2="6"/><line x1="19" y1="4" x2="17.2" y2="6"/></g></svg>',
  clock: '<svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true"><circle cx="12" cy="12" r="8.5" fill="#EAF2FF" stroke="#2563EB" stroke-width="2"/><path d="M12 7.5V12l3.5 2" fill="none" stroke="#2563EB" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  gift: '<svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true"><rect x="4" y="10.5" width="16" height="9.5" rx="1.5" fill="#3B82F6"/><rect x="11" y="10.5" width="2" height="9.5" fill="#BFDBFE"/><path d="M12 10.5C8.5 10.5 7 8 8.5 6.2 10 4.5 12 6.2 12 10.5Z" fill="#60A5FA"/><path d="M12 10.5c3.5 0 5-2.5 3.5-4.3C14 4.5 12 6.2 12 10.5Z" fill="#60A5FA"/></svg>',
  bulb: '<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true"><path d="M12 2.5a6.5 6.5 0 0 1 3.6 11.9c-.6.5-1.1 1.2-1.1 2.1h-5c0-.9-.5-1.6-1.1-2.1A6.5 6.5 0 0 1 12 2.5Z" fill="#2563EB"/><rect x="9.8" y="17.5" width="4.4" height="1.8" rx=".9" fill="#2563EB"/><path d="M11 20.5h2" stroke="#2563EB" stroke-width="1.8" stroke-linecap="round"/></svg>',
  mic: '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><rect x="9" y="2.5" width="6" height="11" rx="3" fill="#fff"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"/><line x1="12" y1="17.5" x2="12" y2="20.5" stroke="#fff" stroke-width="2" stroke-linecap="round"/><line x1="9" y1="20.5" x2="15" y2="20.5" stroke="#fff" stroke-width="2" stroke-linecap="round"/></svg>',
  plane: '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M2.5 11.2 21.5 2.8 15 21.2 11 13.5Z" fill="#fff"/><path d="M21.5 2.8 11 13.5" stroke="#BFDBFE" stroke-width="1.6"/></svg>',
  copy: '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><rect x="9" y="9" width="12" height="12" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.9"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>',
  like: '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3Z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/><path d="M7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  dislike: '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3Z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/><path d="M17 2h3a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-3" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  more: '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><circle cx="5" cy="12" r="1.8" fill="currentColor"/><circle cx="12" cy="12" r="1.8" fill="currentColor"/><circle cx="19" cy="12" r="1.8" fill="currentColor"/></svg>',
  user: '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><circle cx="12" cy="8" r="4" fill="#fff"/><path d="M4.5 20a7.5 7.5 0 0 1 15 0Z" fill="#fff"/></svg>',
  attach: '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M21 12.5 12.5 21a5.5 5.5 0 0 1-7.8-7.8L13 4.9a3.7 3.7 0 0 1 5.2 5.2l-8.3 8.3a1.85 1.85 0 0 1-2.6-2.6l7.6-7.6" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>'
};
/* Friendly rounded robot, thumbs-up, drawn for the AI hero (original, not a copy). */
const AI_ROBOT_SVG = '<svg class="ai-robot-svg" viewBox="0 0 200 176" aria-hidden="true">'
  + '<ellipse cx="100" cy="122" rx="92" ry="26" fill="none" stroke="#BFDBFE" stroke-width="2" opacity=".65"/>'
  + '<path d="M0-5 L1.4-1.4 L5 0 L1.4 1.4 L0 5 L-1.4 1.4 L-5 0 L-1.4-1.4 Z" transform="translate(186 92)" fill="#DBEAFE"/>'
  + '<line x1="100" y1="28" x2="100" y2="14" stroke="#E0E7FF" stroke-width="4" stroke-linecap="round"/>'
  + '<circle cx="100" cy="11" r="9" fill="#93C5FD" opacity=".45"/><circle cx="100" cy="11" r="5.5" fill="#60A5FA"/>'
  + '<circle cx="50" cy="62" r="7" fill="#93C5FD"/><circle cx="150" cy="62" r="7" fill="#93C5FD"/>'
  + '<path d="M64 118 Q48 124 46 142" stroke="#fff" stroke-width="11" fill="none" stroke-linecap="round"/>'
  + '<rect x="62" y="100" width="76" height="60" rx="20" fill="#fff" stroke="#DBEAFE" stroke-width="2"/>'
  + '<circle cx="100" cy="130" r="9" fill="#3B82F6"/><circle cx="100" cy="130" r="4" fill="#BFDBFE"/>'
  + '<rect x="52" y="26" width="96" height="74" rx="26" fill="#fff" stroke="#DBEAFE" stroke-width="2"/>'
  + '<rect x="64" y="42" width="72" height="38" rx="19" fill="#0B1F5C"/>'
  + '<path d="M76 65 Q82 57 88 65" stroke="#38BDF8" stroke-width="4" fill="none" stroke-linecap="round"/>'
  + '<path d="M112 65 Q118 57 124 65" stroke="#38BDF8" stroke-width="4" fill="none" stroke-linecap="round"/>'
  + '<path d="M92 73 Q100 78 108 73" stroke="#38BDF8" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
  + '<path d="M136 118 Q158 110 164 90" stroke="#fff" stroke-width="11" fill="none" stroke-linecap="round"/>'
  + '<circle cx="166" cy="82" r="11" fill="#fff" stroke="#DBEAFE" stroke-width="1.5"/>'
  + '<rect x="161.5" y="64" width="9" height="17" rx="4.5" fill="#fff" stroke="#DBEAFE" stroke-width="1.5" transform="rotate(-10 166 72)"/>'
  + '<path d="M0-5 L1.4-1.4 L5 0 L1.4 1.4 L0 5 L-1.4 1.4 L-5 0 L-1.4-1.4 Z" transform="translate(28 30)" fill="#fff"/>'
  + '<path d="M0-4 L1.2-1.2 L4 0 L1.2 1.2 L0 4 L-1.2 1.2 L-4 0 L-1.2-1.2 Z" transform="translate(176 34)" fill="#fff"/>'
  + '</svg>';
async function renderAi() {
  const view = $('#view');
  const chipIcons = {try1: AI_ICONS.weather, try2: AI_ICONS.siren, try3: AI_ICONS.clock, try4: AI_ICONS.gift};
  view.innerHTML =
    '<div class="ai-page"><div class="page-head ai-hero ai-hero-editorial"><span class="ai-hero-mark" aria-hidden="true">A</span><div class="ai-hero-text"><p class="ai-hero-kicker">AIVERSE</p><h1>' + esc(brandFull()) + '</h1><p>' + esc(t('ai')) + ' · ' + esc(t('aiSub')) + '</p></div></div>'
    + '<div class="ai-try"><p class="ai-try-label">' + AI_ICONS.bulb + '<span>' + esc(t('tryAsk')) + '</span></p><div class="chip-row ai-chips" id="ai-chips"></div></div>'
    + '<div class="ai-log" id="ai-log"></div>'
    + '<div class="ai-attach-row" id="ai-attach-chip" hidden></div>'
    + '<form class="chat-input card ai-composer" id="ai-form" style="position:sticky;bottom:12px"><button type="button" class="ai-mic" id="ai-mic" aria-label="' + esc(t('aiMic')) + '" title="' + esc(t('aiMic')) + '">' + AI_ICONS.mic + '</button><button type="button" class="ai-attach" id="ai-attach" aria-label="Attach a file" title="Attach a file (PDF, Word or text)">' + AI_ICONS.attach + '</button><input type="file" id="ai-file" accept=".pdf,.docx,.txt,.md" hidden><input id="ai-input" required placeholder="' + esc(t('askPlaceholder')) + '" autocomplete="off" aria-label="' + esc(t('askPlaceholder')) + '"><button class="btn btn-primary ai-send" type="submit"><span>' + esc(t('send')) + '</span>' + AI_ICONS.plane + '</button></form>'
    + '<section class="card ai-history-card" style="margin-top:16px"><div class="ai-history-head"><h2>' + esc(t('history')) + '</h2><span class="ai-history-count" id="ai-history-count" hidden></span></div><div id="ai-history"><p class="muted">' + esc(t('loading')) + '</p></div></section></div>';
  const log = $('#ai-log');
  /* TRY ASKING chips: each chip has a × to dismiss it. Dismissed chip ids
     persist in localStorage ('ai-dismissed-tries', JSON array of try1..try4)
     so a reload keeps them gone. When all 4 are gone, a restore link brings
     them all back. The × is a sibling button inside a wrap, never nested in
     the chip button, so dismissing can never trigger the ask action. */
  const TRY_KEYS = ['try1', 'try2', 'try3', 'try4'];
  const aiDismissedTries = () => {
    try { const v = JSON.parse(localStorage.getItem('ai-dismissed-tries') || '[]'); return Array.isArray(v) ? v.filter((k) => TRY_KEYS.indexOf(k) !== -1) : []; }
    catch (e) { return []; }
  };
  const paintTryChips = () => {
    const box = $('#ai-chips');
    if (!box) return;
    const gone = aiDismissedTries();
    const visible = TRY_KEYS.filter((k) => gone.indexOf(k) === -1);
    if (!visible.length) {
      box.innerHTML = '<button type="button" class="ai-try-restore" data-restore-try>' + esc(t('showSuggestionsAgain')) + '</button>';
    } else {
      box.innerHTML = visible.map((k) => '<span class="ai-chip-wrap"><button class="chip ai-chip" data-try="' + esc(t(k)) + '"><span class="ai-chip-ico" aria-hidden="true">' + chipIcons[k] + '</span><span class="ai-chip-txt">' + esc(t(k)) + '</span><span class="ai-chip-chev" aria-hidden="true">›</span></button><button type="button" class="ai-chip-x" data-dismiss-try="' + k + '" aria-label="' + esc(t('removeSuggestion')) + ': ' + esc(t(k)) + '" title="' + esc(t('removeSuggestion')) + '">×</button></span>').join('');
    }
    $$('[data-try]', box).forEach((b) => b.addEventListener('click', () => { $('#ai-input').value = b.getAttribute('data-try'); $('#ai-form').requestSubmit(); }));
    $$('[data-dismiss-try]', box).forEach((b) => b.addEventListener('click', (ev) => {
      ev.stopPropagation();
      const g = aiDismissedTries();
      const k = b.getAttribute('data-dismiss-try');
      if (g.indexOf(k) === -1) g.push(k);
      try { localStorage.setItem('ai-dismissed-tries', JSON.stringify(g)); } catch (e) {}
      paintTryChips();
    }));
    const rb = box.querySelector('[data-restore-try]');
    if (rb) rb.addEventListener('click', () => { try { localStorage.removeItem('ai-dismissed-tries'); } catch (e) {} paintTryChips(); });
  };
  paintTryChips();
  const paint = () => {
    if (!aiLog.length) {
      log.innerHTML = '<div class="ai-empty"><span class="ai-empty-orb" aria-hidden="true">✦</span><p class="ai-empty-title">' + esc(t('askPlaceholder')) + '</p></div>';
      return;
    }
    log.innerHTML = aiLog.map((m) => {
      if (m.role === 'user') return '<div class="ai-msg user"><span class="ai-user-ava" aria-hidden="true">' + AI_ICONS.user + '</span><span class="ai-user-txt">' + esc(m.text) + (m.attachment ? '<span class="ai-attach-note">Attached file: ' + esc(m.attachment) + '</span>' : '') + '</span></div>';
      if (m.pending) return '<div class="ai-msg ai typing" aria-label="' + esc(t('loading')) + '"><span class="ai-ai-ava" aria-hidden="true">✦</span><span class="typing-dot"></span><span class="typing-dot"></span><span class="typing-dot"></span></div>';
      const fbKey = m.history_id ? 'ai-fb-' + m.history_id : '';
      let html = '<div class="ai-msg ai"><span class="ai-ai-ava" aria-hidden="true">✦</span>'
        + '<div class="ai-msg-tools"><button type="button" class="ai-tool" data-ai-copy aria-label="' + esc(t('aiCopy')) + '" title="' + esc(t('aiCopy')) + '">' + AI_ICONS.copy + '</button>'
        + '<button type="button" class="ai-tool" data-ai-like="' + esc(fbKey) + '" aria-label="' + esc(t('aiLike')) + '" title="' + esc(t('aiLike')) + '">' + AI_ICONS.like + '</button>'
        + '<button type="button" class="ai-tool" data-ai-dislike="' + esc(fbKey) + '" aria-label="' + esc(t('aiDislike')) + '" title="' + esc(t('aiDislike')) + '">' + AI_ICONS.dislike + '</button>'
        + '<button type="button" class="ai-tool" data-ai-more aria-label="' + esc(t('aiMore')) + '" title="' + esc(t('aiMore')) + '" aria-haspopup="true" aria-expanded="false">' + AI_ICONS.more + '</button>'
        + '<div class="ai-more-menu" hidden><button type="button" class="ai-more-item" data-ai-copy>' + esc(t('aiCopy')) + '</button><button type="button" class="ai-more-item ai-more-del" data-ai-menu-del>' + esc(t('deleteChat')) + '</button></div></div>'
        + '<div class="ai-msg-body">' + (m.document ? aiDocHtml(m.document) : esc(m.text));
      /* Documents show NO sources anywhere (Shuvro 18:47) — no source
         chips, no intent pill; the title + clean body + Word/PDF
         buttons are the whole answer. */
      if (!m.document && m.sources && m.sources.length) { const srcLabel = /[\u0980-\u09FF]/.test(m.text || '') ? 'সূত্র' : 'Source'; html += m.sources.map((s) => '<a class="source" href="' + esc(s.url) + '" target="_blank" rel="noopener">' + esc(srcLabel) + ': ' + esc(s.title || s.url) + '</a>').join(''); }
      if (!m.document && m.intent) html += '<span class="intent">' + esc(t('intentLabel')) + ': ' + esc(m.intent) + '</span>';
      if (m.preview) html += previewCardHtml(m.preview);
      if (m.document || m.history_id) {
        html += '<div class="ai-msg-actions">';
        if (m.document) html += '<a class="btn btn-outline btn-sm" href="/api/ai/document/' + esc(m.document.id) + '?format=docx" download>Word (.docx)</a><a class="btn btn-outline btn-sm" href="/api/ai/document/' + esc(m.document.id) + '?format=pdf" download>PDF (.pdf)</a>';
        if (m.history_id) html += '<button class="btn btn-ghost btn-sm" data-ai-log-del="' + m.history_id + '">' + esc(t('deleteChat')) + '</button>';
        html += '</div>';
      }
      html += '</div></div>';
      return html;
    }).join('');
    bindPreviewButtons(log);
    bindTeacherTaskButtons(log);
    bindAiLogDelete(log);
    bindAiTools(log);
    log.scrollTop = log.scrollHeight;
  };
  /* Copy / like / dislike / ••• menu for AI answers. Like/dislike are
     device-local only (no server feedback endpoint exists) and persist in
     localStorage keyed by history_id. The ••• menu's Delete reuses the
     message's own [data-ai-log-del] button, so there is still exactly one
     delete hook per message (the 469 matrix contract). */
  function bindAiTools(scope) {
    $$('[data-ai-copy]', scope).forEach((b) => b.addEventListener('click', async () => {
      const msg = b.closest('.ai-msg');
      const body = msg && msg.querySelector('.ai-msg-body');
      const txt = body ? body.innerText : '';
      try { await navigator.clipboard.writeText(txt); toast(t('aiCopied')); }
      catch (e) {
        const ta = document.createElement('textarea');
        ta.value = txt; document.body.appendChild(ta); ta.select();
        try { document.execCommand('copy'); toast(t('aiCopied')); } catch (_) { toast(t('errorGeneric')); }
        ta.remove();
      }
      const menu = b.closest('.ai-more-menu');
      if (menu) menu.hidden = true;
    }));
    let fb = {};
    try { fb = JSON.parse(localStorage.getItem('ai-feedback') || '{}'); } catch (e) { fb = {}; }
    const saveFb = () => { try { localStorage.setItem('ai-feedback', JSON.stringify(fb)); } catch (e) {} };
    $$('[data-ai-like]', scope).forEach((b) => {
      const k = b.getAttribute('data-ai-like');
      if (k && fb[k] === 'like') b.classList.add('on');
      b.addEventListener('click', () => {
        const dis = b.parentElement.querySelector('[data-ai-dislike]');
        const on = b.classList.toggle('on');
        if (dis) dis.classList.remove('on');
        if (k) { if (on) fb[k] = 'like'; else delete fb[k]; saveFb(); }
      });
    });
    $$('[data-ai-dislike]', scope).forEach((b) => {
      const k = b.getAttribute('data-ai-dislike');
      if (k && fb[k] === 'dislike') b.classList.add('on');
      b.addEventListener('click', () => {
        const lk = b.parentElement.querySelector('[data-ai-like]');
        const on = b.classList.toggle('on');
        if (lk) lk.classList.remove('on');
        if (k) { if (on) fb[k] = 'dislike'; else delete fb[k]; saveFb(); }
      });
    });
    $$('[data-ai-more]', scope).forEach((b) => b.addEventListener('click', (ev) => {
      ev.stopPropagation();
      const menu = b.parentElement.querySelector('.ai-more-menu');
      const willOpen = menu.hidden;
      $$('.ai-more-menu', scope).forEach((x) => { x.hidden = true; });
      $$('[data-ai-more]', scope).forEach((x) => x.setAttribute('aria-expanded', 'false'));
      menu.hidden = !willOpen;
      b.setAttribute('aria-expanded', String(willOpen));
    }));
    $$('[data-ai-menu-del]', scope).forEach((b) => b.addEventListener('click', () => {
      const msg = b.closest('.ai-msg');
      const del = msg && msg.querySelector('[data-ai-log-del]');
      if (del) del.click();
    }));
  }
  function bindAiLogDelete(scope) {
    $$('[data-ai-log-del]', scope).forEach((b) => b.addEventListener('click', async () => {
      const hid = b.getAttribute('data-ai-log-del');
      try {
        await ensureCsrf();
        await api('/api/ai/history/' + hid, {method: 'DELETE'});
        const idx = aiLog.findIndex((m) => m.role === 'ai' && String(m.history_id) === String(hid));
        if (idx >= 0) {
          aiLog.splice(idx, 1);
          for (let j = idx - 1; j >= 0; j--) { if (aiLog[j].role === 'user') { aiLog.splice(j, 1); break; } }
        }
        paint();
        loadAiHistory();
      } catch (err) { toast(err.message); }
    }));
  }
  paint();
  /* Close any open ••• menu when clicking elsewhere in the chat log. */
  log.addEventListener('click', (ev) => {
    if (!ev.target.closest('.ai-msg-tools')) {
      $$('.ai-more-menu', log).forEach((x) => { x.hidden = true; });
      $$('[data-ai-more]', log).forEach((x) => x.setAttribute('aria-expanded', 'false'));
    }
  });
  /* Mic: the browser's own Web Speech API (same as the Voice page).
     No key, no account, no payment, no new service; audio is never
     recorded or stored by this app — only the recognised transcript
     text is used. Language follows the app language (bn → bn-BD,
     en → en-US). Interim results stream into the composer; the final
     transcript stays there for the user to review — nothing is
     auto-sent. Tap the mic again to stop. */
  const micBtn = $('#ai-mic');
  let aiRec = null;
  let aiRecBase = '';
  let aiRecFinal = '';
  const aiMicStop = () => {
    if (aiRec) { try { aiRec.stop(); } catch (e) {} aiRec = null; }
    if (micBtn) { micBtn.classList.remove('listening'); micBtn.setAttribute('aria-label', t('aiMic')); }
    const input = $('#ai-input');
    if (input) input.placeholder = t('askPlaceholder');
  };
  if (micBtn) micBtn.addEventListener('click', () => {
    if (aiRec) { aiMicStop(); return; }
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    const input = $('#ai-input');
    if (!SR) { toast(t('aiMicNotSupported')); return; }
    let rec;
    try { rec = new SR(); } catch (e) { toast(t('errorGeneric')); return; }
    aiRec = rec;
    aiRecBase = input.value;
    aiRecFinal = '';
    rec.lang = LANG === 'bn' ? 'bn-BD' : 'en-US';
    rec.interimResults = true; rec.maxAlternatives = 1;
    micBtn.classList.add('listening');
    micBtn.setAttribute('aria-label', t('aiMicListening'));
    input.placeholder = t('aiMicListening');
    input.focus();
    rec.onresult = (ev) => {
      let interim = '';
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        const r = ev.results[i];
        if (r.isFinal) aiRecFinal += r[0].transcript;
        else interim += r[0].transcript;
      }
      const combined = (aiRecFinal + interim).trim();
      input.value = aiRecBase ? (combined ? aiRecBase + ' ' + combined : aiRecBase) : combined;
    };
    rec.onerror = (ev) => {
      const code = ev && ev.error;
      if (code === 'not-allowed' || code === 'service-not-allowed') toast(t('aiMicDenied'));
      else if (code === 'network' || code === 'audio-capture') toast(t('aiMicUnavailable'));
      else if (code === 'no-speech') { /* user said nothing; just stop */ }
      else toast(t('errorGeneric'));
    };
    rec.onend = () => {
      aiRec = null;
      micBtn.classList.remove('listening');
      micBtn.setAttribute('aria-label', t('aiMic'));
      input.placeholder = t('askPlaceholder');
    };
    try { rec.start(); } catch (e) { aiMicStop(); toast(t('errorGeneric')); }
  });
  /* Attach a file (PDF / Word / text) for the Assistant to read.
     Images are refused plainly in the chat — no OCR on this device,
     never faked. A successful upload shows a chip with the filename
     (× removes it); the attachment_id rides with the next send. */
  let aiAttachmentId = null;
  let aiAttachmentName = null;
  const aiChip = $('#ai-attach-chip');
  const paintAiChip = () => {
    if (!aiChip) return;
    if (aiAttachmentId && aiAttachmentName) {
      aiChip.hidden = false;
      aiChip.innerHTML = '<span class="ai-attach-chip"><span class="ai-attach-name">' + esc(aiAttachmentName) + '</span><button type="button" class="ai-chip-x" id="ai-attach-clear" aria-label="Remove attached file">×</button></span>';
      const clr = $('#ai-attach-clear');
      if (clr) clr.addEventListener('click', () => { aiAttachmentId = null; aiAttachmentName = null; paintAiChip(); });
    } else { aiChip.hidden = true; aiChip.innerHTML = ''; }
  };
  const aiAttachBtn = $('#ai-attach');
  const aiFileInput = $('#ai-file');
  if (aiAttachBtn && aiFileInput) aiAttachBtn.addEventListener('click', () => aiFileInput.click());
  if (aiFileInput) aiFileInput.addEventListener('change', async () => {
    const f = aiFileInput.files && aiFileInput.files[0];
    aiFileInput.value = '';
    if (!f) return;
    const ext = (f.name.split('.').pop() || '').toLowerCase();
    const isImage = ['png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'svg', 'avif'].indexOf(ext) !== -1 || (f.type && f.type.indexOf('image/') === 0);
    if (isImage) {
      aiLog.push({role: 'ai', text: "I can't read images — there is no text recognition (OCR) on this device, so I can't read what's in a photo or screenshot. Please upload a PDF, Word (.docx) or text (.txt/.md) file instead."});
      paint(); return;
    }
    if (['pdf', 'docx', 'txt', 'md'].indexOf(ext) === -1) {
      aiLog.push({role: 'ai', text: 'Only PDF, Word (.docx) and text (.txt/.md) files can be read. Images cannot be read on this device.'});
      paint(); return;
    }
    try {
      await ensureCsrf();
      const fd = new FormData();
      fd.append('file', f);
      const headers = {};
      if (csrfToken) headers['X-CSRF-Token'] = csrfToken;
      const res = await fetch('/api/ai/upload', {method: 'POST', body: fd, headers, credentials: 'same-origin'});
      let d = {};
      try { d = await res.json(); } catch (e) { d = {}; }
      if (!res.ok || d.ok === false) {
        aiLog.push({role: 'ai', text: d.message || d.error || 'That file could not be read.'});
        paint(); return;
      }
      aiAttachmentId = d.attachment_id;
      aiAttachmentName = d.filename;
      paintAiChip();
    } catch (err) {
      aiLog.push({role: 'ai', text: (err && err.message) || 'Upload failed.'});
      paint();
    }
  });
  $('#ai-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const input = $('#ai-input');
    const msg = input.value.trim();
    if (!msg) return;
    input.value = '';
    aiLog.push({role: 'user', text: msg, attachment: aiAttachmentName});
    paint();
    aiLog.push({role: 'ai', text: t('loading'), pending: true});
    paint();
    try {
      await ensureCsrf();
      const d = await api('/api/ai/chat', {method: 'POST', body: JSON.stringify({message: msg, attachment_id: aiAttachmentId || undefined})});
      aiAttachmentId = null; aiAttachmentName = null; paintAiChip();
      aiLog.pop();
      aiLog.push({role: 'ai', text: d.reply || '', intent: d.intent, sources: d.sources || [], preview: d.preview || null, history_id: d.history_id || null, document: d.document || null});
      paint();
      loadAiHistory();
    } catch (err) {
      aiLog.pop();
      aiLog.push({role: 'ai', text: err.message});
      paint();
    }
  });
  loadAiHistory();
}
/* Professional document rendering for AI answers (2026-12-04):
   title heading + clean body, no sources. Blocks come from the
   server-side document the download buttons fetch. */
function aiDocHtml(doc) {
  let h = '<h3 class="ai-doc-title">' + esc(doc.title || 'Document') + '</h3>';
  (doc.blocks || []).forEach((b) => {
    if (b.kind === 'h') h += '<h4 class="ai-doc-h">' + esc(b.text) + '</h4>';
    else h += '<p class="ai-doc-p">' + esc(b.text) + '</p>';
  });
  return h;
}
function sentPreviewHtml(s) {
  /* Executed email_send preview (last 7 days): "পাঠানো হয়েছে HH:MM"
     plus the server summary (topic + teacher). */
  const when = s.handled_at || s.created_at;
  let whenTxt = '';
  if (when) {
    const day = String(when).slice(0, 10);
    const today = new Date().toLocaleDateString('en-CA');
    whenTxt = day === today ? fmtTimeOnly(when) : fmtDate(when);
  }
  /* Assignment sends keep their topic + Word/PDF download links on
     the sent card (the payload carries the assignment block — an
     edited-review send would otherwise show only the generic
     "Send email to: …" summary). */
  const asg = emailPreviewAssignment(s);
  let extra = '';
  if (asg) {
    extra = '<p><strong>' + esc(t('emailAssignTopic')) + ':</strong> ' + esc(asg.topic || '') + '</p>'
      + '<p><a class="btn btn-outline btn-sm" href="' + esc(asg.docx_url || '') + '" download>' + esc(t('emailDownloadWord')) + '</a> '
      + '<a class="btn btn-outline btn-sm" href="' + esc(asg.pdf_url || '') + '" download>' + esc(t('emailDownloadPdf')) + '</a></p>';
  }
  return '<div class="preview-card preview-sent" data-preview-token="' + esc(s.token || '') + '" data-preview-kind="' + esc(s.kind || '') + '">'
    + '<h4>' + esc(t('emailSentList')) + (whenTxt ? ' ' + esc(whenTxt) : '') + '</h4>'
    + '<p>' + esc(s.summary || '') + '</p>' + extra + '</div>';
}
function assignmentReviewHtml(p) {
  /* Review panel: full draft with edit fields, then Approve / Reject.
     Edits cannot rewrite the stored preview — approving with changes
     makes a NEW preview from the edited fields (same files attached)
     and discards the old draft (see bindReviewPanelButtons). */
  const pl = emailPreviewPayload(p);
  if (!pl || !pl.body) {
    return '<p class="muted">' + esc(t('emailDraftUnavailable')) + '</p>'
      + '<div class="preview-actions"><button class="btn btn-primary btn-sm" data-review-approve>' + esc(t('emailApproveSend')) + '</button> '
      + '<button class="btn btn-ghost btn-sm" data-review-reject>' + esc(t('rejectPreview')) + '</button></div>';
  }
  const atts = emailPreviewAttachments(p);
  return '<div class="field"><label>' + esc(t('emailTo')) + '</label><input data-review-to value="' + esc(pl.to || '') + '"></div>'
    + '<div class="field"><label>' + esc(t('emailSubject')) + '</label><input data-review-subject value="' + esc(pl.subject || '') + '"></div>'
    + '<div class="field"><label>' + esc(t('emailBody')) + '</label><textarea data-review-body rows="8">' + esc(pl.body || '') + '</textarea></div>'
    + (atts.length ? '<p class="muted">' + esc(t('emailAssignFiles')) + ': ' + atts.map((f) => esc(f.name)).join(', ') + '</p>' : '')
    + '<p class="muted">' + esc(t('emailReviewEditNote')) + '</p>'
    + '<div class="preview-actions"><button class="btn btn-primary btn-sm" data-review-approve>' + esc(t('emailApproveSend')) + '</button> '
    + '<button class="btn btn-ghost btn-sm" data-review-reject>' + esc(t('rejectPreview')) + '</button></div>';
}
/* AI analysis block (demo-eve contract): a preview may carry
   analysis {type, topic, asks, requirements, deadline,
   attachment_summary, confidence} at the top level or inside the
   payload. Rendered defensively — any field may be missing, a
   string, or a list; nothing is invented when it is absent. */
function previewAnalysis(p) {
  if (!p) return null;
  const pl = emailPreviewPayload(p);
  const a = p.analysis || (pl && pl.analysis) || null;
  return (a && typeof a === 'object') ? a : null;
}
function analysisListHtml(v) {
  const items = Array.isArray(v) ? v : (v ? [v] : []);
  const clean = items.map((x) => String(x == null ? '' : x).trim()).filter(Boolean);
  if (!clean.length) return '';
  if (clean.length === 1) return esc(clean[0]);
  return '<ul class="analysis-list">' + clean.map((x) => '<li>' + esc(x) + '</li>').join('') + '</ul>';
}
function analysisHtml(p) {
  const a = previewAnalysis(p);
  if (!a) return '';
  const bn = LANG === 'bn';
  const rows = [];
  const add = (label, html) => { if (html) rows.push('<div class="analysis-row"><dt>' + esc(label) + '</dt><dd>' + html + '</dd></div>'); };
  add(bn ? 'ধরন' : 'Type', a.type ? esc(String(a.type)) : '');
  add(bn ? 'বিষয়' : 'Topic', a.topic ? esc(String(a.topic)) : '');
  add(bn ? 'যা চাওয়া হয়েছে' : 'What is asked', analysisListHtml(a.asks));
  add(bn ? 'শর্ত / নির্দেশনা' : 'Requirements', analysisListHtml(a.requirements));
  add(bn ? 'ডেডলাইন' : 'Deadline', a.deadline ? esc(fmtDate(a.deadline) || String(a.deadline)) : '');
  add(bn ? 'সংযুক্ত ফাইল' : 'Attachments', a.attachment_summary ? analysisListHtml(a.attachment_summary) : '');
  if (a.confidence != null && a.confidence !== '') {
    const c = Number(a.confidence);
    const pct = isNaN(c) ? String(a.confidence) : (c <= 1 ? Math.round(c * 100) + '%' : Math.round(c) + '%');
    add(bn ? 'AI-এর আস্থা' : 'AI confidence', esc(pct));
  }
  if (!rows.length) return '';
  return '<div class="analysis-card"><h5>✦ ' + esc(t('analysisTitle')) + '</h5><dl class="analysis-grid">' + rows.join('') + '</dl></div>';
}
function previewQuestion(p) {
  const pl = emailPreviewPayload(p);
  return String(p.question || (pl && pl.question) || t('teacherQuestion'));
}
function teacherTaskCardHtml(p) {
  const pl = emailPreviewPayload(p);
  const from = (pl && (pl.from || pl.sender || pl.teacher)) || p.from || '';
  const subject = (pl && pl.subject) || p.subject || '';
  return '<div class="preview-card preview-teacher" data-preview-token="' + esc(p.token || '') + '" data-preview-kind="teacher_task_approval">'
    + '<h4>✉ ' + esc(LANG === 'bn' ? 'শিক্ষকের নতুন কাজ' : 'New task from your teacher') + '</h4>'
    + (from ? '<p><strong>' + esc(LANG === 'bn' ? 'প্রেরক' : 'From') + ':</strong> ' + esc(from) + '</p>' : '')
    + (subject ? '<p><strong>' + esc(t('emailSubject')) + ':</strong> ' + esc(subject) + '</p>' : '')
    + '<p>' + esc(p.summary || '') + '</p>'
    + analysisHtml(p)
    + '<p class="teacher-question">' + esc(previewQuestion(p)) + '</p>'
    + '<div class="preview-actions">'
    + '<button class="btn btn-primary btn-sm" data-teacher-approve>' + esc(t('approve')) + '</button> '
    + '<button class="btn btn-ghost btn-sm" data-teacher-reject>' + esc(t('rejectPreview')) + '</button>'
    + '</div><div class="preview-msg"></div></div>';
}
/* Word/PDF links wherever a completion payload carries them. */
function completionFilesHtml(obj) {
  if (!obj || typeof obj !== 'object') return '';
  const asg = obj.assignment || obj;
  let links = '';
  if (asg.docx_url) links += '<a class="btn btn-outline btn-sm" href="' + esc(asg.docx_url) + '" download>' + esc(t('emailDownloadWord')) + '</a> ';
  if (asg.pdf_url) links += '<a class="btn btn-outline btn-sm" href="' + esc(asg.pdf_url) + '" download>' + esc(t('emailDownloadPdf')) + '</a>';
  return links ? '<p class="completion-files">' + links + '</p>' : '';
}
function bindTeacherTaskButtons(scope) {
  $$('[data-teacher-approve], [data-teacher-reject]', scope).forEach((b) => b.addEventListener('click', async () => {
    const card = b.closest('[data-preview-token]');
    const token = card.getAttribute('data-preview-token');
    const decision = b.hasAttribute('data-teacher-approve') ? 'approve' : 'reject';
    $$('button', card).forEach((x) => { x.disabled = true; });
    const msg = card.querySelector('.preview-msg');
    if (decision === 'approve') msg.innerHTML = '<p class="muted" style="margin-top:12px">' + esc(t('emailMakingAssignment')) + '</p>';
    try {
      await ensureCsrf();
      const d = await api('/api/email/approve-task', {method: 'POST', body: JSON.stringify({token, decision})});
      if (decision === 'reject') {
        msg.innerHTML = '<p class="muted" style="margin-top:12px">' + esc(t('rejected')) + '</p>';
        $$('.preview-actions', card).forEach((x) => x.remove());
        const q = card.querySelector('.teacher-question'); if (q) q.remove();
        return;
      }
      /* Approved: the assignment is built, then preview-before-send.
         Show Word/PDF + the send-preview card when the response
         carries them; otherwise refresh the queue, where the new
         assignment card (Word/PDF + Review / auto-send) appears. */
      const filesHtml = completionFilesHtml(d) + completionFilesHtml(d.preview && emailPreviewPayload(d.preview));
      toast(t('emailAssignReady'));
      await loadEmailPreviews(); /* new assignment card: Word/PDF + preview-before-send */
      const box = $('#em-previews');
      if (box && filesHtml && !(d.preview && d.preview.token)) {
        box.insertAdjacentHTML('afterbegin', '<div class="preview-card preview-assignment"><h4>' + esc(t('emailAssignReady')) + '</h4>' + filesHtml + '</div>');
      }
      if (d.preview && d.preview.token) highlightPreviewToken(String(d.preview.token));
      else if (box) box.scrollIntoView({block: 'start'});
      refreshNotifCount();
    } catch (err) {
      $$('button', card).forEach((x) => { x.disabled = false; });
      msg.innerHTML = '<div class="error-box" style="margin-top:12px">' + esc(err.message) + '</div>';
    }
  }));
}
function previewCardHtml(p) {
  if (p.kind === 'teacher_task_approval') return teacherTaskCardHtml(p);
  if (p.kind === 'assignment_failed') {
    /* Honest failure: plain-language reason from the server, no send buttons. */
    return '<div class="preview-card preview-failed" data-preview-token="' + esc(p.token || '') + '" data-preview-kind="assignment_failed">'
      + '<h4>' + esc(t('emailAssignFailed')) + '</h4>'
      + '<p>' + esc(p.summary || '') + '</p>'
      + '<p class="muted">' + esc(t('previewNote')) + '</p></div>';
  }
  if (emailLooksLikeAssignment(p)) {
    /* Choice card: recipient, subject, topic and file names BEFORE any
       tap. Review is first (the safe default); auto-send is one tap
       with no second confirm. Full details need p.payload (see note at
       the top of this section); without it the summary + buttons show. */
    const pl = emailPreviewPayload(p);
    const asg = emailPreviewAssignment(p);
    const files = emailPreviewAttachments(p);
    if (!files.length && asg) {
      if (asg.docx_name) files.push({name: asg.docx_name, url: asg.docx_url});
      if (asg.pdf_name) files.push({name: asg.pdf_name, url: asg.pdf_url});
    }
    let details = '<p>' + esc(p.summary || '') + '</p>';
    if (pl && asg) {
      details = '<p><strong>' + esc(t('emailTo')) + ':</strong> ' + esc(pl.to || '') + '</p>'
        + '<p><strong>' + esc(t('emailSubject')) + ':</strong> ' + esc(pl.subject || '') + '</p>'
        + '<p><strong>' + esc(t('emailAssignTopic')) + ':</strong> ' + esc(asg.topic || '') + '</p>'
        + '<p><strong>' + esc(t('emailAssignFiles')) + ':</strong> ' + files.map((f) => esc(f.name)).join(', ') + '</p>'
        + '<p><a class="btn btn-outline btn-sm" href="' + esc(asg.docx_url || '') + '" download>' + esc(t('emailDownloadWord')) + '</a> '
        + '<a class="btn btn-outline btn-sm" href="' + esc(asg.pdf_url || '') + '" download>' + esc(t('emailDownloadPdf')) + '</a></p>';
    }
    return '<div class="preview-card preview-assignment" data-preview-token="' + esc(p.token || '') + '" data-preview-kind="email_send">'
      + '<h4>' + esc(t('emailAssignReady')) + '</h4>'
      + details + analysisHtml(p)
      + '<div class="preview-actions">'
      + '<button class="btn btn-primary btn-sm" data-assignment-review>' + esc(t('emailReviewIt')) + '</button> '
      + '<button class="btn btn-outline btn-sm" data-assignment-autosend>' + esc(t('emailAutoSend')) + '</button>'
      + '</div><div class="preview-review" hidden></div><div class="preview-msg"></div></div>';
  }
  /* Generic card (behaviour unchanged) + to/subject/attachments when known. */
  const pl = emailPreviewPayload(p);
  const atts = emailPreviewAttachments(p);
  let extra = '';
  if (pl && (pl.to || pl.subject)) extra += '<p><strong>' + esc(t('emailTo')) + ':</strong> ' + esc(pl.to || '') + (pl.subject ? ' · <strong>' + esc(t('emailSubject')) + ':</strong> ' + esc(pl.subject) : '') + '</p>';
  if (atts.length) extra += '<p><strong>' + esc(t('emailAssignFiles')) + ':</strong> ' + atts.map((f) => esc(f.name)).join(', ') + '</p>';
  return '<div class="preview-card" data-preview-token="' + esc(p.token || '') + '" data-preview-kind="' + esc(p.kind || '') + '">'
    + '<h4>✦ ' + esc(t('previewTitle')) + '</h4>'
    + '<p><strong>' + esc(p.kind || '') + '</strong></p><p>' + esc(p.summary || '') + '</p>'
    + analysisHtml(p) + extra
    + '<p class="muted">' + esc(t('previewNote')) + '</p>'
    + '<div class="preview-actions">'
    + '<button class="btn btn-primary btn-sm" data-preview-approve>' + esc(t('approve')) + '</button>'
    + '<button class="btn btn-outline btn-sm" data-preview-edit>' + esc(t('editPreview')) + '</button>'
    + '<button class="btn btn-ghost btn-sm" data-preview-reject>' + esc(t('rejectPreview')) + '</button>'
    + '</div><div class="preview-msg"></div></div>';
}
function bindReviewPanelButtons(card, panel, pv) {
  const token = card.getAttribute('data-preview-token');
  const approveBtn = panel.querySelector('[data-review-approve]');
  const rejectBtn = panel.querySelector('[data-review-reject]');
  if (rejectBtn) rejectBtn.addEventListener('click', async () => {
    try {
      await ensureCsrf();
      await api('/api/ai/reject', {method: 'POST', body: JSON.stringify({token})});
      card.querySelector('.preview-msg').innerHTML = '<p class="muted" style="margin-top:12px">' + esc(t('rejected')) + '</p>';
      $$('.preview-actions', card).forEach((x) => x.remove());
      panel.remove();
    } catch (err) { toast(err.message); }
  });
  if (!approveBtn) return;
  approveBtn.addEventListener('click', async () => {
    approveBtn.disabled = true;
    try {
      await ensureCsrf();
      const pl = emailPreviewPayload(pv);
      const toInput = panel.querySelector('[data-review-to]');
      const changed = pl && toInput && (
        (panel.querySelector('[data-review-to]').value || '') !== (pl.to || '') ||
        (panel.querySelector('[data-review-subject]').value || '') !== (pl.subject || '') ||
        (panel.querySelector('[data-review-body]').value || '') !== (pl.body || ''));
      let sendToken = token;
      if (changed) {
        /* Edited draft: the replacement preview must carry the original
           assignment block (topic + Word/PDF links), message link and
           auto flag exactly as in the original payload, or the sent
           record loses them. */
        const repl = {
          account_id: pl.account_id, to: panel.querySelector('[data-review-to]').value,
          subject: panel.querySelector('[data-review-subject]').value,
          body: panel.querySelector('[data-review-body]').value,
          attachments: emailPreviewAttachments(pv)};
        if (pl.assignment && typeof pl.assignment === 'object') {
          const asg = {};
          ['topic', 'docx_url', 'pdf_url', 'docx_name', 'pdf_name', 'source_name'].forEach((k) => {
            if (pl.assignment[k] != null) asg[k] = pl.assignment[k];
          });
          if (Object.keys(asg).length) repl.assignment = asg;
        }
        if (pl.message_id != null) repl.message_id = pl.message_id;
        if (pl.auto != null) repl.auto = !!pl.auto;
        const d = await api('/api/email/create-send-preview', {method: 'POST', body: JSON.stringify(repl)});
        sendToken = d.preview && d.preview.token;
        if (!sendToken) throw new Error(t('errorGeneric'));
        await api('/api/ai/reject', {method: 'POST', body: JSON.stringify({token})});
      }
      await api('/api/ai/approve', {method: 'POST', body: JSON.stringify({token: sendToken, approve: true, choice: 'review'})});
      card.querySelector('.preview-msg').innerHTML = '<p class="success-box" style="margin-top:12px">' + esc(t('approved')) + '</p>';
      $$('.preview-actions', card).forEach((x) => x.remove());
      panel.remove();
      await loadEmailPreviews();
    } catch (err) { approveBtn.disabled = false; card.querySelector('.preview-msg').innerHTML = '<div class="error-box" style="margin-top:12px">' + esc(err.message) + '</div>'; }
  });
}
function bindAssignmentCardButtons(scope) {
  $$('[data-assignment-review]', scope).forEach((b) => b.addEventListener('click', () => {
    const card = b.closest('[data-preview-token]');
    const panel = card.querySelector('.preview-review');
    if (!panel) return;
    if (panel.hidden) {
      const token = card.getAttribute('data-preview-token');
      const pv = (emailPreviewsCache.pending || []).find((x) => x.token === token) || {token: token, kind: 'email_send'};
      panel.innerHTML = assignmentReviewHtml(pv);
      bindReviewPanelButtons(card, panel, pv);
      panel.hidden = false;
    } else { panel.hidden = true; }
  }));
  $$('[data-assignment-autosend]', scope).forEach((b) => b.addEventListener('click', async () => {
    /* ONE tap = send, no second confirm (per-assignment choice, audited server-side). */
    const card = b.closest('[data-preview-token]');
    const token = card.getAttribute('data-preview-token');
    b.disabled = true;
    const other = card.querySelector('[data-assignment-review]'); if (other) other.disabled = true;
    try {
      await ensureCsrf();
      await api('/api/ai/approve', {method: 'POST', body: JSON.stringify({token, approve: true, choice: 'auto_send'})});
      card.querySelector('.preview-msg').innerHTML = '<p class="success-box" style="margin-top:12px">' + esc(t('approved')) + '</p>';
      $$('.preview-actions', card).forEach((x) => x.remove());
      const rp = card.querySelector('.preview-review'); if (rp) rp.remove();
      await loadEmailPreviews();
    } catch (err) { b.disabled = false; if (other) other.disabled = false; card.querySelector('.preview-msg').innerHTML = '<div class="error-box" style="margin-top:12px">' + esc(err.message) + '</div>'; }
  }));
}
function bindPreviewButtons(scope) {
  $$('[data-preview-approve]', scope).forEach((b) => b.addEventListener('click', async () => {
    const card = b.closest('[data-preview-token]');
    const token = card.getAttribute('data-preview-token');
    b.disabled = true;
    try {
      await ensureCsrf();
      const d = await api('/api/ai/approve', {method: 'POST', body: JSON.stringify({token})});
      const kind = card.getAttribute('data-preview-kind');
      /* reminder_create approval: the armed confirmation below is the
         whole message — never dump the raw result object (nested
         {reminder:{...}} or flat {reminder_id}) into the success box. */
      let msg = esc(t('approved'));
      if (kind !== 'reminder_create' && d.result) {
        msg += ' ' + esc(typeof d.result === 'string' ? d.result : JSON.stringify(d.result));
      }
      /* reminder_create approval: confirm the reminder is armed, with
         its due time when it has one (fetched by the created id).
         Accept both result shapes: flat reminder_id, or nested
         reminder.id. */
      const rid = d.result && (d.result.reminder_id || (d.result.reminder && d.result.reminder.id));
      if (kind === 'reminder_create' && rid) {
        try {
          const rr = await api('/api/reminders');
          const created = (rr.reminders || []).find((r) => r.id === rid);
          if (created) msg += '<br>' + esc(created.due_at ? t('reminderArmed').replace('{time}', fmtDate(created.due_at)) : t('reminderArmedNoTime'));
        } catch (e) { /* armed note is best-effort; the approval already succeeded */ }
      }
      card.querySelector('.preview-msg').innerHTML = '<p class="success-box" style="margin-top:12px">' + msg + '</p>';
      $$('.preview-actions', card).forEach((x) => x.remove());
    } catch (err) { b.disabled = false; card.querySelector('.preview-msg').innerHTML = '<div class="error-box" style="margin-top:12px">' + esc(err.message) + '</div>'; }
  }));
  $$('[data-preview-reject]', scope).forEach((b) => b.addEventListener('click', async () => {
    const card = b.closest('[data-preview-token]');
    const token = card.getAttribute('data-preview-token');
    try {
      await ensureCsrf();
      await api('/api/ai/reject', {method: 'POST', body: JSON.stringify({token})});
      card.querySelector('.preview-msg').innerHTML = '<p class="muted" style="margin-top:12px">' + esc(t('rejected')) + '</p>';
      $$('.preview-actions', card).forEach((x) => x.remove());
    } catch (err) { toast(err.message); }
  }));
  $$('[data-preview-edit]', scope).forEach((b) => b.addEventListener('click', async () => {
    const card = b.closest('[data-preview-token]');
    const kind = card.getAttribute('data-preview-kind');
    const summary = card.querySelector('p:nth-of-type(2)') ? card.querySelector('p:nth-of-type(2)').textContent : '';
    openModal('<h2>' + esc(t('editPreview')) + '</h2><p class="muted">' + esc(t('previewNote')) + '</p><div class="modal-error"></div>'
      + '<div class="field"><label for="pv-text">' + esc(kind === 'expense_add' ? t('expenseTitle') : t('reminderTitle')) + '</label><input id="pv-text" value="' + esc(summary) + '"></div>'
      + (kind === 'expense_add' ? '<div class="field"><label for="pv-amount">' + esc(t('amount')) + '</label><input id="pv-amount" type="number" min="0" step="0.01"></div>' : '')
      + '<button class="btn btn-primary" id="pv-save">' + esc(t('approve')) + '</button> <button class="btn btn-ghost" id="pv-cancel">' + esc(t('cancel')) + '</button>');
    $('#pv-cancel').addEventListener('click', closeModal);
    $('#pv-save').addEventListener('click', async () => {
      let armedMsg = '';
      try {
        await ensureCsrf();
        const token = card.getAttribute('data-preview-token');
        const text = $('#pv-text').value.trim();
        if (kind === 'expense_add') {
          const amt = Number($('#pv-amount').value);
          if (!amt) throw new Error(t('amount'));
          await api('/api/expenses', {method: 'POST', body: JSON.stringify({title: text, amount: amt})});
        } else if (kind === 'reminder_create') {
          const cr = await api('/api/reminders', {method: 'POST', body: JSON.stringify({title: text})});
          armedMsg = (cr.reminder && cr.reminder.due_at) ? t('reminderArmed').replace('{time}', fmtDate(cr.reminder.due_at)) : t('reminderArmedNoTime');
        } else {
          throw new Error(t('errorGeneric'));
        }
        await api('/api/ai/reject', {method: 'POST', body: JSON.stringify({token})});
        closeModal();
        card.querySelector('.preview-msg').innerHTML = '<p class="success-box" style="margin-top:12px">' + esc(t('approved')) + (armedMsg ? '<br>' + esc(armedMsg) : '') + '</p>';
        $$('.preview-actions', card).forEach((x) => x.remove());
      } catch (err) { showError($('.modal-error'), err.message); }
    });
  }));
}
async function loadAiHistory() {
  const box = $('#ai-history');
  if (!box) return;
  try {
    const h = await api('/api/ai/history');
    const list = Array.isArray(h) ? h : (h.history || []);
    const cnt = $('#ai-history-count');
    if (cnt) { cnt.hidden = !list.length; cnt.textContent = list.length; }
    if (!list.length) { box.innerHTML = '<div class="ai-history-empty"><span class="ai-empty-orb" aria-hidden="true">✦</span><p class="muted">' + esc(t('noHistory')) + '</p></div>'; return; }
    box.innerHTML = '<div class="ai-history-tools"><button class="btn btn-ghost btn-sm ai-clear-btn" id="ai-clear-history">' + esc(t('clearHistory')) + '</button></div>'
      + list.slice(0, 20).map((x) => '<div class="list-item ai-history-item"><div class="grow"><strong>' + esc(x.message || '') + '</strong><span class="muted ai-history-a">' + esc(x.reply || '') + '</span><small class="ai-history-meta"><span class="ai-intent-pill">' + esc(x.intent || '') + '</span><span>' + esc(fmtDate(x.created_at)) + '</span></small></div><button class="btn btn-ghost btn-sm ai-del" data-ai-del="' + x.id + '">' + esc(t('deleteChat')) + '</button></div>').join('');
    $$('[data-ai-del]', box).forEach((b) => b.addEventListener('click', async () => {
      try { await ensureCsrf(); await api('/api/ai/history/' + b.getAttribute('data-ai-del'), {method: 'DELETE'}); loadAiHistory(); }
      catch (err) { toast(err.message); }
    }));
    const clearBtn = $('#ai-clear-history');
    if (clearBtn) clearBtn.addEventListener('click', async () => {
      if (!confirm(t('confirmClearHistory'))) return;
      try { await ensureCsrf(); await api('/api/ai/history', {method: 'DELETE'}); loadAiHistory(); toast(t('historyCleared')); }
      catch (err) { toast(err.message); }
    });
  } catch (e) { box.innerHTML = '<p class="muted">' + esc(e.message) + '</p>'; }
}

/* ================= Settings ================= */
/* ================= Email connect + automation (v3.1.2) ================= */
let emailState = {accountId: null, msgId: null};
function emailTriageLabel(kind) {
  const map = {assignment: 'emailTriageAssignment', bill: 'emailTriageBill', otp: 'emailTriageOtp',
    interview: 'emailTriageInterview', offer: 'emailTriageOffer', deadline: 'emailTriageDeadline',
    general: 'emailTriageGeneral'};
  return t(map[kind] || 'emailTriageGeneral');
}
/* Steps card: splits an instruction paragraph into numbered steps.
   Sentences become steps; "→" segments inside a step become chips.
   The wording is unchanged — only the presentation changes. */
function emailStepsHtml(text) {
  const steps = String(text || '').split(/(?<=[।.])\s+/).map((s) => s.trim()).filter(Boolean);
  return '<ol style="list-style:none;margin:0;padding:0;display:grid;gap:10px">'
    + steps.map((s, i) => {
      const parts = s.split('→').map((x) => x.trim()).filter(Boolean);
      const body = parts.length > 1
        ? parts.map((p, j) => '<span style="display:inline-block;background:var(--surface-muted);border:1px solid var(--border);border-radius:8px;padding:3px 9px;font-weight:700">' + esc(p) + '</span>' + (j < parts.length - 1 ? ' <span aria-hidden="true" style="color:var(--accent-text);font-weight:800">→</span> ' : '')).join('')
        : esc(s);
      return '<li style="display:flex;gap:12px;align-items:flex-start"><span style="flex-shrink:0;display:inline-grid;place-items:center;width:30px;height:30px;border-radius:50%;background:var(--accent-soft);color:var(--accent-text);font-weight:800;font-size:14px" aria-hidden="true">' + (i + 1) + '</span><span style="padding-top:4px">' + body + '</span></li>';
    }).join('') + '</ol>';
}
/* ================= Teacher-assignment flow (2026-12-06) ================= */
/* Agentic flow, all inside #/email: fetch -> read -> draft -> notify ->
   speak -> await choice -> send. No "ask the AI" / chat step anywhere.
   BACKEND NOTE: GET /api/email/previews currently returns only
   {token, kind, summary, created_at} per preview — the full payload
   (to/subject/body/assignment/attachments/message_id) lives in the
   ai_previews row but is NOT exposed by any endpoint yet. Every
   renderer below reads p.payload when present and falls back to the
   summary + token-only actions (approve/reject need only the token),
   so the queue works today and shows full details as soon as the
   backend includes the payload in the previews response. */
const fmtTimeOnly = (d) => { if (!d) return ''; try { return new Date(d).toLocaleTimeString(LANG === 'bn' ? 'bn-BD' : 'en-GB', {hour: '2-digit', minute: '2-digit'}); } catch (e) { return String(d); } };
let emailPreviewsCache = {pending: [], sent: []};
let emailPollTimer = null;
function emailPreviewPayload(p) {
  if (!p) return null;
  const pl = p.payload;
  if (pl && typeof pl === 'object') return pl;
  if (typeof pl === 'string') { try { return JSON.parse(pl); } catch (e) { return null; } }
  return null;
}
function emailPreviewAssignment(p) { const pl = emailPreviewPayload(p); return (pl && pl.assignment) || null; }
function emailPreviewAttachments(p) {
  if (Array.isArray(p.attachments) && p.attachments.length) return p.attachments;
  const pl = emailPreviewPayload(p);
  return (pl && Array.isArray(pl.attachments)) ? pl.attachments : [];
}
/* Assignment previews are also recognisable from their server summary
   ("অ্যাসাইনমেন্ট তৈরি: …" / "Assignment ready: …") while the payload
   is not exposed yet — the choice card then shows the summary + the
   two buttons, and full details once the payload arrives. */
function emailLooksLikeAssignment(p) {
  if (emailPreviewAssignment(p)) return true;
  return p && p.kind === 'email_send' && /^(অ্যাসাইনমেন্ট তৈরি|Assignment ready)/.test(String(p.summary || ''));
}
function emailAttachmentErrorText(code) {
  if (code === 'unsupported_type') return t('emailAttUnsupported');
  if (code === 'too_large') return t('emailAttTooLarge');
  if (code === 'unreadable') return t('emailAttUnreadable');
  return '';
}
function emailReadableAttachment(atts) {
  atts = atts || [];
  return atts.some((a) => a && a.stored && !a.error && ['pdf', 'docx', 'txt', 'md'].indexOf(a.kind) !== -1);
}
function emailHasDocsLink(body) { return /docs\.google\.com/i.test(String(body || '')); }
/* message_id -> preview, from the cached queue. Works once the backend
   exposes payload.message_id (see note above). */
function emailAssignmentStatus(messageId) {
  const mid = Number(messageId);
  const find = (list) => (list || []).find((p) => { const pl = emailPreviewPayload(p); return pl && Number(pl.message_id) === mid; });
  const pend = find(emailPreviewsCache.pending);
  if (pend) return {state: pend.kind === 'assignment_failed' ? 'failed' : 'pending', preview: pend};
  const sent = find(emailPreviewsCache.sent);
  if (sent) return {state: 'sent', preview: sent};
  return null;
}
function emailAssignmentStatusHtml(messageId) {
  const st = emailAssignmentStatus(messageId);
  if (!st) return '';
  if (st.state === 'pending') return ckChip(t('emailAssignReady'), 'warn');
  if (st.state === 'sent') return ckChip(t('emailAssignSent') + ' ' + fmtTimeOnly(st.preview.handled_at || st.preview.created_at), 'ok');
  return ckChip(t('emailAssignFailed'), 'neutral');
}
function emailRuleActionLabel(a) {
  const map = {reminder: 'emailActionReminder', draft_reply: 'emailActionDraft', star: 'emailActionStar', make_assignment: 'emailActionMakeAssignment'};
  return map[a] ? t(map[a]) : String(a || '');
}
function emailAttachmentsHtml(m) {
  const atts = m.attachments || [];
  if (!atts.length) {
    return emailHasDocsLink(m.body) ? '<p class="em-note" style="margin-top:12px">' + esc(t('emailDocsLinkOnly')) + '</p>' : '';
  }
  return '<div class="em-atts" style="margin-top:12px"><p class="muted">' + esc(t('emailAttachments')) + '</p>'
    + atts.map((a) => '<div class="em-att-row"><span class="em-att-name">' + esc(a.name || '') + '</span><span class="muted">' + esc(fmtSize(a.size || 0)) + '</span>'
      + '<span class="muted">' + (a.error ? esc(emailAttachmentErrorText(a.error)) : (a.stored ? esc(t('emailAttSaved')) : esc(t('emailAttNotSaved')))) + '</span></div>').join('')
    + '</div>';
}
/* Raw POST for /api/email/make-assignment: api() discards the body on
   error, but the 400 carries {preview_token, kind:"assignment_failed"}
   which the UI needs to link to the failure queue item. */
async function postMakeAssignment(messageId) {
  await ensureCsrf();
  const headers = {'Content-Type': 'application/json'};
  if (csrfToken) headers['X-CSRF-Token'] = csrfToken;
  const res = await fetch('/api/email/make-assignment', {method: 'POST', headers, credentials: 'same-origin', body: JSON.stringify({message_id: messageId})});
  let data = {};
  try { data = await res.json(); } catch (e) { data = {}; }
  return {status: res.status, ok: res.ok, data};
}
/* ---- voice: "Your assignment is ready." (zero-cost speechSynthesis) ---- */
/* Speech can only play after the user has interacted with the page at
   least once. A notification is marked announced ONLY after speech
   actually starts (onstart); if it cannot start, a visible banner in
   the Email section offers a tap-to-play speaker button instead.
   The phrase is identical for every assignment, so one utterance
   covers all pending notifications. */
function assignmentVoicePhrase() {
  const n = userDisplayName();
  return LANG === 'bn' ? ((n ? n + ', ' : '') + 'আপনার অ্যাসাইনমেন্ট তৈরি।')
    : ((n ? n + ', ' : '') + 'your assignment is ready.');
}
let userHasInteracted = false;
let assignmentVoicePending = []; // notification ids waiting to be spoken
function assignmentAnnouncedIds() {
  try { return JSON.parse(localStorage.getItem('shuvro-assignment-announced') || '[]'); } catch (e) { return []; }
}
function markAssignmentAnnounced(id) {
  try {
    const ids = assignmentAnnouncedIds();
    if (ids.indexOf(id) === -1) { ids.push(id); localStorage.setItem('shuvro-assignment-announced', JSON.stringify(ids.slice(-50))); }
  } catch (e) { /* localStorage unavailable: speak again next time */ }
}
function assignmentVoiceBannerEl() { return $('#em-voice-banner'); }
function showAssignmentVoiceBanner() {
  const b = assignmentVoiceBannerEl();
  if (b) b.hidden = false;
}
/* Shared speech helper (zero-cost speechSynthesis): the ONE speech
   engine in the app. speakText(text, lang, onStart, onFail) speaks one
   utterance; onStart runs ONLY when speech actually starts, onFail
   runs when it cannot start within 3s (no voices / blocked). Callers
   mark things announced ONLY in onStart — never claim speech played
   if it did not start. */
function speakText(text, lang, onStart, onFail, onEnd) {
  if (!window.speechSynthesis || !userHasInteracted) { if (onFail) onFail(); return false; }
  try {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = lang || (LANG === 'bn' ? 'bn-BD' : 'en-US');
    let started = false;
    u.onstart = () => { started = true; if (onStart) onStart(); };
    u.onend = () => { if (onEnd) onEnd(); };
    u.onerror = () => { if (!started && onFail) onFail(); else if (onEnd) onEnd(); };
    window.speechSynthesis.speak(u);
    setTimeout(() => { if (!started && onFail) onFail(); }, 3000);
    return true;
  } catch (e) { if (onFail) onFail(); return false; }
}
function speakAssignmentReady() {
  if (!assignmentVoicePending.length) return;
  if (!window.speechSynthesis || !userHasInteracted) { showAssignmentVoiceBanner(); return; }
  speakText(assignmentVoicePhrase(), LANG === 'bn' ? 'bn-BD' : 'en-US',
    () => {
      assignmentVoicePending.forEach((id) => markAssignmentAnnounced(id));
      assignmentVoicePending = [];
      const b = assignmentVoiceBannerEl(); if (b) b.hidden = true;
    },
    () => showAssignmentVoiceBanner());
}
async function checkAssignmentAnnouncements() {
  let items = [];
  try { const d = await api('/api/notifications'); items = d.notifications || []; }
  catch (e) { return; }
  const announced = assignmentAnnouncedIds();
  let added = false;
  items.forEach((n) => {
    if (n.kind === 'assignment_ready' && !n.is_read && announced.indexOf(n.id) === -1 && assignmentVoicePending.indexOf(n.id) === -1) {
      assignmentVoicePending.push(n.id); added = true;
    }
  });
  if (added) speakAssignmentReady();
  else if (assignmentVoicePending.length) showAssignmentVoiceBanner();
}
['pointerdown', 'keydown'].forEach((ev) => document.addEventListener(ev, () => {
  if (userHasInteracted) return;
  userHasInteracted = true;
  if (assignmentVoicePending.length) speakAssignmentReady();
  if (reminderVoicePending.length) speakReminderDue();
  if (topicVoicePending.length) speakTopicVoice();
}, {passive: true}));
/* ---- reminder due-alerts (2026-12-06): shared mechanism ----
   Backend: POST /api/reminders/check-due fires each due reminder once
   (notified_at stamp) and writes a kind="reminder_due" row to the
   shared notifications table (same table/endpoint the assignment
   pipeline uses). Frontend: this section polls check-due every 30s
   (same cadence as the email poller) + on load, and speaks each fired
   reminder IN ITS OWN WORDS — BN "রিমাইন্ডার: <title>", EN
   "Reminder: <title>", title spoken exactly as written, so different
   reminders speak differently. A notification id is marked announced
   ONLY when its speech actually starts (onstart); if speech cannot
   start (no interaction yet / no voices) the global banner stays up
   with a tap-to-play button. Catch-up: on load, unread reminder_due
   notifications whose voice was never announced are queued too —
   those fired while the app was closed and check-due will not return
   them again. Honest limit: nothing can ring while the app/browser
   is closed (localhost app, no push service).
   DEADLINE WATCHER (auto feature 2 of 9) reuses this — INTEGRATED
   2026-12-06: server.py _create_notification with kind="deadline_due"
   from POST /api/deadlines/check-due, returning the same fired-item
   shape {id, title, due_at, notification_id}; checkRemindersDue()
   below also polls that endpoint and checkReminderCatchUp() also
   queues unread deadline_due notifications, both through the same
   queueReminderVoice (no cloned section, no new pending list or key). */
let reminderVoicePending = []; // [{notification_id, title}] waiting to be spoken
let reminderDueTimer = null;
function reminderAnnouncedIds() {
  try { return JSON.parse(localStorage.getItem('shuvro-reminder-announced') || '[]'); } catch (e) { return []; }
}
function markReminderAnnounced(id) {
  try {
    const ids = reminderAnnouncedIds();
    if (ids.indexOf(id) === -1) { ids.push(id); localStorage.setItem('shuvro-reminder-announced', JSON.stringify(ids.slice(-100))); }
  } catch (e) { /* localStorage unavailable: speak again next time */ }
}
function reminderVoiceText(title, item) {
  const serverText = item && (LANG === 'bn' ? (item.voice_text_bn || item.voice_text) : (item.voice_text_en || item.voice_text));
  if (serverText) return String(serverText).trim();
  const n = userDisplayName();
  const base = t('reminderVoice').replace('{title}', title || '');
  return n ? (n + ', ' + base.charAt(0).toLowerCase() + base.slice(1)) : base;
}
function reminderVoiceBannerEl() {
  let b = $('#reminder-voice-banner');
  if (!b) {
    b = document.createElement('div');
    b.id = 'reminder-voice-banner';
    b.className = 'reminder-voice-banner';
    b.hidden = true;
    b.innerHTML = '<span id="reminder-voice-text"></span><span style="display:flex;gap:8px;flex-shrink:0"><button type="button" class="btn btn-primary btn-sm" id="reminder-voice-play">' + esc(t('reminderDueListen')) + '</button><button type="button" class="btn btn-ghost btn-sm" id="reminder-voice-dismiss">' + esc(t('reminderDueDismiss')) + '</button></span>';
    document.body.appendChild(b);
    $('#reminder-voice-play').addEventListener('click', () => { userHasInteracted = true; speakReminderDue(); });
    $('#reminder-voice-dismiss').addEventListener('click', () => {
      reminderVoicePending.shift(); // dismiss = do not speak the displayed reminder
      if (reminderVoicePending.length) showReminderVoiceBanner();
      else b.hidden = true;
    });
  }
  return b;
}
function showReminderVoiceBanner() {
  const b = reminderVoiceBannerEl();
  if (!b || !reminderVoicePending.length) return;
  const first = reminderVoicePending[0];
  const extra = reminderVoicePending.length > 1 ? ' (' + reminderVoicePending.length + ')' : '';
  const tx = $('#reminder-voice-text');
  if (tx) tx.textContent = reminderVoiceText(first.title, first) + extra;
  b.hidden = false;
}
function speakReminderDue() {
  if (!reminderVoicePending.length) return;
  if (!window.speechSynthesis || !userHasInteracted) { showReminderVoiceBanner(); return; }
  const batch = reminderVoicePending.slice(0, 5); // one utterance, each title in its own words
  const text = batch.map((it) => reminderVoiceText(it.title, it)).join(' ');
  speakText(text, LANG === 'bn' ? 'bn-BD' : 'en-US',
    () => {
      batch.forEach((it) => markReminderAnnounced(it.notification_id));
      reminderVoicePending = reminderVoicePending.filter((it) => batch.indexOf(it) === -1);
      const b = reminderVoiceBannerEl();
      if (reminderVoicePending.length) showReminderVoiceBanner();
      else if (b) b.hidden = true;
    },
    () => showReminderVoiceBanner());
}
function queueReminderVoice(item) {
  if (!item || !item.notification_id) return;
  if (reminderAnnouncedIds().indexOf(item.notification_id) !== -1) return;
  if (reminderVoicePending.some((x) => x.notification_id === item.notification_id)) return;
  if (typeof topicVoicePending !== 'undefined' && topicVoicePending.some((x) => x.id === item.notification_id)) return;
  reminderVoicePending.push({notification_id: item.notification_id, title: item.title || '', voice_text: item.voice_text || '', voice_text_bn: item.voice_text_bn || '', voice_text_en: item.voice_text_en || ''});
  showReminderVoiceBanner();
  speakReminderDue();
}
/* Drop a queued voice (e.g. its notification was just marked read from
   the bell panel) and refresh the banner to the next pending item. */
function dropReminderVoice(notificationId) {
  reminderVoicePending = reminderVoicePending.filter((x) => x.notification_id !== notificationId);
  if (reminderVoicePending.length) showReminderVoiceBanner();
  else { const b = $('#reminder-voice-banner'); if (b) b.hidden = true; }
}
async function checkRemindersDue() {
  try {
    await ensureCsrf();
    const d = await api('/api/reminders/check-due', {method: 'POST', body: '{}'});
    const fired = (d && d.fired) || [];
    if (fired.length) {
      await refreshNotifCount(); // bell badge + Notification section
      fired.forEach((f) => queueReminderVoice({notification_id: f.notification_id, title: f.title}));
    }
  } catch (e) { /* best-effort: the next poll retries; the page still works */ }
  // Deadline watcher (2026-12-06 integration): the same poller also
  // calls the deadlines check endpoint — same fired-item shape, same
  // queueReminderVoice (the deadline's own title is spoken as
  // "Reminder: <title>"). No second poller, no second timer.
  try {
    await ensureCsrf();
    const dd = await api('/api/deadlines/check-due', {method: 'POST', body: '{}'});
    const dfired = (dd && dd.fired) || [];
    if (dfired.length) {
      await refreshNotifCount();
      dfired.forEach((f) => queueReminderVoice({notification_id: f.notification_id, title: f.title, voice_text_bn: f.voice_text_bn, voice_text_en: f.voice_text_en}));
    }
  } catch (e) { /* best-effort: the next poll retries; the page still works */ }
  // Bill tracker (2026-12-06, auto feature 4 of 9): the same poller
  // also calls the bills check endpoint — same fired-item shape, same
  // queueReminderVoice (the bill's own title is spoken as
  // "Reminder: <title>"). No second poller, no second timer.
  try {
    await ensureCsrf();
    const bd = await api('/api/bills/check-due', {method: 'POST', body: '{}'});
    const bfired = (bd && bd.fired) || [];
    if (bfired.length) {
      await refreshNotifCount();
      bfired.forEach((f) => queueReminderVoice({notification_id: f.notification_id, title: f.title}));
    }
  } catch (e) { /* best-effort: the next poll retries; the page still works */ }
}
async function checkReminderCatchUp() {
  let items = [];
  try { const d = await api('/api/notifications'); items = d.notifications || []; }
  catch (e) { return; }
  items.forEach((n) => {
    if ((n.kind === 'reminder_due' || n.kind === 'deadline_due' || n.kind === 'bill_due') && !n.is_read) {
      queueReminderVoice({notification_id: n.id, title: n.title, voice_text_bn: n.voice_text_bn, voice_text_en: n.voice_text_en});
    }
  });
}
function startReminderDuePoll() {
  stopReminderDuePoll();
  checkRemindersDue();
  checkReminderCatchUp();
  reminderDueTimer = setInterval(() => { checkRemindersDue(); }, 30000);
}
function stopReminderDuePoll() { if (reminderDueTimer) { clearInterval(reminderDueTimer); reminderDueTimer = null; } }
/* Deep-link: #/email/preview/<token> scrolls to + highlights the queue
   card with that token (pending or sent). The token is hex, so only
   hex chars are kept before the selector is built. */
function highlightPreviewToken(token) {
  const safe = String(token || '').replace(/[^A-Za-z0-9-]/g, '');
  if (!safe) return false;
  const card = document.querySelector('[data-preview-token="' + safe + '"]');
  if (!card) return false;
  card.scrollIntoView({behavior: 'smooth', block: 'center'});
  card.classList.add('preview-flash');
  setTimeout(() => card.classList.remove('preview-flash'), 4000);
  return true;
}
/* While #/email is visible, re-fetch the queue + notifications every
   30s so an assignment created by a background sync is announced
   without a manual refresh. Stopped on route change (route() + re-render). */
function startEmailPoll() {
  stopEmailPoll();
  emailPollTimer = setInterval(async () => {
    if (!document.getElementById('em-previews')) { stopEmailPoll(); return; }
    try { await loadEmailPreviews(); } catch (e) { /* best-effort */ }
    try { await refreshNotifCount(); } catch (e) { /* best-effort */ }
  }, 30000);
}
function stopEmailPoll() { if (emailPollTimer) { clearInterval(emailPollTimer); emailPollTimer = null; } }

function syncResultText(d) {
  if (!d || typeof d !== 'object') return t('syncDone');
  const n = d.new_messages != null ? d.new_messages : (d.fetched != null ? d.fetched : (d.imported != null ? d.imported : (d.new != null ? d.new : null)));
  const extra = [];
  if (n != null) extra.push((LANG === 'bn' ? 'নতুন মেইল: ' : 'new mail: ') + n);
  if (d.tasks != null) extra.push((LANG === 'bn' ? 'নতুন কাজ: ' : 'new tasks: ') + d.tasks);
  if (d.new_deadlines != null) extra.push(t('blcDeadlines') + ': ' + d.new_deadlines);
  if (d.new_items != null) extra.push((LANG === 'bn' ? 'নতুন আইটেম: ' : 'new items: ') + d.new_items);
  if (d.notices != null) extra.push(t('blcNotices') + ': ' + d.notices);
  return t('syncDone') + (extra.length ? ' · ' + extra.join(' · ') : '');
}
async function syncEmailNow(accountId, btn) {
  if (btn) { btn.disabled = true; btn.textContent = t('emailSyncing'); }
  try {
    await ensureCsrf();
    const d = await api('/api/email/sync', {method: 'POST', body: JSON.stringify({account_id: accountId})});
    emailState.accountId = accountId;
    await loadEmailMain();
    await loadEmailPreviews();
    refreshNotifCount();
    toast(syncResultText(d));
  } catch (e) { toast(e.message); }
  if (btn && document.body.contains(btn)) { btn.disabled = false; btn.textContent = t('checkNow'); }
}
async function renderEmail(routeArgs) {
  stopEmailPoll();
  const root = $('#view');
  root.innerHTML = '<div class="page-head"><h1>' + esc(t('email')) + '</h1><p>' + esc(brandFull()) + ' · ' + esc(t('emailSub')) + '</p></div>'
    + '<div id="email-root"><p class="muted">…</p></div>';
  const box = $('#email-root');
  try {
    const d = await api('/api/email/accounts');
    const accounts = d.accounts || [];
    const providers = d.providers || {};
    if (!emailState.accountId && accounts.length) emailState.accountId = accounts[0].id;
    let html = '';
    // --- connect form (collapsed to a one-line "connect another"
    //     disclosure once an account exists, so the connected inbox /
    //     analysis queue is what the page opens on) ---
    const emHasAccount = accounts.length > 0;
    html += emHasAccount
      ? '<details class="crd em-connect connect-another"><summary class="connect-another-summary"><span>' + esc(LANG === 'bn' ? 'আরেকটি অ্যাকাউন্ট কানেক্ট করুন' : 'Connect another account') + '</span><span class="connect-another-hint">' + esc(LANG === 'bn' ? 'খুলতে ক্লিক করুন' : 'Tap to open') + '</span></summary><div class="crd-body">'
      : '<section class="crd em-connect">' + ckHead('mail', t('emailConnect'), null, null, 'blue') + '<div class="crd-body">';
    html += ''
      + '<div class="field"><label for="em-provider">' + esc(t('emailProvider')) + '</label><select id="em-provider">'
      + Object.keys(providers).map((k) => '<option value="' + esc(k) + '">' + esc(providers[k].label) + '</option>').join('') + '</select></div>'
      + '<div id="em-provider-help" class="em-provider-help" style="margin-bottom:14px"></div>'
      + '<div class="field"><label for="em-address">' + esc(t('emailAddress')) + '</label><input id="em-address" type="email" placeholder="you@gmail.com"></div>'
      + '<div class="field"><label for="em-apppw">' + esc(t('emailAppPw')) + '</label><input id="em-apppw" type="password" autocomplete="off" value="" placeholder="abcd efgh ijkl mnop"></div>'
      + '<div style="margin:-4px 0 14px"><button type="button" class="btn btn-sm btn-outline" id="em-apppw-copy">' + (LANG === 'bn' ? 'নির্দেশনা কপি করুন' : 'Copy instructions') + '</button></div>'
      + '<div id="em-custom-fields" hidden>'
      + '<div class="field"><label for="em-imap-host">IMAP host</label><input id="em-imap-host" type="text" placeholder="imap.example.com" autocomplete="off"></div>'
      + '<div class="field"><label for="em-imap-port">IMAP port</label><input id="em-imap-port" type="number" min="1" max="65535" value="993"></div>'
      + '<div class="field"><label for="em-smtp-host">SMTP host</label><input id="em-smtp-host" type="text" placeholder="smtp.example.com" autocomplete="off"></div>'
      + '<div class="field"><label for="em-smtp-port">SMTP port</label><input id="em-smtp-port" type="number" min="1" max="65535" value="587"></div>'
      + '</div>'
      + '<div class="field"><label for="em-poll">' + esc(t('emailPoll')) + '</label><input id="em-poll" type="number" min="5" max="120" value="15"></div>'
      + '<div class="error-box" id="em-connect-err" hidden></div>'
      + '<button class="btn btn-primary" id="em-connect-btn">' + esc(t('emailConnectBtn')) + '</button>'
      + '<span id="em-connect-msg" class="muted"></span></div>' + (emHasAccount ? '</details>' : '</section>');
    // --- connected accounts ---
    if (accounts.length) {
      html += '<section class="crd em-accounts">' + ckHead('mail', t('emailInbox'), null, accounts.length, 'blue') + '<div class="crd-body">'
        + accounts.map((a) => '<div class="crd-row">' + ckTile('mail', 'blue') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(a.email) + '</div><div class="crd-row-s">'
          + esc(a.provider) + ' · ' + esc(a.last_sync_at ? (t('emailSync') + ': ' + fmtDate(a.last_sync_at)) : t('emailNoMail'))
          + (a.last_error ? ' · <span style="color:#b91c1c">' + esc(a.last_error) + '</span>' : '') + '</div></div>'
          + '<div class="crd-row-side"><span style="display:flex;gap:6px">'
          + '<button class="btn btn-primary btn-sm" data-em-sync="' + a.id + '">' + esc(t('checkNow')) + '</button> '
          + '<button class="btn btn-outline btn-sm" data-em-open="' + a.id + '">' + esc(t('emailInbox')) + '</button> '
          + '<button class="btn btn-ghost btn-sm" data-em-disconnect="' + a.id + '">' + esc(t('emailDisconnect')) + '</button></span></div></div>').join('')
        + '</div></section>';
    }
    // --- pending previews (automation + drafts waiting for approval) ---
    html += '<section class="crd em-pending">' + ckHead('bell', t('emailPending'), t('emailPendingSub'), null, 'amber') + '<div class="crd-body"><div id="em-voice-banner" class="em-voice-banner" hidden><span>' + esc(t('emailVoiceBanner')) + '</span><button type="button" class="btn btn-primary btn-sm" id="em-voice-play">' + esc(t('emailVoicePlay')) + '</button></div><div id="em-previews"><p class="muted">…</p></div></div></section>';
    // --- inbox / message / compose ---
    html += '<section class="crd em-inbox">' + ckHead('mail', t('emailInbox'), null, null, 'blue') + '<div class="crd-body"><div id="em-main"><p class="muted">…</p></div></div></section>';
    // --- automation rules ---
    html += '<section class="crd em-rules">' + ckHead('sliders', t('emailRules'), t('emailRulesSub'), null, 'slate') + '<div class="crd-body"><div id="em-rules"><p class="muted">…</p></div>'
      + '<div class="field"><label for="em-rule-name">' + esc(t('emailRuleName')) + '</label><input id="em-rule-name" placeholder="Teacher assignment → reminder"></div>'
      + '<div class="field"><label for="em-rule-sender">' + esc(t('emailMatchSender')) + '</label><input id="em-rule-sender" placeholder="teacher@university.edu"></div>'
      + '<div class="field"><label for="em-rule-subject">' + esc(t('emailMatchSubject')) + '</label><input id="em-rule-subject" placeholder="assignment"></div>'
      + '<div class="field"><label for="em-rule-body">' + esc(t('emailMatchBody')) + '</label><input id="em-rule-body" placeholder="deadline"></div>'
      + '<div class="field"><label for="em-rule-action">' + esc(t('emailAction')) + '</label><select id="em-rule-action">'
      + '<option value="reminder">' + esc(t('emailActionReminder')) + '</option>'
      + '<option value="draft_reply">' + esc(t('emailActionDraft')) + '</option>'
      + '<option value="star">' + esc(t('emailActionStar')) + '</option>'
      + '<option value="make_assignment">' + esc(t('emailActionMakeAssignment')) + '</option></select></div>'
      + '<div class="field"><label for="em-rule-title">Reminder title (optional)</label><input id="em-rule-title" placeholder="Assignment — submit before deadline"></div>'
      + '<div class="error-box" id="em-rule-err" hidden></div>'
      + '<button class="btn btn-primary" id="em-rule-add">' + esc(t('emailRuleAdd')) + '</button></div></section>';
    box.innerHTML = html;
    // provider help text (rendered as numbered steps, same wording)
    const updHelp = () => { const p = $('#em-provider').value; $('#em-provider-help').innerHTML = emailStepsHtml((providers[p] && providers[p].help) || ''); const cf = $('#em-custom-fields'); if (cf) cf.hidden = p !== 'custom'; };
    $('#em-provider').addEventListener('change', updHelp); updHelp();
    // copy the App Password instructions to the clipboard
    const copyBtn = $('#em-apppw-copy');
    if (copyBtn) copyBtn.addEventListener('click', async () => {
      const text = t('emailAppPwHelp');
      const doneMsg = LANG === 'bn' ? 'কপি হয়েছে ✓' : 'Copied ✓';
      try { await navigator.clipboard.writeText(text); toast(doneMsg); }
      catch (e) {
        const ta = document.createElement('textarea'); ta.value = text; document.body.appendChild(ta); ta.select();
        try { document.execCommand('copy'); toast(doneMsg); } catch (e2) { toast(text); }
        ta.remove();
      }
    });
    // connect
    $('#em-connect-btn').addEventListener('click', async () => {
      const btn = $('#em-connect-btn'), errBox = $('#em-connect-err'), msg = $('#em-connect-msg');
      errBox.hidden = true; msg.textContent = t('emailSyncing'); btn.disabled = true;
      try {
        await ensureCsrf();
        const d = await api('/api/email/connect', {method: 'POST', body: JSON.stringify({
          provider: $('#em-provider').value, email: $('#em-address').value,
          app_password: $('#em-apppw').value, imap_host: ($('#em-imap-host') || {}).value || '', imap_port: Number(($('#em-imap-port') || {}).value) || 993, smtp_host: ($('#em-smtp-host') || {}).value || '', smtp_port: Number(($('#em-smtp-port') || {}).value) || 587, poll_minutes: Number($('#em-poll').value) || 15})});
        msg.textContent = t('emailConnectedOk');
        emailState.accountId = d.account.id;
        renderEmail();
      } catch (e) { errBox.hidden = false; errBox.textContent = e.message; msg.textContent = ''; btn.disabled = false; }
    });
    // open / sync / disconnect account
    $$('[data-em-open]', box).forEach((b) => b.addEventListener('click', () => { emailState.accountId = Number(b.getAttribute('data-em-open')); emailState.msgId = null; loadEmailMain(); }));
    $$('[data-em-sync]', box).forEach((b) => b.addEventListener('click', () => syncEmailNow(Number(b.getAttribute('data-em-sync')), b)));
    $$('[data-em-disconnect]', box).forEach((b) => b.addEventListener('click', async () => {
      try { await ensureCsrf(); await api('/api/email/disconnect', {method: 'POST', body: JSON.stringify({account_id: Number(b.getAttribute('data-em-disconnect'))})}); emailState.accountId = null; renderEmail(); }
      catch (e) { toast(e.message); }
    }));
    // add rule
    $('#em-rule-add').addEventListener('click', async () => {
      const errBox = $('#em-rule-err'); errBox.hidden = true;
      try {
        await ensureCsrf();
        await api('/api/email/rules', {method: 'POST', body: JSON.stringify({
          name: $('#em-rule-name').value, match_sender: $('#em-rule-sender').value,
          match_subject: $('#em-rule-subject').value, match_body: $('#em-rule-body').value,
          action: $('#em-rule-action').value,
          action_data: {title: $('#em-rule-title').value || undefined}})});
        renderEmail();
      } catch (e) { errBox.hidden = false; errBox.textContent = e.message; }
    });
    // voice banner: tap-to-play when speech could not start on its own
    const vp = $('#em-voice-play');
    if (vp) vp.addEventListener('click', () => { userHasInteracted = true; speakAssignmentReady(); });
    await loadEmailPreviews();
    await loadEmailRules();
    await loadEmailMain();
    startEmailPoll();
    checkAssignmentAnnouncements();
    if (assignmentVoicePending.length) showAssignmentVoiceBanner();
    // deep-link: #/email/preview/<token> from a notification
    const dl = (routeArgs && routeArgs[0] === 'preview' && routeArgs[1]) ? String(routeArgs[1]) : '';
    if (dl && !highlightPreviewToken(dl)) { const q = $('#em-previews'); if (q) q.scrollIntoView({block: 'start'}); }
  } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
}
/* ================= BLC (Daffodil BLC / Moodle) — 2026-12-08 ================= */
/* Browser UI only, against the /api/blc/* contract. The backend worker
   builds those endpoints in parallel; until they exist each section
   shows the API error verbatim (no fake data anywhere).
   NOTHING is posted to BLC from this page except through the shared
   approval queue (GET /api/email/previews + POST /api/ai/approve |
   reject). No Moodle token anywhere: sign-in is the BLC username +
   password web login, stored encrypted on this machine by the backend.
   Forum cmids are NEVER invented: a course shows "View forum" only
   when the backend's course record carries a forum cmid; otherwise
   the honest fallback is the "open the course in BLC" link.
   Draft replies are READ-ONLY here: no endpoint edits a stored
   preview's text (the Email queue's edit path only handles
   expense_add / reminder_create), so the draft is shown as-is and
   approved / rejected in the queue below. */
let blcState = {accountId: null};
let blcPollTimer = null;
function stopBlcPoll() { if (blcPollTimer) { clearInterval(blcPollTimer); blcPollTimer = null; } }
function startBlcPoll() {
  stopBlcPoll();
  blcPollTimer = setInterval(async () => {
    if (!document.getElementById('blc-previews')) { stopBlcPoll(); return; }
    try { await loadBlcQueue(); } catch (e) { /* best-effort */ }
  }, 30000);
}
/* Forum cmids from the backend course record, when known. Accepts the
   shapes the contract allows (forum_cmid, forumcmid, or a forums
   array); returns [] when the backend supplies none. */
function blcCourseForums(c) {
  const out = [];
  if (!c) return out;
  if (c.forum_cmid) out.push({cmid: c.forum_cmid, name: c.forum_name || ''});
  if (c.forumcmid && c.forumcmid !== c.forum_cmid) out.push({cmid: c.forumcmid, name: ''});
  if (Array.isArray(c.forums)) c.forums.forEach((f) => {
    if (f && (f.cmid || f.id)) out.push({cmid: f.cmid || f.id, name: f.name || f.subject || ''});
  });
  return out;
}
/* BLC assignment payload: flat per the contract ({topic, docx_url,
   pdf_url, ...}) but also accept the nested {assignment: {...}}
   shape the Email queue uses, so either backend shape renders. */
function blcAssignmentBlock(pl) {
  if (!pl) return null;
  if (pl.assignment && typeof pl.assignment === 'object') return pl.assignment;
  if (pl.topic || pl.docx_url || pl.pdf_url) return pl;
  return null;
}
const BLC_KINDS = ['blc_assignment', 'blc_presentation', 'blc_assessment', 'blc_text_task', 'blc_forum_reply'];
function isBlcKind(kind) { return BLC_KINDS.indexOf(kind) !== -1 || String(kind || '').indexOf('blc_') === 0; }
function blcKindLabel(kind) {
  const map = {blc_assignment: t('blcAssignment'), blc_presentation: t('blcPresentation'),
    blc_assessment: t('blcAssessment'), blc_text_task: t('blcTextTask'), blc_forum_reply: t('blcForumReply')};
  return map[kind] || String(kind || '').replace(/^blc_/, '').replace(/_/g, ' ');
}
function blcDownloadLinks(asg) {
  if (!asg) return '';
  let links = '';
  if (asg.docx_url) links += '<a class="btn btn-outline btn-sm" href="' + esc(asg.docx_url) + '" download>' + esc(t('emailDownloadWord')) + '</a> ';
  if (asg.pdf_url) links += '<a class="btn btn-outline btn-sm" href="' + esc(asg.pdf_url) + '" download>' + esc(t('emailDownloadPdf')) + '</a>';
  return links;
}

async function renderBlc() {
  stopBlcPoll();
  const root = $('#view');
  root.innerHTML = '<div class="page-head"><h1>' + esc(t('blc')) + '</h1><p>' + esc(brandFull()) + ' · ' + esc(t('blcSub')) + '</p></div>'
    + '<div id="blc-root"><p class="muted">…</p></div>';
  const box = $('#blc-root');
  try {
    const d = await api('/api/blc/accounts');
    const accounts = d.accounts || [];
    if (!blcState.accountId && accounts.length) blcState.accountId = accounts[0].id;
    let html = '';
    // --- connect form (collapsed once an account exists; see Email) ---
    const blcHasAccount = accounts.length > 0;
    html += blcHasAccount
      ? '<details class="crd blc-connect connect-another"><summary class="connect-another-summary"><span>' + esc(LANG === 'bn' ? 'আরেকটি BLC অ্যাকাউন্ট কানেক্ট করুন' : 'Connect another BLC account') + '</span><span class="connect-another-hint">' + esc(LANG === 'bn' ? 'খুলতে ক্লিক করুন' : 'Tap to open') + '</span></summary><div class="crd-body">'
      : '<section class="crd blc-connect">' + ckHead('grad', t('blcConnect'), null, null, 'blue') + '<div class="crd-body">';
    html += ''
      + '<p class="muted">' + esc(t('blcConnectNote')) + '</p>'
      + '<div class="field"><label for="blc-username">' + esc(t('blcUsername')) + '</label><input id="blc-username" type="text" autocomplete="username"></div>'
      + '<div class="field"><label for="blc-password">' + esc(t('blcPassword')) + '</label><input id="blc-password" type="password" autocomplete="off" value=""></div>'
      + '<div class="field"><label for="blc-poll">' + esc(t('blcPoll')) + '</label><input id="blc-poll" type="number" min="5" max="120" value="15"></div>'
      + '<div class="error-box" id="blc-connect-err" hidden></div>'
      + '<button class="btn btn-primary" id="blc-connect-btn">' + esc(t('blcConnectBtn')) + '</button>'
      + '<span id="blc-connect-msg" class="muted"></span></div>' + (blcHasAccount ? '</details>' : '</section>');
    // --- connected accounts ---
    if (accounts.length) {
      html += '<section class="crd blc-accounts">' + ckHead('grad', t('blcAccount'), null, accounts.length, 'blue') + '<div class="crd-body">'
        + accounts.map((a) => '<div class="crd-row">' + ckTile('grad', 'blue') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(a.username) + '</div><div class="crd-row-s">'
          + esc(a.last_sync_at ? (t('blcLastSync') + ': ' + fmtDate(a.last_sync_at)) : t('blcSyncing'))
          + (a.last_error ? ' · <span style="color:#b91c1c">' + esc(a.last_error) + '</span>' : '') + '</div></div>'
          + '<div class="crd-row-side"><span style="display:flex;gap:6px">'
          + '<button class="btn btn-primary btn-sm" data-blc-sync="' + a.id + '">' + esc(t('blcSync')) + '</button> '
          + '<button class="btn btn-ghost btn-sm" data-blc-disconnect="' + a.id + '">' + esc(t('blcDisconnect')) + '</button></span></div></div>').join('')
        + '</div></section>';
    }
    // --- pending approvals (BLC forum replies + assignments) ---
    html += '<section class="crd blc-pending">' + ckHead('bell', t('blcPending'), t('blcPendingSub'), null, 'amber') + '<div class="crd-body"><div id="blc-previews"><p class="muted">…</p></div></div></section>';
    // --- upcoming (detailed) + deadlines + assignment brief ---
    html += '<section class="crd blc-upcoming">' + ckHead('calendar', t('blcUpcoming'), null, null, 'amber') + '<div class="crd-body"><div id="blc-upcoming"><p class="muted">…</p></div></div></section>';
    html += '<section class="crd blc-deadlines">' + ckHead('book', t('blcDeadlines'), null, null, 'blue') + '<div class="crd-body"><div id="blc-deadlines"><p class="muted">…</p></div><div id="blc-brief"></div></div></section>';
    // --- courses + forums ---
    html += '<section class="crd blc-courses">' + ckHead('grad', t('blcCourses'), null, null, 'blue') + '<div class="crd-body"><div id="blc-courses"><p class="muted">…</p></div><div id="blc-forum"></div></div></section>';
    // --- notices ---
    html += '<section class="crd blc-notices">' + ckHead('bell', t('blcNotices'), null, null, 'blue') + '<div class="crd-body"><div id="blc-notices"><p class="muted">…</p></div></div></section>';
    box.innerHTML = html;
    // connect
    $('#blc-connect-btn').addEventListener('click', async () => {
      const btn = $('#blc-connect-btn'), errBox = $('#blc-connect-err'), msg = $('#blc-connect-msg');
      errBox.hidden = true; msg.textContent = t('blcSyncing'); btn.disabled = true;
      try {
        await ensureCsrf();
        const r = await api('/api/blc/connect', {method: 'POST', body: JSON.stringify({
          username: $('#blc-username').value.trim(),
          password: $('#blc-password').value,
          poll_minutes: Number($('#blc-poll').value) || 15})});
        msg.textContent = t('blcConnectedOk');
        if (r.account) blcState.accountId = r.account.id;
        renderBlc();
      } catch (e) { errBox.hidden = false; errBox.textContent = e.message; msg.textContent = ''; btn.disabled = false; }
    });
    // sync / disconnect account
    $$('[data-blc-sync]', box).forEach((b) => b.addEventListener('click', async () => {
      b.disabled = true; b.textContent = t('blcSyncing');
      try {
        await ensureCsrf();
        const r = await api('/api/blc/sync', {method: 'POST', body: JSON.stringify({account_id: Number(b.getAttribute('data-blc-sync'))})});
        toast(syncResultText(r));
        await renderBlc();
        refreshNotifCount();
      } catch (e) { toast(e.message); b.disabled = false; b.textContent = t('blcSync'); }
    }));
    $$('[data-blc-disconnect]', box).forEach((b) => b.addEventListener('click', async () => {
      try { await ensureCsrf(); await api('/api/blc/disconnect', {method: 'POST', body: JSON.stringify({account_id: Number(b.getAttribute('data-blc-disconnect'))})}); blcState.accountId = null; renderBlc(); }
      catch (e) { toast(e.message); }
    }));
    /* REV8 load order: courses first — that call triggers the first
       sync, so deadlines/upcoming/queue read fresh data instead of
       showing empty on the first connected render. */
    await loadBlcCourses();
    await loadBlcDeadlines();
    await loadBlcUpcoming();
    await loadBlcQueue();
    await loadBlcNotices();
    startBlcPoll();
  } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
}
async function loadBlcQueue() {
  const box = $('#blc-previews'); if (!box) return;
  try {
    const d = await api('/api/email/previews');
    const isBlc = (p) => p && isBlcKind(p.kind);
    const pending = (d.previews || []).filter(isBlc);
    const sent = (d.sent || []).filter(isBlc);
    let html = pending.length ? pending.map((p) => blcPreviewCardHtml(p)).join('') : ckEmpty('bell', t('blcPendingNone'), '', 'amber');
    if (sent.length) {
      html += '<h4 style="margin-top:16px">' + esc(t('blcHandled')) + '</h4>' + sent.map((s) => {
        const when = s.handled_at || s.created_at;
        return '<div class="preview-card preview-sent" data-preview-token="' + esc(s.token || '') + '" data-preview-kind="' + esc(s.kind || '') + '">'
          + '<h4>' + esc(t('blcHandled')) + (when ? ' ' + esc(fmtDate(when)) : '') + '</h4><p>' + esc(s.summary || '') + '</p></div>';
      }).join('');
    }
    box.innerHTML = html;
    blcBindQueueButtons(box);
  } catch (e) { box.innerHTML = '<p class="muted">' + esc(e.message) + '</p>'; }
}
function blcPreviewCardHtml(p) {
  const pl = emailPreviewPayload(p);
  if (p.kind === 'blc_forum_reply') {
    const subject = (pl && pl.subject) || '';
    const message = (pl && pl.message) || '';
    return '<div class="preview-card" data-preview-token="' + esc(p.token || '') + '" data-preview-kind="blc_forum_reply">'
      + '<h4>' + esc(t('blcForumReply') + ((pl && pl.reply_label) ? ' — ' + pl.reply_label : '')) + (subject ? ' — ' + esc(subject) : '') + '</h4>'
      + '<p>' + esc(p.summary || '') + '</p>' + analysisHtml(p)
      + (message ? '<div style="white-space:pre-wrap;word-break:break-word;border:1px solid var(--border);border-radius:12px;padding:12px 14px;background:var(--surface-2);margin:10px 0">' + esc(message) + '</div>' : '<p class="muted">' + esc(t('emailDraftUnavailable')) + '</p>')
      + '<p class="muted"><strong>' + esc(t('blcPostWarning')) + '</strong></p>'
      + '<div class="preview-actions"><button class="btn btn-primary btn-sm" data-blc-approve="review">' + esc(t('blcApprovePost')) + '</button> '
      + '<button class="btn btn-ghost btn-sm" data-blc-reject>' + esc(t('rejectPreview')) + '</button></div><div class="preview-msg"></div></div>';
  }
  if (p.kind === 'blc_assignment') {
    const asg = blcAssignmentBlock(pl);
    const topic = (asg && asg.topic) || (pl && pl.topic) || '';
    const course = (pl && (pl.course_name || pl.course)) || '';
    return '<div class="preview-card preview-assignment" data-preview-token="' + esc(p.token || '') + '" data-preview-kind="blc_assignment">'
      + '<h4>' + esc(t('blcAssignReady')) + '</h4>'
      + '<p>' + esc(p.summary || '') + '</p>'
      + (course ? '<p><strong>' + esc(t('blcCourses')) + ':</strong> ' + esc(course) + '</p>' : '')
      + (topic ? '<p><strong>' + esc(t('blcTopic')) + ':</strong> ' + esc(topic) + '</p>' : '')
      + analysisHtml(p)
      + ((pl && pl.draft_text) ? '<div class="draft-box" style="max-height:360px;overflow:auto">' + esc(pl.draft_text) + '</div>' : '')
      + (asg ? '<p>' + blcDownloadLinks(asg) + '</p>' : '')
      + '<p class="muted">' + esc(t('blcAssignNote')) + '</p>'
      + '<div class="preview-actions"><button class="btn btn-primary btn-sm" data-blc-approve="">' + esc(t('blcApproveMark')) + '</button> '
      + '<button class="btn btn-ghost btn-sm" data-blc-reject>' + esc(t('rejectPreview')) + '</button></div><div class="preview-msg"></div></div>';
  }
  /* blc_presentation / blc_assessment / blc_text_task (+ any future
     blc_*): analysis + draft/files, approval before anything posts. */
  const asg2 = blcAssignmentBlock(pl);
  const draft = (pl && (pl.draft_text || pl.draft || pl.message || pl.body || pl.text)) || '';
  const draftText = typeof draft === 'string' ? draft : (draft && (draft.message || draft.body || draft.text)) || '';
  const outlineHtml = (pl && Array.isArray(pl.outline) && pl.outline.length)
    ? '<div class="draft-box">' + pl.outline.map((sl) => '<div><strong>' + esc((LANG === 'bn' ? 'স্লাইড ' : 'Slide ') + (sl.slide || '') + ': ' + (sl.title || '')) + '</strong>'
      + ((sl.points || []).map((pt) => '<div>• ' + esc(pt) + '</div>').join(''))
      + (sl.speaker_note ? '<div class="muted">' + esc(sl.speaker_note) + '</div>' : '') + '</div>').join('') + '</div>' : '';
  const course2 = (pl && (pl.course_name || pl.course)) || '';
  const topic2 = (asg2 && asg2.topic) || (pl && pl.topic) || '';
  const postsToBlc = p.kind === 'blc_forum_reply';
  return '<div class="preview-card preview-blc" data-preview-token="' + esc(p.token || '') + '" data-preview-kind="' + esc(p.kind || '') + '">'
    + '<h4>🎓 ' + esc(blcKindLabel(p.kind)) + '</h4><p>' + esc(p.summary || '') + '</p>'
    + (course2 ? '<p><strong>' + esc(t('blcCourses')) + ':</strong> ' + esc(course2) + '</p>' : '')
    + (topic2 ? '<p><strong>' + esc(t('blcTopic')) + ':</strong> ' + esc(topic2) + '</p>' : '')
    + analysisHtml(p)
    + (draftText ? '<div class="draft-box" style="white-space:pre-wrap;word-break:break-word;max-height:420px;overflow:auto">' + esc(draftText) + '</div>' : '')
    + outlineHtml
    + (asg2 ? '<p>' + blcDownloadLinks(asg2) + '</p>' : '')
    + (pl && pl.question ? '<p class="teacher-question">' + esc(pl.question) + '</p>' : '')
    + '<p class="muted"><strong>' + esc(postsToBlc ? t('blcPostWarning') : t('blcDownloadNote')) + '</strong></p>'
    + '<div class="preview-actions"><button class="btn btn-primary btn-sm" data-blc-approve="' + (postsToBlc ? 'review' : '') + '">' + esc(postsToBlc ? t('blcApprovePost') : t('blcApproveDownload')) + '</button> '
    + '<button class="btn btn-ghost btn-sm" data-blc-reject>' + esc(t('rejectPreview')) + '</button></div><div class="preview-msg"></div></div>';
}
function blcBindQueueButtons(scope) {
  $$('[data-blc-approve]', scope).forEach((b) => b.addEventListener('click', async () => {
    const card = b.closest('[data-preview-token]');
    const token = card.getAttribute('data-preview-token');
    const choice = b.getAttribute('data-blc-approve');
    b.disabled = true;
    try {
      await ensureCsrf();
      const body = choice ? {token, approve: true, choice: 'review'} : {token};
      await api('/api/ai/approve', {method: 'POST', body: JSON.stringify(body)});
      card.querySelector('.preview-msg').innerHTML = '<p class="success-box" style="margin-top:12px">' + esc(t('approved')) + '</p>';
      $$('.preview-actions', card).forEach((x) => x.remove());
      await loadBlcQueue();
    } catch (err) { b.disabled = false; card.querySelector('.preview-msg').innerHTML = '<div class="error-box" style="margin-top:12px">' + esc(err.message) + '</div>'; }
  }));
  $$('[data-blc-reject]', scope).forEach((b) => b.addEventListener('click', async () => {
    const card = b.closest('[data-preview-token]');
    const token = card.getAttribute('data-preview-token');
    try {
      await ensureCsrf();
      await api('/api/ai/reject', {method: 'POST', body: JSON.stringify({token})});
      card.querySelector('.preview-msg').innerHTML = '<p class="muted" style="margin-top:12px">' + esc(t('rejected')) + '</p>';
      $$('.preview-actions', card).forEach((x) => x.remove());
      await loadBlcQueue();
    } catch (err) { toast(err.message); }
  }));
}
function blcUpcomingRowHtml(x) {
  const due = x.due_at || x.due || x.deadline || '';
  let when = due ? fmtDate(due) : '';
  let daysChip = '';
  if (due) {
    const d = new Date(due);
    if (!isNaN(d.getTime())) {
      const today = new Date(); today.setHours(0, 0, 0, 0);
      const dd = new Date(d); dd.setHours(0, 0, 0, 0);
      const diff = Math.round((dd - today) / 86400000);
      const bn = LANG === 'bn';
      daysChip = diff < 0 ? ckChip(bn ? 'সময় পেরিয়েছে' : 'Overdue', 'warn')
        : diff === 0 ? ckChip(bn ? 'আজই' : 'Due today', 'warn')
        : diff === 1 ? ckChip(bn ? 'আগামীকাল' : 'Tomorrow', 'info')
        : ckChip((bn ? 'আর ' : 'In ') + diff + (bn ? ' দিন' : ' days'), 'info');
    }
  }
  const kind = x.kind || x.type || '';
  return '<div class="crd-row upcoming-row">' + ckTile('calendar', 'amber')
    + '<div class="crd-row-main"><div class="crd-row-t">' + esc(x.title || x.name || '') + '</div>'
    + '<div class="crd-row-s">' + esc(x.course_name || x.course || '') + (when ? ' · ' + esc(t('blcDue')) + ': ' + esc(when) : '') + '</div>'
    + '<div class="crd-chips">' + (kind ? ckChip(isBlcKind(kind) ? blcKindLabel(kind) : String(kind), 'neutral') : '') + daysChip + (x.source ? ckChip(String(x.source), 'info') : '') + '</div>'
    + (x.description ? '<div class="crd-row-s" style="white-space:pre-wrap;margin-top:4px">' + esc(String(x.description).slice(0, 280)) + '</div>' : '')
    + '</div><div class="crd-row-side"><span style="display:flex;gap:6px;flex-wrap:wrap">'
    + (x.cmid ? '<button class="btn btn-outline btn-sm" data-blc-brief="' + x.cmid + '">' + esc(t('blcReadBrief')) + '</button>' : '')
    + (x.url ? '<a class="btn btn-ghost btn-sm" href="' + esc(x.url) + '" target="_blank" rel="noopener">' + esc(t('blcOpenBlc')) + '</a>' : '')
    + '</span></div></div>';
}
function paintBlcUpcoming(list) {
  const box = $('#blc-upcoming'); if (!box) return;
  const sorted = (list || []).slice().sort((a, b) => String(a.due_at || a.due || a.deadline || '9999').localeCompare(String(b.due_at || b.due || b.deadline || '9999')));
  box.innerHTML = sorted.length ? sorted.map(blcUpcomingRowHtml).join('') : ckEmpty('calendar', t('blcNoDeadlines'), '', 'amber');
  $$('[data-blc-brief]', box).forEach((b) => b.addEventListener('click', () => loadBlcBrief(b.getAttribute('data-blc-brief'))));
}
async function loadBlcUpcoming() {
  const box = $('#blc-upcoming'); if (!box) return;
  if (!blcState.accountId) { box.innerHTML = ckEmpty('calendar', t('blcNoAccount'), '', 'amber'); return; }
  /* DEMO-EVE integration: GET /api/blc/upcoming exists in
     blc_connect.py — use it for the detailed Upcoming list
     (deadlines with type/analysis + no-deadline tasks). On any
     failure keep the deadlines-based paint from loadBlcDeadlines
     (graceful fallback, no error box, no console noise). */
  try {
    const d = await api('/api/blc/upcoming?account_id=' + blcState.accountId + '&days=30');
    const seen = new Set();
    const list = [];
    const push = (x) => {
      if (!x || !x.title) return;
      const key = String(x.title) + '|' + String(x.due_at || x.deadline || '');
      if (seen.has(key)) return;
      seen.add(key);
      const a = x.analysis || {};
      const reqs = Array.isArray(a.requirements) ? a.requirements.slice(0, 3).join(' · ') : '';
      list.push(Object.assign({}, x, {
        course_name: x.course_name || x.course || '',
        description: x.description || [a.topic ? (LANG === 'bn' ? 'বিষয়: ' : 'Topic: ') + a.topic : '', reqs].filter(Boolean).join(' — '),
      }));
    };
    (d.deadlines || []).forEach(push);
    (d.presentations || []).forEach(push);
    (d.text_tasks || []).forEach(push);
    (d.assignments || []).forEach(push);
    (d.exams || []).forEach(push);
    if (list.length) paintBlcUpcoming(list);
    /* empty upcoming: leave the deadlines paint (or its empty state) */
  } catch (e) { /* fallback: deadlines paint already on screen */ }
}
async function loadBlcDeadlines() {
  const box = $('#blc-deadlines'); if (!box) return;
  if (!blcState.accountId) { box.innerHTML = ckEmpty('book', t('blcNoAccount'), '', 'blue'); paintBlcUpcoming([]); const ub = $('#blc-upcoming'); if (ub) ub.innerHTML = ckEmpty('calendar', t('blcNoAccount'), '', 'amber'); return; }
  box.innerHTML = '<p class="muted">' + esc(t('blcSyncing')) + '</p>';
  try {
    const d = await api('/api/blc/deadlines?account_id=' + blcState.accountId);
    const list = d.deadlines || [];
    paintBlcUpcoming((Array.isArray(d.upcoming) && d.upcoming.length) ? d.upcoming : list);
    box.innerHTML = list.length ? list.map((dl) => '<div class="crd-row">' + ckTile('book', 'blue') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(dl.title || '') + '</div><div class="crd-row-s">'
      + esc(dl.course_name || '') + (dl.due_at ? ' · ' + esc(t('blcDue')) + ': ' + esc(fmtDate(dl.due_at)) : '') + '</div>'
      + (dl.source ? '<div class="crd-chips">' + ckChip(dl.source, 'info') + '</div>' : '')
      + '</div><div class="crd-row-side"><span style="display:flex;gap:6px;flex-wrap:wrap">'
      + (dl.cmid ? '<button class="btn btn-outline btn-sm" data-blc-brief="' + dl.cmid + '">' + esc(t('blcReadBrief')) + '</button>' : '')
      + (dl.url ? ' <a class="btn btn-ghost btn-sm" href="' + esc(dl.url) + '" target="_blank" rel="noopener">' + esc(t('blcOpenBlc')) + '</a>' : '')
      + '</span></div></div>').join('')
      : ckEmpty('book', t('blcNoDeadlines'), '', 'blue');
    $$('[data-blc-brief]', box).forEach((b) => b.addEventListener('click', () => loadBlcBrief(b.getAttribute('data-blc-brief'))));
  } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
}
async function loadBlcBrief(cmid) {
  const box = $('#blc-brief'); if (!box) return;
  box.innerHTML = '<p class="muted">' + esc(t('blcSyncing')) + '</p>';
  box.scrollIntoView({block: 'start'});
  try {
    const d = await api('/api/blc/assignment?account_id=' + blcState.accountId + '&cmid=' + encodeURIComponent(cmid));
    const a = d.assignment || {};
    const atts = a.attachments || [];
    box.innerHTML = '<div class="preview-card"><h4>' + esc(a.title || t('blcBrief')) + '</h4>'
      + '<p class="muted">' + esc(a.course_name || '') + (a.due_at ? ' · ' + esc(t('blcDue')) + ': ' + esc(fmtDate(a.due_at)) : '') + '</p>'
      + (a.description ? '<div style="white-space:pre-wrap;word-break:break-word;margin:10px 0">' + esc(a.description) + '</div>' : '')
      + (atts.length ? '<p class="muted">' + esc(t('blcAttachments')) + '</p>' + atts.map((f) => '<p><a href="' + esc(f.url || '') + '" target="_blank" rel="noopener">' + esc(f.name || f.url || '') + '</a></p>').join('') : '')
      + '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px"><button class="btn btn-primary btn-sm" id="blc-make-assignment">' + esc(t('blcMakeAssignment')) + '</button></div>'
      + '<div id="blc-make-assignment-msg" style="margin-top:12px"></div></div>';
    $('#blc-make-assignment').addEventListener('click', async () => {
      const btn = $('#blc-make-assignment'), msgBox = $('#blc-make-assignment-msg');
      btn.disabled = true; btn.textContent = t('blcMakingAssignment'); msgBox.innerHTML = '';
      try {
        await ensureCsrf();
        const r = await api('/api/blc/make-assignment', {method: 'POST', body: JSON.stringify({account_id: blcState.accountId, cmid: Number(cmid) || cmid})});
        toast(t('blcAssignReady'));
        await loadBlcQueue();
        const tok = r.token;
        if (tok) { const q = $('#blc-previews'); if (q) q.scrollIntoView({block: 'start'}); highlightPreviewToken(String(tok)); }
        else { const q = $('#blc-previews'); if (q) q.scrollIntoView({block: 'start'}); }
      } catch (e) { msgBox.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
      btn.disabled = false; btn.textContent = t('blcMakeAssignment');
    });
  } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
}
async function loadBlcCourses() {
  const box = $('#blc-courses'); if (!box) return;
  if (!blcState.accountId) { box.innerHTML = ckEmpty('grad', t('blcNoAccount'), '', 'blue'); return; }
  box.innerHTML = '<p class="muted">' + esc(t('blcSyncing')) + '</p>';
  try {
    const d = await api('/api/blc/courses?account_id=' + blcState.accountId);
    const list = d.courses || [];
    box.innerHTML = list.length ? list.map((c) => {
      const forums = blcCourseForums(c);
      return '<div class="crd-row">' + ckTile('grad', 'blue') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(c.fullname || c.shortname || '') + '</div><div class="crd-row-s">'
        + esc(c.shortname || '') + (c.category ? ' · ' + esc(c.category) : '') + '</div></div>'
        + '<div class="crd-row-side"><span style="display:flex;gap:6px;flex-wrap:wrap">'
        + forums.map((f) => '<button class="btn btn-outline btn-sm" data-blc-forum="' + f.cmid + '" data-blc-forum-name="' + esc(f.name || c.fullname || '') + '">' + esc(t('blcViewForum')) + (f.name ? ' — ' + esc(f.name) : '') + '</button>').join(' ')
        + (c.url ? ' <a class="btn btn-ghost btn-sm" href="' + esc(c.url) + '" target="_blank" rel="noopener">' + esc(t('blcOpenCourse')) + '</a>' : '')
        + '</span></div></div>';
    }).join('')
      : ckEmpty('grad', t('blcNoCourses'), '', 'blue');
    $$('[data-blc-forum]', box).forEach((b) => b.addEventListener('click', () => loadBlcForum(b.getAttribute('data-blc-forum'), b.getAttribute('data-blc-forum-name'))));
  } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
}
async function loadBlcForum(cmid, name) {
  const box = $('#blc-forum'); if (!box) return;
  box.innerHTML = '<p class="muted">' + esc(t('blcSyncing')) + '</p>';
  box.scrollIntoView({block: 'start'});
  try {
    const d = await api('/api/blc/forum?account_id=' + blcState.accountId + '&cmid=' + encodeURIComponent(cmid));
    const f = d.forum || {};
    const list = f.discussions || [];
    box.innerHTML = '<div class="preview-card"><button class="btn btn-ghost btn-sm" id="blc-forum-back">← ' + esc(t('blcBackToCourses')) + '</button>'
      + '<h4 style="margin-top:12px">' + esc(f.name || name || t('blcForums')) + '</h4>'
      + (list.length ? list.map((ds) => '<div class="crd-row">' + ckTile('message', 'blue') + '<div class="crd-row-main"><div class="crd-row-t"><a href="javascript:void(0)" data-blc-discussion="' + ds.id + '">' + esc(ds.subject || '') + '</a></div><div class="crd-row-s">'
        + esc(ds.author || '') + (ds.replies != null ? ' · ' + esc(String(ds.replies)) + ' ' + esc(t('blcReplies')) : '') + (ds.last_post ? ' · ' + esc(t('blcLastPost')) + ': ' + esc(fmtDate(ds.last_post)) : '') + '</div></div>'
        + (ds.url ? '<div class="crd-row-side"><a class="btn btn-ghost btn-sm" href="' + esc(ds.url) + '" target="_blank" rel="noopener">' + esc(t('blcOpenBlc')) + '</a></div>' : '') + '</div>').join('')
        : ckEmpty('message', t('blcNoDiscussions'), '', 'blue'))
      + '<div id="blc-discussion"></div></div>';
    $('#blc-forum-back').addEventListener('click', () => { box.innerHTML = ''; const c = $('#blc-courses'); if (c) c.scrollIntoView({block: 'start'}); });
    $$('[data-blc-discussion]', box).forEach((a) => a.addEventListener('click', () => loadBlcDiscussion(a.getAttribute('data-blc-discussion'))));
  } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
}
async function loadBlcDiscussion(did) {
  const box = $('#blc-discussion'); if (!box) return;
  box.innerHTML = '<p class="muted">' + esc(t('blcSyncing')) + '</p>';
  try {
    const d = await api('/api/blc/discussion?account_id=' + blcState.accountId + '&d=' + encodeURIComponent(did));
    const disc = d.discussion || {};
    const posts = disc.posts || [];
    box.innerHTML = '<button class="btn btn-ghost btn-sm" id="blc-disc-back">← ' + esc(t('blcBackToForum')) + '</button>'
      + '<h4 style="margin-top:12px">' + esc(disc.subject || '') + '</h4>'
      + '<div style="display:flex;gap:8px;flex-wrap:wrap;margin:10px 0"><button class="btn btn-primary btn-sm" id="blc-draft-btn">' + esc(t('blcDraftReply')) + '</button></div>'
      + '<div id="blc-draft"></div>'
      + (posts.length ? posts.map((p) => '<div class="crd-row">' + ckTile('user', 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(p.author || '') + ' ' + (p.is_mine ? ckChip(t('blcYou'), 'ok') : '') + '</div><div class="crd-row-s">' + esc(p.posted_at ? fmtDate(p.posted_at) : '') + (p.subject ? ' · ' + esc(p.subject) : '') + '</div>'
        + '<div style="white-space:pre-wrap;word-break:break-word;margin-top:6px">' + esc(p.message || '') + '</div></div>'
        + '<div class="crd-row-side"><button class="btn btn-outline btn-sm" data-blc-draft-post="' + p.id + '">' + esc(t('blcDraftReplyTo')) + '</button></div></div>').join('')
        : '<p class="muted">' + esc(t('blcNoDiscussions')) + '</p>');
    $('#blc-disc-back').addEventListener('click', () => { box.innerHTML = ''; const f = $('#blc-forum'); if (f) f.scrollIntoView({block: 'start'}); });
    $('#blc-draft-btn').addEventListener('click', (ev) => draftBlcReply(did, null, ev.currentTarget));
    $$('[data-blc-draft-post]', box).forEach((b) => b.addEventListener('click', () => draftBlcReply(did, b.getAttribute('data-blc-draft-post'), b)));
  } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
}
async function draftBlcReply(discussionId, replyToPostId, btn) {
  const box = $('#blc-draft'); if (!box) return;
  if (btn) { btn.disabled = true; btn.textContent = t('blcDraftingReply'); }
  box.innerHTML = '<p class="muted">' + esc(t('blcDraftingReply')) + '</p>';
  try {
    await ensureCsrf();
    const body = {account_id: blcState.accountId, discussion_id: Number(discussionId) || discussionId};
    if (replyToPostId != null && replyToPostId !== '') body.reply_to_post_id = Number(replyToPostId) || replyToPostId;
    const r = await api('/api/blc/draft-forum-reply', {method: 'POST', body: JSON.stringify(body)});
    const draft = r.draft || {};
    const text = draft.message || draft.body || '';
    const subject = draft.subject || '';
    box.innerHTML = '<div class="preview-card"><h4>' + esc(t('blcDraftReady')) + '</h4>'
      + (subject ? '<p><strong>' + esc(subject) + '</strong></p>' : '')
      + (text ? '<div style="white-space:pre-wrap;word-break:break-word;border:1px solid var(--border);border-radius:12px;padding:12px 14px;background:var(--surface-2);margin:10px 0">' + esc(text) + '</div>' : '<p class="muted">' + esc(t('emailDraftUnavailable')) + '</p>')
      + '<p class="muted">' + esc(t('blcDraftReadonly')) + '</p>'
      + '<button class="btn btn-outline btn-sm" id="blc-draft-queue">' + esc(t('blcViewQueue')) + '</button></div>';
    await loadBlcQueue();
    const qb = $('#blc-draft-queue');
    if (qb) qb.addEventListener('click', () => {
      const q = $('#blc-previews'); if (!q) return;
      q.scrollIntoView({block: 'start'});
      if (r.token) highlightPreviewToken(String(r.token));
    });
    toast(t('blcDraftReady'));
  } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
  if (btn) { btn.disabled = false; btn.textContent = btn.id === 'blc-draft-btn' ? t('blcDraftReply') : t('blcDraftReplyTo'); }
}
async function loadBlcNotices() {
  const box = $('#blc-notices'); if (!box) return;
  if (!blcState.accountId) { box.innerHTML = ckEmpty('bell', t('blcNoAccount'), '', 'blue'); return; }
  box.innerHTML = '<p class="muted">' + esc(t('blcSyncing')) + '</p>';
  try {
    const d = await api('/api/blc/notices?account_id=' + blcState.accountId);
    const list = d.notices || [];
    box.innerHTML = list.length ? list.map((n) => '<div class="crd-row">' + ckTile('bell', 'blue') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(n.title || '') + '</div><div class="crd-row-s">'
      + esc(n.course_name || '') + (n.posted_at ? ' · ' + esc(fmtDate(n.posted_at)) : '') + '</div>'
      + (n.body ? '<div style="white-space:pre-wrap;word-break:break-word;margin-top:6px">' + esc(n.body) + '</div>' : '')
      + (n.url ? '<p style="margin-top:6px"><a href="' + esc(n.url) + '" target="_blank" rel="noopener">' + esc(t('blcOpenBlc')) + '</a></p>' : '')
      + '</div></div>').join('')
      : ckEmpty('bell', t('blcNoNotices'), '', 'blue');
  } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
}
async function loadEmailPreviews() {
  const box = $('#em-previews'); if (!box) return;
  try {
    const d = await api('/api/email/previews');
    emailPreviewsCache = {pending: d.previews || [], sent: d.sent || []};
    const list = emailPreviewsCache.pending;
    let html = list.length ? list.map((p) => isBlcKind(p.kind) ? blcPreviewCardHtml(p) : previewCardHtml(p)).join('') : ckEmpty('bell', t('emailPendingNone'), '', 'amber');
    if (emailPreviewsCache.sent.length) {
      html += '<h4 style="margin-top:16px">' + esc(t('emailSentList')) + '</h4>' + emailPreviewsCache.sent.map((s) => sentPreviewHtml(s)).join('');
    }
    box.innerHTML = html;
    bindPreviewButtons(box);
    bindAssignmentCardButtons(box);
    bindTeacherTaskButtons(box);
    blcBindQueueButtons(box);
  } catch (e) { box.innerHTML = '<p class="muted">' + esc(e.message) + '</p>'; }
}
async function loadEmailRules() {
  const box = $('#em-rules'); if (!box) return;
  try {
    const d = await api('/api/email/rules');
    const list = d.rules || [];
    box.innerHTML = list.length ? list.map((r) => '<div class="crd-row">' + ckTile('sliders', 'slate') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(r.name) + '</div><div class="crd-row-s">'
      + [r.match_sender ? ('from: ' + r.match_sender) : '', r.match_subject ? ('subject: ' + r.match_subject) : '', r.match_body ? ('text: ' + r.match_body) : ''].filter(Boolean).join(' · ')
      + ' → ' + esc(emailRuleActionLabel(r.action)) + '</div></div><div class="crd-row-side"><button class="btn btn-ghost btn-sm" data-em-rule-del="' + r.id + '">✕</button></div></div>').join('')
      : ckEmpty('sliders', t('emailRuleNone'), '<button type="button" class="btn btn-primary btn-sm" id="em-rule-cta">' + esc(t('emailRuleAdd')) + '</button>', 'slate');
    const ruleCta = $('#em-rule-cta');
    if (ruleCta) ruleCta.addEventListener('click', () => { const n = $('#em-rule-name'); if (n) { n.focus(); n.scrollIntoView({block: 'center'}); } });
    $$('[data-em-rule-del]', box).forEach((b) => b.addEventListener('click', async () => {
      try { await ensureCsrf(); await api('/api/email/rules/delete', {method: 'POST', body: JSON.stringify({rule_id: Number(b.getAttribute('data-em-rule-del'))})}); renderEmail(); }
      catch (e) { toast(e.message); }
    }));
  } catch (e) { box.innerHTML = '<p class="muted">' + esc(e.message) + '</p>'; }
}
async function loadEmailMain() {
  const box = $('#em-main'); if (!box) return;
  if (!emailState.accountId) {
    box.innerHTML = ckEmpty('mail', t('emailSub'), '<button type="button" class="btn btn-primary" id="em-connect-cta">' + esc(t('emailConnectBtn')) + '</button>', 'blue');
    const cta = $('#em-connect-cta');
    if (cta) cta.addEventListener('click', () => { const a = $('#em-address'); if (a) { a.focus(); a.scrollIntoView({block: 'center'}); } });
    return;
  }
  if (emailState.msgId) { await loadEmailMessage(box); return; }
  box.innerHTML = '<p class="muted">' + esc(t('emailSyncing')) + '</p>';
  try {
    const d = await api('/api/email/inbox?account_id=' + emailState.accountId);
    const list = d.messages || [];
    // Refresh the queue cache so inbox status chips never show stale states.
    try { const pv = await api('/api/email/previews'); emailPreviewsCache = {pending: pv.previews || [], sent: pv.sent || []}; } catch (e) { /* cache keeps its last value */ }
    let html = '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px">'
      + '<button class="btn btn-primary btn-sm" id="em-sync-btn">' + esc(t('emailSync')) + '</button>'
      + '<button class="btn btn-outline btn-sm" id="em-compose-btn">' + esc(t('emailCompose')) + '</button></div>'
      + '<div id="em-compose" hidden></div>';
    html += list.length ? list.map((m) => '<div class="crd-row">' + ckTile('mail', 'blue') + '<div class="crd-row-main"><div class="crd-row-t"><a href="javascript:void(0)" data-em-msg="' + m.id + '">' + esc(m.subject || '') + '</a></div><div class="crd-row-s">'
      + esc(m.sender || '') + ' · ' + esc(m.received_at || '') + '</div><div class="crd-chips">' + ckChip(emailTriageLabel(m.triage), 'info') + (m.starred ? ckChip('★', 'warn') : '') + emailAssignmentStatusHtml(m.id) + '</div><div class="crd-row-s">' + esc(m.snippet || '') + '</div></div></div>').join('')
      : ckEmpty('mail', t('emailNoMail'), '', 'blue');
    box.innerHTML = html;
    $('#em-sync-btn').addEventListener('click', () => syncEmailNow(emailState.accountId, $('#em-sync-btn')));
    $('#em-compose-btn').addEventListener('click', () => showEmailCompose({to: '', subject: '', body: ''}));
    $$('[data-em-msg]', box).forEach((a) => a.addEventListener('click', () => { emailState.msgId = Number(a.getAttribute('data-em-msg')); loadEmailMain(); }));
  } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
}
async function loadEmailMessage(box) {
  box.innerHTML = '<p class="muted">' + esc(t('emailSyncing')) + '</p>';
  try {
    const d = await api('/api/email/message?id=' + emailState.msgId);
    const m = d.message;
    let html = '<button class="btn btn-ghost btn-sm" id="em-back">← ' + esc(t('emailBack')) + '</button>'
      + '<h3 style="margin-top:12px">' + esc(m.subject || '') + '</h3>'
      + '<p class="muted">' + esc(m.sender || '') + ' · ' + esc(m.received_at || '') + '</p>'
      + '<p>' + ckChip(emailTriageLabel(m.triage), 'info') + ' <span id="em-assign-status">' + emailAssignmentStatusHtml(m.id) + '</span></p>'
      + (m.triage_reason ? '<p class="muted">✦ ' + esc(m.triage_reason) + '</p>' : '')
      + '<div class="em-body" style="white-space:pre-wrap;word-break:break-word">' + esc(m.body || '') + '</div>'
      + emailAttachmentsHtml(m)
      + '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:16px">'
      + '<button class="btn btn-primary btn-sm" id="em-reply-btn">' + esc(t('emailReply')) + '</button>'
      + '<button class="btn btn-outline btn-sm" id="em-star-btn">' + (m.starred ? '★' : '☆') + '</button>'
      + (emailReadableAttachment(m.attachments) ? '<button class="btn btn-outline btn-sm" id="em-make-assignment-btn">' + esc(t('emailMakeAssignment')) + '</button>' : '') + '</div>'
      + '<div id="em-make-assignment-msg" style="margin-top:12px"></div>'
      + '<div id="em-compose" style="margin-top:16px"></div>';
    box.innerHTML = '<div class="em-view">' + html + '</div>';
    $('#em-back').addEventListener('click', () => { emailState.msgId = null; loadEmailMain(); });
    $('#em-star-btn').addEventListener('click', async () => {
      try { await ensureCsrf(); await api('/api/email/star', {method: 'POST', body: JSON.stringify({message_id: m.id, starred: !m.starred})}); loadEmailMain(); }
      catch (e) { toast(e.message); }
    });
    $('#em-reply-btn').addEventListener('click', async () => {
      try { const r = await api('/api/email/draft-reply', {method: 'POST', body: JSON.stringify({message_id: m.id})}); showEmailCompose(r.draft); }
      catch (e) { toast(e.message); }
    });
    const mkBtn = $('#em-make-assignment-btn');
    if (mkBtn) mkBtn.addEventListener('click', async () => {
      const msgBox = $('#em-make-assignment-msg');
      mkBtn.disabled = true; mkBtn.textContent = t('emailMakingAssignment');
      msgBox.innerHTML = '';
      try {
        const r = await postMakeAssignment(m.id);
        if (r.ok) {
          toast(t('emailAssignReady'));
          await loadEmailPreviews();
          const st = $('#em-assign-status'); if (st) st.innerHTML = emailAssignmentStatusHtml(m.id);
          const tok = r.data.preview_token;
          if (tok) { const q = $('#em-previews'); if (q) q.scrollIntoView({block: 'start'}); highlightPreviewToken(String(tok)); }
        } else if (r.data && r.data.kind === 'assignment_failed' && r.data.preview_token) {
          /* Plain reason + a link to the failure queue item (no bare error). */
          msgBox.innerHTML = '<div class="error-box">' + esc(r.data.error || t('emailAssignFailed')) + '</div>'
            + '<button type="button" class="btn btn-outline btn-sm" data-goto-queue="' + esc(r.data.preview_token) + '">' + esc(t('emailViewQueue')) + '</button>';
          await loadEmailPreviews();
          const gb = msgBox.querySelector('[data-goto-queue]');
          if (gb) gb.addEventListener('click', () => { const q = $('#em-previews'); if (q) q.scrollIntoView({block: 'start'}); highlightPreviewToken(gb.getAttribute('data-goto-queue')); });
        } else {
          msgBox.innerHTML = '<div class="error-box">' + esc((r.data && r.data.error) || t('errorGeneric')) + '</div>';
        }
      } catch (e) { msgBox.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
      mkBtn.disabled = false; mkBtn.textContent = t('emailMakeAssignment');
    });
  } catch (e) { box.innerHTML = '<div class="error-box">' + esc(e.message) + '</div>'; }
}
function showEmailCompose(draft) {
  const box = $('#em-compose'); if (!box) return;
  box.hidden = false;
  box.classList.add('em-compose');
  box.innerHTML = '<div class="field"><label for="em-c-to">' + esc(t('emailTo')) + '</label><input id="em-c-to" type="email" value="' + esc(draft.to || '') + '"></div>'
    + '<div class="field"><label for="em-c-subject">' + esc(t('emailSubject')) + '</label><input id="em-c-subject" value="' + esc(draft.subject || '') + '"></div>'
    + '<div class="field"><label for="em-c-body">' + esc(t('emailBody')) + '</label><textarea id="em-c-body" rows="6">' + esc(draft.body || '') + '</textarea></div>'
    + '<div class="field"><label for="em-c-files">' + esc(t('emailComposeAttach')) + '</label><input id="em-c-files" type="file" multiple accept=".pdf,.docx,.txt,.md"><p class="muted" id="em-c-files-list"></p></div>'
    + '<p class="muted">' + esc(t('emailSendNote')) + '</p>'
    + '<div class="error-box" id="em-c-err" hidden></div><div id="em-c-preview"></div>'
    + '<button class="btn btn-primary" id="em-c-make">' + esc(t('emailMakePreview')) + '</button>';
  const filesInput = $('#em-c-files');
  if (filesInput) filesInput.addEventListener('change', () => {
    const names = Array.from(filesInput.files || []).map((f) => f.name);
    const list = $('#em-c-files-list');
    if (list) list.textContent = names.join(', ');
  });
  $('#em-c-make').addEventListener('click', async () => {
    const errBox = $('#em-c-err'); errBox.hidden = true;
    try {
      await ensureCsrf();
      const files = filesInput ? Array.from(filesInput.files || []) : [];
      let d;
      if (files.length) {
        /* Multipart: fields to/subject/body/account_id + files[] — the
           preview echoes the file names so they show before approval. */
        const fd = new FormData();
        fd.append('account_id', String(emailState.accountId || ''));
        fd.append('to', $('#em-c-to').value);
        fd.append('subject', $('#em-c-subject').value);
        fd.append('body', $('#em-c-body').value);
        files.forEach((f) => fd.append('files', f));
        d = await apiForm('/api/email/create-send-preview', fd);
      } else {
        d = await api('/api/email/create-send-preview', {method: 'POST', body: JSON.stringify({
          account_id: emailState.accountId, to: $('#em-c-to').value,
          subject: $('#em-c-subject').value, body: $('#em-c-body').value})});
      }
      const pv = $('#em-c-preview');
      pv.innerHTML = previewCardHtml(d.preview);
      bindPreviewButtons(pv);
      bindAssignmentCardButtons(pv);
      bindTeacherTaskButtons(pv);
      await loadEmailPreviews();
    } catch (e) { errBox.hidden = false; errBox.textContent = e.message; }
  });
}
async function renderSettings() {
  const view = $('#view');
  const prof = await api('/api/profile');
  view.innerHTML =
    '<div class="st-page"><div class="page-head"><h1>' + esc(t('settings')) + '</h1></div>'
    + '<div class="st-hero"><div class="st-hero-ava">' + (prof.photo_url ? '<img src="' + esc(prof.photo_url) + '" alt="">' : esc((prof.name || '?').charAt(0).toUpperCase())) + '</div><div class="st-hero-info"><strong>' + esc(prof.name || '') + '</strong><span>' + esc(prof.email || '') + '</span></div><a class="btn btn-outline btn-sm" href="#/profile">' + esc(t('viewProfile')) + '</a></div>'
    + '<section class="crd st-card st-prefs">' + ckHead('settings', t('language') + ' / ' + t('theme') + ' / ' + t('location'), null, null, 'blue') + '<div class="crd-body"><div class="settings-msg"></div>'
    + '<form id="settings-form">'
    + '<div class="st-grid-2">'
    + '<div class="field"><label for="set-lang">' + esc(t('language')) + '</label><select id="set-lang"><option value="bn"' + (prof.lang === 'bn' ? ' selected' : '') + '>বাংলা</option><option value="en"' + (prof.lang === 'en' ? ' selected' : '') + '>English</option></select></div>'
    + '<div class="field"><label for="set-theme">' + esc(t('theme')) + '</label><select id="set-theme"><option value="light"' + (prof.theme === 'light' ? ' selected' : '') + '>' + esc(t('themeLight')) + '</option><option value="dark"' + (prof.theme === 'dark' ? ' selected' : '') + '>' + esc(t('themeDark')) + '</option></select></div>'
    + '</div>'
    + '<div class="st-loc-row"><label class="switch" style="display:flex;width:100%;margin-bottom:14px"><input type="checkbox" id="set-location"' + (prof.location_enabled ? ' checked' : '') + '><span class="switch-track" aria-hidden="true"></span><span class="switch-label"><strong>' + esc(t('locationOn')) + '</strong><br><small>' + esc(t('locationHint')) + '</small></span></label></div>'
    + '<button class="btn btn-primary" type="submit">' + esc(t('saveSettings')) + '</button></form></div></section>'
    + '<section class="crd st-card st-notif">' + ckHead('bell', t('notifications'), null, null, 'amber') + '<div class="crd-body">' + notifPermHtml() + '</div></section>'
    + '<section class="crd st-card st-export">' + ckHead('download', t('dataExport'), t('exportHint'), null, 'green') + '<div class="crd-foot">'
    + '<a class="btn btn-primary" href="/api/export" download>⬇ ' + esc(t('exportBtn')) + '</a></div></section>'
    + '<section class="crd st-card st-phase2">' + ckHead('info', t('phase2Title'), t('notBuiltNote'), null, 'slate') + '<div class="crd-body">'
    + '<div class="row-actions"><button class="btn btn-sm btn-outline" disabled style="opacity:.6;cursor:not-allowed">' + esc(t('emailAuto')) + ' <span class="badge badge-phase2">' + (LANG === 'bn' ? 'শীঘ্রই আসছে' : 'Coming soon') + '</span></button>'
    + '<button class="btn btn-sm btn-outline" disabled style="opacity:.6;cursor:not-allowed">' + esc(t('calSync')) + ' <span class="badge badge-phase2">' + (LANG === 'bn' ? 'শীঘ্রই আসছে' : 'Coming soon') + '</span></button>'
    + '<button class="btn btn-sm btn-outline" disabled style="opacity:.6;cursor:not-allowed">' + esc(t('payments')) + ' <span class="badge badge-phase2">' + (LANG === 'bn' ? 'শীঘ্রই আসছে' : 'Coming soon') + '</span></button></div></div></section>'
    + '<section class="crd st-card st-danger">' + ckHead('trash', t('deleteAccount'), t('deleteHint'), null, 'rose') + '<div class="crd-foot">'
    + '<button class="btn btn-danger" id="delete-account-btn">' + esc(t('deleteBtn')) + '</button></div></section>'
    + '<div class="st-logout"><button class="btn btn-outline" id="logout-btn">🚪 ' + esc(t('logout')) + '</button></div></div>';
  $('#settings-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const lang = $('#set-lang').value, theme = $('#set-theme').value, loc = $('#set-location').checked;
    try {
      await ensureCsrf();
      await api('/api/settings', {method: 'PUT', body: JSON.stringify({lang, theme, location_enabled: loc})});
      LANG = lang; localStorage.setItem('shuvro-lang', LANG);
      THEME = theme; applyTheme(); applyI18n();
      showError($('.settings-msg'), '');
      $('.settings-msg').innerHTML = '<div class="success-box">' + esc(t('settingsSaved')) + '</div>';
    } catch (err) { showError($('.settings-msg'), err.message); }
  });
  bindNotifPerm(view);
  if (window.AIVERSE) window.AIVERSE.mountSettings(view); // picture-password card (aiverse.js)
  $('#logout-btn').addEventListener('click', doLogout);
  $('#delete-account-btn').addEventListener('click', () => {
    openModal('<h2>' + esc(t('deleteAccount')) + '</h2><p class="muted">' + esc(t('confirmDeleteAccount')) + '</p><div class="modal-error"></div>'
      + '<div class="field"><label for="del-password">' + esc(t('password')) + '</label><input id="del-password" type="password" autocomplete="current-password"></div>'
      + '<button class="btn btn-danger" id="del-confirm">' + esc(t('deleteBtn')) + '</button> <button class="btn btn-ghost" id="del-cancel">' + esc(t('cancel')) + '</button>');
    $('#del-cancel').addEventListener('click', closeModal);
    $('#del-confirm').addEventListener('click', async () => {
      try {
        await ensureCsrf();
        await api('/api/account', {method: 'DELETE', body: JSON.stringify({password: $('#del-password').value})});
        currentUser = null; closeModal(); location.hash = '#/register';
      } catch (err) { showError($('.modal-error'), err.message); }
    });
  });
}

/* ================= Audit ================= */
/* Human labels for audit actions (snake_case -> Bengali + icon + category pill). */
const AUDIT_LABELS = {
  login: ['🔐', 'লগইন', 'অ্যাকাউন্ট'],
  register: ['🆕', 'রেজিস্টার', 'অ্যাকাউন্ট'],
  ai_chat: ['💬', 'AI চ্যাট', 'AI'],
  ai_approve: ['✅', 'AI অনুমোদন', 'AI'],
  ai_reject: ['✖️', 'AI বাতিল', 'AI'],
  block_user: ['🚫', 'ব্যবহারকারী ব্লক', 'সামাজিক'],
  email_connect: ['✉️', 'ইমেইল কানেক্ট', 'ইমেইল'],
  email_disconnect: ['✉️', 'ইমেইল বিচ্ছিন্ন', 'ইমেইল'],
  email_send: ['📤', 'ইমেইল পাঠানো', 'ইমেইল'],
  email_sync: ['🔄', 'ইমেইল সিঙ্ক', 'ইমেইল'],
  friend_accept: ['🤝', 'বন্ধুত্ব গ্রহণ', 'সামাজিক'],
  friend_request: ['👋', 'বন্ধুত্বের অনুরোধ', 'সামাজিক'],
  group_create: ['👥', 'গ্রুপ তৈরি', 'সামাজিক'],
  report: ['⚠️', 'রিপোর্ট', 'সামাজিক'],
  scheduler_run: ['⏰', 'শিডিউল চালানো', 'অটোমেশন'],
  scheduler_job_create: ['⏰', 'শিডিউল কাজ তৈরি', 'অটোমেশন'],
  storage_upload: ['📁', 'ফাইল আপলোড', 'ফাইল'],
  people_log_create: ['📝', 'লগ তৈরি', 'সামাজিক']
};
function auditLabel(action) {
  const a = String(action || '');
  if (AUDIT_LABELS[a]) return AUDIT_LABELS[a];
  const prefix = a.split('_')[0];
  const cat = {ai: 'AI', email: 'ইমেইল', friend: 'সামাজিক', group: 'সামাজিক', storage: 'ফাইল', scheduler: 'অটোমেশন', automation: 'অটোমেশন', admission: 'ভর্তি', login: 'অ্যাকাউন্ট', register: 'অ্যাকাউন্ট'}[prefix] || 'সিস্টেম';
  const label = a.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()) || '—';
  return ['📋', label, cat];
}
function auditDetailShort(detail) {
  const d = String(detail || '');
  // 32-char hex hash filenames (e.g. storage uploads) -> short readable name
  const short = d.replace(/\b([0-9a-f]{8})[0-9a-f]{24,}(\.[A-Za-z0-9]+)?\b/g, (m, head, ext) => head + '…' + (ext || ''));
  return short.length > 80 ? short.slice(0, 80) + '…' : short;
}
async function renderAudit() {
  const view = $('#view');
  const log = await api('/api/audit');
  const list = Array.isArray(log) ? log : (log.audit || log.entries || []);
  /* ui-redesign: category keys + chip kinds for the premium treatment. */
  const AUDIT_CAT_KEY = {'AI': 'ai', 'ইমেইল': 'email', 'সামাজিক': 'social', 'অটোমেশন': 'auto', 'ফাইল': 'file', 'অ্যাকাউন্ট': 'account'};
  const AUDIT_CHIP = {ai: 'info', email: 'info', social: 'ok', auto: 'warn', file: 'neutral', account: 'neutral', system: 'neutral'};
  const catKey = (x) => AUDIT_CAT_KEY[auditLabel(x.action)[2]] || 'system';
  const todayStr = new Date().toLocaleDateString('en-CA'); /* local YYYY-MM-DD */
  const todayN = list.filter((x) => String(x.created_at || '').slice(0, 10) === todayStr).length;
  const catsN = new Set(list.map((x) => auditLabel(x.action)[2])).size;
  const catOpts = Array.from(new Set(list.map((x) => auditLabel(x.action)[2])));
  view.innerHTML =
    '<div class="page-head"><h1>' + esc(t('audit')) + '</h1><p>' + esc(t('auditSub')) + '</p></div>'
    + '<div class="crd-stats audit-stats">' + ckStat(list.length, LANG === 'bn' ? 'মোট রেকর্ড' : 'Total records', LANG === 'bn' ? 'bn' : 'en')
    + ckStat(todayN, LANG === 'bn' ? 'আজ' : 'Today', LANG === 'bn' ? 'bn' : 'en')
    + ckStat(catsN, LANG === 'bn' ? 'ক্যাটাগরি' : 'Categories', LANG === 'bn' ? 'bn' : 'en') + '</div>'
    + '<section class="crd audit-page">' + ckHead('list', t('audit'), null, list.length, 'slate') + '<div class="crd-body"><div class="form-row" style="margin-bottom:14px">'
    + '<input type="search" id="audit-q" placeholder="' + (LANG === 'bn' ? 'অ্যাকশন বা বিবরণ খুঁজুন…' : 'Search action or detail…') + '" aria-label="' + (LANG === 'bn' ? 'খুঁজুন' : 'Search') + '" style="flex:1 1 220px">'
    + '<select id="audit-cat" aria-label="' + (LANG === 'bn' ? 'ক্যাটাগরি' : 'Category') + '" style="flex:0 0 auto"><option value="">' + (LANG === 'bn' ? 'সব ক্যাটাগরি' : 'All categories') + '</option>'
    + catOpts.map((c) => '<option value="' + esc(c) + '">' + esc(c) + '</option>').join('') + '</select>'
    + '<input type="date" id="audit-date" aria-label="' + (LANG === 'bn' ? 'তারিখ' : 'Date') + '" style="flex:0 0 auto"></div>'
    + '<div id="audit-body"></div>'
    + '<p class="muted audit-count" id="audit-count" style="margin-top:12px"></p></div></section>';
  const paint = () => {
    const q = ($('#audit-q').value || '').trim().toLowerCase();
    const d = $('#audit-date').value || '';
    const c = $('#audit-cat').value || '';
    const rows = list.filter((x) => {
      const lbl = auditLabel(x.action);
      const hay = ((x.action || '') + ' ' + lbl[1] + ' ' + (x.detail || '')).toLowerCase();
      if (q && !hay.includes(q)) return false;
      if (d && String(x.created_at || '').slice(0, 10) !== d) return false;
      if (c && lbl[2] !== c) return false;
      return true;
    });
    $('#audit-body').innerHTML = rows.length ? rows.map((x) => {
      const lbl = auditLabel(x.action);
      const k = catKey(x);
      return '<div class="crd-row audit-row" data-cat="' + k + '">' + ckEmojiTile(lbl[0], 'slate')
        + '<div class="crd-row-main"><div class="crd-row-t">' + esc(lbl[1]) + '</div><div class="crd-row-s">' + esc(fmtDate(x.created_at)) + (x.detail ? ' · ' + esc(auditDetailShort(x.detail)) : '') + '</div></div>'
        + '<div class="crd-row-side">' + ckChip(lbl[2], AUDIT_CHIP[k] || 'neutral') + '</div></div>';
    }).join('') : ckEmpty('list', t('noHistory'), '', 'slate');
    $('#audit-count').textContent = (LANG === 'bn' ? 'দেখাচ্ছে: ' : 'Showing: ') + rows.length + ' / ' + list.length;
  };
  $('#audit-q').addEventListener('input', paint);
  $('#audit-date').addEventListener('change', paint);
  $('#audit-cat').addEventListener('change', paint);
  paint();
}

/* ================= Features (633 blueprint, honest) ================= */
const FEATURE_CATS = [
  {key: 'catAccount', p1: ['Register & log in with email', 'Profile photo & cover upload', 'Bio editing', 'Language Bengali / English', 'Light & dark theme', 'Location on/off toggle', 'Download your own data (JSON)', 'Delete your own account', 'Block a user', 'Report a post or user', 'PIN lock for sensitive actions', 'Login history & privacy audit'], p2: ['Two-factor login', 'Profile verification badge', 'Import contacts']},
  {key: 'catSocial', p1: ['Create, edit & delete posts', 'Photo posts (up to 5 MB)', 'Audience: public / friends / only me', 'Like & unlike', 'Comments', 'Save posts', 'Friend requests: send / accept / decline', 'Create & join groups', 'Group posts', 'One-to-one messages', 'Video upload (up to 100 MB) & watch', 'Post scheduler (draft + post now)', 'Story drafts', 'Post analytics from your own data'], p2: ['Live video calls', 'Stories that expire in 24h', 'Marketplace', 'Events & invitations', 'Page & business profiles']},
  {key: 'catAi', p1: ['Chat in Bengali & English', 'Bangladesh places (192-place database)', 'Emergency & service numbers (verified only)', 'Weather via Open-Meteo', 'Wikipedia answers with source links', 'Reminders with preview & approve', 'Expense tracking with preview & approve', 'Assignment outline drafts', 'Bengali ↔ English translation drafts', 'Calculator & date/time answers', 'Full audit log of AI actions', 'AI intents in all 24 app modules', 'Voice input (browser speech recognition)', 'Voice notes to tasks', 'AI settings & conversation history', 'Small local intent model (trained on real Bengali/English examples)', 'Background scheduler: scheduled posts, reminders & digests while the server runs'], p2: ['Email automation', 'Calendar sync', 'Smart scheduling suggestions']},
  {key: 'catDaily', p1: ['Reminders (add / done / delete)', 'Expenses (add / 30-day total)', 'Dashboard: tasks today & spending', 'Search people by name', 'Calendar events & free-slot finder', 'To-do lists, habits & streaks, Pomodoro', 'Budgets, bills & savings goals', 'Health logs & BMI', 'Grocery lists & meal planner', 'Flashcards & study planner', 'CV builder & job tracker', 'Mood journal & gratitude', 'Internal mail between app users', 'Notes, document drafts & file vault', 'Government document checklist tracker'], p2: ['Smart-home control', 'Live price comparison', 'Doctor appointment booking']},
  {key: 'catSafety', p1: ['Preview before any AI action is sent', 'AI whitelist: groups only with your switch on', 'Session login & CSRF protection', 'No invented phone numbers or locations', '“Don’t know” instead of guessing', 'Audit log you can read any time', 'Emergency contacts & one-tap call links (verified numbers only)'], p2: ['End-to-end encrypted messages', 'Login alerts', 'Data export in more formats']},
  {key: 'catFuture', p1: ['Student tools: citations, admission & scholarship trackers, mess bill splitter', 'All-people trackers 601–630: farmer, driver, shopkeeper, homemaker, elderly, expatriate, garment worker & more', 'Disaster help: checklist, verified emergency numbers, shelters'], p2: ['Payments & bills', 'Ride booking', 'Food ordering', 'Job board', 'Online classes', 'Doctor appointments']}
];
async function renderFeatures() {
  const view = $('#view');
  let p1 = 0, p2 = 0;
  FEATURE_CATS.forEach((c) => { p1 += c.p1.length; p2 += c.p2.length; });
  const soon = LANG === 'bn' ? 'শীঘ্রই আসছে' : 'Coming soon';
  const CAT_ICONS = {catAccount: ['user', 'slate'], catSocial: ['users', 'blue'], catAi: ['spark', 'blue'], catDaily: ['calendar', 'green'], catSafety: ['shield', 'rose'], catFuture: ['star', 'amber']};
  view.innerHTML =
    '<div class="page-head"><h1>' + esc(t('features')) + '</h1><p>' + esc(t('featuresSub')) + '</p></div>'
    + '<section class="crd feat-hero">' + ckHead('checkCircle', t('workingNow'), null, '633 / 633', 'green') + '<div class="crd-body"><p><span class="badge badge-phase1">' + esc(t('workingNow')) + ': 633 / 633</span> <span class="badge badge-phase2">' + esc(t('partialTitle')) + ': 39</span></p>'
    + '<div class="crd-stats">' + ckStat(633, LANG === 'bn' ? 'মোট ফিচার' : 'Total features', LANG === 'bn' ? 'bn' : 'en')
    + ckStat(594, esc(t('fullyWorking')), LANG === 'bn' ? 'bn' : 'en')
    + ckStat(39, esc(t('partialBadge')), LANG === 'bn' ? 'bn' : 'en') + '</div>'
    + ckBar(94, '') + '<p class="muted feat-bar-label"><b>594 / 633</b> ' + esc(t('fullyWorking')) + ' · 39 ' + esc(t('partialBadge')) + '</p>'
    + '<p>' + esc(t('featureCount')) + ' — ' + esc(t('workingNow')) + ' 633 (594 ' + esc(t('fullyWorking')) + ' + 39 ' + esc(t('partialBadge')) + ').</p>'
    + '<p class="muted" style="margin-bottom:0">' + esc(t('featuresNote')) + '</p></div></section>'
    + '<div class="crd">' + ckHead('info', t('aiWhitelistTitle'), null, null, 'blue') + '<div class="crd-body"><p style="margin:0">' + esc(t('aiWhitelistText')) + '</p></div></div>'
    + '<div class="crd feat-search">' + ckHead('search', t('searchFeatures'), null, null, 'slate') + '<div class="crd-body"><input type="search" id="feat-q" placeholder="' + (LANG === 'bn' ? 'ফিচার খুঁজুন… যেমন: রিমাইন্ডার, ভিডিও' : 'Search features… e.g. reminder, video') + '" aria-label="' + (LANG === 'bn' ? 'ফিচার খুঁজুন' : 'Search features') + '" style="width:100%"><p class="muted" id="feat-count" style="margin:10px 0 0"></p>'
    + '<div class="feat-jumps">' + FEATURE_CATS.map((c, i) => '<button type="button" class="feat-jump" data-target="feat-cat-' + i + '">' + esc(t(c.key)) + '</button>').join('') + '</div></div></div>'
    + '<div id="feat-list">'
    + FEATURE_CATS.map((c, ci) => {
      const ic = CAT_ICONS[c.key] || ['grid', 'slate'];
      return '<section class="crd feature-cat" id="feat-cat-' + ci + '">' + ckHead(ic[0], t(c.key), null, c.p1.length + c.p2.length, ic[1]) + '<div class="crd-body">'
      + (c.p1.length ? '<h3><span class="badge badge-phase1">' + esc(t('phase1Working')) + '</span></h3><div class="feat-group">' + c.p1.map((f) => '<div class="crd-row feat-row">' + ckTile('check', 'green') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(f) + '</div></div></div>').join('') + '</div>' : '')
      + (c.p2.length ? '<h3><span class="badge badge-phase2">' + esc(t('phase2Planned')) + '</span></h3><div class="feat-group phase2-row">' + c.p2.map((f) => '<div class="crd-row feat-row">' + ckTile(null, 'slate', '○') + '<div class="crd-row-main"><div class="crd-row-t">' + esc(f) + ' <span class="badge badge-phase2">' + esc(t('phase2Badge')) + '</span></div></div></div>').join('') + '</div>' : '')
      + '</div></section>';
    }).join('')
    + '</div><div id="feat-none" hidden>' + ckEmpty('search', t('noResults'), '', 'slate') + '</div>'
    + '<section class="crd feat-partial">' + ckHead('info', t('partialTitle'), null, '33', 'amber') + '<div class="crd-body"><p class="muted">' + esc(t('partialText')) + '</p>'
    + '<div class="row-actions"><button class="btn btn-sm btn-outline" disabled style="opacity:.6;cursor:not-allowed">' + esc(t('emailAuto')) + ' <span class="badge badge-phase2">' + soon + '</span></button>'
    + '<button class="btn btn-sm btn-outline" disabled style="opacity:.6;cursor:not-allowed">' + esc(t('calSync')) + ' <span class="badge badge-phase2">' + soon + '</span></button>'
    + '<button class="btn btn-sm btn-outline" disabled style="opacity:.6;cursor:not-allowed">' + esc(t('payments')) + ' <span class="badge badge-phase2">' + soon + '</span></button></div></div></section>';
  // client-side filter over the feature list (no backend)
  const total = p1 + p2;
  const applyFilter = () => {
    const q = ($('#feat-q').value || '').trim().toLowerCase();
    let shown = 0;
    $$('.feature-cat').forEach((sec) => {
      let secShown = 0;
      $$('.feat-row', sec).forEach((row) => {
        const hit = !q || row.textContent.toLowerCase().includes(q);
        row.style.display = hit ? '' : 'none';
        if (hit) { shown++; secShown++; }
      });
      sec.style.display = secShown ? '' : 'none';
      $$('.feat-group', sec).forEach((g) => { g.style.display = Array.from(g.querySelectorAll('.feat-row')).some((r) => r.style.display !== 'none') ? '' : 'none'; });
      $$('.crd-body > h3', sec).forEach((h) => { const g = h.nextElementSibling; h.style.display = (g && g.style.display !== 'none') ? '' : 'none'; });
    });
    $('#feat-none').hidden = shown > 0;
    $('#feat-count').textContent = (LANG === 'bn' ? 'দেখাচ্ছে: ' : 'Showing: ') + shown + ' / ' + total;
  };
  $('#feat-q').addEventListener('input', applyFilter);
  /* ui-redesign: category jump chips scroll to the section (no hash change). */
  $$('.feat-jump').forEach((b) => b.addEventListener('click', () => {
    const el = document.getElementById(b.getAttribute('data-target'));
    if (el) el.scrollIntoView({behavior: 'smooth', block: 'start'});
  }));
  applyFilter();
}

/* ================= Notification center (demo-eve) =================
   Three honest channels while the app is open: desktop Notification
   API (after permission), the in-app bell, and topic voice lines
   spoken with the user's name. Phone-screen push is impossible
   (PC localhost, no push service) and the UI says so plainly.
   Desktop alerts fire once per notification id; voice lines are
   deduped per user in localStorage and marked announced only when
   speech actually starts (tap-to-play banner otherwise). */
let notifPollTimer = null;
let notifDesktopSeeded = false;
let topicVoicePending = []; // [{id, text}]
let topicVoiceSpeaking = false;
function notifStoreKey(kind) { return 'plai-' + kind + '-' + (currentUser ? currentUser.id : 'anon'); }
function notifStoredIds(kind) {
  try { const v = JSON.parse(localStorage.getItem(notifStoreKey(kind)) || '[]'); return Array.isArray(v) ? v : []; }
  catch (e) { return []; }
}
function notifStoreIds(kind, ids) {
  try { localStorage.setItem(notifStoreKey(kind), JSON.stringify(ids.slice(-200))); } catch (e) {}
}
function notifPermState() {
  if (!('Notification' in window)) return 'unsupported';
  return Notification.permission; // granted | denied | default
}
function notifPermHtml() {
  const st = notifPermState();
  const btn = st === 'default'
    ? '<button type="button" class="btn btn-primary btn-sm" data-notif-enable>' + esc(t('notifEnable')) + '</button>'
    : '<span class="notif-perm-state">' + esc(st === 'granted' ? '✓ ' + t('notifEnabled') : st === 'denied' ? t('notifBlocked') : t('notifUnsupported')) + '</span>';
  return '<div class="notif-perm-box"><div class="notif-perm-row">' + btn + '</div>'
    + '<p class="muted notif-perm-note">' + esc(t('notifDesktopNote')) + '</p>'
    + '<p class="muted notif-perm-note">' + esc(t('notifPhoneNote')) + '</p></div>';
}
function bindNotifPerm(scope) {
  $$('[data-notif-enable]', scope || document).forEach((b) => b.addEventListener('click', async () => {
    try {
      const r = await Notification.requestPermission();
      toast(r === 'granted' ? t('notifEnabled') : t('notifBlocked'));
    } catch (e) { toast(t('notifUnsupported')); }
    $$('.notif-perm-box').forEach((box) => { box.outerHTML = notifPermHtml(); });
    bindNotifPerm(document);
  }));
}
function notifHref(n) {
  const kind = String(n.kind || '');
  if (kind === 'assignment_ready' && n.ref_token) return '#/email/preview/' + encodeURIComponent(n.ref_token);
  if (n.link) return n.link;
  if (kind.indexOf('blc') === 0) return '#/blc';
  if (/briefing|morning/.test(kind)) return '#/zerotouch';
  if (/teacher|email|mail|assignment/.test(kind)) return '#/email';
  if (/message/.test(kind)) return '#/messages';
  if (/reminder|deadline|bill|exam/.test(kind)) return '#/dashboard';
  return '#/dashboard';
}
/* Topic voice: assignment due today / exam / new teacher mail /
   new BLC item / briefing ready. A server voice_text (briefing
   refresh creates one) wins over the local template. Kinds already
   voiced by the assignment/reminder pipelines are excluded here so
   nothing is spoken twice. */
function topicVoiceText(n) {
  const kind = String(n.kind || '').toLowerCase();
  const name = userDisplayName();
  const bn = LANG === 'bn';
  const serverText = bn ? (n.voice_text_bn || n.voice_text) : (n.voice_text_en || n.voice_text);
  /* REV8: deadline_due speaks the server's topic voice line
     (assignment/exam due, with the user's name), never a generic
     reminder. Without a server line it stays with the reminder
     pipeline. */
  if (kind === 'deadline_due') {
    if (!serverText) return null;
    const txt0 = String(serverText).trim();
    return (name && txt0.indexOf(name) === -1) ? (name + ', ' + txt0) : txt0;
  }
  if (['assignment_ready', 'reminder_due', 'bill_due'].indexOf(kind) !== -1) return null;
  const hay = (kind + ' ' + (n.title || '') + ' ' + (n.body || '')).toLowerCase();
  const title = String(n.title || '').trim();
  let topic = null;
  if (/briefing|ব্রিফিং|morning_brief/.test(hay)) topic = bn ? 'আপনার আজকের ব্রিফিং তৈরি' : 'your daily briefing is ready';
  else if (/exam|পরীক্ষা|quiz|কুইজ|assessment/.test(hay)) topic = bn ? 'পরীক্ষার খবর আছে' : 'there is exam news';
  else if (kind.indexOf('blc') === 0 || /\bblc\b/.test(hay)) topic = bn ? 'BLC-তে নতুন কিছু এসেছে' : 'something new arrived in BLC';
  else if (/teacher|শিক্ষক/.test(hay) || kind.indexOf('teacher') === 0) topic = bn ? 'শিক্ষকের নতুন মেইল এসেছে' : 'a new mail from your teacher has arrived';
  else if (/assignment|অ্যাসাইনমেন্ট/.test(hay) && /today|আজ|due|জমা/.test(hay)) topic = bn ? 'আজ একটি অ্যাসাইনমেন্ট জমা দিতে হবে' : 'an assignment is due today';
  else if (serverText) topic = '';
  else return null;
  if (serverText) {
    const txt = String(serverText).trim();
    return (name && txt.indexOf(name) === -1) ? (name + ', ' + txt) : txt;
  }
  return (name ? name + ', ' : '') + topic + (title ? (bn ? ' — ' : ' — ') + title : '') + (bn ? '।' : '.');
}
function topicVoiceBannerEl() {
  let b = $('#topic-voice-banner');
  if (!b) {
    b = document.createElement('div');
    b.id = 'topic-voice-banner';
    b.className = 'reminder-voice-banner';
    b.hidden = true;
    b.innerHTML = '<span id="topic-voice-text"></span><span style="display:flex;gap:8px;flex-shrink:0"><button type="button" class="btn btn-primary btn-sm" id="topic-voice-play">' + esc(t('reminderDueListen')) + '</button><button type="button" class="btn btn-ghost btn-sm" id="topic-voice-dismiss">' + esc(t('reminderDueDismiss')) + '</button></span>';
    document.body.appendChild(b);
    $('#topic-voice-play').addEventListener('click', () => { userHasInteracted = true; speakTopicVoice(); });
    $('#topic-voice-dismiss').addEventListener('click', () => {
      const it = topicVoicePending.shift();
      if (it) { const ids = notifStoredIds('topic-voice'); ids.push(it.id); notifStoreIds('topic-voice', ids); }
      if (topicVoicePending.length) showTopicVoiceBanner(); else b.hidden = true;
    });
  }
  return b;
}
function showTopicVoiceBanner() {
  const b = topicVoiceBannerEl();
  if (!topicVoicePending.length) { b.hidden = true; return; }
  const tx = $('#topic-voice-text');
  if (tx) tx.textContent = topicVoicePending[0].text + (topicVoicePending.length > 1 ? ' (' + topicVoicePending.length + ')' : '');
  b.hidden = false;
}
function speakTopicVoice() {
  if (topicVoiceSpeaking || !topicVoicePending.length) return;
  if (!window.speechSynthesis || !userHasInteracted) { showTopicVoiceBanner(); return; }
  const item = topicVoicePending[0];
  topicVoiceSpeaking = true;
  speakText(item.text, LANG === 'bn' ? 'bn-BD' : 'en-US',
    () => {
      const ids = notifStoredIds('topic-voice');
      if (ids.indexOf(item.id) === -1) { ids.push(item.id); notifStoreIds('topic-voice', ids); }
      topicVoicePending = topicVoicePending.filter((x) => x.id !== item.id);
      showTopicVoiceBanner();
    },
    () => { topicVoiceSpeaking = false; showTopicVoiceBanner(); },
    () => { topicVoiceSpeaking = false; if (topicVoicePending.length) speakTopicVoice(); });
}
function desktopNotify(n) {
  if (notifPermState() !== 'granted') return;
  try {
    const note = new Notification(brandFull(), {
      body: [n.title, n.body].filter(Boolean).join(' — '),
      tag: 'plai-notif-' + n.id
    });
    note.onclick = () => { window.focus(); location.hash = notifHref(n); note.close(); };
  } catch (e) { /* desktop alerts are best-effort; bell + voice remain */ }
}
function processNotifications(items) {
  if (!currentUser || !Array.isArray(items)) return;
  const unread = items.filter((n) => n && !n.is_read);
  /* Desktop: seed on first poll so old unread items do not burst;
     after that, each newly-seen unread id alerts exactly once. */
  const seen = notifStoredIds('desktop-seen');
  if (!notifDesktopSeeded) {
    notifDesktopSeeded = true;
    unread.forEach((n) => { if (seen.indexOf(n.id) === -1) seen.push(n.id); });
    notifStoreIds('desktop-seen', seen);
  } else {
    let changed = false;
    unread.forEach((n) => {
      if (seen.indexOf(n.id) === -1) { seen.push(n.id); changed = true; desktopNotify(n); }
    });
    if (changed) notifStoreIds('desktop-seen', seen);
  }
  /* Voice: catch-up for unannounced topic items (incl. first load). */
  const announced = notifStoredIds('topic-voice');
  let queued = false;
  unread.slice().reverse().forEach((n) => {
    if (announced.indexOf(n.id) !== -1) return;
    if (reminderAnnouncedIds().indexOf(n.id) !== -1) return;
    if (reminderVoicePending.some((x) => x.notification_id === n.id)) return;
    if (topicVoicePending.some((x) => x.id === n.id)) return;
    const text = topicVoiceText(n);
    if (text) { topicVoicePending.push({id: n.id, text}); queued = true; }
  });
  if (queued) { showTopicVoiceBanner(); speakTopicVoice(); }
}
/* Briefing refresh (zerotouch.js) calls this: the backend creates a
   notification with voice_text fields — refresh the bell so desktop
   + topic voice fire through the one deduped pipeline. A voice_text
   returned directly in the refresh payload is queued once per day. */
window.__onBriefingReady = function (data) {
  refreshNotifCount();
  const vt = data && (LANG === 'bn' ? (data.voice_text_bn || data.voice_text) : (data.voice_text_en || data.voice_text));
  if (vt) {
    const day = (data.briefing && data.briefing.date) || new Date().toLocaleDateString('en-CA');
    processNotifications([{id: 'briefing-' + day, kind: 'briefing_ready', title: '', body: '', voice_text: vt, is_read: false}]);
  }
};
function startNotificationPoll() {
  stopNotificationPoll();
  notifPollTimer = setInterval(() => { if (currentUser) refreshNotifCount(); }, 30000);
}
function stopNotificationPoll() { if (notifPollTimer) { clearInterval(notifPollTimer); notifPollTimer = null; } }

/* ================= Header: search, language, theme, notifications ================= */
function initHeader() {
  $('#lang-toggle').addEventListener('click', async () => {
    LANG = LANG === 'bn' ? 'en' : 'bn';
    localStorage.setItem('shuvro-lang', LANG);
    applyI18n();
    if (currentUser) {
      try { await ensureCsrf(); await api('/api/settings', {method: 'PUT', body: JSON.stringify({lang: LANG})}); } catch (e) { /* local switch still applies */ }
    }
    route();
  });
  $('#theme-toggle').addEventListener('click', async () => {
    THEME = THEME === 'light' ? 'dark' : 'light';
    applyTheme();
    if (currentUser) {
      try { await ensureCsrf(); await api('/api/settings', {method: 'PUT', body: JSON.stringify({theme: THEME})}); } catch (e) { /* local switch still applies */ }
    }
  });
  $('#notif-btn').addEventListener('click', async (e) => {
    e.stopPropagation();
    const panel = $('#notif-panel');
    if (!panel.hidden) { panel.hidden = true; return; }
    panel.hidden = false;
    panel.innerHTML = '<h3>' + esc(t('notifications')) + '</h3><p class="muted">' + esc(t('loading')) + '</p>';
    try {
      const fr = await api('/api/friends/requests');
      let nt = {notifications: [], unread_count: 0};
      try { nt = await api('/api/notifications'); } catch (e) { /* feed is best-effort */ }
      const inc = fr.incoming || [];
      const notes = nt.notifications || [];
      notifCount = inc.length;
      notifUnreadCount = nt.unread_count || 0;
      $('#notif-dot').hidden = (inc.length + notifUnreadCount) === 0;
      let html = '<h3>' + esc(t('notifications')) + (notifUnreadCount ? ' <span class="badge">' + notifUnreadCount + '</span>' : '') + '</h3>' + notifPermHtml();
      if (notes.length) {
        html += notes.map((n) => {
          const href = notifHref(n);
          return '<a class="notif-item' + (n.is_read ? '' : ' notif-unread') + '" href="' + esc(href) + '" data-notif-id="' + n.id + '" data-notif-kind="' + esc(n.kind || '') + '" data-notif-token="' + esc(n.ref_token || '') + '">'
            + (n.is_read ? '' : '<span class="notif-unread-dot" aria-hidden="true"></span>')
            + '<strong>' + esc(n.title || '') + '</strong>'
            + (n.body ? '<span class="notif-body muted">' + esc(String(n.body).length > 600 ? String(n.body).slice(0, 600) + '…' : n.body).replace(/\n/g, '<br>') + '</span>' : '')
            + (n.created_at ? '<br><small class="muted">' + esc(fmtDate(n.created_at)) + '</small>' : '') + '</a>';
        }).join('');
      }
      if (inc.length) {
        html += inc.map((u) => '<a class="notif-item" href="#/friends"><strong>' + esc(u.name || '') + '</strong> — ' + esc(t('incoming')) + '</a>').join('');
      }
      if (!notes.length && !inc.length) html += '<p class="muted" style="padding:8px 12px">' + esc(t('noNotifications')) + '</p>';
      html += '<a class="notif-item" href="#/friends">' + esc(t('viewAll')) + ' →</a>';
      panel.innerHTML = html;
      bindNotifPerm(panel);
      renderNav();
      /* Clicking an assignment_ready item marks it read, then deep-links
         to the queue card in #/email (see highlightPreviewToken).
         A reminder_due item is marked read the same way, then goes to
         the dashboard reminders. */
      $$('[data-notif-id]', panel).forEach((a) => a.addEventListener('click', async (ev) => {
        ev.preventDefault();
        panel.hidden = true;
        const nid = Number(a.getAttribute('data-notif-id'));
        const tok = a.getAttribute('data-notif-token');
        const nkind = a.getAttribute('data-notif-kind');
        try { await ensureCsrf(); await api('/api/notifications/read', {method: 'POST', body: JSON.stringify({id: nid})}); } catch (e) { /* read-mark is best-effort */ }
        if (nkind === 'reminder_due') dropReminderVoice(nid);
        topicVoicePending = topicVoicePending.filter((x) => x.id !== nid); showTopicVoiceBanner();
        refreshNotifCount();
        const target = a.getAttribute('href') || '#/dashboard';
        const already = location.hash === target;
        location.hash = target;
        if (already) route();
      }));
    } catch (err) { panel.innerHTML = '<p class="muted" style="padding:8px 12px">' + esc(err.message) + '</p>'; }
  });
  document.addEventListener('click', (e) => {
    const panel = $('#notif-panel');
    if (panel && !panel.hidden && !panel.contains(e.target) && e.target.id !== 'notif-btn') panel.hidden = true;
    const sr = $('#search-results');
    if (sr && !sr.hidden && !sr.contains(e.target) && e.target.id !== 'global-search') sr.hidden = true;
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { closeModal(); const p = $('#notif-panel'); if (p) p.hidden = true; } });
  let timer = null;
  $('#global-search').addEventListener('input', () => {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const q = $('#global-search').value.trim();
      const box = $('#search-results');
      if (q.length < 1 || !currentUser) { box.hidden = true; return; }
      try {
        const res = await api('/api/users/search?q=' + encodeURIComponent(q));
        const list = Array.isArray(res) ? res : (res.users || []);
        box.innerHTML = list.length ? list.map((u) => '<a href="#/profile/' + u.id + '">' + avatarHtml(u) + '<span><strong>' + esc(u.name || '') + '</strong></span></a>').join('') : '<a href="#/friends">' + esc(t('noResults')) + '</a>';
        box.hidden = false;
      } catch (e) { box.hidden = true; }
    }, 300);
  });
}

/* ================= Init ================= */
(async function init() {
  applyTheme();
  applyI18n();
  initHeader();
  bindReactions();
  await ensureCsrf();
  await loadMe();
  if (currentUser) {
    if (currentUser.lang) { LANG = currentUser.lang; localStorage.setItem('shuvro-lang', LANG); }
    if (currentUser.theme) { THEME = currentUser.theme; applyTheme(); }
    applyI18n();
    refreshNotifCount();
    startReminderDuePoll();
    startNotificationPoll();
  }
  if (!location.hash) location.hash = '#/dashboard';
  route();
})();

// Set by the app boot sequence; index.html's load guard checks this flag
// (~2s after load) to detect a failed app.js load and show a banner.
window.__APP_LOADED__ = true;
