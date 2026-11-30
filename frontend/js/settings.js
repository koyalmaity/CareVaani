/* CareVaani Settings: Profile, Language, Accessibility, Emergency Contacts & Health Profile */
window.CareVaaniSettings = (() => {
  function escapeHtml(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
  }

  async function loadAll(user) {
    const [profile, contacts, hp] = await Promise.all([
      window.CareVaaniAPI.get("/api/users/profile"),
      window.CareVaaniAPI.get("/api/emergency/contacts"),
      window.CareVaaniAPI.get("/api/users/health-profile"),
    ]);

    if (profile) {
      document.getElementById("prof-name").value = user.full_name || "";
      document.getElementById("prof-lang").value = profile.preferred_language || "en-IN";
      document.getElementById("prof-phone").value = profile.phone || "";
      document.getElementById("prof-city").value = profile.city || "";
      document.getElementById("prof-voice-speed").value = profile.voice_speed ?? 0.95;
      document.getElementById("prof-high-contrast").checked = Boolean(profile.high_contrast);
      document.getElementById("prof-notify-meds").checked = Boolean(profile.notify_medicines);
      document.getElementById("prof-notify-tasks").checked = Boolean(profile.notify_tasks);
      document.getElementById("prof-notify-sos").checked = Boolean(profile.notify_family_on_sos);

      document.body.classList.toggle("high-contrast", Boolean(profile.high_contrast));
      if (profile.preferred_language) {
        window.CareVaaniLang.setLanguage(profile.preferred_language);
      }
      window.CareVaaniVoiceOutput.setRate(profile.voice_speed ?? 0.93);
    }

    if (hp) {
      document.getElementById("hp-blood").value = hp.blood_group || "";
      document.getElementById("hp-allergies").value = hp.allergies || "";
      document.getElementById("hp-conditions").value = hp.chronic_conditions || "";
      document.getElementById("hp-doctor").value = hp.primary_doctor_name || "";
      document.getElementById("hp-doctor-phone").value = hp.primary_doctor_phone || "";
    }

    renderContacts(contacts || []);
  }

  function renderContacts(contacts) {
    const container = document.getElementById("emergency-contacts-list");
    const familyView = document.getElementById("family-emergency-contacts-view");
    const emptyHtml = `<p class="empty-note">No emergency contacts added yet.</p>`;

    if (familyView) {
      familyView.innerHTML = !contacts.length
        ? emptyHtml
        : contacts
            .map(
              (c) => `
              <div class="item-card">
                <div class="item-title">${escapeHtml(c.name)} ${c.is_primary ? "⭐ Primary" : ""}</div>
                <div class="item-meta">${escapeHtml(c.relationship_label)} • ${escapeHtml(c.phone)}</div>
              </div>
            `
            )
            .join("");
    }

    if (!container) return;
    if (!contacts.length) {
      container.innerHTML = emptyHtml;
      return;
    }
    container.innerHTML = contacts
      .map(
        (c) => `
          <div class="item-card">
            <div class="item-title">${escapeHtml(c.name)} ${c.is_primary ? "⭐ Primary" : ""}</div>
            <div class="item-meta">${escapeHtml(c.relationship_label)} • ${escapeHtml(c.phone)}</div>
            <button type="button" class="btn btn-sm btn-danger" data-del-ec="${c.id}">Remove</button>
          </div>
        `
      )
      .join("");

    container.querySelectorAll("[data-del-ec]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await window.CareVaaniAPI.del(`/api/emergency/contacts/${btn.dataset.delEc}`);
          window.CareVaaniApp.toast("Emergency contact removed.");
          const updated = await window.CareVaaniAPI.get("/api/emergency/contacts");
          renderContacts(updated || []);
        } catch (err) {
          window.CareVaaniApp.toast(err.message, true);
        }
      });
    });
  }

  function init() {
    const profileForm = document.getElementById("profile-form");
    const ecForm = document.getElementById("emergency-contact-form");
    const hpForm = document.getElementById("health-profile-form");

    if (profileForm) {
      profileForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const highContrast = document.getElementById("prof-high-contrast").checked;
        const lang = document.getElementById("prof-lang").value;
        const speed = parseFloat(document.getElementById("prof-voice-speed").value);
        try {
          await window.CareVaaniAPI.put("/api/users/profile", {
            full_name: document.getElementById("prof-name").value.trim(),
            preferred_language: lang,
            phone: document.getElementById("prof-phone").value.trim() || null,
            city: document.getElementById("prof-city").value.trim() || null,
            voice_speed: speed,
            high_contrast: highContrast,
            notify_medicines: document.getElementById("prof-notify-meds").checked,
            notify_tasks: document.getElementById("prof-notify-tasks").checked,
            notify_family_on_sos: document.getElementById("prof-notify-sos").checked,
          });
          document.body.classList.toggle("high-contrast", highContrast);
          window.CareVaaniVoiceInput.stop();
          window.CareVaaniVoiceOutput.stop();
          window.CareVaaniLang.setLanguage(lang);
          window.CareVaaniVoiceOutput.setRate(speed);
          window.CareVaaniApp.refreshHeaderUser();
          window.CareVaaniApp.toast(window.CareVaaniLang.t("settings_saved", "Settings saved!"));
        } catch (err) {
          window.CareVaaniApp.toast(err.message, true);
        }
      });
    }

    const profLangSelect = document.getElementById("prof-lang");
    if (profLangSelect) {
      profLangSelect.addEventListener("change", async () => {
        const newLang = profLangSelect.value;
        window.CareVaaniVoiceInput.stop();
        window.CareVaaniVoiceOutput.stop();
        window.CareVaaniLang.setLanguage(newLang);
        try {
          await window.CareVaaniAPI.put("/api/users/profile", { preferred_language: newLang });
          const cfg = window.CareVaaniLang.getConfig(newLang);
          window.CareVaaniApp.toast(
            window.CareVaaniLang.t("lang_updated_toast", "Language switched to {lang}.", {
              lang: cfg.label,
            })
          );
        } catch (err) {
          window.CareVaaniApp.toast(err.message, true);
        }
      });
    }

    if (ecForm) {
      ecForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          await window.CareVaaniAPI.post("/api/emergency/contacts", {
            name: document.getElementById("ec-name").value.trim(),
            relationship_label: document.getElementById("ec-rel").value.trim() || "Family",
            phone: document.getElementById("ec-phone").value.trim(),
            is_primary: document.getElementById("ec-primary").checked,
          });
          ecForm.reset();
          window.CareVaaniApp.toast("Emergency contact added!");
          const updated = await window.CareVaaniAPI.get("/api/emergency/contacts");
          renderContacts(updated || []);
        } catch (err) {
          window.CareVaaniApp.toast(err.message, true);
        }
      });
    }

    if (hpForm) {
      hpForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          await window.CareVaaniAPI.put("/api/users/health-profile", {
            blood_group: document.getElementById("hp-blood").value.trim() || null,
            allergies: document.getElementById("hp-allergies").value.trim() || null,
            chronic_conditions: document.getElementById("hp-conditions").value.trim() || null,
            primary_doctor_name: document.getElementById("hp-doctor").value.trim() || null,
            primary_doctor_phone: document.getElementById("hp-doctor-phone").value.trim() || null,
          });
          window.CareVaaniApp.toast("Health profile saved!");
        } catch (err) {
          window.CareVaaniApp.toast(err.message, true);
        }
      });
    }
  }

  return { init, loadAll };
})();

