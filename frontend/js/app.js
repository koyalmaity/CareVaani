/* CareVaani Main Frontend Application Controller */
window.CareVaaniApp = (() => {
  let currentUser = null;
  let currentConversationId = null;
  let conversationHistory = [];
  let currentVoiceState = "idle";
  let announcementTimer = null;
  let pendingAuthSession = null;
  let isRequestInFlight = false;
  let lastSubmittedUtterance = { key: "", ts: 0 };
  let sessionEntrySeq = 0;
  let voiceHomeInitialized = false;
  const renderedResponseIds = new Set();
  const seenAnnouncementKeys = new Set();

  function generateRequestId() {
    if (window.crypto && typeof window.crypto.randomUUID === "function") {
      return window.crypto.randomUUID();
    }
    return `req_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;
  }

  function toast(message, isError = false) {
    const el = document.getElementById("app-toast");
    if (!el) return;
    el.textContent = message;
    el.classList.remove("hidden", "error");
    if (isError) el.classList.add("error");
    clearTimeout(toast._timer);
    toast._timer = setTimeout(() => el.classList.add("hidden"), 4500);
  }

  function setVoiceState(state) {
    currentVoiceState = state || "idle";
    const micBtn = document.getElementById("mic-btn");
    const micLabel = document.getElementById("mic-btn-label");
    if (micBtn && micLabel) {
      const isListening = currentVoiceState === "listening";
      micBtn.classList.toggle("listening", isListening);
      micBtn.setAttribute("aria-pressed", String(isListening));
      micBtn.disabled = isRequestInFlight;
      micLabel.textContent = isListening
        ? window.CareVaaniLang.t("listening_label")
        : window.CareVaaniLang.t("tap_to_speak");
    }
  }

  function appendTranscript(sender, text, options = {}) {
    if (options.responseId) {
      const rid = String(options.responseId);
      if (renderedResponseIds.has(rid)) return;
      if (renderedResponseIds.size > 200) renderedResponseIds.clear();
      renderedResponseIds.add(rid);
    }

    const box = document.getElementById("transcript-box");
    if (!box) return;
    const emptyNote = box.querySelector(".empty-note");
    if (emptyNote) emptyNote.remove();

    const bubble = document.createElement("div");
    bubble.className = `msg-bubble ${sender} ${options.isEmergency ? "emergency" : ""}`;
    if (options.responseId) {
      bubble.dataset.responseId = String(options.responseId);
    }

    const meta = document.createElement("div");
    meta.className = "msg-meta";
    meta.textContent = sender === "user" ? `${currentUser?.full_name || "You"}` : "CareVaani";

    const body = document.createElement("div");
    body.textContent = text;

    bubble.appendChild(meta);
    bubble.appendChild(body);

    if (options.disclaimer) {
      const disc = document.createElement("div");
      disc.className = "item-meta";
      disc.style.marginTop = "4px";
      disc.textContent = options.disclaimer;
      bubble.appendChild(disc);
    }

    box.appendChild(bubble);
    box.scrollTop = box.scrollHeight;
  }

  async function sendVoiceOrTextMessage(text) {
    const clean = (text || "").trim();
    if (!clean || !currentUser || isRequestInFlight) return;

    const lang = window.CareVaaniLang.getLanguage();
    const now = Date.now();
    const uttKey = `${lang}:${clean.toLowerCase()}`;
    if (uttKey === lastSubmittedUtterance.key && now - lastSubmittedUtterance.ts < 2000) {
      return;
    }
    lastSubmittedUtterance = { key: uttKey, ts: now };

    isRequestInFlight = true;
    window.CareVaaniVoiceInput.stop();
    window.CareVaaniVoiceOutput.stop();

    const submitBtn = document.querySelector("#text-chat-form button[type='submit']");
    if (submitBtn) submitBtn.disabled = true;

    const requestId = generateRequestId();
    appendTranscript("user", clean, { responseId: `user_${requestId}` });
    setVoiceState("thinking");

    try {
      const res = await window.CareVaaniAPI.post("/api/voice/message", {
        request_id: requestId,
        user_id: currentUser.id,
        text: clean,
        message: clean,
        language: lang,
        conversation_id: currentConversationId,
        history: conversationHistory.slice(-10),
      });

      const replyText = res.answer || res.reply_text || "";
      const responseId = res.response_id || requestId;
      const replyLang = window.CareVaaniLang.normalizeLanguage(res.language || lang);
      currentConversationId = res.conversation_id;

      conversationHistory.push(
        { sender: "user", content: clean },
        { sender: "assistant", content: replyText }
      );
      if (conversationHistory.length > 24) {
        conversationHistory = conversationHistory.slice(-20);
      }

      appendTranscript("assistant", replyText, {
        responseId,
        isEmergency: res.is_emergency,
        disclaimer: res.disclaimer,
      });

      if (res.is_emergency && res.emergency_details) {
        window.CareVaaniEmergency.showEmergencyModal(res.emergency_details);
      }

      if (res.action_executed) {
        window.CareVaaniMedicines.loadAll();
        window.CareVaaniTasks.loadAll();
        window.CareVaaniAppointments.loadAll();
      }

      await window.CareVaaniVoiceOutput.speak(replyText, replyLang, setVoiceState, { responseId });

      window.CareVaaniMessages.loadAll();
    } catch (err) {
      setVoiceState("idle");
      appendTranscript(
        "assistant",
        window.CareVaaniLang.t("assistant_error", "Sorry, something went wrong: {message}", {
          message: err.message,
        }),
        { responseId: `err_${requestId}` }
      );
    } finally {
      isRequestInFlight = false;
      if (submitBtn) submitBtn.disabled = false;
      const micBtn = document.getElementById("mic-btn");
      if (micBtn) micBtn.disabled = false;
    }
  }

  function showScreen(screenName) {
    if (!currentUser) {
      document.getElementById("app-shell").classList.add("hidden");
      document.getElementById("auth-screen").classList.remove("hidden");
      return;
    }

    document.querySelectorAll(".screen").forEach((el) => el.classList.remove("active"));
    const target = document.getElementById(`screen-${screenName}`);
    if (target) target.classList.add("active");

    document.querySelectorAll(".nav-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.screen === screenName);
    });

    if (screenName === "messages") {
      window.CareVaaniMessages.loadAll();
    }
  }

  async function refreshHeaderUser() {
    try {
      currentUser = await window.CareVaaniAPI.get("/api/auth/me");
      document.getElementById("header-user-name").textContent = `${currentUser.full_name} (${currentUser.role})`;
      const namaste = window.CareVaaniLang.t("greeting_namaste", "Namaste");
      document.getElementById("home-welcome-heading").textContent = `${namaste}, ${currentUser.full_name}!`;
    } catch {
      // Ignore if logged out
    }
  }

  async function showPostLoginLanguageScreen(user, options = {}) {
    pendingAuthSession = { user, isNewUser: Boolean(options.isNewUser) };
    let savedLang = "hi-IN";
    try {
      const profile = await window.CareVaaniAPI.get("/api/users/profile");
      if (profile && profile.preferred_language) {
        savedLang = profile.preferred_language;
      }
    } catch {
      // Fallback to default if profile unavailable
    }

    window.CareVaaniLang.setLanguage(savedLang);
    document.getElementById("auth-screen").classList.add("hidden");
    document.getElementById("app-shell").classList.add("hidden");
    document.getElementById("language-screen").classList.remove("hidden");
    const langFeedback = document.getElementById("lang-screen-feedback");
    if (langFeedback) langFeedback.textContent = "";
  }

  async function enterWorkspace(user, options = {}) {
    currentUser = user;
    pendingAuthSession = null;
    sessionEntrySeq += 1;
    if (options.fromLanguageScreen) {
      currentConversationId = null;
      conversationHistory = [];
      renderedResponseIds.clear();
      seenAnnouncementKeys.clear();
      window.CareVaaniVoiceOutput.clearSpokenHistory();
    }
    if (options.selectedLanguage) {
      window.CareVaaniLang.setLanguage(options.selectedLanguage);
    }
    document.getElementById("auth-screen").classList.add("hidden");
    document.getElementById("language-screen").classList.add("hidden");
    document.getElementById("app-shell").classList.remove("hidden");

    document.getElementById("header-user-name").textContent = `${user.full_name} (${user.role})`;

    await Promise.all([
      window.CareVaaniMedicines.loadAll(),
      window.CareVaaniMessages.loadAll(),
      window.CareVaaniTasks.loadAll(),
      window.CareVaaniAppointments.loadAll(),
      window.CareVaaniFamily.loadForUser(user),
      window.CareVaaniSettings.loadAll(user),
    ]);

    if (options.selectedLanguage) {
      window.CareVaaniLang.setLanguage(options.selectedLanguage);
    }

    const namaste = window.CareVaaniLang.t("greeting_namaste", "Namaste");
    document.getElementById("home-welcome-heading").textContent = `${namaste}, ${user.full_name}!`;

    showScreen(user.role === "family" ? "family" : "home");

    await speakIntroduction(user, { ...options, sessionSeq: sessionEntrySeq });

    if (user.role === "elder") {
      startAnnouncementPolling(user);
    }
  }

  async function speakIntroduction(user, options = {}) {
    const lang = window.CareVaaniLang.getLanguage();
    const introMsg = window.CareVaaniLang.getIntroduction(lang);
    const introResponseId = `intro_${user.id || "0"}_${options.sessionSeq || sessionEntrySeq}_${lang}`;
    const box = document.getElementById("transcript-box");
    if (box && options.fromLanguageScreen) {
      box.innerHTML = "";
    }
    appendTranscript("assistant", introMsg, { responseId: introResponseId });

    const speakResult = await window.CareVaaniVoiceOutput.speak(introMsg, lang, setVoiceState, {
      responseId: introResponseId,
    });

    const supportNote = document.getElementById("voice-support-note");
    if (
      supportNote &&
      (!speakResult || speakResult.reason === "ok") &&
      options.isNewUser &&
      navigator.permissions &&
      typeof navigator.permissions.query === "function"
    ) {
      try {
        const perm = await navigator.permissions.query({ name: "microphone" });
        if (perm.state === "prompt") {
          supportNote.textContent = window.CareVaaniLang.t("mic_prompt_hint");
          supportNote.classList.remove("voice-warning");
        } else if (perm.state === "denied") {
          supportNote.textContent = window.CareVaaniLang.t("mic_blocked_hint");
          supportNote.classList.add("voice-warning");
        }
      } catch {
        // Ignore browsers that don't support microphone permission query
      }
    }
  }

  function startAnnouncementPolling(user) {
    stopAnnouncementPolling();
    const poll = async () => {
      if (!currentUser) return;
      try {
        const res = await fetch(`/voice/announcements?user_id=${encodeURIComponent(user.id)}`);
        if (!res.ok) return;
        const items = await res.json();
        if (Array.isArray(items) && items.length) {
          const lang = window.CareVaaniLang.getLanguage();
          for (const a of items) {
            const annKey = `ann_${a.kind}_${a.text}_${lang}`;
            if (seenAnnouncementKeys.has(annKey)) continue;
            seenAnnouncementKeys.add(annKey);
            appendTranscript("assistant", `[${a.kind.toUpperCase()}] ${a.text}`, {
              responseId: annKey,
            });
            toast(a.text);
            await window.CareVaaniVoiceOutput.speak(a.text, lang, setVoiceState, {
              responseId: annKey,
            });
          }
        }
      } catch {
        // Ignore transient polling errors
      }
    };
    announcementTimer = setInterval(poll, 20000);
  }

  function stopAnnouncementPolling() {
    if (announcementTimer) {
      clearInterval(announcementTimer);
      announcementTimer = null;
    }
  }

  function signOut() {
    stopAnnouncementPolling();
    window.CareVaaniVoiceInput.stop();
    window.CareVaaniVoiceOutput.stop();
    window.CareVaaniAPI.setToken("");
    currentUser = null;
    pendingAuthSession = null;
    currentConversationId = null;
    conversationHistory = [];
    isRequestInFlight = false;
    renderedResponseIds.clear();
    seenAnnouncementKeys.clear();
    window.CareVaaniVoiceOutput.clearSpokenHistory();
    document.getElementById("app-shell").classList.add("hidden");
    document.getElementById("language-screen").classList.add("hidden");
    document.getElementById("auth-screen").classList.remove("hidden");
    document.getElementById("page-register").classList.add("hidden");
    document.getElementById("page-login").classList.remove("hidden");
    const authCard = document.getElementById("auth-card");
    if (authCard) authCard.classList.add("login-mode");
  }

  function bindPasswordToggle(btnId, inputId) {
    const btn = document.getElementById(btnId);
    const input = document.getElementById(inputId);
    if (!btn || !input) return;
    btn.addEventListener("click", () => {
      const showing = input.type === "text";
      input.type = showing ? "password" : "text";
      btn.setAttribute("data-i18n", showing ? "show_pw" : "hide_pw");
      btn.textContent = window.CareVaaniLang.t(showing ? "show_pw" : "hide_pw");
    });
  }

  function initAuth() {
    const pageLogin = document.getElementById("page-login");
    const pageRegister = document.getElementById("page-register");
    const loginForm = document.getElementById("login-form");
    const regForm = document.getElementById("register-form");
    const forgotBox = document.getElementById("forgot-password-box");
    const forgotForm = document.getElementById("forgot-password-form");
    const forgotFeedback = document.getElementById("forgot-feedback");
    const feedback = document.getElementById("auth-feedback");

    bindPasswordToggle("toggle-login-pw", "login-password");
    bindPasswordToggle("toggle-reg-pw", "reg-password");
    bindPasswordToggle("toggle-reg-confirm-pw", "reg-confirm-password");

    document.querySelectorAll("[data-session-lang]").forEach((card) => {
      card.addEventListener("click", () => {
        window.CareVaaniLang.setLanguage(card.dataset.sessionLang);
      });
    });

    const continueLangBtn = document.getElementById("continue-lang-btn");
    if (continueLangBtn) {
      continueLangBtn.addEventListener("click", async () => {
        if (!pendingAuthSession) return;
        const langFeedback = document.getElementById("lang-screen-feedback");
        const selectedLang = window.CareVaaniLang.getLanguage();
        window.CareVaaniVoiceOutput.preloadVoices();
        try {
          await window.CareVaaniAPI.put("/api/users/profile", {
            preferred_language: selectedLang,
          });
          await enterWorkspace(pendingAuthSession.user, {
            isNewUser: pendingAuthSession.isNewUser,
            fromLanguageScreen: true,
            selectedLanguage: selectedLang,
          });
        } catch (err) {
          if (langFeedback) langFeedback.textContent = err.message;
        }
      });
    }

    const authCard = document.getElementById("auth-card");

    document.getElementById("go-register-btn").addEventListener("click", () => {
      pageLogin.classList.add("hidden");
      pageRegister.classList.remove("hidden");
      if (authCard) authCard.classList.remove("login-mode");
      feedback.textContent = "";
    });

    document.getElementById("go-login-btn").addEventListener("click", () => {
      pageRegister.classList.add("hidden");
      pageLogin.classList.remove("hidden");
      if (authCard) authCard.classList.add("login-mode");
      feedback.textContent = "";
    });

    document.getElementById("open-forgot-btn").addEventListener("click", () => {
      forgotBox.classList.toggle("hidden");
      forgotFeedback.textContent = "";
    });

    document.getElementById("close-forgot-btn").addEventListener("click", () => {
      forgotBox.classList.add("hidden");
    });

    forgotForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      forgotFeedback.textContent = "";
      try {
        const res = await window.CareVaaniAPI.post("/api/auth/forgot-password", {
          identifier: document.getElementById("forgot-identifier").value.trim(),
        });
        forgotFeedback.textContent = res.message;
      } catch (err) {
        forgotFeedback.textContent = err.message;
      }
    });

    // Login -> Post-Login Language Selection Screen
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      feedback.textContent = "";
      try {
        const res = await window.CareVaaniAPI.post("/api/auth/login", {
          identifier: document.getElementById("login-identifier").value.trim(),
          password: document.getElementById("login-password").value,
        });
        window.CareVaaniAPI.setToken(res.access_token);
        await showPostLoginLanguageScreen(res.user, { isNewUser: false });
      } catch (err) {
        feedback.textContent = err.message;
      }
    });

    // Register (without language field) -> Post-Login Language Selection Screen
    regForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      feedback.textContent = "";
      const pw = document.getElementById("reg-password").value;
      const confirmPw = document.getElementById("reg-confirm-password").value;
      if (pw !== confirmPw) {
        feedback.textContent = window.CareVaaniLang.t("pw_mismatch_err");
        document.getElementById("reg-confirm-password").focus();
        return;
      }

      const ageRaw = document.getElementById("reg-age").value;
      const ageVal = ageRaw ? parseInt(ageRaw, 10) : null;

      try {
        const res = await window.CareVaaniAPI.post("/api/auth/register", {
          full_name: document.getElementById("reg-name").value.trim(),
          identifier: document.getElementById("reg-identifier").value.trim(),
          age: ageVal,
          password: pw,
          role: document.getElementById("reg-role").value,
        });
        window.CareVaaniAPI.setToken(res.access_token);
        await showPostLoginLanguageScreen(res.user, { isNewUser: true });
      } catch (err) {
        feedback.textContent = err.message;
      }
    });

    document.getElementById("demo-elder-btn").addEventListener("click", async () => {
      try {
        const res = await window.CareVaaniAPI.post("/api/auth/demo-login?role=elder", {});
        window.CareVaaniAPI.setToken(res.access_token);
        await showPostLoginLanguageScreen(res.user, { isNewUser: true });
      } catch (err) {
        feedback.textContent = err.message;
      }
    });

    document.getElementById("demo-family-btn").addEventListener("click", async () => {
      try {
        const res = await window.CareVaaniAPI.post("/api/auth/demo-login?role=family", {});
        window.CareVaaniAPI.setToken(res.access_token);
        await showPostLoginLanguageScreen(res.user, { isNewUser: false });
      } catch (err) {
        feedback.textContent = err.message;
      }
    });
  }

  function initVoiceAndHome() {
    if (voiceHomeInitialized) return;
    voiceHomeInitialized = true;

    const supportNote = document.getElementById("voice-support-note");
    const textChatForm = document.getElementById("text-chat-form");
    const toggleChatBtn = document.getElementById("toggle-text-chat-btn");

    if (!window.CareVaaniVoiceInput.isSupported()) {
      supportNote.textContent = window.CareVaaniLang.t("speech_unavailable_note");
      supportNote.classList.add("voice-warning");
      textChatForm.classList.remove("hidden");
    } else {
      supportNote.textContent = "";
      supportNote.classList.remove("voice-warning");
    }

    if (toggleChatBtn) {
      toggleChatBtn.addEventListener("click", () => {
        textChatForm.classList.toggle("hidden");
        if (!textChatForm.classList.contains("hidden")) {
          document.getElementById("chat-text-input").focus();
        }
      });
    }

    document.getElementById("mic-btn").addEventListener("click", () => {
      if (isRequestInFlight) return;
      if (window.CareVaaniVoiceInput.getListeningState()) {
        window.CareVaaniVoiceInput.stop();
        setVoiceState("idle");
        return;
      }

      const wasSpeaking = window.CareVaaniVoiceOutput.isSpeaking();
      window.CareVaaniVoiceOutput.stop();
      const lang = window.CareVaaniLang.getLanguage();
      if (!window.CareVaaniVoiceInput.isSupported()) {
        const errMsg = window.CareVaaniLang.t("stt_unsupported");
        supportNote.textContent = errMsg;
        supportNote.classList.add("voice-warning");
        textChatForm.classList.remove("hidden");
        const chatInput = document.getElementById("chat-text-input");
        if (chatInput) chatInput.focus();
        toast(errMsg, true);
        return;
      }

      const startRecognition = () => {
        if (isRequestInFlight || window.CareVaaniVoiceOutput.isSpeaking()) return;
        supportNote.textContent = "";
        supportNote.classList.remove("voice-warning");
        window.CareVaaniVoiceInput.start({
          language: lang,
          canStart: () => !isRequestInFlight && !window.CareVaaniVoiceOutput.isSpeaking(),
          onStateChange: setVoiceState,
          onTranscript: (transcript) => {
            sendVoiceOrTextMessage(transcript);
          },
          onError: (errMsg) => {
            supportNote.textContent = errMsg;
            supportNote.classList.add("voice-warning");
            textChatForm.classList.remove("hidden");
            toast(errMsg, true);
          },
        });
      };

      // Brief delay when stopping assistant TTS prevents CareVaani from capturing its own audio
      if (wasSpeaking) {
        setTimeout(startRecognition, 150);
      } else {
        startRecognition();
      }
    });

    const replayBtn = document.getElementById("replay-voice-btn");
    if (replayBtn) {
      replayBtn.addEventListener("click", () => {
        window.CareVaaniVoiceOutput.replayLast(setVoiceState);
      });
    }

    document.getElementById("stop-speaking-btn").addEventListener("click", () => {
      window.CareVaaniVoiceOutput.stop();
      setVoiceState("idle");
    });

    textChatForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const input = document.getElementById("chat-text-input");
      const val = input.value.trim();
      if (!val) return;
      input.value = "";
      await sendVoiceOrTextMessage(val);
    });

    // Quick-fill & voice dictation helpers on Medicines and Tasks pages
    document.querySelectorAll("[data-fill-target]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const el = document.getElementById(btn.dataset.fillTarget);
        if (el) el.value = btn.dataset.fillValue;
      });
    });

    document.querySelectorAll("[data-dictate-target]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const targetEl = document.getElementById(btn.dataset.dictateTarget);
        if (!targetEl) return;
        window.CareVaaniVoiceInput.start({
          language: window.CareVaaniLang.getLanguage(),
          onStateChange: setVoiceState,
          onTranscript: (transcript) => {
            targetEl.value = transcript;
            toast(window.CareVaaniLang.t("stt_captured", 'Captured: "{text}"', { text: transcript }));
          },
          onError: (errMsg) => toast(errMsg, true),
        });
      });
    });
  }

  function initNavigation() {
    document.querySelectorAll(".nav-btn").forEach((btn) => {
      btn.addEventListener("click", () => showScreen(btn.dataset.screen));
    });
    document.getElementById("logout-btn").addEventListener("click", signOut);

    window.CareVaaniLang.onChange(() => {
      if (currentUser) {
        const namaste = window.CareVaaniLang.t("greeting_namaste", "Namaste");
        const heading = document.getElementById("home-welcome-heading");
        if (heading) heading.textContent = `${namaste}, ${currentUser.full_name}!`;
      }
      const supportNote = document.getElementById("voice-support-note");
      if (supportNote && !window.CareVaaniVoiceInput.isSupported()) {
        supportNote.textContent = window.CareVaaniLang.t("speech_unavailable_note");
        supportNote.classList.add("voice-warning");
      } else if (supportNote && supportNote.classList.contains("voice-warning")) {
        supportNote.textContent = "";
        supportNote.classList.remove("voice-warning");
      }
      const replayBtn = document.getElementById("replay-voice-btn");
      if (replayBtn && !replayBtn.classList.contains("hidden")) {
        replayBtn.textContent = window.CareVaaniLang.t("hear_again_btn");
      }
    });

    const langSelect = document.getElementById("language-select");

    langSelect.value = window.CareVaaniLang.getLanguage();
    langSelect.addEventListener("change", async () => {
      window.CareVaaniVoiceInput.stop();
      window.CareVaaniVoiceOutput.stop();
      setVoiceState("idle");
      window.CareVaaniLang.setLanguage(langSelect.value);
      const cfg = window.CareVaaniLang.getConfig(langSelect.value);
      toast(window.CareVaaniLang.t("lang_updated_toast", "Language switched to {lang}.", { lang: cfg.label }));
      if (currentUser) {
        try {
          await window.CareVaaniAPI.put("/api/users/profile", {
            preferred_language: langSelect.value,
          });
        } catch {
          // Ignore transient profile sync errors
        }
      }
    });
    window.CareVaaniLang.applyTranslations();
  }

  async function boot() {
    initNavigation();
    initAuth();
    initVoiceAndHome();
    window.CareVaaniEmergency.init();
    window.CareVaaniMedicines.init();
    window.CareVaaniTasks.init();
    window.CareVaaniAppointments.init();
    window.CareVaaniFamily.init();
    window.CareVaaniSettings.init();

    if (window.CareVaaniAPI.getToken()) {
      try {
        const user = await window.CareVaaniAPI.get("/api/auth/me");
        await enterWorkspace(user);
      } catch {
        window.CareVaaniAPI.setToken("");
      }
    }
  }

  document.addEventListener("DOMContentLoaded", boot);

  return { toast, showScreen, refreshHeaderUser };
})();
