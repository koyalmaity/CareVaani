/* CareVaani Language Helper supporting English (en-IN), Hindi (hi-IN), and Marathi (mr-IN) */
window.CareVaaniLang = (() => {
  const STORAGE_KEY = "carevaani_lang";

  const TRANSLATIONS = {
    "en-IN": {
      tagline: "Your Voice. Your Companion. Your Care.",
      nav_home: "Home",
      nav_medicines: "Medicines",
      nav_tasks: "Tasks & Visits",
      nav_family: "Family",
      nav_settings: "Settings",
      disclaimer_prefix: "Care Note:",
      disclaimer_text:
        "CareVaani is a daily companion and is NOT a replacement for qualified medical professionals. In an emergency, call 112.",
      auth_welcome: "Sign In to CareVaani",
      auth_subtitle: "Your voice-first daily companion. Choose your language and sign in.",
      choose_language: "Choose Your Language",
      tab_login: "Sign In",
      tab_register: "Create Account",
      login_email: "Email Address",
      login_password: "Password",
      login_btn: "Sign In",
      demo_heading: "Or Try Instant Demo (No API keys needed)",
      sos_button: "EMERGENCY SOS",
      voice_companion_title: "Voice Companion (Demo Mode)",
      tap_to_speak: "Tap to Speak",
      listening_label: "Listening... Tap to Stop",
      speak_reminders: "🔊 Read My Reminders",
      type_fallback_btn: "⌨️ Type instead",
      upcoming_meds: "Upcoming Medicines",
      upcoming_tasks: "Upcoming Tasks",
      health_checkin: "How Are You Feeling?",
    },
    "hi-IN": {
      tagline: "आपकी आवाज़। आपका साथी। आपकी देखभाल।",
      nav_home: "होम",
      nav_medicines: "दवाइयाँ",
      nav_tasks: "काम और डॉक्टर",
      nav_family: "परिवार",
      nav_settings: "सेटिंग्स",
      disclaimer_prefix: "ध्यान दें:",
      disclaimer_text:
        "केयरवाणी एक दैनिक साथी है, यह डॉक्टर या चिकित्सा सलाह का विकल्प नहीं है। आपातकाल में 112 पर कॉल करें।",
      auth_welcome: "केयरवाणी में साइन इन करें",
      auth_subtitle: "आपका आवाज़-आधारित दैनिक साथी। अपनी भाषा चुनें और साइन इन करें।",
      choose_language: "अपनी भाषा चुनें",
      tab_login: "साइन इन",
      tab_register: "नया खाता बनाएँ",
      login_email: "ईमेल पता",
      login_password: "पासवर्ड",
      login_btn: "साइन इन करें",
      demo_heading: "या तुरंत डेमो आज़माएँ",
      sos_button: "आपातकालीन SOS",
      voice_companion_title: "आवाज़ साथी (डेमो मोड)",
      tap_to_speak: "बोलने के लिए दबाएँ",
      listening_label: "सुन रहा हूँ... रोकने के लिए दबाएँ",
      speak_reminders: "🔊 रिमाइंडर सुनें",
      type_fallback_btn: "⌨️ लिखकर भेजें",
      upcoming_meds: "आने वाली दवाइयाँ",
      upcoming_tasks: "आने वाले काम",
      health_checkin: "आज तबीयत कैसी है?",
    },
    "mr-IN": {
      tagline: "तुमचा आवाज. तुमचा सोबती. तुमची काळजी.",
      nav_home: "मुख्यपृष्ठ",
      nav_medicines: "औषधे",
      nav_tasks: "कामे आणि भेटी",
      nav_family: "कुटुंब",
      nav_settings: "सेटिंग्ज",
      disclaimer_prefix: "महत्त्वाची सूचना:",
      disclaimer_text:
        "केअरवाणी हा दैनंदिन सोबती आहे, डॉक्टरांच्या सल्ल्याचा पर्याय नाही. आणीबाणीत 112 वर कॉल करा.",
      auth_welcome: "केअरवाणीमध्ये साइन इन करा",
      auth_subtitle: "तुमचा आवाज-आधारित सोबती. तुमची भाषा निवडा आणि साइन इन करा.",
      choose_language: "तुमची भाषा निवडा",
      tab_login: "साइन इन",
      tab_register: "नवीन खाते तयार करा",
      login_email: "ईमेल पत्ता",
      login_password: "पासवर्ड",
      login_btn: "साइन इन करा",
      demo_heading: "किंवा झटपट डेमो पहा",
      sos_button: "आणीबाणी SOS",
      voice_companion_title: "आवाज सोबती (डेमो मोड)",
      tap_to_speak: "बोलण्यासाठी दाबा",
      listening_label: "ऐकत आहे... थांबवण्यासाठी दाबा",
      speak_reminders: "🔊 आठवणी ऐका",
      type_fallback_btn: "⌨️ टाइप करून पाठवा",
      upcoming_meds: "पुढील औषधे",
      upcoming_tasks: "पुढील कामे",
      health_checkin: "आज कसे वाटत आहे?",
    },
  };

  let current = localStorage.getItem(STORAGE_KEY) || "en-IN";
  if (!TRANSLATIONS[current]) current = "en-IN";

  function getLanguage() {
    return current;
  }

  function t(key) {
    return (TRANSLATIONS[current] && TRANSLATIONS[current][key]) || TRANSLATIONS["en-IN"][key] || key;
  }

  function syncLanguageUI() {
    const headerSelect = document.getElementById("language-select");
    if (headerSelect && headerSelect.value !== current) headerSelect.value = current;

    const regSelect = document.getElementById("reg-language");
    if (regSelect && regSelect.value !== current) regSelect.value = current;

    const loginSelect = document.getElementById("login-language");
    if (loginSelect && loginSelect.value !== current) loginSelect.value = current;

    document.querySelectorAll("[data-lang-choice]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.langChoice === current);
    });
  }

  function applyTranslations() {
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      el.textContent = t(key);
    });
    syncLanguageUI();
  }

  function setLanguage(lang) {
    if (!TRANSLATIONS[lang]) return;
    current = lang;
    localStorage.setItem(STORAGE_KEY, lang);
    applyTranslations();
  }

  return {
    getLanguage,
    setLanguage,
    t,
    applyTranslations,
  };
})();
