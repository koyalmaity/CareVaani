/* CareVaani Page 5: Messages & Conversation History */
window.CareVaaniMessages = (() => {
  let conversations = [];
  let selectedId = null;

  function escapeHtml(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
  }

  async function loadAll() {
    try {
      conversations = (await window.CareVaaniAPI.get("/api/history/conversations")) || [];
      if (!selectedId && conversations.length) {
        selectedId = conversations[0].id;
      }
      renderConversations();
      renderSelectedMessages();
    } catch {
      // Ignore if unauthenticated
    }
  }

  function renderConversations() {
    const listEl = document.getElementById("conversations-list");
    if (!listEl) return;
    if (!conversations.length) {
      listEl.innerHTML = `<p class="empty-note">No conversations yet. Tap the microphone on Home to start talking.</p>`;
      return;
    }

    listEl.innerHTML = conversations
      .map((c) => {
        const dt = new Date(c.updated_at || c.created_at).toLocaleString();
        const activeClass = c.id === selectedId ? "active" : "";
        const count = (c.messages || []).length;
        return `
          <div class="item-card ${activeClass}">
            <div class="item-title">💬 ${escapeHtml(c.title || "CareVaani Conversation")}</div>
            <div class="item-meta">${escapeHtml(dt)} • ${count} message(s) • ${escapeHtml(c.language)}</div>
            <button type="button" class="btn btn-sm btn-outline" data-open-conv="${c.id}">Open Thread</button>
          </div>
        `;
      })
      .join("");

    listEl.querySelectorAll("[data-open-conv]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedId = Number(btn.dataset.openConv);
        renderConversations();
        renderSelectedMessages();
      });
    });
  }

  function renderSelectedMessages() {
    const detailEl = document.getElementById("conversation-messages");
    const titleEl = document.getElementById("conversation-detail-title");
    if (!detailEl) return;

    const conv = conversations.find((c) => c.id === selectedId);
    if (!conv || !(conv.messages || []).length) {
      if (titleEl) titleEl.textContent = "Conversation Messages";
      detailEl.innerHTML = `<p class="empty-note">Select a conversation to view messages.</p>`;
      return;
    }

    if (titleEl) {
      titleEl.textContent = `${conv.title || "Conversation"} (${conv.language})`;
    }

    detailEl.innerHTML = "";
    conv.messages.forEach((m) => {
      const card = document.createElement("div");
      card.className = `item-card ${m.is_emergency ? "emergency" : ""}`;

      const meta = document.createElement("div");
      meta.className = "item-meta";
      const when = new Date(m.created_at).toLocaleTimeString();
      meta.textContent = `${m.sender === "user" ? "You" : "CareVaani"} • ${when}`;

      const body = document.createElement("div");
      body.textContent = m.content;

      card.append(meta, body);

      if (m.sender === "assistant") {
        const hearBtn = document.createElement("button");
        hearBtn.type = "button";
        hearBtn.className = "btn btn-sm btn-outline";
        hearBtn.textContent = "🔊 Hear Reply";
        hearBtn.addEventListener("click", () => {
          window.CareVaaniVoiceOutput.speak(m.content, m.language || window.CareVaaniLang.getLanguage());
        });
        card.appendChild(hearBtn);
      }

      detailEl.appendChild(card);
    });
  }

  return { loadAll };
})();

