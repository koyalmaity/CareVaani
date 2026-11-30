/* CareVaani Language Configuration & Translations for Hindi (hi-IN), Marathi (mr-IN), and English (en-IN) */
window.CareVaaniLang = (() => {
  const STORAGE_KEY = "carevaani_lang";

  const LANGUAGE_CONFIG = {
    "hi-IN": {
      code: "hi-IN",
      shortCode: "hi",
      label: "Hindi — हिंदी",
      recognitionLang: "hi-IN",
      speechLang: "hi-IN",
      introduction:
        "नमस्ते! केयरवाणी में आपका स्वागत है। मैं आपकी मदद के लिए यहाँ हूँ। बताइए, मैं आपकी क्या सहायता कर सकती हूँ?",
    },
    "mr-IN": {
      code: "mr-IN",
      shortCode: "mr",
      label: "Marathi — मराठी",
      recognitionLang: "mr-IN",
      speechLang: "mr-IN",
      introduction:
        "नमस्कार! केअरवाणीमध्ये तुमचे स्वागत आहे. मी तुमची मदत करण्यासाठी येथे आहे. तुम्हाला औषधांची आठवण करून देणे, दैनंदिन कामे आणि आरोग्यविषयक सामान्य माहिती देणे यामध्ये मदत करू शकते. सांगा, मी तुमची काय मदत करू?",
    },
    "en-IN": {
      code: "en-IN",
      shortCode: "en",
      label: "English",
      recognitionLang: "en-IN",
      speechLang: "en-IN",
      introduction:
        "Hello! Welcome to CareVaani. I am here to help you with medicine reminders, daily tasks, appointments, and everyday assistance. How can I help you today?",
    },
  };

  const SHORT_TO_FULL = {
    hi: "hi-IN",
    "hi-in": "hi-IN",
    mr: "mr-IN",
    "mr-in": "mr-IN",
    en: "en-IN",
    "en-in": "en-IN",
  };

  const TRANSLATIONS = {
    "en-IN": {
      tagline: "Your Voice. Your Companion. Your Care.",
      nav_home: "Home",
      nav_medicines: "Medicines",
      nav_messages: "Messages",
      nav_tasks: "Tasks",
      nav_appointments: "Appointments",
      nav_family: "Family",
      nav_settings: "Profile",
      welcome_heading: "Welcome to CareVaani!",
      register_heading: "Create Your CareVaani Account",
      choose_lang_subtitle: "Choose your preferred language to continue.",
      continue_btn: "Continue",
      greeting_namaste: "Namaste",
      auth_welcome: "Welcome Back — Login",
      choose_language: "Which language would you prefer to speak with CareVaani?",
      reg_name_label: "Full Name *",
      reg_name_ph: "e.g., Asha Sharma",
      reg_age_label: "Age *",
      reg_age_ph: "65",
      reg_identifier_label: "Email or Phone Number *",
      reg_identifier_ph: "asha@example.com or 9876543210",
      reg_role_label: "Account Type",
      role_elder: "Senior / Elderly",
      role_family: "Family Caregiver",
      reg_pw_label: "Password * (6+ chars)",
      reg_pw_ph: "Password",
      reg_confirm_pw_label: "Confirm Password *",
      reg_confirm_pw_ph: "Confirm",
      create_account_submit: "Create Account",
      already_account: "Already have an account?",
      login_link: "Login",
      login_identifier: "Email or Phone Number",
      login_identifier_ph: "e.g., asha@example.com or +91-9876543210",
      login_password: "Password",
      login_password_ph: "Enter password",
      forgot_pw: "Forgot password?",
      login_btn: "Sign In",
      new_to_carevaani: "New to CareVaani?",
      create_account_btn: "Create Account",
      forgot_heading: "Reset Password Assistance",
      forgot_identifier_label: "Enter your Email or Phone Number",
      forgot_identifier_ph: "e.g., asha@example.com",
      request_recovery_btn: "Request Recovery",
      cancel_btn: "Cancel",
      show_pw: "Show",
      hide_pw: "Hide",
      demo_elder_btn: "👵 Demo Elder",
      demo_family_btn: "👨‍👩‍👧 Demo Family",
      sos_short: "SOS 112",
      sign_out_btn: "Sign Out",
      home_prompt: "How can I help you today?",
      tap_to_speak: "Tap to Speak",
      listening_label: "Listening... Tap to Stop",
      state_ready: "Ready",
      state_listening: "🎙️ Listening...",
      state_thinking: "💭 Thinking...",
      state_speaking: "🔊 Speaking...",
      type_fallback_btn: "⌨️ Type instead",
      chat_input_ph: "Type your message here...",
      send_btn: "Send",
      hear_again_btn: "🔁 Hear Again",
      stop_btn: "🔇 Stop",
      assistant_placeholder: "Tap the microphone and speak in English, Hindi, or Marathi.",
      pw_mismatch_err: "Passwords do not match. Please enter the same password in both fields.",
      mic_prompt_hint: "Tap the microphone and click 'Allow' when your browser asks for microphone access.",
      mic_blocked_hint: "Microphone permission is blocked in browser settings; enable it or tap 'Type instead'.",
      speech_unavailable_note: "Speech recognition is unavailable in this browser; text fallback is ready.",
      lang_selected_badge: "✓ Selected",
      lang_select_badge: "Select",
      replay_tap_btn: "🔊 Tap to Hear Voice",
      stt_unsupported: "Browser speech recognition is unavailable. Please type your message below.",
      stt_mic_denied: "Microphone permission was denied. Please allow microphone access in your browser or type your message below.",
      stt_no_mic: "No microphone was detected. Please type your message below.",
      stt_no_speech: "I did not hear anything. Tap the microphone again or type your message below.",
      stt_generic_error: "Voice recognition error ({code}). You can type your message below.",
      stt_start_error: "Could not start microphone ({message}). Please type your message below.",
      stt_captured: "Captured: \"{text}\"",
      tts_unsupported: "Speech synthesis is unavailable in this browser. The response text remains visible below.",
      tts_voice_unavailable: "A compatible {lang} voice is unavailable in your current browser, so the text response is shown below. To enable speech: install the {lang} speech voice in your device Speech settings (Windows Settings → Time & language → Speech → Add voices) or use Chrome/Edge with online voices, then refresh.",
      tts_error: "Voice playback encountered a browser error. Please read the response below.",
      assistant_error: "Sorry, something went wrong: {message}",
      settings_saved: "Settings saved!",
      lang_updated_toast: "Language switched to {lang}.",
      med_saved: "Medicine saved!",
      med_updated: "Medicine updated.",
      med_removed: "Medicine removed.",
      dose_confirmed: "Dose confirmed as taken!",
      med_snoozed: "Okay, we will remind you again in 15 minutes.",
      task_added: "Task added!",
      task_updated: "Task updated!",
      task_completed: "Task marked completed!",
      task_deleted: "Task deleted.",
      appt_saved: "Appointment saved!",
      appt_updated: "Appointment updated!",
      appt_completed: "Appointment marked completed.",
      appt_deleted: "Appointment deleted.",
    },
    "hi-IN": {
      tagline: "आपकी आवाज़। आपका साथी। आपकी देखभाल।",
      nav_home: "होम",
      nav_medicines: "दवाइयाँ",
      nav_messages: "संदेश",
      nav_tasks: "काम",
      nav_appointments: "अपॉइंटमेंट",
      nav_family: "परिवार",
      nav_settings: "प्रोफ़ाइल",
      welcome_heading: "केयरवाणी में आपका स्वागत है!",
      register_heading: "अपना केयरवाणी खाता बनाएँ",
      choose_lang_subtitle: "आगे बढ़ने के लिए अपनी पसंदीदा भाषा चुनें।",
      continue_btn: "आगे बढ़ें",
      greeting_namaste: "नमस्ते",
      auth_welcome: "वापसी पर स्वागत है — लॉग इन करें",
      choose_language: "आप केयरवाणी से किस भाषा में बात करना पसंद करेंगे?",
      reg_name_label: "पूरा नाम *",
      reg_name_ph: "उदा. आशा शर्मा",
      reg_age_label: "उम्र *",
      reg_age_ph: "65",
      reg_identifier_label: "ईमेल या फोन नंबर *",
      reg_identifier_ph: "asha@example.com या 9876543210",
      reg_role_label: "खाते का प्रकार",
      role_elder: "वरिष्ठ नागरिक",
      role_family: "परिवार के सदस्य",
      reg_pw_label: "पासवर्ड * (कम से कम 6 अक्षर)",
      reg_pw_ph: "पासवर्ड",
      reg_confirm_pw_label: "पासवर्ड की पुष्टि करें *",
      reg_confirm_pw_ph: "दोबारा लिखें",
      create_account_submit: "खाता बनाएँ",
      already_account: "क्या आपका पहले से खाता है?",
      login_link: "लॉग इन",
      login_identifier: "ईमेल या फोन नंबर",
      login_identifier_ph: "उदा. asha@example.com या +91-9876543210",
      login_password: "पासवर्ड",
      login_password_ph: "पासवर्ड लिखें",
      forgot_pw: "पासवर्ड भूल गए?",
      login_btn: "साइन इन करें",
      new_to_carevaani: "केयरवाणी में नए हैं?",
      create_account_btn: "नया खाता बनाएँ",
      forgot_heading: "पासवर्ड रीसेट सहायता",
      forgot_identifier_label: "अपना ईमेल या फोन नंबर लिखें",
      forgot_identifier_ph: "उदा. asha@example.com",
      request_recovery_btn: "सहायता भेजें",
      cancel_btn: "रद्द करें",
      show_pw: "देखें",
      hide_pw: "छुपाएँ",
      demo_elder_btn: "👵 डेमो वरिष्ठ",
      demo_family_btn: "👨‍👩‍👧 डेमो परिवार",
      sos_short: "SOS 112",
      sign_out_btn: "साइन आउट",
      home_prompt: "आज मैं आपकी क्या मदद कर सकती हूँ?",
      tap_to_speak: "बोलने के लिए दबाएँ",
      listening_label: "सुन रही हूँ... रोकने के लिए दबाएँ",
      state_ready: "तैयार",
      state_listening: "🎙️ सुन रही हूँ...",
      state_thinking: "💭 सोच रही हूँ...",
      state_speaking: "🔊 बोल रही हूँ...",
      type_fallback_btn: "⌨️ लिखकर भेजें",
      chat_input_ph: "यहाँ अपना संदेश लिखें...",
      send_btn: "भेजें",
      hear_again_btn: "🔁 फिर से सुनें",
      stop_btn: "🔇 रोकें",
      assistant_placeholder: "माइक दबाएँ और हिन्दी, मराठी या अंग्रेज़ी में बोलें।",
      pw_mismatch_err: "दोनों पासवर्ड मेल नहीं खा रहे हैं। कृपया एक ही पासवर्ड लिखें।",
      mic_prompt_hint: "माइक दबाएँ और ब्राउज़र द्वारा माइक की अनुमति माँगने पर 'Allow' चुनें।",
      mic_blocked_hint: "ब्राउज़र में माइक अनुमति बंद है; इसे चालू करें या 'लिखकर भेजें' चुनें।",
      speech_unavailable_note: "इस ब्राउज़र में वॉइस पहचान उपलब्ध नहीं है; लिखकर बात करें।",
      lang_selected_badge: "✓ चयनित",
      lang_select_badge: "चुनें",
      replay_tap_btn: "🔊 सुनने के लिए दबाएँ",
      stt_unsupported: "इस ब्राउज़र में वॉइस पहचान उपलब्ध नहीं है। कृपया नीचे संदेश लिखें।",
      stt_mic_denied: "माइक्रोफ़ोन की अनुमति अस्वीकार की गई। कृपया ब्राउज़र में माइक अनुमति दें या नीचे लिखें।",
      stt_no_mic: "कोई माइक्रोफ़ोन नहीं मिला। कृपया नीचे अपना संदेश लिखें।",
      stt_no_speech: "मुझे कुछ सुनाई नहीं दिया। कृपया माइक दोबारा दबाएँ या नीचे लिखें।",
      stt_generic_error: "वॉइस पहचान त्रुटि ({code})। कृपया नीचे अपना संदेश लिखें।",
      stt_start_error: "माइक्रोफ़ोन शुरू नहीं हो सका ({message})। कृपया नीचे लिखकर भेजें।",
      stt_captured: "सुना गया: \"{text}\"",
      tts_unsupported: "इस ब्राउज़र में बोलकर सुनाने की सुविधा उपलब्ध नहीं है। उत्तर नीचे पढ़ा जा सकता है।",
      tts_voice_unavailable: "आपके वर्तमान ब्राउज़र में {lang} की आवाज़ उपलब्ध नहीं है, इसलिए उत्तर नीचे टेक्स्ट में दिखाया गया है। आवाज़ शुरू करने के लिए अपने डिवाइस की Speech सेटिंग (Windows Settings → Time & language → Speech → Add voices) में हिंदी वॉइस जोड़ें या Chrome/Edge में ऑनलाइन वॉइस चालू करके पेज रीफ्रेश करें।",
      tts_error: "ब्राउज़र में आवाज़ चलाने में समस्या आई। कृपया नीचे लिखा उत्तर पढ़ें।",
      assistant_error: "माफ़ कीजिए, कुछ समस्या आई: {message}",
      settings_saved: "सेटिंग्स सहेजी गईं!",
      lang_updated_toast: "भाषा {lang} पर बदल दी गई है।",
      med_saved: "दवाई सहेजी गई!",
      med_updated: "दवाई अपडेट की गई।",
      med_removed: "दवाई हटाई गई।",
      dose_confirmed: "खुराक लेने की पुष्टि दर्ज की गई!",
      med_snoozed: "ठीक है, हम 15 मिनट बाद फिर से याद दिलाएंगे।",
      task_added: "काम जोड़ा गया!",
      task_updated: "काम अपडेट किया गया!",
      task_completed: "काम पूरा चिह्नित किया गया!",
      task_deleted: "काम हटाया गया।",
      appt_saved: "अपॉइंटमेंट सहेजा गया!",
      appt_updated: "अपॉइंटमेंट अपडेट किया गया!",
      appt_completed: "अपॉइंटमेंट पूरा चिह्नित किया गया।",
      appt_deleted: "अपॉइंटमेंट हटाया गया।",
    },
    "mr-IN": {
      tagline: "तुमचा आवाज. तुमचा सोबती. तुमची काळजी.",
      nav_home: "मुख्यपृष्ठ",
      nav_medicines: "औषधे",
      nav_messages: "संदेश",
      nav_tasks: "कामे",
      nav_appointments: "भेटी",
      nav_family: "कुटुंब",
      nav_settings: "प्रोफाइल",
      welcome_heading: "केअरवाणीमध्ये तुमचे स्वागत आहे!",
      register_heading: "तुमचे केअरवाणी खाते तयार करा",
      choose_lang_subtitle: "पुढे जाण्यासाठी तुमची आवडती भाषा निवडा.",
      continue_btn: "पुढे जा",
      greeting_namaste: "नमस्कार",
      auth_welcome: "पुन्हा स्वागत आहे — लॉग इन करा",
      choose_language: "तुम्ही केअरवाणीशी कोणत्या भाषेत बोलणे पसंत कराल?",
      reg_name_label: "पूर्ण नाव *",
      reg_name_ph: "उदा. आशा शर्मा",
      reg_age_label: "वय *",
      reg_age_ph: "65",
      reg_identifier_label: "ईमेल किंवा फोन नंबर *",
      reg_identifier_ph: "asha@example.com किंवा 9876543210",
      reg_role_label: "खात्याचा प्रकार",
      role_elder: "ज्येष्ठ नागरिक",
      role_family: "कुटुंबातील सदस्य",
      reg_pw_label: "पासवर्ड * (किमान 6 अक्षरे)",
      reg_pw_ph: "पासवर्ड",
      reg_confirm_pw_label: "पासवर्डची पुष्टी करा *",
      reg_confirm_pw_ph: "पुन्हा लिहा",
      create_account_submit: "खाते तयार करा",
      already_account: "तुमचे आधीच खाते आहे का?",
      login_link: "लॉग इन",
      login_identifier: "ईमेल किंवा फोन नंबर",
      login_identifier_ph: "उदा. asha@example.com किंवा +91-9876543210",
      login_password: "पासवर्ड",
      login_password_ph: "पासवर्ड लिहा",
      forgot_pw: "पासवर्ड विसरलात?",
      login_btn: "साइन इन करा",
      new_to_carevaani: "केअरवाणीवर नवीन आहात?",
      create_account_btn: "नवीन खाते तयार करा",
      forgot_heading: "पासवर्ड पुनर्प्राप्ती मदत",
      forgot_identifier_label: "तुमचा ईमेल किंवा फोन नंबर लिहा",
      forgot_identifier_ph: "उदा. asha@example.com",
      request_recovery_btn: "मदत पाठवा",
      cancel_btn: "रद्द करा",
      show_pw: "पहा",
      hide_pw: "लपवा",
      demo_elder_btn: "👵 डेमो ज्येष्ठ",
      demo_family_btn: "👨‍👩‍👧 डेमो कुटुंब",
      sos_short: "SOS 112",
      sign_out_btn: "साइन आउट",
      home_prompt: "आज मी तुम्हाला कशी मदत करू शकते?",
      tap_to_speak: "बोलण्यासाठी दाबा",
      listening_label: "ऐकत आहे... थांबवण्यासाठी दाबा",
      state_ready: "तयार",
      state_listening: "🎙️ ऐकत आहे...",
      state_thinking: "💭 विचार करत आहे...",
      state_speaking: "🔊 बोलत आहे...",
      type_fallback_btn: "⌨️ टाइप करून पाठवा",
      chat_input_ph: "येथे तुमचा संदेश लिहा...",
      send_btn: "पाठवा",
      hear_again_btn: "🔁 पुन्हा ऐका",
      stop_btn: "🔇 थांबवा",
      assistant_placeholder: "माइक दाबा आणि मराठी, हिंदी किंवा इंग्रजीमध्ये बोला.",
      pw_mismatch_err: "दोन्ही पासवर्ड जुळत नाहीत. कृपया दोन्हीकडे समान पासवर्ड लिहा.",
      mic_prompt_hint: "माइक दाबा आणि ब्राउझरने विचारल्यास मायक्रोफोनला परवानगी द्या.",
      mic_blocked_hint: "ब्राउझरमध्ये माइक परवानगी बंद आहे; ती सुरू करा किंवा 'टाइप करून पाठवा' वापरा.",
      speech_unavailable_note: "या ब्राउझरमध्ये व्हॉइस ओळख उपलब्ध नाही; टाइप करून संवाद साधा.",
      lang_selected_badge: "✓ निवडलेली",
      lang_select_badge: "निवडा",
      replay_tap_btn: "🔊 ऐकण्यासाठी दाबा",
      stt_unsupported: "या ब्राउझरमध्ये व्हॉइस ओळख उपलब्ध नाही. कृपया खाली संदेश टाइप करा.",
      stt_mic_denied: "मायक्रोफोनची परवानगी नाकारली आहे. कृपया ब्राउझरमध्ये माइक परवानगी द्या किंवा खाली टाइप करा.",
      stt_no_mic: "मायक्रोफोन आढळला नाही. कृपया खाली तुमचा संदेश टाइप करा.",
      stt_no_speech: "मला काही ऐकू आले नाही. कृपया पुन्हा माइक दाबा किंवा खाली टाइप करा.",
      stt_generic_error: "व्हॉइस ओळख त्रुटी ({code}). कृपया खाली तुमचा संदेश टाइप करा.",
      stt_start_error: "मायक्रोफोन सुरू करता आला नाही ({message}). कृपया खाली टाइप करा.",
      stt_captured: "ऐकलेले वाक्य: \"{text}\"",
      tts_unsupported: "या ब्राउझरमध्ये बोलून दाखवण्याची सुविधा उपलब्ध नाही. उत्तर खाली स्क्रीनवर दिसेल.",
      tts_voice_unavailable: "तुमच्या सध्याच्या ब्राउझरमध्ये {lang} आवाज उपलब्ध नाही, त्यामुळे मराठी उत्तर खाली मजकुरात ठेवले आहे. आवाज सुरू करण्यासाठी डिव्हाइसच्या Speech सेटिंग्जमध्ये (Windows Settings → Time & language → Speech → Add voices) मराठी आवाज जोडा किंवा Chrome/Edge मधील ऑनलाइन व्हॉइस सुरू करून पृष्ठ रीफ्रेश करा.",
      tts_error: "ब्राउझरमध्ये आवाज ऐकवताना त्रुटी आली. कृपया खाली दिलेला मजकूर वाचा.",
      assistant_error: "माफ करा, काही तांत्रिक अडचण आली: {message}",
      settings_saved: "सेटिंग्ज जतन केल्या!",
      lang_updated_toast: "भाषा {lang} वर बदलली आहे.",
      med_saved: "औषध जतन केले!",
      med_updated: "औषध अद्ययावत केले.",
      med_removed: "औषध काढून टाकले.",
      dose_confirmed: "औषध घेतल्याची नोंद जतन केली!",
      med_snoozed: "ठीक आहे, १५ मिनिटांनी पुन्हा आठवण करून देऊ.",
      task_added: "काम जोडले!",
      task_updated: "काम अद्ययावत केले!",
      task_completed: "काम पूर्ण झाले म्हणून नोंदवले!",
      task_deleted: "काम काढून टाकले.",
      appt_saved: "भेट जतन केली!",
      appt_updated: "भेट अद्ययावत केली!",
      appt_completed: "भेट पूर्ण झाली म्हणून नोंदवली.",
      appt_deleted: "भेट काढून टाकली.",
    },
  };

  const listeners = new Set();

  function normalizeLanguage(lang) {
    const raw = String(lang || "").trim().toLowerCase().replaceAll("_", "-");
    if (SHORT_TO_FULL[raw]) return SHORT_TO_FULL[raw];
    const short = raw.split("-")[0];
    if (SHORT_TO_FULL[short]) return SHORT_TO_FULL[short];
    return "hi-IN";
  }

  let current = normalizeLanguage(localStorage.getItem(STORAGE_KEY) || "hi-IN");

  function getLanguage() {
    return current;
  }

  function getConfig(lang = current) {
    const code = normalizeLanguage(lang);
    return LANGUAGE_CONFIG[code] || LANGUAGE_CONFIG["hi-IN"];
  }

  function getIntroduction(lang = current) {
    return getConfig(lang).introduction;
  }

  function _humanizeKey(key) {
    return String(key || "").replaceAll("_", " ").trim();
  }

  function _formatVars(str, vars) {
    if (!vars || typeof vars !== "object") return str;
    return Object.entries(vars).reduce(
      (acc, [k, v]) => acc.replaceAll(`{${k}}`, String(v ?? "")),
      str
    );
  }

  function t(key, fallbackText = "", vars = null) {
    const active = TRANSLATIONS[current];
    let resolved = "";
    if (active && typeof active[key] === "string") {
      resolved = active[key];
    } else {
      const english = TRANSLATIONS["en-IN"];
      if (english && typeof english[key] === "string") {
        resolved = english[key];
      } else {
        resolved = fallbackText || _humanizeKey(key);
      }
    }
    return _formatVars(resolved, vars);
  }

  function syncLanguageUI() {
    document.documentElement.lang = current.split("-")[0];

    const headerSelect = document.getElementById("language-select");
    if (headerSelect && headerSelect.value !== current) headerSelect.value = current;

    const profSelect = document.getElementById("prof-lang");
    if (profSelect && profSelect.value !== current) profSelect.value = current;

    const regInput = document.getElementById("reg-selected-language");
    if (regInput) regInput.value = current;

    document.querySelectorAll("[data-reg-lang], [data-session-lang]").forEach((card) => {
      const cardLang = card.dataset.sessionLang || card.dataset.regLang;
      const isSelected = cardLang === current;
      card.classList.toggle("active", isSelected);
      card.setAttribute("aria-checked", String(isSelected));
      const checkEl = card.querySelector(".lang-check");
      if (checkEl) {
        checkEl.textContent = isSelected ? t("lang_selected_badge") : t("lang_select_badge");
      }
    });
  }

  function applyTranslations() {
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (!el.hasAttribute("data-i18n-default")) {
        el.setAttribute("data-i18n-default", el.textContent.trim());
      }
      const fallback = el.getAttribute("data-i18n-default") || "";
      el.textContent = t(key, fallback);
    });

    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      const key = el.getAttribute("data-i18n-placeholder");
      if (!el.hasAttribute("data-i18n-ph-default")) {
        el.setAttribute("data-i18n-ph-default", el.getAttribute("placeholder") || "");
      }
      const fallback = el.getAttribute("data-i18n-ph-default") || "";
      el.setAttribute("placeholder", t(key, fallback));
    });

    syncLanguageUI();
  }

  function onChange(listener) {
    if (typeof listener === "function") listeners.add(listener);
    return () => listeners.delete(listener);
  }

  function setLanguage(lang) {
    const normalized = normalizeLanguage(lang);
    if (!TRANSLATIONS[normalized]) return;
    current = normalized;
    localStorage.setItem(STORAGE_KEY, normalized);
    applyTranslations();
    listeners.forEach((fn) => {
      try {
        fn(normalized, getConfig(normalized));
      } catch {
        // Ignore listener errors
      }
    });
  }

  return {
    LANGUAGE_CONFIG,
    normalizeLanguage,
    getLanguage,
    getConfig,
    getIntroduction,
    setLanguage,
    t,
    applyTranslations,
    onChange,
  };
})();
