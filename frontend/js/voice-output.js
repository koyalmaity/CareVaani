/* CareVaani Text-to-Speech using browser Web Speech API */
window.CareVaaniVoiceOutput = (() => {
  const synth = window.speechSynthesis || null;
  let speechRate = 0.95;

  function isSupported() {
    return Boolean(synth && typeof window.SpeechSynthesisUtterance !== "undefined");
  }

  function setRate(rate) {
    const num = parseFloat(rate);
    if (!Number.isNaN(num) && num >= 0.5 && num <= 1.5) {
      speechRate = num;
    }
  }

  function stop() {
    if (synth) {
      synth.cancel();
    }
    const stopBtn = document.getElementById("stop-speaking-btn");
    if (stopBtn) stopBtn.classList.add("hidden");
  }

  function pickVoice(lang) {
    if (!synth) return null;
    const voices = synth.getVoices() || [];
    if (!voices.length) return null;
    const exact = voices.find((v) => v.lang && v.lang.toLowerCase() === lang.toLowerCase());
    if (exact) return exact;
    const prefix = lang.split("-")[0].toLowerCase();
    return voices.find((v) => v.lang && v.lang.toLowerCase().startsWith(prefix)) || null;
  }

  function speak(text, lang = "en-IN", onStateChange = () => {}) {
    if (!text || !isSupported()) {
      onStateChange("idle");
      return false;
    }
    try {
      synth.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = lang;
      utterance.rate = speechRate;
      const matchedVoice = pickVoice(lang);
      if (matchedVoice) {
        utterance.voice = matchedVoice;
      }

      const stopBtn = document.getElementById("stop-speaking-btn");
      utterance.onstart = () => {
        if (stopBtn) stopBtn.classList.remove("hidden");
        onStateChange("speaking");
      };
      utterance.onend = () => {
        if (stopBtn) stopBtn.classList.add("hidden");
        onStateChange("idle");
      };
      utterance.onerror = () => {
        if (stopBtn) stopBtn.classList.add("hidden");
        onStateChange("idle");
      };

      synth.speak(utterance);
      return true;
    } catch {
      onStateChange("idle");
      return false;
    }
  }

  return { isSupported, setRate, speak, stop };
})();

