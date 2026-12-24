/**
 * Module 2: Client Account Configuration (Admin).
 * Create, view, edit, and delete client accounts with required technologies & pass marks.
 */
const AccountsModule = {
  async load() {
    await refreshGlobalData();
    this.renderTable();
    if (document.getElementById("accountReqsContainer").children.length === 0) {
      this.addRequirementRow("Java", "Intermediate", true);
    }
  },

  addRequirementRow(tech = "", level = "Intermediate", mandatory = true) {
    const container = document.getElementById("accountReqsContainer");
    const row = document.createElement("div");
    row.className = "dynamic-row";
    row.innerHTML = `
      <input type="text" class="req-tech" placeholder="Technology (e.g., Spring Boot)" value="${escapeHtml(tech)}" required />
      <select class="req-level">
        <option value="Beginner" ${level === "Beginner" ? "selected" : ""}>Beginner</option>
        <option value="Intermediate" ${level === "Intermediate" ? "selected" : ""}>Intermediate</option>
        <option value="Advanced" ${level === "Advanced" ? "selected" : ""}>Advanced</option>
      </select>
      <label style="display:flex; align-items:center; gap:6px; margin:0; font-size:0.82rem; white-space:nowrap;">
        <input type="checkbox" class="req-mandatory" ${mandatory ? "checked" : ""} /> Mandatory
      </label>
      <button type="button" class="btn btn-danger btn-sm remove-row-btn">Remove</button>
    `;
    row.querySelector(".remove-row-btn").addEventListener("click", () => row.remove());
    container.appendChild(row);
  },

  resetForm() {
    document.getElementById("accountIdInput").value = "";
    document.getElementById("accountNameInput").value = "";
    document.getElementById("accountDescInput").value = "";
    document.getElementById("accountPassMarkInput").value = "70";
    document.getElementById("accountFormTitle").textContent = "Create Client Account";
    document.getElementById("saveAccountBtn").textContent = "Save Client Account";
    document.getElementById("resetAccountFormBtn").style.display = "none";
    document.getElementById("accountReqsContainer").innerHTML = "";
    this.addRequirementRow("", "Intermediate", true);
  },

  editAccount(accountId) {
    const acc = AppState.accounts.find((a) => a.id === accountId);
    if (!acc) return;

    document.getElementById("accountIdInput").value = acc.id;
    document.getElementById("accountNameInput").value = acc.name;
    document.getElementById("accountDescInput").value = acc.description;
    document.getElementById("accountPassMarkInput").value = acc.pass_mark;
    document.getElementById("accountFormTitle").textContent = `Edit Account: ${acc.name}`;
    document.getElementById("saveAccountBtn").textContent = "Update Client Account";
    document.getElementById("resetAccountFormBtn").style.display = "inline-flex";

    const container = document.getElementById("accountReqsContainer");
    container.innerHTML = "";
    if (acc.requirements.length === 0) {
      this.addRequirementRow();
    } else {
      acc.requirements.forEach((r) =>
        this.addRequirementRow(r.technology, r.required_level, r.is_mandatory)
      );
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  },

  async deleteAccount(accountId, name) {
    if (!confirm(`Delete client account "${name}"?`)) return;
    try {
      await API.delete(`/api/accounts/${accountId}`);
      showToast(`Account "${name}" deleted`, "success");
      await this.load();
    } catch (err) {
      showToast(err.message, "error");
    }
  },

  renderTable() {
    const tbody = document.getElementById("accountsTableBody");
    if (AppState.accounts.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty-state">No client accounts configured yet.</td></tr>`;
      return;
    }

    tbody.innerHTML = AppState.accounts
      .map((acc) => {
        const badges = acc.requirements
          .map(
            (r) =>
              `<span class="badge badge-info" style="margin:2px;">${escapeHtml(r.technology)} (${escapeHtml(r.required_level)})</span>`
          )
          .join("");
        return `
          <tr>
            <td><strong>${escapeHtml(acc.name)}</strong></td>
            <td>${escapeHtml(acc.description)}</td>
            <td>${badges || "<span style='color:#94a3b8'>None</span>"}</td>
            <td><strong>${acc.pass_mark}%</strong></td>
            <td style="white-space:nowrap;">
              <button class="btn btn-secondary btn-sm" onclick="AccountsModule.editAccount(${acc.id})">Edit</button>
              <button class="btn btn-danger btn-sm" onclick="AccountsModule.deleteAccount(${acc.id}, '${escapeHtml(acc.name)}')">Delete</button>
            </td>
          </tr>
        `;
      })
      .join("");
  },
};

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("addAccountReqBtn").addEventListener("click", () => {
    AccountsModule.addRequirementRow();
  });

  document.getElementById("resetAccountFormBtn").addEventListener("click", () => {
    AccountsModule.resetForm();
  });

  document.getElementById("accountForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("accountIdInput").value;
    const reqRows = Array.from(document.querySelectorAll("#accountReqsContainer .dynamic-row"));
    const requirements = reqRows
      .map((row) => ({
        technology: row.querySelector(".req-tech").value.trim(),
        required_level: row.querySelector(".req-level").value,
        is_mandatory: row.querySelector(".req-mandatory").checked,
      }))
      .filter((r) => r.technology.length > 0);

    if (requirements.length === 0) {
      showToast("Please add at least one required technology.", "error");
      return;
    }

    const payload = {
      name: document.getElementById("accountNameInput").value.trim(),
      description: document.getElementById("accountDescInput").value.trim(),
      pass_mark: Number(document.getElementById("accountPassMarkInput").value),
      requirements,
    };

    try {
      if (id) {
        await API.put(`/api/accounts/${id}`, payload);
        showToast("Client account updated successfully", "success");
      } else {
        await API.post("/api/accounts", payload);
        showToast("Client account created successfully", "success");
      }
      AccountsModule.resetForm();
      await AccountsModule.load();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
});
