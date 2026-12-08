/* ============================================================
   AIVERSE — splash + authentication frontend (demo-eve)
   Loaded before app.js: paints the splash immediately, then
   app.js routes /login, /register, /verify here.
   Backend contract: hidden_files/demo-eve/auth-backend/CONTRACT.md
   Pictures are sent as original-file base64 (never re-encoded,
   never stored server-side — only fingerprints are kept).
   ============================================================ */
'use strict';
(function () {

  /* ---------- tiny helpers (no dependency on app.js at load) ---------- */
  const $q = (s, el) => (el || document).querySelector(s);
  const $$q = (s, el) => Array.from((el || document).querySelectorAll(s));
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  function lang() {
    try { if (typeof LANG !== 'undefined' && LANG) return LANG; } catch (e) { /* app.js not loaded yet */ }
    return localStorage.getItem('shuvro-lang') || 'bn';
  }
  const bn = () => lang() === 'bn';

  const STR = {
    bn: {
      tagline: 'আপনার <strong>পার্সোনাল লাইফ AI অ্যাসিস্ট্যান্ট</strong>',
      splashFoot: 'বাংলা · English — ফ্রি, কোনো পেইড API নয়',
      skip: 'এড়িয়ে যান',
      sideSub: 'পার্সোনাল লাইফ AI অ্যাসিস্ট্যান্ট',
      loginEyebrow: 'আবার স্বাগতম', loginTitle: 'আপনার দিনটা যেখানে রেখেছিলেন, সেখান থেকেই শুরু করুন।',
      loginSub: 'ইমেইল বা মোবাইল নম্বর দিয়ে লগইন করুন — পাসওয়ার্ডে, অথবা আপনার ছবি-পাসওয়ার্ডে।',
      regEyebrow: 'নতুন অ্যাকাউন্ট', regTitle: 'এক মিনিটে আপনার নিজের AI সহকারী।',
      regSub: 'ফ্রি অ্যাকাউন্ট। কোনো পেমেন্ট লাগবে না, আপনার ডেটা আপনার কাছেই থাকে।',
      verEyebrow: 'যাচাইকরণ', verTitle: 'শেষ এক ধাপ — কোডটি লিখুন।',
      verSub: 'অ্যাকাউন্টটি সক্রিয় করতে ৬ সংখ্যার যাচাইকরণ কোডটি দিন।',
      sideLoginH: 'একজন সহকারী, <em>আপনার পুরো দিনের</em> জন্য।',
      sideRegH: 'আপনার জীবন, <em>এক জায়গায়</em> গোছানো।',
      sideVerH: 'প্রায় হয়ে গেছে। <em>আপনার অ্যাকাউন্ট</em> সুরক্ষিত থাকুক।',
      sideLede: 'ইমেইল, পড়াশোনা, খরচ, রিমাইন্ডার আর বন্ধুদের সঙ্গে যোগাযোগ — সব এক অ্যাপে, বাংলা ও ইংরেজিতে। কিছু পাঠানো বা পোস্ট করার আগে সবসময় আপনার অনুমোদন লাগবে।',
      sideItems: [
        ['ইমেইল ও অ্যাসাইনমেন্ট', 'শিক্ষকের মেইল পড়ে AI খসড়া বানায় — পাঠানোর আগে আপনি দেখে অনুমোদন দেন।'],
        ['BLC ও ডেডলাইন', 'কোর্সের ডেডলাইন আর নোটিশ নিজে থেকে নজরে রাখে, সময়মতো মনে করিয়ে দেয়।'],
        ['খরচ, রিমাইন্ডার, ব্রিফিং', 'প্রতিদিনের হিসাব আর কাজ — সকালে এক নজরে পুরো দিনের ছবি।']
      ],
      sideFoot: '<b>শূন্য খরচে তৈরি।</b> কোনো পেইড API নেই, আপনার তথ্য বিক্রি হয় না — সব আপনার নিজের মেশিনেই থাকে।',
      identifier: 'ইমেইল অথবা মোবাইল নম্বর', identifierPh: 'you@example.com অথবা 01XXXXXXXXX',
      password: 'পাসওয়ার্ড', passwordPh: 'আপনার পাসওয়ার্ড',
      show: 'দেখুন', hide: 'লুকান',
      tabPassword: 'পাসওয়ার্ড', tabPicture: 'ছবি-পাসওয়ার্ড',
      loginBtn: 'লগইন করুন', loggingIn: 'লগইন হচ্ছে…',
      noAccount: 'অ্যাকাউন্ট নেই?', createAccount: 'অ্যাকাউন্ট খুলুন',
      hasAccount: 'ইতিমধ্যে অ্যাকাউন্ট আছে?', goLogin: 'লগইন করুন',
      firstName: 'নামের প্রথম অংশ', middleName: 'মাঝের অংশ', lastName: 'নামের শেষ অংশ',
      optional: '(ঐচ্ছিক)', email: 'ইমেইল', phone: 'মোবাইল নম্বর',
      emailPh: 'you@example.com', phonePh: '01XXXXXXXXX',
      contactNote: 'ইমেইল অথবা মোবাইল — অন্তত একটি দিন। দুটোই দিলে যেকোনোটি দিয়ে লগইন করতে পারবেন।',
      age: 'বয়স', agePh: 'যেমন: ২২', gender: 'লিঙ্গ',
      male: 'পুরুষ', female: 'নারী', other: 'অন্যান্য',
      secName: 'আপনার নাম', secContact: 'যোগাযোগ', secAbout: 'আপনার সম্পর্কে',
      secSignIn: 'কীভাবে লগইন করবেন', secHuman: 'মানুষ যাচাই',
      modePassword: 'পাসওয়ার্ড', modePasswordSub: 'শুধু লেখা পাসওয়ার্ড',
      modePicture: 'ছবি-পাসওয়ার্ড', modePictureSub: '১–৩টি গোপন ছবি',
      modeBoth: 'দুটোই', modeBothSub: 'যেকোনো একটিতে লগইন',
      modeNotePassword: 'কমপক্ষে ৮ অক্ষরের একটি পাসওয়ার্ড দিন।',
      modeNotePicture: 'পাসওয়ার্ড লাগবে না — আপনার বেছে নেওয়া ১–৩টি ছবিই হবে চাবি। লগইনের সময় ঠিক সেই ফাইলগুলোই আবার দিতে হবে।',
      modeNoteBoth: 'পাসওয়ার্ড ও ছবি — দুটোই সেট থাকবে, লগইনে যেকোনো একটি ব্যবহার করলেই হবে। ছবি হারিয়ে গেলেও পাসওয়ার্ড দিয়ে ঢুকতে পারবেন বলে এটাই সবচেয়ে নিরাপদ।',
      newPassword: 'পাসওয়ার্ড তৈরি করুন', passwordHint: 'কমপক্ষে ৮ অক্ষর। অক্ষর, সংখ্যা আর চিহ্ন মেশালে আরও শক্তিশালী হয়।',
      addPicture: 'ছবি যোগ করুন', pictureSlot: 'ছবি',
      removePicture: 'ছবি সরান',
      captchaTitle: 'আপনি মানুষ কি না যাচাই করা হচ্ছে',
      captchaSub: 'অ্যাকাউন্ট খোলা শেষ করতে নিচের যাচাইটি সম্পন্ন করুন।',
      captchaPh: 'ছবিতে দেখা অক্ষরগুলো লিখুন', captchaMathPh: 'উত্তর লিখুন',
      captchaRefresh: 'নতুন ছবি', captchaMathLink: 'অক্ষর পড়তে পারছেন না? গণিতের প্রশ্ন দিন',
      captchaImageLink: 'ছবির চ্যালেঞ্জে ফিরে যান', captchaLoading: 'যাচাই লোড হচ্ছে…',
      captchaFailed: 'যাচাই লোড হয়নি। আবার চেষ্টা করুন।',
      registerBtn: 'অ্যাকাউন্ট খুলুন', registering: 'অ্যাকাউন্ট তৈরি হচ্ছে…',
      fineprint: 'অ্যাকাউন্ট খুললেই পরের ধাপে একটি যাচাইকরণ কোড দিয়ে অ্যাকাউন্টটি সক্রিয় করতে হবে।',
      verifyBtn: 'যাচাই করে লগইন করুন', verifying: 'যাচাই হচ্ছে…',
      codeLabel: '৬ সংখ্যার কোড',
      expiresIn: 'কোডের মেয়াদ বাকি', expired: 'কোডটির মেয়াদ শেষ হয়ে গেছে — নতুন কোড নিন।',
      resend: 'নতুন কোড পাঠান', resendIn: 'আবার পাঠানো যাবে', seconds: 'সেকেন্ডে',
      resending: 'নতুন কোড তৈরি হচ্ছে…',
      sentEmailTitle: 'কোডটি আপনার ইমেইলে পাঠানো হয়েছে।',
      sentEmailBody: 'ইনবক্স দেখুন — না পেলে স্প্যাম/জাঙ্ক ফোল্ডারটাও দেখে নিন। কোডটি কারও সঙ্গে শেয়ার করবেন না।',
      emailFailedTitle: 'ইমেইলটি পাঠানো যায়নি।',
      emailFailedBody: 'সার্ভার থেকে মেইল পাঠাতে সমস্যা হয়েছে, তাই কোনো কোড পৌঁছায়নি। নিচের বোতামে আবার চেষ্টা করুন।',
      localTitle: 'ডেমো মোড — কোডটি এখানেই দেখানো হচ্ছে',
      localBodyEmail: 'এই ইনস্টলেশনে কোনো ইমেইল পাঠানোর সেবা সেট করা নেই, তাই কোডটি মেইলে যায়নি। ডেমোর জন্য কোডটি এখানে দেখানো হলো — এটাই লিখুন।',
      localBodyPhone: 'SMS পাঠাতে পেইড গেটওয়ে লাগে, যা এই ফ্রি অ্যাপে নেই — তাই কোডটি SMS-এ যায়নি। ডেমোর জন্য কোডটি এখানে দেখানো হলো — এটাই লিখুন।',
      unknownDeliveryTitle: 'আপনার অ্যাকাউন্টটি এখনো যাচাই করা হয়নি।',
      unknownDeliveryBody: 'রেজিস্ট্রেশনের সময় পাওয়া কোডটি লিখুন, অথবা নিচে থেকে নতুন কোড নিন।',
      resentTitle: 'নতুন কোড তৈরি হয়েছে। আগের কোডটি আর কাজ করবে না।',
      needIdentifierTitle: 'কোন অ্যাকাউন্টটি যাচাই করবেন?',
      needIdentifierSub: 'রেজিস্ট্রেশনে ব্যবহার করা ইমেইল বা মোবাইল নম্বরটি দিন, তারপর নতুন কোড নিন।',
      getCode: 'কোড নিন',
      verifiedNotice: 'অ্যাকাউন্ট যাচাই হয়েছে। এখন লগইন করুন।',
      alreadyVerified: 'এই অ্যাকাউন্টটি আগেই যাচাই করা হয়েছে — সরাসরি লগইন করুন।',
      guideTitle: 'ছবি-পাসওয়ার্ড: যত্নে রাখুন, এটাই আপনার চাবি',
      guideSub: 'ছবি-পাসওয়ার্ড মানে আপনার বেছে নেওয়া ছবির ফাইলটাই পাসওয়ার্ড। নিচের নিয়মগুলো মানলেই প্রতিবার ঝামেলা ছাড়া লগইন হবে।',
      guideItems: [
        ['গোপন ফোল্ডারে রাখুন।', 'ছবিগুলো ফোন বা কম্পিউটারের একটি ব্যক্তিগত, গোপন ফোল্ডারে রাখুন — গ্যালারিতে সবার সামনে নয়।'],
        ['একদমই এডিট করবেন না।', 'ক্রপ, ফিল্টার, রিসাইজ বা কমপ্রেস করলে ফাইলটি বদলে যায়, আর বদলে যাওয়া ছবি মিলবে না। যেমন আছে, ঠিক তেমনই রাখুন।'],
        ['ব্যাকআপ কপি রাখুন।', 'নিরাপদ আরেক জায়গায় (অন্য ডিভাইস বা ব্যক্তিগত ড্রাইভে) হুবহু একই ফাইলের একটি কপি রেখে দিন।'],
        ['লগইনে ঠিক সেই ফাইলটাই লাগবে।', 'যতগুলো ছবি সেট করেছেন, লগইনে ঠিক ততগুলোই দিতে হবে — ক্রম বদলালেও চলবে, কিন্তু ফাইল হতে হবে হুবহু একই।'],
        ['কারও সঙ্গে শেয়ার করবেন না।', 'যার কাছে এই ছবি থাকবে, সে-ই আপনার অ্যাকাউন্টে ঢুকতে পারবে। পাসওয়ার্ডের মতোই গোপন রাখুন।'],
        ['হারিয়ে গেলে?', 'পাসওয়ার্ডও সেট করা থাকলে সেটি দিয়ে ঢুকুন — তাই “দুটোই” বেছে নেওয়াই সবচেয়ে নিরাপদ। শুধু ছবি থাকলে অ্যাকাউন্ট পুনরুদ্ধারের পথ নিতে হবে।']
      ],
      guideFoot: 'আপনার ছবি আমাদের কাছে জমা থাকে না — শুধু ছবির একটি ডিজিটাল ফিঙ্গারপ্রিন্ট (হ্যাশ) রাখা হয়, যা থেকে ছবিটি ফিরে পাওয়া যায় না।',
      reminderTitle: 'মনে রাখুন:',
      reminderBody: 'ঠিক সেই একই ছবির ফাইলগুলো দিন — এডিট, ক্রপ বা কমপ্রেস করা কপি মিলবে না। ছবি হারিয়ে গেলে পাসওয়ার্ড দিয়ে লগইন করুন (যদি সেট করা থাকে)।',
      errFirst: 'নামের প্রথম অংশ দিন।', errLast: 'নামের শেষ অংশ দিন।',
      errContact: 'ইমেইল অথবা মোবাইল নম্বর — অন্তত একটি দিন।',
      errEmail: 'সঠিক ইমেইল ঠিকানা দিন।', errPhone: 'সঠিক মোবাইল নম্বর দিন (যেমন 01XXXXXXXXX)।',
      errAge: 'বয়স ৫ থেকে ১২০-এর মধ্যে একটি পূর্ণ সংখ্যা দিন।',
      errGender: 'লিঙ্গ বেছে নিন।',
      errPassword: 'পাসওয়ার্ড কমপক্ষে ৮ অক্ষরের হতে হবে।',
      errPictures: '১ থেকে ৩টি ছবি বেছে নিন।',
      errPictureType: 'শুধু PNG, JPEG, GIF বা WebP ছবি চলবে।',
      errPictureSize: 'প্রতিটি ছবি সর্বোচ্চ ৫ MB হতে পারবে।',
      errCaptcha: 'যাচাইয়ের উত্তরটি লিখুন।',
      errIdentifier: 'ইমেইল অথবা মোবাইল নম্বর দিন।',
      errCode: '৬ সংখ্যার পুরো কোডটি লিখুন।',
      errGeneric: 'কিছু একটা ভুল হয়েছে। আবার চেষ্টা করুন।',
      errNetwork: 'সার্ভারের সঙ্গে যোগাযোগ হয়নি। সংযোগ দেখে আবার চেষ্টা করুন।',
      errEmailTaken: 'এই ইমেইল দিয়ে আগেই অ্যাকাউন্ট খোলা আছে। লগইন করুন, অথবা অন্য ইমেইল ব্যবহার করুন।',
      errPhoneTaken: 'এই মোবাইল নম্বর দিয়ে আগেই অ্যাকাউন্ট খোলা আছে। লগইন করুন, অথবা অন্য নম্বর ব্যবহার করুন।',
      errInvalidCreds: 'ইমেইল/নম্বর অথবা পাসওয়ার্ড মিলছে না। আবার দেখে চেষ্টা করুন।',
      errPictureMismatch: 'ছবিগুলো মিলছে না। ঠিক সেই একই ফাইলগুলো, একই সংখ্যায় দিন — এডিট করা কপি চলবে না।',
      errPictureOnly: 'এই অ্যাকাউন্টে শুধু ছবি-পাসওয়ার্ড সেট করা আছে — ছবি দিয়ে লগইন করুন।',
      errLockout: 'অনেকবার ভুল চেষ্টা হয়েছে, তাই কিছুক্ষণের জন্য লগইন বন্ধ আছে। ১৫ মিনিট পর আবার চেষ্টা করুন।',
      errUnverified: 'অ্যাকাউন্টটি এখনো যাচাই করা হয়নি — কোড দিয়ে যাচাই শেষ করুন।',
      errWrongCode: 'কোডটি মিলছে না।', attemptsLeft: 'আর {n} বার চেষ্টা করা যাবে।',
      errExpiredCode: 'কোডটির মেয়াদ শেষ। নতুন কোড নিন।',
      errTooManyCodes: 'অনেকবার ভুল কোড দেওয়া হয়েছে। নতুন কোড নিয়ে আবার চেষ্টা করুন।',
      errNoAccount: 'এই ইমেইল/নম্বরে যাচাইয়ের অপেক্ষায় থাকা কোনো অ্যাকাউন্ট পাওয়া যায়নি।',
      errCaptchaWrong: 'যাচাইয়ের উত্তরটি মিলছে না — নতুন ছবি দেখে আবার লিখুন।',
      settingsTitle: 'ছবি-পাসওয়ার্ড',
      settingsSub: 'ছবি দিয়ে লগইন চালু করুন বা বদলান। পাসওয়ার্ডও থাকলে যেকোনো একটিতেই লগইন হবে।',
      settingsCurrent: 'বর্তমান অবস্থা',
      modeNames: {password: 'শুধু পাসওয়ার্ড', picture: 'শুধু ছবি-পাসওয়ার্ড', both: 'পাসওয়ার্ড ও ছবি — যেকোনো একটিতে লগইন'},
      picturesSet: '{n}টি ছবি সেট করা আছে', noPictures: 'কোনো ছবি সেট করা নেই',
      settingsSave: 'ছবি-পাসওয়ার্ড সেভ করুন', settingsSaving: 'সেভ হচ্ছে…',
      settingsSaved: 'ছবি-পাসওয়ার্ড সেভ হয়েছে। পরের লগইন থেকে এই ছবিগুলোই ব্যবহার করুন।',
      settingsRemove: 'ছবি-পাসওয়ার্ড সরিয়ে ফেলুন',
      settingsRemoved: 'ছবি-পাসওয়ার্ড সরিয়ে ফেলা হয়েছে। এখন পাসওয়ার্ড দিয়ে লগইন হবে।',
      settingsRemoveConfirm: 'ছবি-পাসওয়ার্ড সরিয়ে ফেলতে চান? এরপর শুধু পাসওয়ার্ড দিয়ে লগইন হবে।',
      settingsLoadFailed: 'ছবি-পাসওয়ার্ডের অবস্থা লোড হয়নি — তবু নতুন ছবি সেট করা যাবে।'
    },
    en: {
      tagline: 'Your <strong>Personal Life AI Assistant</strong>',
      splashFoot: 'বাংলা · English — free, no paid API',
      skip: 'Skip',
      sideSub: 'Personal Life AI Assistant',
      loginEyebrow: 'Welcome back', loginTitle: 'Pick up your day right where you left it.',
      loginSub: 'Sign in with your email or mobile number — with a password, or with your picture password.',
      regEyebrow: 'New account', regTitle: 'Your own AI assistant, in about a minute.',
      regSub: 'A free account. No payment, and your data stays yours.',
      verEyebrow: 'Verification', verTitle: 'One last step — enter your code.',
      verSub: 'Enter the 6-digit verification code to activate your account.',
      sideLoginH: 'One assistant for <em>your whole day</em>.',
      sideRegH: 'Your life, organised in <em>one place</em>.',
      sideVerH: 'Almost there. <em>Your account</em>, kept safe.',
      sideLede: 'Email, study, expenses, reminders and friends — one app, in Bengali and English. Nothing is ever sent or posted without your approval first.',
      sideItems: [
        ['Email & assignments', 'The AI reads your teacher\u2019s mail and drafts the work — you review and approve before anything is sent.'],
        ['BLC & deadlines', 'Course deadlines and notices are watched for you, with reminders in good time.'],
        ['Expenses, reminders, briefing', 'Everyday money and tasks — your whole day in one morning glance.']
      ],
      sideFoot: '<b>Built at zero cost.</b> No paid API, your data is never sold — everything stays on your own machine.',
      identifier: 'Email or mobile number', identifierPh: 'you@example.com or 01XXXXXXXXX',
      password: 'Password', passwordPh: 'Your password',
      show: 'Show', hide: 'Hide',
      tabPassword: 'Password', tabPicture: 'Picture password',
      loginBtn: 'Log in', loggingIn: 'Logging in…',
      noAccount: 'No account yet?', createAccount: 'Create an account',
      hasAccount: 'Already have an account?', goLogin: 'Log in',
      firstName: 'First name', middleName: 'Middle name', lastName: 'Last name',
      optional: '(optional)', email: 'Email', phone: 'Mobile number',
      emailPh: 'you@example.com', phonePh: '01XXXXXXXXX',
      contactNote: 'Give an email or a mobile number — at least one. With both, either one can sign you in.',
      age: 'Age', agePh: 'e.g. 22', gender: 'Gender',
      male: 'Male', female: 'Female', other: 'Other',
      secName: 'Your name', secContact: 'Contact', secAbout: 'About you',
      secSignIn: 'How you will sign in', secHuman: 'Human check',
      modePassword: 'Password', modePasswordSub: 'Typed password only',
      modePicture: 'Picture password', modePictureSub: '1–3 secret pictures',
      modeBoth: 'Both', modeBothSub: 'Either one signs you in',
      modeNotePassword: 'Choose a password of at least 8 characters.',
      modeNotePicture: 'No typed password — your chosen 1–3 pictures are the key. At login you must give the exact same files again.',
      modeNoteBoth: 'Both are set up, and either one signs you in. This is the safest choice: lose the pictures and your password still gets you in.',
      newPassword: 'Create a password', passwordHint: 'At least 8 characters. Mixing letters, numbers and symbols makes it stronger.',
      addPicture: 'Add picture', pictureSlot: 'Picture',
      removePicture: 'Remove picture',
      captchaTitle: 'Checking that you are human',
      captchaSub: 'Complete this check to finish creating your account.',
      captchaPh: 'Type the characters in the image', captchaMathPh: 'Type the answer',
      captchaRefresh: 'New image', captchaMathLink: 'Can\u2019t read it? Give me a maths question',
      captchaImageLink: 'Back to the image challenge', captchaLoading: 'Loading the check…',
      captchaFailed: 'The check did not load. Please try again.',
      registerBtn: 'Create account', registering: 'Creating your account…',
      fineprint: 'After creating the account, you will activate it with a verification code on the next step.',
      verifyBtn: 'Verify & log in', verifying: 'Verifying…',
      codeLabel: '6-digit code',
      expiresIn: 'Code expires in', expired: 'This code has expired — get a new one.',
      resend: 'Send a new code', resendIn: 'You can resend in', seconds: 'seconds',
      resending: 'Creating a new code…',
      sentEmailTitle: 'Your code has been sent to your email.',
      sentEmailBody: 'Check your inbox — and your spam/junk folder if it is not there. Never share the code with anyone.',
      emailFailedTitle: 'The email could not be sent.',
      emailFailedBody: 'The server failed to send the mail, so no code arrived. Use the button below to try again.',
      localTitle: 'Demo mode — your code is shown here',
      localBodyEmail: 'No email sender is configured on this installation, so the code was not emailed. For the demo it is shown here — type that code.',
      localBodyPhone: 'SMS needs a paid gateway, which this free app does not have — so the code was not texted. For the demo it is shown here — type that code.',
      unknownDeliveryTitle: 'Your account is not verified yet.',
      unknownDeliveryBody: 'Enter the code from registration, or get a fresh code below.',
      resentTitle: 'A new code has been created. The old code no longer works.',
      needIdentifierTitle: 'Which account are you verifying?',
      needIdentifierSub: 'Enter the email or mobile number you registered with, then get a code.',
      getCode: 'Get code',
      verifiedNotice: 'Your account is verified. Please log in.',
      alreadyVerified: 'This account is already verified — just log in.',
      guideTitle: 'Picture password: guard it like a key',
      guideSub: 'With a picture password, the picture file itself is your password. Follow these rules and every login will just work.',
      guideItems: [
        ['Keep them in a secret folder.', 'Store the pictures in a private folder on your phone or computer — not out in the open in your gallery.'],
        ['Never edit them.', 'Cropping, filtering, resizing or compressing changes the file, and a changed picture will not match. Keep them exactly as they are.'],
        ['Keep a backup copy.', 'Keep an exact copy of each file somewhere else safe — another device or a private drive.'],
        ['Login needs the exact same files.', 'Give the same number of pictures you set up. The order may change, but the files must be identical.'],
        ['Never share them.', 'Anyone who has these pictures can sign in as you. Guard them exactly like a password.'],
        ['If you lose them?', 'If a password is also set, sign in with that — which is why choosing “Both” is safest. With pictures only, you would need account recovery.']
      ],
      guideFoot: 'Your pictures are never stored with us — only a digital fingerprint (hash) is kept, and the picture cannot be recovered from it.',
      reminderTitle: 'Remember:',
      reminderBody: 'give the exact same picture files — edited, cropped or compressed copies will not match. If you lose them, sign in with your password (if one is set).',
      errFirst: 'Enter your first name.', errLast: 'Enter your last name.',
      errContact: 'Enter an email or a mobile number — at least one.',
      errEmail: 'Enter a valid email address.', errPhone: 'Enter a valid mobile number (e.g. 01XXXXXXXXX).',
      errAge: 'Enter your age as a whole number between 5 and 120.',
      errGender: 'Choose a gender.',
      errPassword: 'Your password must be at least 8 characters.',
      errPictures: 'Choose between 1 and 3 pictures.',
      errPictureType: 'Only PNG, JPEG, GIF or WebP pictures are accepted.',
      errPictureSize: 'Each picture must be at most 5 MB.',
      errCaptcha: 'Type the answer to the human check.',
      errIdentifier: 'Enter your email or mobile number.',
      errCode: 'Enter the full 6-digit code.',
      errGeneric: 'Something went wrong. Please try again.',
      errNetwork: 'Could not reach the server. Check your connection and try again.',
      errEmailTaken: 'An account with this email already exists. Log in, or use a different email.',
      errPhoneTaken: 'An account with this mobile number already exists. Log in, or use a different number.',
      errInvalidCreds: 'That email/number and password do not match. Check them and try again.',
      errPictureMismatch: 'Those pictures do not match. Give the exact same files, the same number of them — edited copies will not work.',
      errPictureOnly: 'This account has only a picture password — sign in with your pictures.',
      errLockout: 'Too many failed attempts, so sign-in is paused. Try again in 15 minutes.',
      errUnverified: 'This account is not verified yet — finish verification with your code.',
      errWrongCode: 'That code does not match.', attemptsLeft: '{n} attempt(s) left.',
      errExpiredCode: 'That code has expired. Get a new code.',
      errTooManyCodes: 'Too many wrong codes. Get a new code and try again.',
      errNoAccount: 'No account waiting for verification was found for that email/number.',
      errCaptchaWrong: 'That answer did not match — look at the new image and type it again.',
      settingsTitle: 'Picture password',
      settingsSub: 'Turn on or replace picture sign-in. If a password is also set, either one signs you in.',
      settingsCurrent: 'Current setup',
      modeNames: {password: 'Password only', picture: 'Picture password only', both: 'Password and pictures — either signs you in'},
      picturesSet: '{n} picture(s) set', noPictures: 'No pictures set',
      settingsSave: 'Save picture password', settingsSaving: 'Saving…',
      settingsSaved: 'Picture password saved. Use these pictures from your next login.',
      settingsRemove: 'Remove picture password',
      settingsRemoved: 'Picture password removed. You will sign in with your password now.',
      settingsRemoveConfirm: 'Remove your picture password? After this, only your password will sign you in.',
      settingsLoadFailed: 'Could not load the current picture-password status — you can still set new pictures.'
    }
  };
  const S = () => STR[bn() ? 'bn' : 'en'];

  /* ---------- the AIVERSE mark ---------- */
  function logoSvg(animated) {
    const c1 = animated ? ' class="av-draw"' : '';
    const c2 = animated ? ' class="av-draw2"' : '';
    const c3 = animated ? ' class="av-orbit"' : '';
    const c4 = animated ? ' class="av-node"' : '';
    return '<svg viewBox="0 0 100 100" fill="none" aria-hidden="true" focusable="false">'
      + '<path' + c1 + ' d="M50 14 L22 84" stroke="#0C1B33" stroke-width="9" stroke-linecap="round"/>'
      + '<path' + c2 + ' d="M50 14 L78 84" stroke="#2563EB" stroke-width="9" stroke-linecap="round"/>'
      + '<ellipse' + c3 + ' cx="50" cy="58" rx="44" ry="15" transform="rotate(-16 50 58)" stroke="#7FB0F7" stroke-width="3.4" stroke-linecap="round" stroke-dasharray="0.1 0" opacity=".95"/>'
      + '<circle' + c4 + ' cx="86" cy="42" r="6" fill="#2563EB" stroke="#fff" stroke-width="2.4"/>'
      + '</svg>';
  }
  function shieldSvg() {
    return '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 3l7 2.6v5.2c0 4.6-3 8-7 9.7-4-1.7-7-5.1-7-9.7V5.6L12 3z" stroke="#2563EB" stroke-width="1.8" stroke-linejoin="round"/><path d="M9 11.6l2.1 2.1L15.4 9.4" stroke="#2563EB" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  }

  /* ================= Splash (first entry per session) ================= */
  const splashInfo = {shown: false, startedAt: 0, endedAt: 0, durationMs: 0};
  (function splash() {
    let seen = false;
    try { seen = sessionStorage.getItem('aiverse-splash-seen') === '1'; } catch (e) { /* private mode */ }
    const hash = (location.hash || '').replace(/^#/, '');
    const entryHashes = ['', '/', '/dashboard', '/login', '/register', '/verify'];
    const deepLink = entryHashes.indexOf(hash) === -1;
    if (seen || deepLink || /[?&]nosplash\b/.test(location.search)) return;
    try { sessionStorage.setItem('aiverse-splash-seen', '1'); } catch (e) { /* ignore */ }

    const reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const holdMs = reduced ? 1100 : 2500;
    const s = S();
    const letters = 'AIVERSE'.split('').map((ch, i) =>
      '<span style="animation-delay:' + (0.55 + i * 0.09).toFixed(2) + 's">' + ch + '</span>').join('');
    const el = document.createElement('div');
    el.className = 'av-splash';
    el.id = 'av-splash';
    el.setAttribute('role', 'status');
    el.setAttribute('aria-label', 'AIVERSE');
    el.innerHTML =
      '<svg class="av-splash-field" viewBox="0 0 880 880" aria-hidden="true">'
      + '<circle cx="440" cy="440" r="215"/><circle class="av-field-dash" cx="440" cy="440" r="300"/>'
      + '<circle cx="440" cy="440" r="385"/><circle class="av-field-dash2" cx="440" cy="440" r="160"/></svg>'
      + '<button type="button" class="av-splash-skip" id="av-splash-skip">' + esc(s.skip) + '</button>'
      + '<div class="av-splash-core">'
      + '<div class="av-splash-mark">' + logoSvg(true) + '</div>'
      + '<div class="av-wordmark" aria-hidden="true">' + letters + '</div>'
      + '<div class="av-splash-rule"></div>'
      + '<p class="av-splash-tag">' + s.tagline + '</p>'
      + '<div class="av-splash-load" aria-hidden="true"><i></i></div>'
      + '</div>'
      + '<div class="av-splash-foot">' + esc(s.splashFoot) + '</div>';
    document.body.appendChild(el);
    document.documentElement.style.overflow = 'hidden';
    splashInfo.shown = true;
    splashInfo.startedAt = performance.now();

    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      splashInfo.endedAt = performance.now();
      splashInfo.durationMs = Math.round(splashInfo.endedAt - splashInfo.startedAt);
      window.__AIVERSE_SPLASH_MS = splashInfo.durationMs;
      document.documentElement.dataset.splashMs = String(splashInfo.durationMs);
      el.classList.add('av-leaving');
      document.documentElement.style.overflow = '';
      setTimeout(() => { el.remove(); }, reduced ? 220 : 580);
    };
    const timer = setTimeout(finish, holdMs);
    $q('#av-splash-skip', el).addEventListener('click', () => { clearTimeout(timer); finish(); });
  })();

  /* ================= API (own wrapper: auth errors must not
     trigger app.js's global 401 redirect) ================= */
  async function authFetch(path, body, method) {
    const headers = {'Content-Type': 'application/json'};
    try { if (typeof csrfToken !== 'undefined' && csrfToken) headers['X-CSRF-Token'] = csrfToken; } catch (e) { /* logged out */ }
    let res;
    try {
      res = await fetch(path, {
        method: method || (body === undefined ? 'GET' : 'POST'),
        headers, credentials: 'same-origin',
        body: body === undefined ? undefined : JSON.stringify(body)
      });
    } catch (e) { return {status: 0, data: {ok: false, error: S().errNetwork}}; }
    let data = {};
    try { data = await res.json(); } catch (e) { data = {}; }
    return {status: res.status, data};
  }

  function friendlyError(status, data) {
    const s = S();
    const raw = String((data && data.error) || '');
    const low = raw.toLowerCase();
    if (status === 0) return s.errNetwork;
    if (low.indexOf('email already') !== -1) return s.errEmailTaken;
    if (low.indexOf('phone already') !== -1) return s.errPhoneTaken;
    if (status === 429 && low.indexOf('code') === -1 && low.indexOf('resend') === -1) return s.errLockout;
    if (low.indexOf('picture') !== -1 && (low.indexOf('match') !== -1 || status === 401)) return s.errPictureMismatch;
    if (status === 401) return s.errInvalidCreds;
    if (low.indexOf('captcha') !== -1) return s.errCaptchaWrong;
    if (raw && !bn()) return raw;
    if (raw && bn() && /[\u0980-\u09FF]/.test(raw)) return raw;
    return raw ? (bn() ? s.errGeneric + ' (' + raw + ')' : raw) : s.errGeneric;
  }

  function completeLogin(data) {
    try {
      currentUser = data.user || currentUser;
      csrfToken = data.csrf_token || data.csrfToken || csrfToken;
    } catch (e) { /* app.js globals unavailable */ }
    localStorage.setItem('shuvro-logged-in', '1');
    sessionStorage.setItem('aiverse-reset-login-tab', '1');
    const u = data.user || {};
    try {
      if (u.lang) { LANG = u.lang; localStorage.setItem('shuvro-lang', LANG); }
      if (u.theme && typeof applyTheme === 'function') { THEME = u.theme; applyTheme(); }
      if (typeof applyI18n === 'function') applyI18n();
      if (typeof updateHeaderUser === 'function') updateHeaderUser();
      if (typeof refreshNotifCount === 'function') refreshNotifCount();
      if (typeof startReminderDuePoll === 'function') startReminderDuePoll();
      if (typeof startNotificationPoll === 'function') startNotificationPoll();
    } catch (e) { /* non-fatal */ }
    if (location.hash === '#/dashboard' && typeof route === 'function') route();
    else location.hash = '#/dashboard';
  }

  /* ================= shared shell ================= */
  function sideHtml(heading) {
    const s = S();
    const items = s.sideItems.map((it, i) =>
      '<li><span class="av-num">0' + (i + 1) + '</span><div><strong>' + esc(it[0]) + '</strong><span>' + esc(it[1]) + '</span></div></li>').join('');
    return '<aside class="av-side">'
      + '<svg class="av-side-orbit" viewBox="0 0 430 430" aria-hidden="true"><circle cx="215" cy="215" r="120"/><circle cx="215" cy="215" r="180"/><circle cx="215" cy="215" r="82"/></svg>'
      + '<div class="av-side-brand">' + logoSvg(false)
      + '<div><div class="av-side-name">AIVERSE</div><div class="av-side-sub">' + esc(s.sideSub) + '</div></div></div>'
      + '<h2>' + heading + '</h2>'
      + '<p class="av-side-lede">' + esc(s.sideLede) + '</p>'
      + '<ul class="av-side-list">' + items + '</ul>'
      + '<p class="av-side-foot">' + s.sideFoot + '</p>'
      + '</aside>';
  }
  function shell(heading, eyebrow, title, sub, inner) {
    return '<div class="av-auth">' + sideHtml(heading)
      + '<section class="av-main">'
      + '<div class="av-langrow"><button type="button" class="av-langbtn" id="av-lang-toggle">'
      + (bn() ? 'English' : 'বাংলা') + '</button></div>'
      + '<p class="av-eyebrow">' + esc(eyebrow) + '</p>'
      + '<h1>' + esc(title) + '</h1>'
      + '<p class="av-sub">' + esc(sub) + '</p>'
      + inner
      + '</section></div>';
  }
  function bindLangToggle() {
    const btn = $q('#av-lang-toggle');
    if (!btn) return;
    btn.addEventListener('click', () => {
      const next = bn() ? 'en' : 'bn';
      /* keep whatever the user already typed */
      const keep = {};
      $$q('#view input[id]').forEach((inp) => { if (inp.type !== 'file' && inp.type !== 'password') keep[inp.id] = inp.value; });
      sessionStorage.setItem('aiverse-form-keep', JSON.stringify(keep));
      try { LANG = next; } catch (e) { /* ignore */ }
      localStorage.setItem('shuvro-lang', next);
      if (typeof applyI18n === 'function') applyI18n();
      if (typeof route === 'function') route();
    });
  }
  function restoreKept() {
    let keep = {};
    try { keep = JSON.parse(sessionStorage.getItem('aiverse-form-keep') || '{}'); } catch (e) { keep = {}; }
    sessionStorage.removeItem('aiverse-form-keep');
    Object.keys(keep).forEach((id) => { const el = document.getElementById(id); if (el && keep[id]) el.value = keep[id]; });
  }

  function alertHtml(id) { return '<div class="av-alert" id="' + id + '" role="alert"></div>'; }
  function showAlert(id, kind, html) {
    const el = document.getElementById(id);
    if (!el) return;
    el.className = 'av-alert av-show av-alert-' + kind;
    el.innerHTML = html;
    el.scrollIntoView({block: 'nearest', behavior: 'smooth'});
  }
  function hideAlert(id) { const el = document.getElementById(id); if (el) el.className = 'av-alert'; }

  function fieldHtml(id, label, inputHtml, errId) {
    return '<div class="av-field" id="wrap-' + id + '"><label for="' + id + '">' + label + '</label>'
      + inputHtml + '<p class="av-err" id="' + (errId || ('err-' + id)) + '"></p></div>';
  }
  function setFieldError(id, msg) {
    const wrap = document.getElementById('wrap-' + id);
    const err = document.getElementById('err-' + id);
    if (wrap) wrap.classList.toggle('av-invalid', !!msg);
    if (err) err.textContent = msg || '';
    return !msg;
  }
  function clearFieldErrorOnInput(ids) {
    ids.forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.addEventListener('input', () => setFieldError(id, ''));
    });
  }

  /* ================= picture picker ================= */
  const PIC_TYPES = ['image/png', 'image/jpeg', 'image/gif', 'image/webp'];
  const picStates = {register: [], login: [], settings: []};

  function pickerHtml(key) {
    return '<div class="av-pics" id="av-pics-' + key + '"></div>'
      + '<input type="file" id="av-file-' + key + '" accept="image/png,image/jpeg,image/gif,image/webp" multiple hidden>'
      + '<p class="av-err" id="err-pics-' + key + '"></p>';
  }
  function renderPicker(key) {
    const box = document.getElementById('av-pics-' + key);
    if (!box) return;
    const s = S();
    const pics = picStates[key];
    let html = pics.map((p, i) =>
      '<div class="av-pic-wrap"><div class="av-pic" role="img" aria-label="' + esc(p.name) + '">'
      + '<img src="' + p.dataUrl + '" alt="">'
      + '<span class="av-pic-order">' + (i + 1) + '</span>'
      + '<button type="button" class="av-pic-remove" data-remove="' + i + '" aria-label="' + esc(s.removePicture) + '">×</button>'
      + '</div><div class="av-pic-name">' + esc(p.name) + '</div></div>').join('');
    if (pics.length < 3) {
      html += '<div class="av-pic-wrap"><button type="button" class="av-pic" id="av-add-' + key + '">'
        + '<span><span class="av-pic-plus">+</span><span class="av-pic-label" style="display:block">'
        + esc(s.addPicture) + '<br>(' + pics.length + '/3)</span></span></button>'
        + '<div class="av-pic-name">&nbsp;</div></div>';
    }
    box.innerHTML = html;
    const add = document.getElementById('av-add-' + key);
    if (add) add.addEventListener('click', () => document.getElementById('av-file-' + key).click());
    $$q('[data-remove]', box).forEach((btn) => btn.addEventListener('click', () => {
      pics.splice(Number(btn.getAttribute('data-remove')), 1);
      renderPicker(key);
    }));
  }
  function bindPicker(key) {
    renderPicker(key);
    const input = document.getElementById('av-file-' + key);
    if (!input) return;
    input.addEventListener('change', async () => {
      const s = S();
      const errEl = document.getElementById('err-pics-' + key);
      const showErr = (m) => { if (errEl) { errEl.textContent = m; errEl.classList.toggle('av-show', !!m); } };
      showErr('');
      const files = Array.from(input.files || []);
      input.value = '';
      for (const file of files) {
        if (picStates[key].length >= 3) break;
        if (PIC_TYPES.indexOf(file.type) === -1) { showErr(s.errPictureType); continue; }
        if (file.size > 5 * 1024 * 1024) { showErr(s.errPictureSize); continue; }
        const dataUrl = await new Promise((resolve) => {
          const r = new FileReader();
          r.onload = () => resolve(String(r.result || ''));
          r.onerror = () => resolve('');
          r.readAsDataURL(file);
        });
        if (!dataUrl) continue;
        /* original file bytes, untouched — the exact file is the password */
        picStates[key].push({name: file.name, dataUrl, base64: dataUrl.split(',')[1] || ''});
      }
      renderPicker(key);
    });
  }
  const picBase64s = (key) => picStates[key].map((p) => p.base64);

  /* ================= picture-password instructions ================= */
  function guideHtml() {
    const s = S();
    const items = s.guideItems.map((it) =>
      '<li><strong>' + esc(it[0]) + '</strong> ' + esc(it[1]) + '</li>').join('');
    return '<div class="av-pic-guide" id="av-pic-guide">'
      + '<div class="av-pic-guide-head">' + shieldSvg()
      + '<div><h4>' + esc(s.guideTitle) + '</h4><p>' + esc(s.guideSub) + '</p></div></div>'
      + '<ol>' + items + '</ol>'
      + '<p class="av-guide-foot">' + esc(s.guideFoot) + '</p>'
      + '</div>';
  }
  function reminderHtml() {
    const s = S();
    return '<div class="av-pic-reminder" id="av-pic-reminder">' + shieldSvg()
      + '<div><strong>' + esc(s.reminderTitle) + '</strong> ' + esc(s.reminderBody) + '</div></div>';
  }

  function segHtml(id, options, active) {
    return '<div class="av-seg" id="' + id + '" role="radiogroup">'
      + options.map((o) =>
        '<button type="button" role="radio" aria-checked="' + (o.value === active) + '" data-value="' + o.value + '"'
        + (o.value === active ? ' class="av-on"' : '') + '>' + esc(o.label)
        + (o.sub ? '<small>' + esc(o.sub) + '</small>' : '') + '</button>').join('')
      + '</div>';
  }
  function bindSeg(id, onChange) {
    const box = document.getElementById(id);
    if (!box) return;
    $$q('button[data-value]', box).forEach((btn) => btn.addEventListener('click', () => {
      $$q('button[data-value]', box).forEach((b) => { b.classList.remove('av-on'); b.setAttribute('aria-checked', 'false'); });
      btn.classList.add('av-on');
      btn.setAttribute('aria-checked', 'true');
      onChange(btn.getAttribute('data-value'));
    }));
  }
  const segValue = (id) => {
    const on = $q('#' + id + ' button.av-on');
    return on ? on.getAttribute('data-value') : '';
  };

  function ctaHtml(id, label) {
    return '<button type="submit" class="av-cta" id="' + id + '"><span>' + esc(label) + '</span><span class="av-arrow" aria-hidden="true">→</span></button>';
  }
  function setCtaBusy(id, busy, busyLabel, label) {
    const btn = document.getElementById(id);
    if (!btn) return;
    btn.disabled = busy;
    btn.innerHTML = busy
      ? '<span class="av-spin" aria-hidden="true"></span><span>' + esc(busyLabel) + '</span>'
      : '<span>' + esc(label) + '</span><span class="av-arrow" aria-hidden="true">→</span>';
  }

  /* ================= verify-state handoff ================= */
  function saveVerifyState(state) {
    state.issuedAt = Date.now();
    sessionStorage.setItem('aiverse-verify', JSON.stringify(state));
  }
  function loadVerifyState() {
    try { return JSON.parse(sessionStorage.getItem('aiverse-verify') || 'null'); } catch (e) { return null; }
  }
  function goVerify(state) {
    saveVerifyState(state);
    if (location.hash === '#/verify' && typeof route === 'function') route();
    else location.hash = '#/verify';
  }

  /* ================= LOGIN ================= */
  let loginTab = 'password';
  function renderLogin() {
    if (sessionStorage.getItem('aiverse-reset-login-tab')) {
      sessionStorage.removeItem('aiverse-reset-login-tab');
      loginTab = 'password';
    }
    const s = S();
    const inner = alertHtml('av-login-alert')
      + '<form id="av-login-form" novalidate>'
      + fieldHtml('av-login-id', esc(s.identifier),
          '<input id="av-login-id" type="text" autocomplete="username" placeholder="' + esc(s.identifierPh) + '">')
      + '<div class="av-field"><label>' + esc(s.secSignIn) + '</label>'
      + segHtml('av-login-tabs', [
          {value: 'password', label: s.tabPassword},
          {value: 'picture', label: s.tabPicture}
        ], loginTab)
      + '</div>'
      + '<div id="av-login-password-pane"' + (loginTab === 'password' ? '' : ' hidden') + '>'
      + fieldHtml('av-login-password', esc(s.password),
          '<input id="av-login-password" type="password" autocomplete="current-password" placeholder="' + esc(s.passwordPh) + '">')
      + '<p class="av-hint" style="margin:-6px 2px 16px"><a href="#" id="av-show-password" style="font-weight:700">' + esc(s.show) + ' ' + esc(s.password) + '</a></p>'
      + '</div>'
      + '<div id="av-login-picture-pane"' + (loginTab === 'picture' ? '' : ' hidden') + '>'
      + pickerHtml('login') + reminderHtml()
      + '</div>'
      + ctaHtml('av-login-btn', s.loginBtn)
      + '</form>'
      + '<p class="av-alt">' + esc(s.noAccount) + ' <a href="#/register">' + esc(s.createAccount) + '</a></p>';
    $q('#view').innerHTML = shell(s.sideLoginH, s.loginEyebrow, s.loginTitle, s.loginSub, inner);
    bindLangToggle();
    restoreKept();
    bindPicker('login');
    clearFieldErrorOnInput(['av-login-id', 'av-login-password']);
    const savedId = sessionStorage.getItem('aiverse-identifier');
    const idEl = document.getElementById('av-login-id');
    if (savedId && !idEl.value) idEl.value = savedId;
    const notice = sessionStorage.getItem('aiverse-notice');
    if (notice) { sessionStorage.removeItem('aiverse-notice'); showAlert('av-login-alert', 'ok', esc(notice)); }

    bindSeg('av-login-tabs', (v) => {
      loginTab = v;
      document.getElementById('av-login-password-pane').hidden = v !== 'password';
      document.getElementById('av-login-picture-pane').hidden = v !== 'picture';
      hideAlert('av-login-alert');
    });
    const showLink = document.getElementById('av-show-password');
    showLink.addEventListener('click', (e) => {
      e.preventDefault();
      const pw = document.getElementById('av-login-password');
      const showing = pw.type === 'text';
      pw.type = showing ? 'password' : 'text';
      showLink.textContent = (showing ? s.show : s.hide) + ' ' + s.password;
    });

    document.getElementById('av-login-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      hideAlert('av-login-alert');
      const identifier = idEl.value.trim();
      if (!setFieldError('av-login-id', identifier ? '' : s.errIdentifier)) { idEl.focus(); return; }
      sessionStorage.setItem('aiverse-identifier', identifier);
      let path, body;
      if (loginTab === 'password') {
        const pw = document.getElementById('av-login-password').value;
        if (!setFieldError('av-login-password', pw ? '' : s.errPassword)) return;
        path = '/api/auth/login';
        body = {identifier, password: pw};
        if (identifier.indexOf('@') !== -1) body.email = identifier; else body.phone = identifier;
      } else {
        const pics = picBase64s('login');
        const errEl = document.getElementById('err-pics-login');
        if (!pics.length) {
          if (errEl) { errEl.textContent = s.errPictures; errEl.classList.add('av-show'); }
          return;
        }
        path = '/api/auth/login-picture';
        body = {identifier, pictures: pics};
      }
      setCtaBusy('av-login-btn', true, s.loggingIn, s.loginBtn);
      const {status, data} = await authFetch(path, body);
      setCtaBusy('av-login-btn', false, s.loggingIn, s.loginBtn);
      if (data && data.ok && data.user) { completeLogin(data); return; }
      if (status === 403 && data && data.needs_verification) {
        showAlert('av-login-alert', 'warn', '<strong>' + esc(s.errUnverified) + '</strong>');
        goVerify({identifier: data.identifier || identifier, delivery: 'unknown'});
        return;
      }
      if (data && data.auth_mode === 'picture' && loginTab === 'password') {
        showAlert('av-login-alert', 'warn', esc(s.errPictureOnly));
        const picBtn = $q('#av-login-tabs button[data-value="picture"]');
        if (picBtn) picBtn.click();
        return;
      }
      if (status === 401 && loginTab === 'picture') {
        showAlert('av-login-alert', 'error', '<strong>' + esc(s.errPictureMismatch) + '</strong>');
        return;
      }
      showAlert('av-login-alert', 'error', '<strong>' + esc(friendlyError(status, data)) + '</strong>');
    });
  }

  /* ================= REGISTER ================= */
  let regMode = 'password';
  let regGender = '';
  let captchaState = {kind: 'image', id: null};

  async function loadCaptcha() {
    const s = S();
    const stage = document.getElementById('av-captcha-stage');
    if (!stage) return;
    stage.innerHTML = '<p class="muted" style="margin:0">' + esc(s.captchaLoading) + '</p>';
    const {status, data} = await authFetch('/api/auth/captcha?type=' + captchaState.kind, undefined, 'GET');
    if (!document.getElementById('av-captcha-stage')) return;
    if (!data || !data.challenge_id) {
      stage.innerHTML = '<p class="av-err av-show">' + esc(s.captchaFailed) + '</p>'
        + '<p style="margin:10px 0 0"><a href="#" id="av-captcha-retry" style="font-weight:700">' + esc(s.captchaRefresh) + '</a></p>';
      const retry = document.getElementById('av-captcha-retry');
      if (retry) retry.addEventListener('click', (e) => { e.preventDefault(); loadCaptcha(); });
      return;
    }
    captchaState.id = data.challenge_id;
    const visual = data.type === 'math'
      ? '<div class="av-captcha-q">' + esc(data.question || '') + '</div>'
      : '<div class="av-captcha-img">' + (data.svg || '') + '</div>';
    stage.innerHTML = visual
      + fieldHtml('av-captcha-answer', esc(data.type === 'math' ? s.captchaMathPh : s.captchaPh),
          '<input id="av-captcha-answer" type="text" autocomplete="off" autocapitalize="characters" spellcheck="false">')
      + '<p class="av-hint" style="margin:0"><a href="#" id="av-captcha-refresh" style="font-weight:700">' + esc(s.captchaRefresh) + '</a>'
      + ' &nbsp;·&nbsp; <a href="#" id="av-captcha-switch" style="font-weight:700">'
      + esc(captchaState.kind === 'image' ? s.captchaMathLink : s.captchaImageLink) + '</a></p>';
    clearFieldErrorOnInput(['av-captcha-answer']);
    document.getElementById('av-captcha-refresh').addEventListener('click', (e) => { e.preventDefault(); loadCaptcha(); });
    document.getElementById('av-captcha-switch').addEventListener('click', (e) => {
      e.preventDefault();
      captchaState.kind = captchaState.kind === 'image' ? 'math' : 'image';
      loadCaptcha();
    });
  }

  function renderRegister() {
    const s = S();
    const inner = alertHtml('av-reg-alert')
      + '<form id="av-register-form" novalidate>'
      + '<div class="av-sec"><div class="av-sec-head"><span class="av-num">01</span><h3>' + esc(s.secName) + '</h3></div>'
      + '<div class="av-grid3">'
      + fieldHtml('av-first', esc(s.firstName), '<input id="av-first" type="text" autocomplete="given-name">')
      + fieldHtml('av-middle', esc(s.middleName) + ' <span class="av-opt">' + esc(s.optional) + '</span>', '<input id="av-middle" type="text" autocomplete="additional-name">')
      + fieldHtml('av-last', esc(s.lastName), '<input id="av-last" type="text" autocomplete="family-name">')
      + '</div></div>'
      + '<div class="av-sec"><div class="av-sec-head"><span class="av-num">02</span><h3>' + esc(s.secContact) + '</h3></div>'
      + '<p class="av-sec-note">' + esc(s.contactNote) + '</p>'
      + '<div class="av-grid2">'
      + fieldHtml('av-email', esc(s.email), '<input id="av-email" type="email" autocomplete="email" placeholder="' + esc(s.emailPh) + '">')
      + fieldHtml('av-phone', esc(s.phone), '<input id="av-phone" type="tel" autocomplete="tel" placeholder="' + esc(s.phonePh) + '">')
      + '</div></div>'
      + '<div class="av-sec"><div class="av-sec-head"><span class="av-num">03</span><h3>' + esc(s.secAbout) + '</h3></div>'
      + '<div class="av-grid2">'
      + fieldHtml('av-age', esc(s.age), '<input id="av-age" type="number" min="5" max="120" inputmode="numeric" placeholder="' + esc(s.agePh) + '">')
      + '<div class="av-field" id="wrap-av-gender"><label>' + esc(s.gender) + '</label>'
      + segHtml('av-gender', [
          {value: 'male', label: s.male}, {value: 'female', label: s.female}, {value: 'other', label: s.other}
        ], regGender)
      + '<p class="av-err" id="err-av-gender"></p></div>'
      + '</div></div>'
      + '<div class="av-sec"><div class="av-sec-head"><span class="av-num">04</span><h3>' + esc(s.secSignIn) + '</h3></div>'
      + segHtml('av-mode', [
          {value: 'password', label: s.modePassword, sub: s.modePasswordSub},
          {value: 'picture', label: s.modePicture, sub: s.modePictureSub},
          {value: 'both', label: s.modeBoth, sub: s.modeBothSub}
        ], regMode)
      + '<p class="av-hint" id="av-mode-note" style="margin:12px 2px 16px"></p>'
      + '<div id="av-reg-password-pane">'
      + fieldHtml('av-reg-password', esc(s.newPassword),
          '<input id="av-reg-password" type="password" autocomplete="new-password" placeholder="' + esc(s.passwordPh) + '">')
      + '<p class="av-hint" style="margin:-6px 2px 4px">' + esc(s.passwordHint) + '</p>'
      + '</div>'
      + '<div id="av-reg-picture-pane" hidden>'
      + pickerHtml('register')
      + guideHtml()
      + '</div>'
      + '</div>'
      + '<div class="av-sec"><div class="av-sec-head"><span class="av-num">05</span><h3>' + esc(s.secHuman) + '</h3></div>'
      + '<div class="av-captcha"><h3>' + esc(s.captchaTitle) + '</h3><p>' + esc(s.captchaSub) + '</p>'
      + '<div id="av-captcha-stage"></div></div></div>'
      + ctaHtml('av-register-btn', s.registerBtn)
      + '<p class="av-fineprint">' + esc(s.fineprint) + '</p>'
      + '</form>'
      + '<p class="av-alt">' + esc(s.hasAccount) + ' <a href="#/login">' + esc(s.goLogin) + '</a></p>';
    $q('#view').innerHTML = shell(s.sideRegH, s.regEyebrow, s.regTitle, s.regSub, inner);
    bindLangToggle();
    restoreKept();
    bindPicker('register');
    clearFieldErrorOnInput(['av-first', 'av-last', 'av-email', 'av-phone', 'av-age', 'av-reg-password']);

    const applyMode = (mode) => {
      regMode = mode;
      document.getElementById('av-reg-password-pane').hidden = mode === 'picture';
      document.getElementById('av-reg-picture-pane').hidden = mode === 'password';
      document.getElementById('av-mode-note').textContent =
        mode === 'picture' ? s.modeNotePicture : mode === 'both' ? s.modeNoteBoth : s.modeNotePassword;
    };
    bindSeg('av-mode', applyMode);
    applyMode(regMode);
    bindSeg('av-gender', (v) => { regGender = v; setFieldError('av-gender', ''); });
    loadCaptcha();

    document.getElementById('av-register-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      hideAlert('av-reg-alert');
      const val = (id) => document.getElementById(id).value.trim();
      const first = val('av-first'), middle = val('av-middle'), last = val('av-last');
      const email = val('av-email'), phone = val('av-phone');
      const ageRaw = val('av-age');
      const age = Number(ageRaw);
      const password = document.getElementById('av-reg-password').value;
      const pics = picBase64s('register');
      const captchaAnswer = (document.getElementById('av-captcha-answer') || {value: ''}).value.trim();

      let ok = true;
      ok = setFieldError('av-first', first ? '' : s.errFirst) && ok;
      ok = setFieldError('av-last', last ? '' : s.errLast) && ok;
      if (!email && !phone) {
        setFieldError('av-email', s.errContact); setFieldError('av-phone', s.errContact); ok = false;
      } else {
        ok = setFieldError('av-email', !email || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ? '' : s.errEmail) && ok;
        const digits = phone.replace(/[\s\-()]/g, '');
        ok = setFieldError('av-phone', !phone || /^\+?\d{7,15}$/.test(digits) ? '' : s.errPhone) && ok;
      }
      ok = setFieldError('av-age',
        ageRaw && Number.isInteger(age) && age >= 5 && age <= 120 ? '' : s.errAge) && ok;
      ok = setFieldError('av-gender', regGender ? '' : s.errGender) && ok;
      if (regMode !== 'picture') {
        ok = setFieldError('av-reg-password', password.length >= 8 ? '' : s.errPassword) && ok;
      }
      if (regMode !== 'password' && !pics.length) {
        const errEl = document.getElementById('err-pics-register');
        if (errEl) { errEl.textContent = s.errPictures; errEl.classList.add('av-show'); }
        ok = false;
      }
      if (!captchaState.id || !captchaAnswer) {
        setFieldError('av-captcha-answer', s.errCaptcha);
        ok = false;
      }
      if (!ok) {
        const firstBad = $q('#av-register-form .av-invalid input, #av-register-form .av-err.av-show');
        if (firstBad) firstBad.scrollIntoView({block: 'center', behavior: 'smooth'});
        return;
      }

      const body = {
        first_name: first, middle_name: middle, last_name: last,
        name: [first, middle, last].filter(Boolean).join(' '),
        age, gender: regGender, lang: lang(), auth_mode: regMode,
        captcha_id: captchaState.id, captcha_answer: captchaAnswer
      };
      if (email) body.email = email;
      if (phone) body.phone = phone;
      if (regMode !== 'picture') body.password = password;
      if (regMode !== 'password') body.pictures = pics;

      setCtaBusy('av-register-btn', true, s.registering, s.registerBtn);
      const {status, data} = await authFetch('/api/auth/register', body);
      setCtaBusy('av-register-btn', false, s.registering, s.registerBtn);

      if (data && data.ok && data.needs_verification) {
        sessionStorage.setItem('aiverse-identifier', data.identifier || email || phone);
        goVerify({
          identifier: data.identifier || email || phone,
          delivery: data.delivery || 'local_demo',
          code: data.verification_code || '',
          expiresIn: data.code_expires_in || 600,
          resendAfterSec: 60
        });
        return;
      }
      if (data && data.ok && data.user && data.csrf_token) { completeLogin(data); return; }
      if (data && data.ok) {
        sessionStorage.setItem('aiverse-notice', s.verifiedNotice);
        location.hash = '#/login';
        return;
      }
      const raw = String((data && data.error) || '').toLowerCase();
      if (raw.indexOf('email already') !== -1) setFieldError('av-email', s.errEmailTaken);
      if (raw.indexOf('phone already') !== -1) setFieldError('av-phone', s.errPhoneTaken);
      showAlert('av-reg-alert', 'error', '<strong>' + esc(friendlyError(status, data)) + '</strong>');
      if (raw.indexOf('captcha') !== -1) loadCaptcha();
    });
  }

  /* ================= VERIFY ================= */
  function deliveryHtml(state) {
    const s = S();
    const isPhone = state.identifier && state.identifier.indexOf('@') === -1;
    if (state.delivery === 'email') {
      return '<div class="av-alert av-show av-alert-ok"><strong>' + esc(s.sentEmailTitle) + '</strong>'
        + esc(s.sentEmailBody) + '</div>';
    }
    if (state.delivery === 'email_failed') {
      return '<div class="av-alert av-show av-alert-error"><strong>' + esc(s.emailFailedTitle) + '</strong>'
        + esc(s.emailFailedBody) + '</div>';
    }
    if (state.delivery === 'local_demo') {
      return '<div class="av-demo-code"><div class="av-demo-digits" id="av-demo-digits">'
        + esc(state.code || '------') + '</div>'
        + '<p><strong>' + esc(s.localTitle) + '</strong>'
        + esc(isPhone ? s.localBodyPhone : s.localBodyEmail) + '</p></div>';
    }
    return '<div class="av-alert av-show av-alert-info"><strong>' + esc(s.unknownDeliveryTitle) + '</strong>'
      + esc(s.unknownDeliveryBody) + '</div>';
  }

  function renderVerify() {
    const s = S();
    let state = loadVerifyState();
    if (!state || !state.identifier) {
      const inner = alertHtml('av-verify-alert')
        + '<form id="av-verify-id-form" novalidate>'
        + fieldHtml('av-verify-id', esc(s.identifier),
            '<input id="av-verify-id" type="text" autocomplete="username" placeholder="' + esc(s.identifierPh) + '">')
        + ctaHtml('av-verify-id-btn', s.getCode)
        + '</form>'
        + '<p class="av-alt">' + esc(s.hasAccount) + ' <a href="#/login">' + esc(s.goLogin) + '</a></p>';
      $q('#view').innerHTML = shell(s.sideVerH, s.verEyebrow, s.needIdentifierTitle, s.needIdentifierSub, inner);
      bindLangToggle();
      document.getElementById('av-verify-id-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const identifier = document.getElementById('av-verify-id').value.trim();
        if (!setFieldError('av-verify-id', identifier ? '' : s.errIdentifier)) return;
        setCtaBusy('av-verify-id-btn', true, s.resending, s.getCode);
        const {status, data} = await authFetch('/api/auth/verify/resend', {identifier});
        setCtaBusy('av-verify-id-btn', false, s.resending, s.getCode);
        if (data && data.ok) {
          goVerify({identifier, delivery: data.delivery || 'local_demo',
            code: data.verification_code || '', expiresIn: data.code_expires_in || 600, resendAfterSec: 60});
          return;
        }
        if (status === 409) {
          sessionStorage.setItem('aiverse-notice', s.alreadyVerified);
          location.hash = '#/login';
          return;
        }
        showAlert('av-verify-alert', 'error',
          '<strong>' + esc(status === 404 ? s.errNoAccount : friendlyError(status, data)) + '</strong>');
      });
      return;
    }

    const boxes = [0, 1, 2, 3, 4, 5].map((i) =>
      '<input type="text" inputmode="numeric" autocomplete="' + (i === 0 ? 'one-time-code' : 'off')
      + '" maxlength="1" aria-label="' + esc(s.codeLabel) + ' ' + (i + 1) + '" data-code-box="' + i + '">').join('');
    const inner = '<div id="av-delivery">' + deliveryHtml(state) + '</div>'
      + alertHtml('av-verify-alert')
      + '<form id="av-verify-form" novalidate>'
      + '<div class="av-field"><label>' + esc(s.codeLabel) + ' — ' + esc(state.identifier) + '</label>'
      + '<div class="av-code" id="av-code-boxes">' + boxes + '</div>'
      + '<p class="av-err" id="err-av-code"></p></div>'
      + '<div class="av-verify-meta">'
      + '<span id="av-expiry"></span>'
      + '<button type="button" class="av-resend" id="av-resend"></button>'
      + '</div>'
      + ctaHtml('av-verify-btn', s.verifyBtn)
      + '</form>'
      + '<p class="av-alt"><a href="#/login">' + esc(s.goLogin) + '</a></p>';
    $q('#view').innerHTML = shell(s.sideVerH, s.verEyebrow, s.verTitle, s.verSub, inner);
    bindLangToggle();

    const codeInputs = $$q('[data-code-box]');
    const codeValue = () => codeInputs.map((i) => i.value).join('');
    const setCodeError = (msg) => {
      document.getElementById('av-code-boxes').classList.toggle('av-invalid', !!msg);
      const err = document.getElementById('err-av-code');
      err.textContent = msg || '';
      err.classList.toggle('av-show', !!msg);
    };
    codeInputs.forEach((input, i) => {
      input.addEventListener('input', () => {
        input.value = input.value.replace(/\D/g, '').slice(-1);
        setCodeError('');
        if (input.value && i < 5) codeInputs[i + 1].focus();
        if (codeValue().length === 6) submitVerify();
      });
      input.addEventListener('keydown', (e) => {
        if (e.key === 'Backspace' && !input.value && i > 0) codeInputs[i - 1].focus();
      });
      input.addEventListener('paste', (e) => {
        e.preventDefault();
        const text = (e.clipboardData.getData('text') || '').replace(/\D/g, '').slice(0, 6);
        text.split('').forEach((ch, j) => { if (codeInputs[j]) codeInputs[j].value = ch; });
        if (text.length === 6) submitVerify();
        else if (codeInputs[text.length]) codeInputs[text.length].focus();
      });
    });
    if (codeInputs[0]) codeInputs[0].focus();

    /* expiry + resend cooldown timers (self-cleaning) */
    let expiresAt = (state.issuedAt || Date.now()) + (state.expiresIn || 600) * 1000;
    let resendAt = (state.issuedAt || Date.now()) + (state.resendAfterSec || 0) * 1000;
    if (state.delivery === 'unknown') { expiresAt = 0; resendAt = 0; }
    const fmtClock = (ms) => {
      const sec = Math.max(0, Math.ceil(ms / 1000));
      return Math.floor(sec / 60) + ':' + String(sec % 60).padStart(2, '0');
    };
    const paintTimers = () => {
      const expiryEl = document.getElementById('av-expiry');
      const resendBtn = document.getElementById('av-resend');
      if (!expiryEl || !resendBtn) return false;
      const now = Date.now();
      if (!expiresAt) expiryEl.innerHTML = '';
      else if (now >= expiresAt) expiryEl.innerHTML = '<span class="av-timer av-expired">' + esc(s.expired) + '</span>';
      else expiryEl.innerHTML = esc(s.expiresIn) + ' <span class="av-timer">' + fmtClock(expiresAt - now) + '</span>';
      if (now < resendAt) {
        resendBtn.disabled = true;
        resendBtn.textContent = s.resendIn + ' ' + Math.ceil((resendAt - now) / 1000) + ' ' + s.seconds;
      } else {
        resendBtn.disabled = false;
        resendBtn.textContent = s.resend;
      }
      return true;
    };
    paintTimers();
    const timer = setInterval(() => { if (!paintTimers()) clearInterval(timer); }, 500);

    document.getElementById('av-resend').addEventListener('click', async () => {
      hideAlert('av-verify-alert');
      const btn = document.getElementById('av-resend');
      btn.disabled = true;
      btn.textContent = s.resending;
      let {status, data} = await authFetch('/api/auth/verify/resend', {identifier: state.identifier});
      if (status === 404 && data && /not found|no such|unknown route/i.test(String(data.error || ''))) {
        /* older/alternate route name, if the backend ever renames it */
        const alt = await authFetch('/api/auth/resend-code', {identifier: state.identifier});
        if (alt.data && alt.data.ok) { status = alt.status; data = alt.data; }
      }
      if (data && data.ok) {
        state = Object.assign({}, state, {
          delivery: data.delivery || 'local_demo',
          code: data.verification_code || '',
          expiresIn: data.code_expires_in || 600,
          resendAfterSec: 60
        });
        saveVerifyState(state);
        state.issuedAt = Date.now();
        expiresAt = state.issuedAt + state.expiresIn * 1000;
        resendAt = state.issuedAt + 60000;
        document.getElementById('av-delivery').innerHTML = deliveryHtml(state);
        codeInputs.forEach((i) => { i.value = ''; });
        if (codeInputs[0]) codeInputs[0].focus();
        showAlert('av-verify-alert', 'ok', '<strong>' + esc(s.resentTitle) + '</strong>');
        paintTimers();
        return;
      }
      if (status === 429 && data && data.retry_after) {
        resendAt = Date.now() + Number(data.retry_after) * 1000;
        paintTimers();
        return;
      }
      if (status === 409) {
        sessionStorage.setItem('aiverse-notice', s.alreadyVerified);
        location.hash = '#/login';
        return;
      }
      showAlert('av-verify-alert', 'error',
        '<strong>' + esc(status === 404 ? s.errNoAccount : friendlyError(status, data)) + '</strong>');
      paintTimers();
    });

    let submitting = false;
    async function submitVerify() {
      if (submitting) return;
      const code = codeValue();
      if (code.length !== 6) { setCodeError(s.errCode); return; }
      submitting = true;
      hideAlert('av-verify-alert');
      setCtaBusy('av-verify-btn', true, s.verifying, s.verifyBtn);
      const {status, data} = await authFetch('/api/auth/verify', {identifier: state.identifier, code});
      submitting = false;
      setCtaBusy('av-verify-btn', false, s.verifying, s.verifyBtn);
      if (data && data.ok) {
        sessionStorage.removeItem('aiverse-verify');
        clearInterval(timer);
        if (data.user && data.csrf_token) completeLogin(data);
        else {
          sessionStorage.setItem('aiverse-notice', s.verifiedNotice);
          location.hash = '#/login';
        }
        return;
      }
      if (status === 410) { setCodeError(s.errExpiredCode); expiresAt = Date.now() - 1; paintTimers(); return; }
      if (status === 429) { showAlert('av-verify-alert', 'error', '<strong>' + esc(s.errTooManyCodes) + '</strong>'); return; }
      if (status === 409) {
        sessionStorage.setItem('aiverse-notice', s.alreadyVerified);
        location.hash = '#/login';
        return;
      }
      if (status === 404) { showAlert('av-verify-alert', 'error', '<strong>' + esc(s.errNoAccount) + '</strong>'); return; }
      let msg = s.errWrongCode;
      if (data && data.attempts_left != null) msg += ' ' + s.attemptsLeft.replace('{n}', data.attempts_left);
      setCodeError(msg);
      codeInputs.forEach((i) => { i.value = ''; });
      if (codeInputs[0]) codeInputs[0].focus();
    }
    document.getElementById('av-verify-form').addEventListener('submit', (e) => {
      e.preventDefault();
      submitVerify();
    });
  }

  /* ================= SETTINGS: picture password ================= */
  async function mountSettings(view) {
    if (!view || document.getElementById('av-settings-card')) return;
    const s = S();
    const card = document.createElement('section');
    card.className = 'crd st-card av-settings-card';
    card.id = 'av-settings-card';
    card.innerHTML =
      '<div class="crd-head"><div class="crd-head-text"><h3 class="crd-title">' + esc(s.settingsTitle) + '</h3>'
      + '<div class="crd-sub">' + esc(s.settingsSub) + '</div></div></div>'
      + '<div class="crd-body">'
      + '<p class="av-hint" id="av-settings-current" style="margin:0 0 14px">' + esc(s.settingsCurrent) + ': …</p>'
      + pickerHtml('settings')
      + guideHtml()
      + '<div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:20px">'
      + '<button type="button" class="btn btn-primary" id="av-settings-save">' + esc(s.settingsSave) + '</button>'
      + '<button type="button" class="btn btn-outline" id="av-settings-remove" hidden>' + esc(s.settingsRemove) + '</button>'
      + '</div>'
      + '<div class="av-settings-msg">' + alertHtml('av-settings-alert') + '</div>'
      + '</div>';
    const logoutRow = $q('.st-danger', view) || $q('.st-logout', view);
    if (logoutRow && logoutRow.parentNode) logoutRow.parentNode.insertBefore(card, logoutRow);
    else view.appendChild(card);
    bindPicker('settings');

    const paintCurrent = (info) => {
      const el = document.getElementById('av-settings-current');
      if (!el || !info) return;
      const modeName = s.modeNames[info.auth_mode] || info.auth_mode || '';
      const count = info.picture_count || 0;
      el.innerHTML = '<strong>' + esc(s.settingsCurrent) + ':</strong> ' + esc(modeName)
        + ' · ' + esc(count ? s.picturesSet.replace('{n}', count) : s.noPictures);
      const removeBtn = document.getElementById('av-settings-remove');
      if (removeBtn) removeBtn.hidden = !count || info.auth_mode === 'picture';
    };
    try {
      if (typeof ensureCsrf === 'function') await ensureCsrf();
      const {data} = await authFetch('/api/auth/picture-password', undefined, 'GET');
      if (data && data.ok) paintCurrent(data);
      else showAlert('av-settings-alert', 'warn', esc(s.settingsLoadFailed));
    } catch (e) { showAlert('av-settings-alert', 'warn', esc(s.settingsLoadFailed)); }

    document.getElementById('av-settings-save').addEventListener('click', async () => {
      hideAlert('av-settings-alert');
      const pics = picBase64s('settings');
      if (!pics.length) {
        const errEl = document.getElementById('err-pics-settings');
        if (errEl) { errEl.textContent = s.errPictures; errEl.classList.add('av-show'); }
        return;
      }
      const btn = document.getElementById('av-settings-save');
      btn.disabled = true;
      btn.textContent = s.settingsSaving;
      try { if (typeof ensureCsrf === 'function') await ensureCsrf(); } catch (e) { /* try anyway */ }
      const {status, data} = await authFetch('/api/auth/picture-password', {pictures: pics});
      btn.disabled = false;
      btn.textContent = s.settingsSave;
      if (data && data.ok) {
        picStates.settings = [];
        renderPicker('settings');
        paintCurrent(data);
        showAlert('av-settings-alert', 'ok', '<strong>' + esc(s.settingsSaved) + '</strong>');
      } else {
        showAlert('av-settings-alert', 'error', '<strong>' + esc(friendlyError(status, data)) + '</strong>');
      }
    });
    document.getElementById('av-settings-remove').addEventListener('click', async () => {
      if (!window.confirm(s.settingsRemoveConfirm)) return;
      hideAlert('av-settings-alert');
      try { if (typeof ensureCsrf === 'function') await ensureCsrf(); } catch (e) { /* try anyway */ }
      const {status, data} = await authFetch('/api/auth/picture-password', {}, 'DELETE');
      if (data && data.ok) {
        paintCurrent({auth_mode: data.auth_mode || 'password', picture_count: 0});
        showAlert('av-settings-alert', 'ok', '<strong>' + esc(s.settingsRemoved) + '</strong>');
      } else {
        showAlert('av-settings-alert', 'error', '<strong>' + esc(friendlyError(status, data)) + '</strong>');
      }
    });
  }

  window.AIVERSE = {
    renderLogin, renderRegister, renderVerify, mountSettings,
    logoSvg, splashInfo
  };
})();
