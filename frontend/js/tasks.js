/* CareVaani Daily Tasks CRUD Controller */
window.CareVaaniTasks = (() => {
  let tasks = [];

  function escapeHtml(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
  }

  async function loadAll() {
    tasks = (await window.CareVaaniAPI.get("/api/tasks")) || [];
    renderHomeTasks();
    renderTasksList();
  }

  function renderHomeTasks() {
    const container = document.getElementById("home-tasks-list");
    if (!container) return;
    const pending = tasks.filter((t) => t.status === "pending");
    if (!pending.length) {
      container.innerHTML = `<p class="empty-note">No pending tasks right now.</p>`;
      return;
    }

    container.innerHTML = pending
      .slice(0, 4)
      .map((t) => {
        const due = t.due_at ? new Date(t.due_at).toLocaleString() : "Flexible";
        return `
          <div class="item-card">
            <div class="item-title">${escapeHtml(t.title)}</div>
            <div class="item-meta">🕒 ${escapeHtml(due)}</div>
            <button type="button" class="btn btn-sm btn-primary" data-complete-task="${t.id}">✅ Mark Done</button>
          </div>
        `;
      })
      .join("");

    container.querySelectorAll("[data-complete-task]").forEach((btn) => {
      btn.addEventListener("click", () => completeTask(Number(btn.dataset.completeTask)));
    });
  }

  function renderTasksList() {
    const container = document.getElementById("tasks-list");
    if (!container) return;
    if (!tasks.length) {
      container.innerHTML = `<p class="empty-note">No tasks yet. Add one above!</p>`;
      return;
    }

    container.innerHTML = tasks
      .map((t) => {
        const isDone = t.status === "completed";
        const due = t.due_at ? new Date(t.due_at).toLocaleString() : "No due date";
        return `
          <div class="item-card ${isDone ? "completed" : ""}">
            <div class="item-title">${isDone ? "✅" : "⏳"} ${escapeHtml(t.title)}</div>
            <div class="item-meta">${escapeHtml(due)} ${t.description ? `• ${escapeHtml(t.description)}` : ""}</div>
            <div class="btn-row">
              ${!isDone ? `<button type="button" class="btn btn-sm btn-primary" data-complete-task="${t.id}">✅ Complete</button>` : ""}
              <button type="button" class="btn btn-sm btn-secondary" data-edit-task="${t.id}">✏️ Edit</button>
              <button type="button" class="btn btn-sm btn-danger" data-del-task="${t.id}">🗑️ Delete</button>
            </div>
          </div>
        `;
      })
      .join("");

    container.querySelectorAll("[data-complete-task]").forEach((btn) => {
      btn.addEventListener("click", () => completeTask(Number(btn.dataset.completeTask)));
    });
    container.querySelectorAll("[data-edit-task]").forEach((btn) => {
      btn.addEventListener("click", () => startEdit(Number(btn.dataset.editTask)));
    });
    container.querySelectorAll("[data-del-task]").forEach((btn) => {
      btn.addEventListener("click", () => deleteTask(Number(btn.dataset.delTask)));
    });
  }

  async function completeTask(id) {
    try {
      await window.CareVaaniAPI.post(`/api/tasks/${id}/complete`, {});
      window.CareVaaniApp.toast(window.CareVaaniLang.t("task_completed", "Task marked completed!"));
      await loadAll();
    } catch (err) {
      window.CareVaaniApp.toast(err.message, true);
    }
  }

  async function deleteTask(id) {
    try {
      await window.CareVaaniAPI.del(`/api/tasks/${id}`);
      window.CareVaaniApp.toast(window.CareVaaniLang.t("task_deleted", "Task deleted."));
      await loadAll();
    } catch (err) {
      window.CareVaaniApp.toast(err.message, true);
    }
  }

  function startEdit(id) {
    const task = tasks.find((t) => t.id === id);
    if (!task) return;
    document.getElementById("task-edit-id").value = task.id;
    document.getElementById("task-title").value = task.title;
    document.getElementById("task-desc").value = task.description || "";
    document.getElementById("task-due").value = task.due_at ? task.due_at.slice(0, 16) : "";
    document.getElementById("task-form-title").textContent = "Edit Task";
    document.getElementById("task-save-btn").textContent = "Update Task";
    document.getElementById("task-cancel-edit-btn").classList.remove("hidden");
  }

  function resetForm() {
    document.getElementById("task-form").reset();
    document.getElementById("task-edit-id").value = "";
    document.getElementById("task-form-title").textContent = "Add Daily Task";
    document.getElementById("task-save-btn").textContent = "Save Task";
    document.getElementById("task-cancel-edit-btn").classList.add("hidden");
  }

  function init() {
    const form = document.getElementById("task-form");
    const cancelBtn = document.getElementById("task-cancel-edit-btn");
    if (form) {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const editId = document.getElementById("task-edit-id").value;
        const dueRaw = document.getElementById("task-due").value;
        const payload = {
          title: document.getElementById("task-title").value.trim(),
          description: document.getElementById("task-desc").value.trim() || null,
          due_at: dueRaw ? new Date(dueRaw).toISOString() : null,
          reminder_at: dueRaw ? new Date(dueRaw).toISOString() : null,
        };
        try {
          if (editId) {
            await window.CareVaaniAPI.put(`/api/tasks/${editId}`, payload);
            window.CareVaaniApp.toast(window.CareVaaniLang.t("task_updated", "Task updated!"));
          } else {
            await window.CareVaaniAPI.post("/api/tasks", payload);
            window.CareVaaniApp.toast(window.CareVaaniLang.t("task_added", "Task added!"));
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

