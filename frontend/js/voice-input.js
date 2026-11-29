/* CareVaani Speech-to-Text using browser Web Speech API with duplicate-event & permission guards */
window.CareVaaniVoiceInput = (() => {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition || null;
  let recognition = null;
  let isListening = false;
  let lastResultKey = "";
  let lastResultTimestamp = 0;

  function isSupported() {
    return Boolean(SpeechRecognition);
  }

  function getListeningState() {
    return isListening;
  }

  function stop() {
    if (recognition && isListening) {
      try {
        recognition.stop();
      } catch {
        // Ignore stop errors if already stopped
      }
    }
    isListening = false;
  }

  function start({ language = "en-IN", onTranscript, onError, onStateChange }) {
    if (!isSupported()) {
      onError(
        "Voice recognition is not supported in this browser. Please use the text box below to chat."
      );
      return false;
    }

    if (isListening) {
      stop();
      return false;
    }

    try {
      recognition = new SpeechRecognition();
      recognition.lang = language;
      recognition.continuous = false;
      recognition.interimResults = false;
      recognition.maxAlternatives = 1;

      recognition.onstart = () => {
        isListening = true;
        onStateChange("listening");
      };

      recognition.onresult = (event) => {
        if (!event.results || !event.results.length) return;
        const result = event.results[event.results.length - 1];
        if (!result.isFinal) return;

        const transcript = (result[0] && result[0].transcript ? result[0].transcript : "").trim();
        if (!transcript) return;

        // Guard against duplicate recognition events fired rapidly on some mobile browsers
        const now = Date.now();
        const key = `${language}:${transcript.toLowerCase()}`;
        if (key === lastResultKey && now - lastResultTimestamp < 2500) {
          return;
        }
        lastResultKey = key;
        lastResultTimestamp = now;

        onTranscript(transcript);
      };

      recognition.onerror = (event) => {
        isListening = false;
        onStateChange("idle");
        const code = event.error || "unknown";
        if (code === "not-allowed" || code === "service-not-allowed") {
          onError(
            "Microphone permission was denied. Please allow microphone access in your browser or use the text input below."
          );
        } else if (code === "audio-capture") {
          onError("No microphone was detected. You can type your message in the text box below.");
        } else if (code === "no-speech") {
          onError("I did not hear anything. Tap the microphone again or type your message below.");
        } else {
          onError(`Voice recognition error (${code}). You can type your message below.`);
        }
      };

      recognition.onend = () => {
        isListening = false;
        onStateChange("idle");
      };

      recognition.start();
      return true;
    } catch (err) {
      isListening = false;
      onStateChange("idle");
      onError(`Could not start microphone (${err.message}). Please use the text input below.`);
      return false;
    }
  }

  return { isSupported, getListeningState, start, stop };
})();

