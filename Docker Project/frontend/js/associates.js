/**
 * Module 3: Associate Profile Management.
 * Register associates, select client account, view account requirements, and update skills.
 */
const AssociatesModule = {
  async load() {
    await refreshGlobalData();
    this.populateAccountDropdown();
    this.renderSelectedAccountPreview();
    this.renderTable();

    if (document.getElementById("assocSkillsContainer").children.length === 0) {
      this.addSkillRow("Java", "Intermediate");
    }
  },

  populateAccountDropdown() {
    const select = document.getElementById("assocAccountSelect");
    const currentVal = select.value;
    const options = [
      `<option value="">-- Select Client Account --</option>`,
      ...AppState.accounts.map(
        (acc) => `<option value="${acc.id}">${escapeHtml(acc.name)} (Pass: ${acc.pass_mark}%)</option>`
      ),
    ];
    select.innerHTML = options.join("");
    if (currentVal) select.value = currentVal;
  },

  renderSelectedAccountPreview() {
    const accountId = Number(document.getElementById("assocAccountSelect").value);
    const preview = document.getElementById("selectedAccountPreview");
    const acc = AppState.accounts.find((a) => a.id === accountId);

    if (!acc) {
      preview.innerHTML = `<div class="empty-state">Select a client account to view its required technologies and pass mark.</div>`;
      return;
    }

    const reqRows = acc.requirements
      .map(
        (r) => `
        <tr>
          <td><strong>${escapeHtml(r.technology)}</strong></td>
          <td>${escapeHtml(r.required_level)}</td>
          <td>${r.is_mandatory ? '<span class="badge badge-info">Mandatory</span>' : '<span class="badge badge-warning">Optional</span>'}</td>
        </tr>
      `
      )
      .join("");

    preview.innerHTML = `
      <p style="margin-bottom:10px;"><strong>${escapeHtml(acc.name)}</strong> &mdash; Pass Mark: <span class="badge badge-success">${acc.pass_mark}%</span></p>
      <p style="font-size:0.86rem; color:var(--text-muted); margin-bottom:14px;">${escapeHtml(acc.description)}</p>
      <table>
        <thead>
          <tr><th>Technology</th><th>Expected Level</th><th>Type</th></tr>
        </thead>
        <tbody>${reqRows}</tbody>
      </table>
    `;
  },

  addSkillRow(tech = "", level = "Intermediate") {
    const container = document.getElementById("assocSkillsContainer");
    const row = document.createElement("div");
    row.className = "dynamic-row skill-row";
    row.innerHTML = `
      <input type="text" class="skill-tech" placeholder="Technology (e.g., Java)" value="${escapeHtml(tech)}" required />
      <select class="skill-level">
        <option value="Beginner" ${level === "Beginner" ? "selected" : ""}>Beginner</option>
        <option value="Intermediate" ${level === "Intermediate" ? "selected" : ""}>Intermediate</option>
        <option value="Advanced" ${level === "Advanced" ? "selected" : ""}>Advanced</option>
      </select>
      <button type="button" class="btn btn-danger btn-sm remove-skill-btn">Remove</button>
    `;
    row.querySelector(".remove-skill-btn").addEventListener("click", () => row.remove());
    container.appendChild(row);
  },

  resetForm() {
    document.getElementById("associateIdInput").value = "";
    document.getElementById("assocNameInput").value = "";
    document.getElementById("assocEmailInput").value = "";
    document.getElementById("assocAccountSelect").value = "";
    document.getElementById("associateFormTitle").textContent = "Register Associate Profile";
    document.getElementById("saveAssociateBtn").textContent = "Save Profile";
    document.getElementById("resetAssociateFormBtn").style.display = "none";
    document.getElementById("assocSkillsContainer").innerHTML = "";
    this.addSkillRow("", "Intermediate");
    this.renderSelectedAccountPreview();
  },

  editAssociate(associateId) {
    const assoc = AppState.associates.find((a) => a.id === associateId);
    if (!assoc) return;

    document.getElementById("associateIdInput").value = assoc.id;
    document.getElementById("assocNameInput").value = assoc.name;
    document.getElementById("assocEmailInput").value = assoc.email;
    document.getElementById("assocAccountSelect").value = assoc.account_id ? String(assoc.account_id) : "";
    document.getElementById("associateFormTitle").textContent = `Edit Profile: ${assoc.name}`;
    document.getElementById("saveAssociateBtn").textContent = "Update Profile";
    document.getElementById("resetAssociateFormBtn").style.display = "inline-flex";

    const container = document.getElementById("assocSkillsContainer");
    container.innerHTML = "";
    if (assoc.skills.length === 0) {
      this.addSkillRow();
    } else {
      assoc.skills.forEach((s) => this.addSkillRow(s.technology, s.proficiency_level));
    }

    this.renderSelectedAccountPreview();
    window.scrollTo({ top: 0, behavior: "smooth" });
  },

  selectActive(associateId) {
    AppState.activeAssociateId = associateId;
    document.getElementById("globalAssociateSelect").value = String(associateId);
    const assoc = getActiveAssociate();
    showToast(`Active associate set to ${assoc ? assoc.name : ""}`, "info");
  },

  renderTable() {
    const tbody = document.getElementById("associatesTableBody");
    if (AppState.associates.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty-state">No associates registered yet.</td></tr>`;
      return;
    }

    tbody.innerHTML = AppState.associates
      .map((a) => {
        const skillBadges = a.skills
          .map(
            (s) =>
              `<span class="badge badge-info" style="margin:2px;">${escapeHtml(s.technology)} (${escapeHtml(s.proficiency_level)})</span>`
          )
          .join("");
        return `
          <tr>
            <td><strong>${escapeHtml(a.name)}</strong></td>
            <td>${escapeHtml(a.email)}</td>
            <td>${escapeHtml(a.account_name || "Not Assigned")}</td>
            <td>${skillBadges || "<span style='color:#94a3b8'>None</span>"}</td>
            <td style="white-space:nowrap;">
              <button class="btn btn-primary btn-sm" onclick="AssociatesModule.selectActive(${a.id})">Select</button>
              <button class="btn btn-secondary btn-sm" onclick="AssociatesModule.editAssociate(${a.id})">Edit</button>
            </td>
          </tr>
        `;
      })
      .join("");
  },
};

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("addAssocSkillBtn").addEventListener("click", () => {
    AssociatesModule.addSkillRow();
  });

  document.getElementById("assocAccountSelect").addEventListener("change", () => {
    AssociatesModule.renderSelectedAccountPreview();
  });

  document.getElementById("resetAssociateFormBtn").addEventListener("click", () => {
    AssociatesModule.resetForm();
  });

  document.getElementById("associateForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("associateIdInput").value;
    const skillRows = Array.from(document.querySelectorAll("#assocSkillsContainer .skill-row"));
    const skills = skillRows
      .map((row) => ({
        technology: row.querySelector(".skill-tech").value.trim(),
        proficiency_level: row.querySelector(".skill-level").value,
      }))
      .filter((s) => s.technology.length > 0);

    const accVal = document.getElementById("assocAccountSelect").value;
    const payload = {
      name: document.getElementById("assocNameInput").value.trim(),
      email: document.getElementById("assocEmailInput").value.trim(),
      account_id: accVal ? Number(accVal) : null,
      skills,
    };

    try {
      let saved;
      if (id) {
        saved = await API.put(`/api/associates/${id}`, payload);
        showToast("Associate profile updated successfully", "success");
      } else {
        saved = await API.post("/api/associates", payload);
        showToast("Associate registered successfully", "success");
      }
      AppState.activeAssociateId = saved.id;
      AssociatesModule.resetForm();
      await AssociatesModule.load();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
});
