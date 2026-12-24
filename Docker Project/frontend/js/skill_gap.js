/**
 * Module 4 (Skill Gap Analysis) & Module 5 (Quick Learning).
 */
const SkillGapModule = {
  chartInstance: null,

  async loadGapAnalysis() {
    const assoc = getActiveAssociate();
    const summaryEl = document.getElementById("skillGapSummary");
    const barsEl = document.getElementById("skillGapBars");

    if (!assoc || !assoc.account_id) {
      summaryEl.innerHTML = `<div class="empty-state">Please select an active associate with an assigned client account first.</div>`;
      barsEl.innerHTML = "";
      return;
    }

    const data = await API.get(`/api/skill-gap/${assoc.id}`);
    document.getElementById("skillGapSubtitle").textContent =
      `${data.associate_name} vs. ${data.account_name} requirements`;

    const weakText =
      data.weak_topics.length > 0
        ? data.weak_topics.map((t) => `<span class="badge badge-danger" style="margin-right:4px;">${escapeHtml(t)}</span>`).join("")
        : `<span class="badge badge-success">No weak or missing topics!</span>`;

    summaryEl.innerHTML = `
      <div style="display:flex; flex-wrap:wrap; gap:18px; align-items:center; justify-content:space-between;">
        <div>
          <div style="font-size:0.84rem; color:var(--text-muted); font-weight:600;">OVERALL SKILL MATCH</div>
          <div style="font-size:1.9rem; font-weight:800; color:var(--primary);">${data.overall_skill_match}%
            <span style="font-size:0.9rem; font-weight:500; color:var(--text-muted);">(${data.matched_count} of ${data.total_required} skills matched)</span>
          </div>
        </div>
        <div>
          <div style="font-size:0.84rem; color:var(--text-muted); font-weight:600; margin-bottom:6px;">HIGHLIGHTED WEAK / MISSING TOPICS</div>
          <div>${weakText}</div>
        </div>
      </div>
    `;

    // Progress bars per technology
    barsEl.innerHTML = data.comparisons
      .map((c) => {
        const badgeClass =
          c.status === "Matched"
            ? "badge-success"
            : c.status === "Weak"
            ? "badge-warning"
            : "badge-danger";
        const barClass =
          c.status === "Matched"
            ? "success"
            : c.status === "Weak"
            ? "warning"
            : "danger";

        return `
          <div style="margin-bottom:16px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:5px;">
              <div>
                <strong>${escapeHtml(c.technology)}</strong>
                <span style="font-size:0.8rem; color:var(--text-muted);">
                  (You: ${escapeHtml(c.associate_level)} | Required: ${escapeHtml(c.required_level)})
                </span>
              </div>
              <span class="badge ${badgeClass}">${escapeHtml(c.status)}</span>
            </div>
            <div class="progress-track">
              <div class="progress-fill ${barClass}" style="width:${c.match_percentage}%"></div>
            </div>
          </div>
        `;
      })
      .join("");

    // Chart.js comparison bar chart
    if (typeof Chart !== "undefined") {
      const ctx = document.getElementById("skillGapChart").getContext("2d");
      if (this.chartInstance) this.chartInstance.destroy();
      this.chartInstance = new Chart(ctx, {
        type: "bar",
        data: {
          labels: data.comparisons.map((c) => c.technology),
          datasets: [
            {
              label: "Required Level (1=Beg, 2=Int, 3=Adv)",
              data: data.comparisons.map((c) => c.required_score),
              backgroundColor: "#94a3b8",
              borderRadius: 5,
            },
            {
              label: "Associate Level",
              data: data.comparisons.map((c) => c.associate_score),
              backgroundColor: "#2563eb",
              borderRadius: 5,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            y: {
              beginAtZero: true,
              max: 3,
              ticks: {
                stepSize: 1,
                callback: (v) => ({ 0: "None", 1: "Beginner", 2: "Intermediate", 3: "Advanced" }[v] || v),
              },
            },
          },
          plugins: {
            legend: { position: "bottom" },
          },
        },
      });
    }
  },

  async loadLearningResources() {
    const assoc = getActiveAssociate();
    const grid = document.getElementById("learningResourcesGrid");
    const summary = document.getElementById("learningProgressSummary");

    const url = assoc
      ? `/api/learning/resources?associate_id=${assoc.id}`
      : "/api/learning/resources";
    const resources = await API.get(url);

    const completedCount = resources.filter((r) => r.completed).length;
    summary.textContent = `${completedCount} / ${resources.length} Completed`;

    if (resources.length === 0) {
      grid.innerHTML = `<div class="empty-state">No learning resources available.</div>`;
      return;
    }

    grid.innerHTML = resources
      .map((r) => {
        const cardClass = r.completed
          ? "resource-card completed"
          : r.recommended
          ? "resource-card recommended"
          : "resource-card";

        return `
          <div class="${cardClass}">
            <div>
              <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px;">
                <span class="badge badge-info">${escapeHtml(r.technology)}</span>
                ${
                  r.recommended
                    ? `<span class="badge badge-warning">Recommended (Weak Topic)</span>`
                    : `<span class="badge" style="background:#f1f5f9; color:#475569;">${escapeHtml(r.difficulty_level)}</span>`
                }
              </div>
              <h3 style="font-size:0.98rem; margin-bottom:6px;">${escapeHtml(r.title)}</h3>
              <p style="font-size:0.85rem; color:var(--text-muted); margin-bottom:10px;">${escapeHtml(r.description)}</p>
              <div class="resource-notes">${escapeHtml(r.notes)}</div>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; padding-top:8px; border-top:1px solid var(--border);">
              <a href="${escapeHtml(r.resource_url)}" target="_blank" rel="noopener noreferrer" style="font-size:0.84rem; font-weight:600; color:var(--primary); text-decoration:none;">
                Open Study Guide &rarr;
              </a>
              ${
                assoc
                  ? `<button class="btn btn-sm ${r.completed ? "btn-success" : "btn-secondary"}" onclick="SkillGapModule.toggleResource(${assoc.id}, ${r.id}, ${!r.completed})">
                      ${r.completed ? "Completed ✓" : "Mark Completed"}
                    </button>`
                  : ""
              }
            </div>
          </div>
        `;
      })
      .join("");
  },

  async toggleResource(associateId, resourceId, completed) {
    try {
      await API.post("/api/learning/progress", {
        associate_id: associateId,
        resource_id: resourceId,
        completed,
      });
      showToast(
        completed ? "Learning resource marked completed!" : "Marked as incomplete",
        "success"
      );
      await this.loadLearningResources();
    } catch (err) {
      showToast(err.message, "error");
    }
  },
};

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("goToLearningBtn").addEventListener("click", () => {
    navigateTo("learning");
  });
});
