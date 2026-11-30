/* CareVaani Text-to-Speech using native Browser Web Speech API (window.speechSynthesis) */
window.CareVaaniVoiceOutput = (() => {
  let speechRate = 0.93;
  let lastSpoken = null;
  let speakGeneration = 0;
  let isSpeakingNow = false;
  let inFlightResponseId = null;
  const spokenResponseIds = new Set();
  let cachedVoices = [];
  let voicesListenerAttached = false;

  function _getSynth() {
    return window.speechSynthesis || null;
  }

  function _t(key, fallback, vars) {
    if (window.CareVaaniLang && typeof window.CareVaaniLang.t === "function") {
      return window.CareVaaniLang.t(key, fallback, vars);
    }
    return fallback;
  }

  function _resolveConfig(language) {
    if (window.CareVaaniLang && typeof window.CareVaaniLang.getConfig === "function") {
      return window.CareVaaniLang.getConfig(language);
    }
    const code = language || "hi-IN";
    return {
      code,
      shortCode: code.split("-")[0].toLowerCase(),
      label: code,
      speechLang: code,
    };
  }

  function _refreshVoices() {
    const synth = _getSynth();
    if (!synth || typeof synth.getVoices !== "function") return [];
    const list = synth.getVoices() || [];
    if (list.length) cachedVoices = list;
    return list;
  }

  function preloadVoices() {
    const synth = _getSynth();
    if (!synth) return [];
    if (!voicesListenerAttached) {
      voicesListenerAttached = true;
      if (typeof synth.addEventListener === "function") {
        synth.addEventListener("voiceschanged", _refreshVoices);
      } else {
        synth.onvoiceschanged = _refreshVoices;
      }
    }
    return _refreshVoices();
  }

  function waitForVoices(timeoutMs = 800) {
    const synth = _getSynth();
    if (!synth || typeof synth.getVoices !== "function") {
      return Promise.resolve([]);
    }
    const immediate = preloadVoices();
    if (immediate.length) {
      return Promise.resolve(immediate);
    }

    return new Promise((resolve) => {
      let settled = false;
      const done = (voices) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        if (typeof synth.removeEventListener === "function") {
          synth.removeEventListener("voiceschanged", onVoicesChanged);
        }
        resolve(voices);
      };

      const onVoicesChanged = () => {
        const list = _refreshVoices();
        if (list.length) done(list);
      };

      if (typeof synth.addEventListener === "function") {
        synth.addEventListener("voiceschanged", onVoicesChanged);
      } else {
        const prev = synth.onvoiceschanged;
        synth.onvoiceschanged = () => {
          if (typeof prev === "function") prev();
          onVoicesChanged();
        };
      }

      const timer = setTimeout(() => {
        done(_refreshVoices());
      }, timeoutMs);
    });
  }

  function hasBrowserSpeech() {
    return Boolean(_getSynth() && typeof window.SpeechSynthesisUtterance !== "undefined");
  }

  function isSupported() {
    return hasBrowserSpeech();
  }

  function isSpeaking() {
    const synth = _getSynth();
    return Boolean(isSpeakingNow || (synth && synth.speaking));
  }

  function hasSpokenResponse(responseId) {
    return Boolean(responseId && spokenResponseIds.has(String(responseId)));
  }

  function clearSpokenHistory() {
    spokenResponseIds.clear();
    inFlightResponseId = null;
  }

  function _markSpoken(responseId) {
    if (!responseId) return;
    const key = String(responseId);
    if (spokenResponseIds.size > 150) {
      spokenResponseIds.clear();
    }
    spokenResponseIds.add(key);
    if (inFlightResponseId === key) {
      inFlightResponseId = null;
    }
  }

  function setRate(rate) {
    const num = parseFloat(rate);
    if (!Number.isNaN(num) && num >= 0.5 && num <= 1.5) {
      speechRate = num;
    }
  }

  function stop() {
    speakGeneration += 1;
    isSpeakingNow = false;
    inFlightResponseId = null;
    const synth = _getSynth();
    if (synth) {
      try {
        synth.cancel();
      } catch {
        // Ignore cancel errors
      }
    }
    const stopBtn = document.getElementById("stop-speaking-btn");
    if (stopBtn) stopBtn.classList.add("hidden");
  }

  function _showReplayButton(labelKey = "hear_again_btn", fallback = "🔁 Hear Again") {
    const replayBtn = document.getElementById("replay-voice-btn");
    if (replayBtn) {
      replayBtn.textContent = _t(labelKey, fallback);
      replayBtn.classList.remove("hidden");
    }
  }

  function _scoreVoice(voice, targetLang, prefix) {
    const vLang = (voice.lang || "").toLowerCase().replaceAll("_", "-");
    const name = (voice.name || "").toLowerCase();
    let score = 0;
    if (vLang === targetLang) score += 100;
    else if (vLang === prefix || vLang.startsWith(`${prefix}-`)) score += 60;
    else return -1;

    if (name.includes("natural") || name.includes("online") || name.includes("google")) score += 20;
    if (voice.localService === false) score += 5;
    return score;
  }

  function pickVoice(lang, voicesOverride = null) {
    const voices = voicesOverride || _refreshVoices();
    if (!voices || !voices.length) return null;

    const cfg = _resolveConfig(lang);
    const target = cfg.speechLang.toLowerCase();
    const prefix = cfg.shortCode.toLowerCase();

    // Strictly prevent selecting an English voice when Marathi (mr) or Hindi (hi) is active
    let bestVoice = null;
    let bestScore = -1;
    for (const v of voices) {
      const s = _scoreVoice(v, target, prefix);
      if (s > bestScore) {
        bestScore = s;
        bestVoice = v;
      }
    }
    return bestVoice;
  }

  function _reportVoiceStatus(message, isWarning = false) {
    const note = document.getElementById("voice-support-note");
    if (!note) return;
    note.textContent = message || "";
    note.classList.toggle("voice-warning", Boolean(isWarning && message));
  }

  async function speak(text, lang = null, onStateChange = () => {}, options = {}) {
    const cleanText = String(text || "").trim();
    if (!cleanText) {
      onStateChange("idle");
      return { spoken: false, reason: "empty" };
    }

    const responseId = options && options.responseId ? String(options.responseId) : null;
    const forceReplay = Boolean(options && options.forceReplay);

    // Prevent duplicate playback for the same assistant response_id
    if (responseId && !forceReplay) {
      if (spokenResponseIds.has(responseId) || inFlightResponseId === responseId) {
        return { spoken: false, reason: "duplicate_response_id", responseId };
      }
    }

    const activeLang = lang || (window.CareVaaniLang ? window.CareVaaniLang.getLanguage() : "hi-IN");
    const cfg = _resolveConfig(activeLang);
    lastSpoken = { text: cleanText, lang: cfg.speechLang, responseId };
    _showReplayButton("hear_again_btn", "🔁 Hear Again");

    // Stop any previous speech only when starting a genuinely new utterance
    stop();
    const gen = speakGeneration;
    if (responseId && !forceReplay) {
      inFlightResponseId = responseId;
    }

    if (!hasBrowserSpeech()) {
      _markSpoken(responseId);
      const msg = _t(
        "tts_unsupported",
        "Speech synthesis is not supported in this browser. Please read the response on screen."
      );
      _reportVoiceStatus(msg, true);
      if (typeof options.onVoiceUnavailable === "function") options.onVoiceUnavailable(msg);
      onStateChange("idle");
      return { spoken: false, reason: "unsupported", language: cfg.speechLang, message: msg };
    }

    const voices = await waitForVoices();
    if (gen !== speakGeneration) {
      return { spoken: false, reason: "cancelled", language: cfg.speechLang };
    }

    const matchedVoice = pickVoice(cfg.speechLang, voices);
    if (!matchedVoice) {
      _markSpoken(responseId);
      const msg = _t(
        "tts_voice_unavailable",
        "A compatible voice for {lang} is not installed in this browser. The response text remains visible below.",
        { lang: cfg.label }
      );
      _reportVoiceStatus(msg, true);
      if (typeof options.onVoiceUnavailable === "function") options.onVoiceUnavailable(msg);
      onStateChange("idle");
      return { spoken: false, reason: "voice_unavailable", language: cfg.speechLang, message: msg };
    }

    try {
      const synth = _getSynth();
      _reportVoiceStatus("", false);
      _markSpoken(responseId);

      const utterance = new window.SpeechSynthesisUtterance(cleanText);
      utterance.lang = cfg.speechLang;
      utterance.voice = matchedVoice;
      utterance.rate = speechRate;

      const stopBtn = document.getElementById("stop-speaking-btn");
      isSpeakingNow = true;
      utterance.onstart = () => {
        if (gen !== speakGeneration) return;
        isSpeakingNow = true;
        if (stopBtn) stopBtn.classList.remove("hidden");
        onStateChange("speaking");
      };
      utterance.onend = () => {
        if (gen !== speakGeneration) return;
        isSpeakingNow = false;
        if (stopBtn) stopBtn.classList.add("hidden");
        onStateChange("idle");
      };
      utterance.onerror = (event) => {
        if (gen !== speakGeneration) return;
        isSpeakingNow = false;
        if (stopBtn) stopBtn.classList.add("hidden");
        onStateChange("idle");
        const errCode = event && event.error ? event.error : "";
        if (errCode === "interrupted" || errCode === "canceled") return;
        _reportVoiceStatus(
          _t("tts_error", "Could not play voice output in this browser. Please read the text below."),
          true
        );
      };

      synth.speak(utterance);
      return {
        spoken: true,
        reason: "ok",
        responseId,
        language: cfg.speechLang,
        voice: matchedVoice.name || matchedVoice.lang,
      };
    } catch {
      isSpeakingNow = false;
      onStateChange("idle");
      _reportVoiceStatus(
        _t("tts_error", "Could not play voice output in this browser. Please read the text below."),
        true
      );
      return { spoken: false, reason: "error", language: cfg.speechLang };
    }
  }

  function playBase64(_b64, _mime = "audio/mpeg", onStateChange = () => {}, fallbackText = "", lang = null, options = {}) {
    return speak(fallbackText, lang, onStateChange, options);
  }

  function replayLast(onStateChange = () => {}) {
    if (!lastSpoken || !lastSpoken.text) return Promise.resolve({ spoken: false, reason: "empty" });
    return speak(lastSpoken.text, lastSpoken.lang, onStateChange, {
      responseId: lastSpoken.responseId,
      forceReplay: true,
    });
  }

  preloadVoices();

  return {
    isSupported,
    hasBrowserSpeech,
    isSpeaking,
    hasSpokenResponse,
    clearSpokenHistory,
    preloadVoices,
    waitForVoices,
    pickVoice,
    setRate,
    speak,
    playBase64,
    replayLast,
    stop,
  };
})();
