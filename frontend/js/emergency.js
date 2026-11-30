/* CareVaani Emergency SOS UI & API controller */
window.CareVaaniEmergency = (() => {
  function showEmergencyModal(details) {
    const modal = document.getElementById("emergency-modal");
    const banner = document.getElementById("sos-sim-banner");
    const list = document.getElementById("sos-instructions");
    const contactsBox = document.getElementById("sos-contacts-status");

    if (!modal) return;

    banner.textContent = details.is_simulated
      ? "SIMULATED ALERT — No real message was sent."
      : details.notification_label || "Emergency contacts notified.";

    list.innerHTML = "";
    (details.instructions || []).forEach((step) => {
      const li = document.createElement("li");
      li.textContent = step;
      list.appendChild(li);
    });

    const contacts = details.contacts_notified || [];
    contactsBox.innerHTML = `
      <strong>Emergency Contacts Status:</strong>
      <ul>${contacts.map((c) => `<li>${escapeHtml(c)}</li>`).join("")}</ul>
    `;

    modal.classList.remove("hidden");
  }

  function hideEmergencyModal() {
    const modal = document.getElementById("emergency-modal");
    if (modal) modal.classList.add("hidden");
  }

  async function triggerSOS(reason = "Manual Emergency SOS button pressed", triggerPhrase = null) {
    try {
      const result = await window.CareVaaniAPI.post("/api/emergency/sos", {
        reason,
        trigger_phrase: triggerPhrase,
      });
      showEmergencyModal(result);
    } catch (err) {
      // Even if network fails, still show 112 emergency guidance immediately
      showEmergencyModal({
        is_simulated: true,
        notification_label: `Could not reach server (${err.message}). Call 112 directly.`,
        instructions: [
          "Call India's national emergency number 112 immediately.",
          "Sit or lie down safely and keep your phone nearby.",
        ],
        contacts_notified: ["Server offline — please call your family directly."],
      });
    }
  }

  function escapeHtml(str) {
    return String(str)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
  }

  function init() {
    const headerSosBtn = document.getElementById("header-sos-btn");
    const familySosBtn = document.getElementById("family-sos-btn");
    const closeBtn = document.getElementById("close-sos-modal-btn");
    if (headerSosBtn) {
      headerSosBtn.addEventListener("click", () => triggerSOS("Emergency SOS button pressed from header"));
    }
    if (familySosBtn) {
      familySosBtn.addEventListener("click", () => triggerSOS("Emergency SOS button pressed from Family page"));
    }
    if (closeBtn) {
      closeBtn.addEventListener("click", hideEmergencyModal);
    }
  }

  return { init, triggerSOS, showEmergencyModal, hideEmergencyModal };
})();

