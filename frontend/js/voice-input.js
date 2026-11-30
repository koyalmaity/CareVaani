/* CareVaani Speech-to-Text using native Browser Web Speech API (window.SpeechRecognition || window.webkitSpeechRecognition) */
window.CareVaaniVoiceInput = (() => {
  let recognition = null;
  let isListening = false;
  let manualStop = false;
  let sessionSeq = 0;
  let activeSessionId = 0;
  let deliveredSessionId = 0;
  let lastResultKey = "";
  let lastResultTimestamp = 0;

  function _t(key, fallback, vars) {
    if (window.CareVaaniLang && typeof window.CareVaaniLang.t === "function") {
      return window.CareVaaniLang.t(key, fallback, vars);
    }
    return fallback;
  }

  function _resolveRecognitionLang(language) {
    if (window.CareVaaniLang && typeof window.CareVaaniLang.getConfig === "function") {
      return window.CareVaaniLang.getConfig(language).recognitionLang;
    }
    return language || "hi-IN";
  }

  function isSupported() {
    return Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);
  }

  function canRecordAudio() {
    return Boolean(
      navigator.mediaDevices &&
        typeof navigator.mediaDevices.getUserMedia === "function" &&
        typeof window.MediaRecorder !== "undefined"
    );
  }

  function getListeningState() {
    return isListening;
  }

  function _detachListeners(instance) {
    if (!instance) return;
    instance.onstart = null;
    instance.onspeechend = null;
    instance.onresult = null;
    instance.onerror = null;
    instance.onend = null;
  }

  function stop() {
    manualStop = true;
    activeSessionId += 1;
    const current = recognition;
    recognition = null;
    isListening = false;
    if (current) {
      _detachListeners(current);
      try {
        current.stop();
      } catch {
        // Ignore stop errors if already stopped
      }
    }
  }

  function start({
    language,
    canStart = null,
    onTranscript = () => {},
    onError = () => {},
    onStateChange = () => {},
  }) {
    const RecognitionCtor = window.SpeechRecognition || window.webkitSpeechRecognition || null;
    if (!RecognitionCtor) {
      onStateChange("idle");
      onError(_t("stt_unsupported", "Speech recognition is unavailable in this browser. Please type your message below."));
      return false;
    }

    if (typeof canStart === "function" && !canStart()) {
      return false;
    }

    // Prevent multiple concurrent speech recognition instances
    if (isListening || recognition) {
      stop();
      onStateChange("idle");
      return false;
    }

    const activeLang = _resolveRecognitionLang(
      language || (window.CareVaaniLang ? window.CareVaaniLang.getLanguage() : "hi-IN")
    );

    sessionSeq += 1;
    const mySessionId = sessionSeq;
    activeSessionId = mySessionId;
    manualStop = false;

    try {
      const instance = new RecognitionCtor();
      recognition = instance;
      instance.lang = activeLang;
      instance.continuous = false;
      instance.interimResults = false;
      instance.maxAlternatives = 1;

      instance.onstart = () => {
        if (activeSessionId !== mySessionId) return;
        isListening = true;
        onStateChange("listening");
      };

      instance.onspeechend = () => {
        if (activeSessionId !== mySessionId) return;
        if (isListening) {
          try {
            instance.stop();
          } catch {
            // Ignore if already stopping
          }
        }
      };

      instance.onresult = (event) => {
        if (activeSessionId !== mySessionId) return;
        if (deliveredSessionId === mySessionId) return;
        if (!event.results || !event.results.length) {
          deliveredSessionId = mySessionId;
          isListening = false;
          onStateChange("idle");
          onError(_t("stt_no_speech", "I did not hear anything. Tap the microphone again or type your message below."));
          return;
        }

        // Process only final results; never submit interim results
        const startIdx = typeof event.resultIndex === "number" ? event.resultIndex : event.results.length - 1;
        let finalTranscript = "";
        for (let i = startIdx; i < event.results.length; i += 1) {
          const res = event.results[i];
          if (res && res.isFinal === true && res[0] && res[0].transcript) {
            finalTranscript += ` ${res[0].transcript}`;
          }
        }
        const transcript = finalTranscript.trim();
        if (!transcript) {
          // Ignore interim event without final text unless results claim final
          const lastRes = event.results[event.results.length - 1];
          if (lastRes && lastRes.isFinal === false) return;
          deliveredSessionId = mySessionId;
          isListening = false;
          onStateChange("idle");
          onError(_t("stt_no_speech", "I did not hear anything. Tap the microphone again or type your message below."));
          return;
        }

        // Prevent duplicate transcript submissions for rapid duplicate browser callbacks
        const now = Date.now();
        const dedupKey = `${activeLang}:${transcript.toLowerCase()}`;
        if (dedupKey === lastResultKey && now - lastResultTimestamp < 2500) {
          deliveredSessionId = mySessionId;
          isListening = false;
          return;
        }
        lastResultKey = dedupKey;
        lastResultTimestamp = now;

        deliveredSessionId = mySessionId;
        isListening = false;
        recognition = null;
        _detachListeners(instance);
        try {
          instance.stop();
        } catch {
          // Ignore stop errors after final transcript capture
        }
        onTranscript(transcript, activeLang);
      };

      instance.onerror = (event) => {
        if (activeSessionId !== mySessionId) return;
        const alreadyDelivered = deliveredSessionId === mySessionId;
        deliveredSessionId = mySessionId;
        isListening = false;
        recognition = null;
        _detachListeners(instance);
        if (alreadyDelivered) return;

        onStateChange("idle");
        const code = (event && event.error) || "unknown";
        if (code === "aborted" && manualStop) {
          return;
        }
        if (code === "not-allowed" || code === "service-not-allowed") {
          onError(
            _t(
              "stt_mic_denied",
              "Microphone permission was denied. Please allow microphone access in your browser or type below."
            )
          );
        } else if (code === "audio-capture") {
          onError(_t("stt_no_mic", "No microphone was detected. Please type your message below."));
        } else if (code === "no-speech") {
          onError(
            _t(
              "stt_no_speech",
              "I did not hear anything. Tap the microphone again or type your message below."
            )
          );
        } else {
          onError(
            _t(
              "stt_generic_error",
              "Voice recognition error ({code}). Please type your message below.",
              { code }
            )
          );
        }
      };

      instance.onend = () => {
        if (activeSessionId !== mySessionId) return;
        const alreadyDelivered = deliveredSessionId === mySessionId;
        isListening = false;
        recognition = null;
        _detachListeners(instance);
        if (!alreadyDelivered) {
          onStateChange("idle");
        }
      };

      instance.start();
      return true;
    } catch (err) {
      isListening = false;
      recognition = null;
      onStateChange("idle");
      onError(
        _t(
          "stt_start_error",
          "Could not start microphone ({message}). Please type your message below.",
          { message: err && err.message ? err.message : "error" }
        )
      );
      return false;
    }
  }

  return {
    isSupported,
    canRecordAudio,
    getListeningState,
    start,
    stop,
  };
})();
