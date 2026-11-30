/* CareVaani Medical Appointments CRUD Controller */
window.CareVaaniAppointments = (() => {
  let appointments = [];

  function escapeHtml(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
  }

  async function loadAll() {
    appointments = (await window.CareVaaniAPI.get("/api/appointments")) || [];
    renderList();
  }

  function renderList() {
    const container = document.getElementById("appointments-list");
    if (!container) return;
    if (!appointments.length) {
      container.innerHTML = `<p class="empty-note">No appointments scheduled yet.</p>`;
      return;
    }

    container.innerHTML = appointments
      .map((a) => {
        const dt = new Date(a.appointment_at).toLocaleString();
        return `
          <div class="item-card ${a.status !== "upcoming" ? "completed" : ""}">
            <div class="item-title">🩺 ${escapeHtml(a.title)} (${escapeHtml(a.status)})</div>
            <div class="item-meta">📅 ${escapeHtml(dt)}</div>
            <div class="item-meta">${escapeHtml(a.doctor_name || "Doctor")} ${a.clinic_location ? `• ${escapeHtml(a.clinic_location)}` : ""}</div>
            ${a.notes ? `<div class="item-meta">📝 ${escapeHtml(a.notes)}</div>` : ""}
            <div class="btn-row">
              ${a.status === "upcoming" ? `<button type="button" class="btn btn-sm btn-primary" data-done-appt="${a.id}">✅ Completed</button>` : ""}
              <button type="button" class="btn btn-sm btn-secondary" data-edit-appt="${a.id}">✏️ Edit</button>
              <button type="button" class="btn btn-sm btn-danger" data-del-appt="${a.id}">🗑️ Delete</button>
            </div>
          </div>
        `;
      })
      .join("");

    container.querySelectorAll("[data-done-appt]").forEach((btn) => {
      btn.addEventListener("click", () => markCompleted(Number(btn.dataset.doneAppt)));
    });
    container.querySelectorAll("[data-edit-appt]").forEach((btn) => {
      btn.addEventListener("click", () => startEdit(Number(btn.dataset.editAppt)));
    });
    container.querySelectorAll("[data-del-appt]").forEach((btn) => {
      btn.addEventListener("click", () => deleteAppointment(Number(btn.dataset.delAppt)));
    });
  }

  async function markCompleted(id) {
    try {
      await window.CareVaaniAPI.put(`/api/appointments/${id}`, { status: "completed" });
      window.CareVaaniApp.toast(window.CareVaaniLang.t("appt_completed", "Appointment marked completed."));
      await loadAll();
    } catch (err) {
      window.CareVaaniApp.toast(err.message, true);
    }
  }

  async function deleteAppointment(id) {
    try {
      await window.CareVaaniAPI.del(`/api/appointments/${id}`);
      window.CareVaaniApp.toast(window.CareVaaniLang.t("appt_deleted", "Appointment deleted."));
      await loadAll();
    } catch (err) {
      window.CareVaaniApp.toast(err.message, true);
    }
  }

  function startEdit(id) {
    const appt = appointments.find((a) => a.id === id);
    if (!appt) return;
    document.getElementById("appt-edit-id").value = appt.id;
    document.getElementById("appt-title").value = appt.title;
    document.getElementById("appt-doctor").value = appt.doctor_name || "";
    document.getElementById("appt-clinic").value = appt.clinic_location || "";
    document.getElementById("appt-date").value = appt.appointment_at ? appt.appointment_at.slice(0, 16) : "";
    document.getElementById("appt-notes").value = appt.notes || "";
    document.getElementById("appt-form-title").textContent = "Edit Appointment";
    document.getElementById("appt-save-btn").textContent = "Update Appointment";
    document.getElementById("appt-cancel-edit-btn").classList.remove("hidden");
  }

  function resetForm() {
    document.getElementById("appointment-form").reset();
    document.getElementById("appt-edit-id").value = "";
    document.getElementById("appt-form-title").textContent = "Add Medical Appointment";
    document.getElementById("appt-save-btn").textContent = "Save Appointment";
    document.getElementById("appt-cancel-edit-btn").classList.add("hidden");
  }

  function init() {
    const form = document.getElementById("appointment-form");
    const cancelBtn = document.getElementById("appt-cancel-edit-btn");
    if (form) {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const editId = document.getElementById("appt-edit-id").value;
        const dateVal = document.getElementById("appt-date").value;
        const payload = {
          title: document.getElementById("appt-title").value.trim(),
          doctor_name: document.getElementById("appt-doctor").value.trim() || null,
          clinic_location: document.getElementById("appt-clinic").value.trim() || null,
          appointment_at: new Date(dateVal).toISOString(),
          reminder_at: new Date(dateVal).toISOString(),
          notes: document.getElementById("appt-notes").value.trim() || null,
        };
        try {
          if (editId) {
            await window.CareVaaniAPI.put(`/api/appointments/${editId}`, payload);
            window.CareVaaniApp.toast(window.CareVaaniLang.t("appt_updated", "Appointment updated!"));
          } else {
            await window.CareVaaniAPI.post("/api/appointments", payload);
            window.CareVaaniApp.toast(window.CareVaaniLang.t("appt_saved", "Appointment saved!"));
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

