/* CareVaani Main Frontend Application Controller */
window.CareVaaniApp = (() => {
  let currentUser = null;
  let currentConversationId = null;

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
    const states = ["idle", "listening", "thinking", "speaking"];
    states.forEach((s) => {
      const pill = document.getElementById(`state-${s}`);
      if (pill) pill.classList.toggle("active", s === state);
    });
    const micBtn = document.getElementById("mic-btn");
    const micLabel = document.getElementById("mic-btn-label");
    if (micBtn && micLabel) {
      const isListening = state === "listening";
      micBtn.classList.toggle("listening", isListening);
      micBtn.setAttribute("aria-pressed", String(isListening));
      micLabel.textContent = isListening
        ? window.CareVaaniLang.t("listening_label")
        : window.CareVaaniLang.t("tap_to_speak");
    }
  }

  function appendTranscript(sender, text, options = {}) {
    const box = document.getElementById("transcript-box");
    if (!box) return;
    const emptyNote = box.querySelector(".empty-note");
    if (emptyNote) emptyNote.remove();

    const bubble = document.createElement("div");
    bubble.className = `msg-bubble ${sender} ${options.isEmergency ? "emergency" : ""}`;

    const meta = document.createElement("div");
    meta.className = "msg-meta";
    meta.textContent = sender === "user" ? `${currentUser?.full_name || "You"}` : "CareVaani (Demo)";

    const body = document.createElement("div");
    body.textContent = text;

    bubble.appendChild(meta);
    bubble.appendChild(body);

    if (options.disclaimer) {
      const disc = document.createElement("div");
      disc.className = "item-meta";
      disc.style.marginTop = "6px";
      disc.textContent = options.disclaimer;
      bubble.appendChild(disc);
    }

    box.appendChild(bubble);
    box.scrollTop = box.scrollHeight;
  }

  async function sendVoiceOrTextMessage(text) {
    const clean = (text || "").trim();
    if (!clean) return;

    appendTranscript("user", clean);
    setVoiceState("thinking");

    try {
      const lang = window.CareVaaniLang.getLanguage();
      const res = await window.CareVaaniAPI.post("/api/voice/message", {
        text: clean,
        language: lang,
        conversation_id: currentConversationId,
      });

      currentConversationId = res.conversation_id;
      appendTranscript("assistant", res.reply_text, {
        isEmergency: res.is_emergency,
        disclaimer: res.disclaimer,
      });

      if (res.is_emergency && res.emergency_details) {
        window.CareVaaniEmergency.showEmergencyModal(res.emergency_details);
      }

      if (window.CareVaaniVoiceOutput.isSupported()) {
        window.CareVaaniVoiceOutput.speak(res.reply_text, lang, setVoiceState);
      } else {
        setVoiceState("idle");
      }
    } catch (err) {
      setVoiceState("idle");
      appendTranscript("assistant", `Sorry, something went wrong: ${err.message}`);
    }
  }

  function showScreen(screenName) {
    document.querySelectorAll(".screen").forEach((el) => el.classList.remove("active"));
    const target = document.getElementById(`screen-${screenName}`);
    if (target) target.classList.add("active");

    document.querySelectorAll(".nav-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.screen === screenName);
    });
  }

  async function refreshHeaderUser() {
    try {
      currentUser = await window.CareVaaniAPI.get("/api/auth/me");
      document.getElementById("header-user-name").textContent = `${currentUser.full_name} (${currentUser.role})`;
      document.getElementById("home-welcome-heading").textContent = `Namaste, ${currentUser.full_name}!`;
    } catch {
      // Ignore if logged out
    }
  }

  async function enterWorkspace(user) {
    currentUser = user;
    document.getElementById("auth-screen").classList.add("hidden");
    document.getElementById("main-nav").classList.remove("hidden");
    document.getElementById("app-workspace").classList.remove("hidden");
    document.getElementById("user-badge").classList.remove("hidden");

    document.getElementById("header-user-name").textContent = `${user.full_name} (${user.role})`;
    document.getElementById("home-welcome-heading").textContent = `Namaste, ${user.full_name}!`;

    await Promise.all([
      window.CareVaaniMedicines.loadAll(),
      window.CareVaaniTasks.loadAll(),
      window.CareVaaniAppointments.loadAll(),
      window.CareVaaniFamily.loadForUser(user),
      window.CareVaaniSettings.loadAll(user),
    ]);

    showScreen(user.role === "family" ? "family" : "home");
  }

  function signOut() {
    window.CareVaaniVoiceInput.stop();
    window.CareVaaniVoiceOutput.stop();
    window.CareVaaniAPI.setToken("");
    currentUser = null;
    currentConversationId = null;
    document.getElementById("auth-screen").classList.remove("hidden");
    document.getElementById("main-nav").classList.add("hidden");
    document.getElementById("app-workspace").classList.add("hidden");
    document.getElementById("user-badge").classList.add("hidden");
  }

  function initAuth() {
    const tabLogin = document.getElementById("tab-login");
    const tabReg = document.getElementById("tab-register");
    const loginForm = document.getElementById("login-form");
    const regForm = document.getElementById("register-form");
    const feedback = document.getElementById("auth-feedback");

    tabLogin.addEventListener("click", () => {
      tabLogin.classList.add("active");
      tabReg.classList.remove("active");
      loginForm.classList.remove("hidden");
      regForm.classList.add("hidden");
      feedback.textContent = "";
    });

    tabReg.addEventListener("click", () => {
      tabReg.classList.add("active");
      tabLogin.classList.remove("active");
      regForm.classList.remove("hidden");
      loginForm.classList.add("hidden");
      feedback.textContent = "";
    });

    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      feedback.textContent = "";
      try {
        const chosenLang = document.getElementById("login-language").value || window.CareVaaniLang.getLanguage();
        window.CareVaaniLang.setLanguage(chosenLang);
        sessionStorage.setItem("carevaani_login_lang_override", "1");

        const res = await window.CareVaaniAPI.post("/api/auth/login", {
          email: document.getElementById("login-email").value.trim(),
          password: document.getElementById("login-password").value,
        });
        window.CareVaaniAPI.setToken(res.access_token);
        await window.CareVaaniAPI.put("/api/users/profile", { preferred_language: chosenLang });
        await enterWorkspace(res.user);
      } catch (err) {
        sessionStorage.removeItem("carevaani_login_lang_override");
        feedback.textContent = err.message;
      }
    });

    regForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      feedback.textContent = "";
      try {
        const chosenLang = document.getElementById("reg-language").value;
        window.CareVaaniLang.setLanguage(chosenLang);
        const res = await window.CareVaaniAPI.post("/api/auth/register", {
          full_name: document.getElementById("reg-name").value.trim(),
          email: document.getElementById("reg-email").value.trim(),
          password: document.getElementById("reg-password").value,
          role: document.getElementById("reg-role").value,
          preferred_language: chosenLang,
        });
        window.CareVaaniAPI.setToken(res.access_token);
        await enterWorkspace(res.user);
      } catch (err) {
        feedback.textContent = err.message;
      }
    });

    document.getElementById("demo-elder-btn").addEventListener("click", async () => {
      try {
        const chosenLang = window.CareVaaniLang.getLanguage();
        sessionStorage.setItem("carevaani_login_lang_override", "1");
        const res = await window.CareVaaniAPI.post("/api/auth/demo-login?role=elder", {});
        window.CareVaaniAPI.setToken(res.access_token);
        await window.CareVaaniAPI.put("/api/users/profile", { preferred_language: chosenLang });
        await enterWorkspace(res.user);
      } catch (err) {
        sessionStorage.removeItem("carevaani_login_lang_override");
        feedback.textContent = err.message;
      }
    });

    document.getElementById("demo-family-btn").addEventListener("click", async () => {
      try {
        const chosenLang = window.CareVaaniLang.getLanguage();
        sessionStorage.setItem("carevaani_login_lang_override", "1");
        const res = await window.CareVaaniAPI.post("/api/auth/demo-login?role=family", {});
        window.CareVaaniAPI.setToken(res.access_token);
        await window.CareVaaniAPI.put("/api/users/profile", { preferred_language: chosenLang });
        await enterWorkspace(res.user);
      } catch (err) {
        sessionStorage.removeItem("carevaani_login_lang_override");
        feedback.textContent = err.message;
      }
    });
  }

  async function submitHealthGuidance(symptoms, severity) {
    const box = document.getElementById("health-guidance-result");
    const lang = window.CareVaaniLang.getLanguage();
    try {
      const res = await window.CareVaaniAPI.post("/api/health/guidance", {
        symptoms,
        severity,
        language: lang,
      });
      box.classList.remove("hidden", "urgent");
      if (res.is_emergency) box.classList.add("urgent");
      box.innerHTML = "";
      const heading = document.createElement("p");
      const strong = document.createElement("strong");
      strong.textContent = res.is_emergency ? "🚨 Urgent Safety Guidance" : "🩺 General Guidance";
      heading.appendChild(strong);
      const guidanceP = document.createElement("p");
      guidanceP.textContent = res.guidance;
      const ul = document.createElement("ul");
      (res.recommended_steps || []).forEach((s) => {
        const li = document.createElement("li");
        li.textContent = s;
        ul.appendChild(li);
      });
      const discP = document.createElement("p");
      discP.className = "item-meta";
      const em = document.createElement("em");
      em.textContent = res.disclaimer;
      discP.appendChild(em);
      box.append(heading, guidanceP, ul, discP);

      if (window.CareVaaniVoiceOutput.isSupported()) {
        window.CareVaaniVoiceOutput.speak(res.guidance, lang, setVoiceState);
      }
    } catch (err) {
      toast(err.message, true);
    }
  }

  function initVoiceAndHome() {
    const supportNote = document.getElementById("voice-support-note");
    const textChatForm = document.getElementById("text-chat-form");
    const toggleChatBtn = document.getElementById("toggle-text-chat-btn");

    if (!window.CareVaaniVoiceInput.isSupported()) {
      supportNote.textContent =
        "Speech recognition is unavailable in this browser. The text box below is open as a fallback.";
      textChatForm.classList.remove("hidden");
    } else if (!window.CareVaaniVoiceOutput.isSupported()) {
      supportNote.textContent =
        "Voice reading is unavailable in this browser; CareVaani will show text responses clearly.";
    } else {
      supportNote.textContent = "Voice-first mode ready: tap the microphone and speak.";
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
      window.CareVaaniVoiceOutput.stop();
      window.CareVaaniVoiceInput.start({
        language: window.CareVaaniLang.getLanguage(),
        onStateChange: setVoiceState,
        onTranscript: (transcript) => {
          sendVoiceOrTextMessage(transcript);
        },
        onError: (errMsg) => {
          supportNote.textContent = errMsg;
          textChatForm.classList.remove("hidden");
          toast(errMsg, true);
        },
      });
    });

    document.getElementById("speak-reminders-btn").addEventListener("click", async () => {
      const lang = window.CareVaaniLang.getLanguage();
      try {
        const [meds, tasks] = await Promise.all([
          window.CareVaaniAPI.get("/api/medicines/upcoming"),
          window.CareVaaniAPI.get("/api/tasks?status=pending"),
        ]);
        const medLine = meds && meds.length
          ? meds.slice(0, 3).map((m) => `${m.medicine_name} ${m.dosage} at ${m.time_of_day}`).join(", ")
          : "no active medicines";
        const taskLine = tasks && tasks.length
          ? tasks.slice(0, 3).map((t) => t.title).join(", ")
          : "no pending tasks";
        const spokenSummary = `Hello ${currentUser?.full_name || ""}. Your upcoming medicines are: ${medLine}. Your pending tasks are: ${taskLine}.`;
        appendTranscript("assistant", spokenSummary);
        if (window.CareVaaniVoiceOutput.isSupported()) {
          window.CareVaaniVoiceOutput.speak(spokenSummary, lang, setVoiceState);
        }
      } catch (err) {
        toast(err.message, true);
      }
    });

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

    document.querySelectorAll("[data-phrase]").forEach((btn) => {
      btn.addEventListener("click", () => sendVoiceOrTextMessage(btn.dataset.phrase));
    });

    // One-tap symptoms (no typing)
    document.querySelectorAll("[data-symptom]").forEach((btn) => {
      btn.addEventListener("click", () =>
        submitHealthGuidance(btn.dataset.symptom, btn.dataset.severity || "mild")
      );
    });

    document.getElementById("speak-symptom-btn").addEventListener("click", () => {
      window.CareVaaniVoiceOutput.stop();
      window.CareVaaniVoiceInput.start({
        language: window.CareVaaniLang.getLanguage(),
        onStateChange: setVoiceState,
        onTranscript: (transcript) => {
          submitHealthGuidance(transcript, "moderate");
        },
        onError: (errMsg) => {
          document.getElementById("health-guidance-form").classList.remove("hidden");
          toast(errMsg, true);
        },
      });
    });

    document.getElementById("toggle-symptom-type-btn").addEventListener("click", () => {
      document.getElementById("health-guidance-form").classList.toggle("hidden");
    });

    document.getElementById("health-guidance-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      await submitHealthGuidance(
        document.getElementById("symptom-input").value.trim(),
        document.getElementById("symptom-severity").value
      );
    });

    // Quick-fill buttons & field voice dictation to reduce typing across Medicine & Task forms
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
            toast(`Captured: "${transcript}"`);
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
    document.querySelectorAll("[data-goto]").forEach((btn) => {
      btn.addEventListener("click", () => showScreen(btn.dataset.goto));
    });
    document.getElementById("open-settings-btn").addEventListener("click", () => {
      if (currentUser) showScreen("settings");
    });
    document.getElementById("logout-btn").addEventListener("click", signOut);

    const langSelect = document.getElementById("language-select");
    const loginLangSelect = document.getElementById("login-language");
    const regLangSelect = document.getElementById("reg-language");

    langSelect.value = window.CareVaaniLang.getLanguage();
    langSelect.addEventListener("change", () => {
      window.CareVaaniLang.setLanguage(langSelect.value);
    });
    if (loginLangSelect) {
      loginLangSelect.addEventListener("change", () => {
        window.CareVaaniLang.setLanguage(loginLangSelect.value);
      });
    }
    if (regLangSelect) {
      regLangSelect.addEventListener("change", () => {
        window.CareVaaniLang.setLanguage(regLangSelect.value);
      });
    }
    document.querySelectorAll("[data-lang-choice]").forEach((btn) => {
      btn.addEventListener("click", () => {
        window.CareVaaniLang.setLanguage(btn.dataset.langChoice);
      });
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
