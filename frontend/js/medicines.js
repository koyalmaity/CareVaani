/* CareVaani Medicines CRUD, Explicit Dose Confirmation & Remind Later */
window.CareVaaniMedicines = (() => {
  let medicines = [];

  function escapeHtml(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
  }

  async function loadAll() {
    const [meds, logs] = await Promise.all([
      window.CareVaaniAPI.get("/api/medicines"),
      window.CareVaaniAPI.get("/api/medicines/dose-logs"),
    ]);
    medicines = meds || [];
    renderHomeUpcoming();
    renderMedicinesList();
    renderDoseLogs(logs || []);
  }

  function renderHomeUpcoming() {
    const container = document.getElementById("home-meds-list");
    if (!container) return;
    if (!medicines.length) {
      container.innerHTML = `<p class="empty-note">No medicines added yet.</p>`;
      return;
    }

    container.innerHTML = medicines
      .slice(0, 4)
      .map((m) => {
        const times = (m.schedules || []).map((s) => s.time_of_day).join(", ") || "No schedule";
        const schedId = m.schedules && m.schedules[0] ? m.schedules[0].id : null;
        return `
          <div class="item-card">
            <div class="item-title">${escapeHtml(m.name)} — ${escapeHtml(m.dosage)}</div>
            <div class="item-meta">⏰ ${escapeHtml(times)} ${m.instructions ? `• ${escapeHtml(m.instructions)}` : ""}</div>
            <div class="btn-row">
              <button type="button" class="btn btn-sm btn-primary" data-confirm-med="${m.id}" data-sched="${schedId || ""}">✅ I Took It</button>
              <button type="button" class="btn btn-sm btn-outline" data-snooze-med="${m.id}" data-sched="${schedId || ""}">⏰ Later (15m)</button>
            </div>
          </div>
        `;
      })
      .join("");

    bindDoseButtons(container);
  }

  function renderMedicinesList() {
    const container = document.getElementById("medicines-list");
    if (!container) return;
    if (!medicines.length) {
      container.innerHTML = `<p class="empty-note">Add your first medicine using the form.</p>`;
      return;
    }

    container.innerHTML = medicines
      .map((m) => {
        const sched = m.schedules && m.schedules[0];
        const timeStr = sched ? `${sched.time_of_day} (${sched.frequency})` : "No reminder set";
        return `
          <div class="item-card">
            <div class="item-title">${escapeHtml(m.name)} — ${escapeHtml(m.dosage)}</div>
            <div class="item-meta">⏰ ${escapeHtml(timeStr)}</div>
            ${m.instructions ? `<div class="item-meta">📝 ${escapeHtml(m.instructions)}</div>` : ""}
            <div class="btn-row">
              <button type="button" class="btn btn-sm btn-primary" data-confirm-med="${m.id}" data-sched="${sched ? sched.id : ""}">✅ Confirm Dose</button>
              <button type="button" class="btn btn-sm btn-outline" data-snooze-med="${m.id}" data-sched="${sched ? sched.id : ""}">⏰ Remind Later</button>
              <button type="button" class="btn btn-sm btn-secondary" data-edit-med="${m.id}">✏️ Edit</button>
              <button type="button" class="btn btn-sm btn-danger" data-del-med="${m.id}">🗑️ Delete</button>
            </div>
          </div>
        `;
      })
      .join("");

    bindDoseButtons(container);

    container.querySelectorAll("[data-edit-med]").forEach((btn) => {
      btn.addEventListener("click", () => startEdit(Number(btn.dataset.editMed)));
    });
    container.querySelectorAll("[data-del-med]").forEach((btn) => {
      btn.addEventListener("click", () => removeMedicine(Number(btn.dataset.delMed)));
    });
  }

  function bindDoseButtons(scope) {
    scope.querySelectorAll("[data-confirm-med]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const medId = Number(btn.dataset.confirmMed);
        const schedId = btn.dataset.sched ? Number(btn.dataset.sched) : null;
        await confirmDose(medId, schedId);
      });
    });
    scope.querySelectorAll("[data-snooze-med]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const medId = Number(btn.dataset.snoozeMed);
        const schedId = btn.dataset.sched ? Number(btn.dataset.sched) : null;
        await remindLater(medId, schedId);
      });
    });
  }

  function renderDoseLogs(logs) {
    const container = document.getElementById("dose-logs-list");
    if (!container) return;
    if (!logs.length) {
      container.innerHTML = `<p class="empty-note">No dose confirmations recorded yet.</p>`;
      return;
    }
    const medMap = new Map(medicines.map((m) => [m.id, m.name]));
    container.innerHTML = logs
      .slice(0, 12)
      .map((log) => {
        const medName = medMap.get(log.medicine_id) || `Medicine #${log.medicine_id}`;
        const when = new Date(log.confirmed_at || log.scheduled_for).toLocaleString();
        return `
          <div class="item-card">
            <div class="item-title">${escapeHtml(medName)} — Status: ${escapeHtml(log.status.toUpperCase())}</div>
            <div class="item-meta">${escapeHtml(when)} ${log.notes ? `• ${escapeHtml(log.notes)}` : ""}</div>
          </div>
        `;
      })
      .join("");
  }

  async function confirmDose(medId, scheduleId) {
    try {
      await window.CareVaaniAPI.post(`/api/medicines/${medId}/confirm`, {
        schedule_id: scheduleId,
        confirmed_by_user: true,
        notes: "Confirmed by user",
      });
      window.CareVaaniApp.toast(window.CareVaaniLang.t("dose_confirmed", "Dose confirmed as taken!"));
      await loadAll();
    } catch (err) {
      window.CareVaaniApp.toast(err.message, true);
    }
  }

  async function remindLater(medId, scheduleId) {
    try {
      await window.CareVaaniAPI.post(`/api/medicines/${medId}/remind-later`, {
        schedule_id: scheduleId,
        delay_minutes: 15,
      });
      window.CareVaaniApp.toast(window.CareVaaniLang.t("med_snoozed", "Okay, we will remind you again in 15 minutes."));
      await loadAll();
    } catch (err) {
      window.CareVaaniApp.toast(err.message, true);
    }
  }

  function startEdit(medId) {
    const med = medicines.find((m) => m.id === medId);
    if (!med) return;
    document.getElementById("med-edit-id").value = med.id;
    document.getElementById("med-name").value = med.name;
    document.getElementById("med-dosage").value = med.dosage;
    document.getElementById("med-instructions").value = med.instructions || "";
    if (med.schedules && med.schedules[0]) {
      document.getElementById("med-time").value = med.schedules[0].time_of_day;
      document.getElementById("med-frequency").value = med.schedules[0].frequency;
    }
    document.getElementById("med-form-title").textContent = "Edit Medicine";
    document.getElementById("med-save-btn").textContent = "Update Medicine";
    document.getElementById("med-cancel-edit-btn").classList.remove("hidden");
  }

  function resetForm() {
    document.getElementById("medicine-form").reset();
    document.getElementById("med-edit-id").value = "";
    document.getElementById("med-time").value = "08:00";
    document.getElementById("med-form-title").textContent = "Add New Medicine";
    document.getElementById("med-save-btn").textContent = "Save Medicine";
    document.getElementById("med-cancel-edit-btn").classList.add("hidden");
  }

  async function removeMedicine(medId) {
    try {
      await window.CareVaaniAPI.del(`/api/medicines/${medId}`);
      window.CareVaaniApp.toast(window.CareVaaniLang.t("med_removed", "Medicine removed."));
      await loadAll();
    } catch (err) {
      window.CareVaaniApp.toast(err.message, true);
    }
  }

  function init() {
    const form = document.getElementById("medicine-form");
    const cancelBtn = document.getElementById("med-cancel-edit-btn");

    if (form) {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const editId = document.getElementById("med-edit-id").value;
        const payload = {
          name: document.getElementById("med-name").value.trim(),
          dosage: document.getElementById("med-dosage").value.trim(),
          instructions: document.getElementById("med-instructions").value.trim() || null,
          schedules: [
            {
              time_of_day: document.getElementById("med-time").value,
              frequency: document.getElementById("med-frequency").value,
              reminder_enabled: true,
            },
          ],
        };

        try {
          if (editId) {
            await window.CareVaaniAPI.put(`/api/medicines/${editId}`, payload);
            window.CareVaaniApp.toast(window.CareVaaniLang.t("med_updated", "Medicine updated."));
          } else {
            await window.CareVaaniAPI.post("/api/medicines", payload);
            window.CareVaaniApp.toast(window.CareVaaniLang.t("med_saved", "Medicine saved!"));
          }
          resetForm();
          await loadAll();
        } catch (err) {
          window.CareVaaniApp.toast(err.message, true);
        }
      });
    }

    if (cancelBtn) cancelBtn.addEventListener("click", resetForm);
  }

  return { init, loadAll };
})();

