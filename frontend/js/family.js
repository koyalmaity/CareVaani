/* CareVaani Family Dashboard & Elder Consent Permissions */
window.CareVaaniFamily = (() => {
  function escapeHtml(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
  }

  async function loadForUser(user) {
    const elderControls = document.getElementById("elder-family-controls");
    const caregiverView = document.getElementById("caregiver-family-view");

    if (user.role === "elder") {
      elderControls.classList.remove("hidden");
      caregiverView.classList.add("hidden");
      await loadElderFamilyMembers();
    } else {
      elderControls.classList.add("hidden");
      caregiverView.classList.remove("hidden");
      await loadConnectedElders();
    }
  }

  async function loadElderFamilyMembers() {
    const container = document.getElementById("family-members-list");
    if (!container) return;
    const members = (await window.CareVaaniAPI.get("/api/family/members")) || [];
    if (!members.length) {
      container.innerHTML = `<p class="empty-note">No family members invited yet.</p>`;
      return;
    }

    container.innerHTML = members
      .map((m) => {
        const p = m.permission || {};
        return `
          <div class="item-card">
            <div class="item-title">${escapeHtml(m.name)} (${escapeHtml(m.relationship_label)}) — ${escapeHtml(m.status)}</div>
            <div class="item-meta">Email: ${escapeHtml(m.invited_email)} | Invite Code: <strong>${escapeHtml(m.invite_code)}</strong></div>
            ${m.status !== "revoked" ? `
              <div class="perm-toggles">
                <label class="checkbox-row"><input type="checkbox" data-perm="${m.id}" data-field="consent_given" ${p.consent_given ? "checked" : ""}/> <span>Overall Sharing Consent</span></label>
                <label class="checkbox-row"><input type="checkbox" data-perm="${m.id}" data-field="can_view_medicines" ${p.can_view_medicines ? "checked" : ""}/> <span>Medicines &amp; Adherence</span></label>
                <label class="checkbox-row"><input type="checkbox" data-perm="${m.id}" data-field="can_view_appointments" ${p.can_view_appointments ? "checked" : ""}/> <span>Appointments</span></label>
                <label class="checkbox-row"><input type="checkbox" data-perm="${m.id}" data-field="can_view_tasks" ${p.can_view_tasks ? "checked" : ""}/> <span>Pending Tasks</span></label>
                <label class="checkbox-row"><input type="checkbox" data-perm="${m.id}" data-field="can_view_alerts" ${p.can_view_alerts ? "checked" : ""}/> <span>Emergency Alerts</span></label>
                <label class="checkbox-row"><input type="checkbox" data-perm="${m.id}" data-field="can_view_activity" ${p.can_view_activity ? "checked" : ""}/> <span>Recent Activity</span></label>
              </div>
              <button type="button" class="btn btn-sm btn-danger" data-revoke-fam="${m.id}">Revoke Access</button>
            ` : ""}
          </div>
        `;
      })
      .join("");

    container.querySelectorAll("[data-perm]").forEach((cb) => {
      cb.addEventListener("change", async () => {
        const id = Number(cb.dataset.perm);
        const field = cb.dataset.field;
        try {
          await window.CareVaaniAPI.put(`/api/family/permissions/${id}`, {
            [field]: cb.checked,
          });
          window.CareVaaniApp.toast("Privacy permissions updated.");
        } catch (err) {
          window.CareVaaniApp.toast(err.message, true);
        }
      });
    });

    container.querySelectorAll("[data-revoke-fam]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await window.CareVaaniAPI.del(`/api/family/members/${btn.dataset.revokeFam}`);
          window.CareVaaniApp.toast("Family access revoked.");
          await loadElderFamilyMembers();
        } catch (err) {
          window.CareVaaniApp.toast(err.message, true);
        }
      });
    });
  }

  async function loadConnectedElders() {
    const listEl = document.getElementById("connected-elders-list");
    const contentEl = document.getElementById("family-dashboard-content");
    if (!listEl) return;

    const elders = (await window.CareVaaniAPI.get("/api/family/connected-elders")) || [];
    if (!elders.length) {
      listEl.innerHTML = `<p class="empty-note">Enter an invite code from your parent/elder above to connect.</p>`;
      contentEl.classList.add("hidden");
      return;
    }

    listEl.innerHTML = elders
      .map(
        (e) => `
          <button type="button" class="chip-btn" data-view-elder="${e.elder_user_id}">
            👵 ${escapeHtml(e.elder_name)} (${escapeHtml(e.relationship_label)})
          </button>
        `
      )
      .join("");

    listEl.querySelectorAll("[data-view-elder]").forEach((btn) => {
      btn.addEventListener("click", () => loadElderDashboard(Number(btn.dataset.viewElder)));
    });

    await loadElderDashboard(elders[0].elder_user_id);
  }

  async function loadElderDashboard(elderUserId) {
    const contentEl = document.getElementById("family-dashboard-content");
    const cardsEl = document.getElementById("family-dashboard-cards");
    try {
      const data = await window.CareVaaniAPI.get(`/api/family/dashboard/${elderUserId}`);
      contentEl.classList.remove("hidden");

      const cards = [];

      // Medicine Adherence
      if (data.medicine_adherence) {
        const ma = data.medicine_adherence;
        cards.push(`
          <div class="card">
            <h3>💊 Medicine Adherence (${escapeHtml(data.elder_name)})</h3>
            <p>Active Medicines: <strong>${ma.active_medicines_count}</strong></p>
            <p>Confirmed Taken: <strong>${ma.taken_count}</strong> / ${ma.total_logged} logged (${ma.adherence_percent ?? "N/A"}%)</p>
            <ul>${(ma.medicines || []).map((m) => `<li>${escapeHtml(m.name)} (${escapeHtml(m.dosage)}) — ${escapeHtml(m.times.join(", "))}</li>`).join("")}</ul>
          </div>
        `);
      } else {
        cards.push(`<div class="card"><h3>💊 Medicines</h3><p class="empty-note">Sharing disabled by elder's privacy settings.</p></div>`);
      }

      // Appointments
      if (data.upcoming_appointments) {
        cards.push(`
          <div class="card">
            <h3>📅 Upcoming Appointments</h3>
            ${data.upcoming_appointments.length ? `<ul>${data.upcoming_appointments.map((a) => `<li>${escapeHtml(a.title)} — ${new Date(a.appointment_at).toLocaleString()}</li>`).join("")}</ul>` : `<p class="empty-note">No upcoming appointments.</p>`}
          </div>
        `);
      } else {
        cards.push(`<div class="card"><h3>📅 Appointments</h3><p class="empty-note">Sharing disabled by elder's privacy settings.</p></div>`);
      }

      // Pending Tasks
      if (data.pending_tasks) {
        cards.push(`
          <div class="card">
            <h3>✅ Pending Tasks</h3>
            ${data.pending_tasks.length ? `<ul>${data.pending_tasks.map((t) => `<li>${escapeHtml(t.title)}</li>`).join("")}</ul>` : `<p class="empty-note">All tasks completed!</p>`}
          </div>
        `);
      }

      // Emergency Alerts
      if (data.emergency_alerts) {
        cards.push(`
          <div class="card">
            <h3>🚨 Emergency Alerts</h3>
            ${data.emergency_alerts.length ? `<ul>${data.emergency_alerts.map((al) => `<li><strong>${escapeHtml(al.title)}</strong> (${escapeHtml(al.status)}) — ${escapeHtml(al.notification_status)}</li>`).join("")}</ul>` : `<p class="empty-note">No alerts recorded.</p>`}
          </div>
        `);
      }

      // Recent Activity
      if (data.recent_activity) {
        cards.push(`
          <div class="card">
            <h3>🕒 Recent Activity</h3>
            ${data.recent_activity.length ? `<ul>${data.recent_activity.map((ac) => `<li>${escapeHtml(ac.action)}: ${escapeHtml(ac.details || "")}</li>`).join("")}</ul>` : `<p class="empty-note">No recent activity.</p>`}
          </div>
        `);
      }

      cardsEl.innerHTML = cards.join("");
    } catch (err) {
      contentEl.classList.remove("hidden");
      cardsEl.innerHTML = `<div class="card"><h3>Access Restricted</h3><p class="feedback-msg">${escapeHtml(err.message)}</p></div>`;
    }
  }

  function init() {
    const inviteForm = document.getElementById("family-invite-form");
    const joinForm = document.getElementById("family-join-form");

    if (inviteForm) {
      inviteForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          const created = await window.CareVaaniAPI.post("/api/family/invite", {
            name: document.getElementById("fam-name").value.trim(),
            invited_email: document.getElementById("fam-email").value.trim(),
            relationship_label: document.getElementById("fam-rel").value.trim() || "Child",
          });
          window.CareVaaniApp.toast(`Invite created! Share code: ${created.invite_code}`);
          inviteForm.reset();
          await loadElderFamilyMembers();
        } catch (err) {
          window.CareVaaniApp.toast(err.message, true);
        }
      });
    }

    if (joinForm) {
      joinForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          await window.CareVaaniAPI.post("/api/family/join", {
            invite_code: document.getElementById("family-invite-code").value.trim(),
          });
          window.CareVaaniApp.toast("Connected to elder's care circle!");
          joinForm.reset();
          await loadConnectedElders();
        } catch (err) {
          window.CareVaaniApp.toast(err.message, true);
        }
      });
    }
  }

  return { init, loadForUser };
})();

