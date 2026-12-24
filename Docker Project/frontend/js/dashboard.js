/**
 * Module 1: Dashboard KPIs, Chart.js visualizations, and Recent Assessment Activities.
 */
const DashboardModule = {
  readinessChartInstance: null,
  performanceChartInstance: null,

  async load() {
    const data = await API.get("/api/dashboard/stats");
    this.renderKpis(data.kpis);
    this.renderCharts(data.readiness_breakdown, data.associate_performance);
    this.renderRecentActivities(data.recent_activities);
  },

  renderKpis(kpis) {
    const container = document.getElementById("dashboardKpis");
    container.innerHTML = `
      <div class="kpi-card">
        <div class="kpi-label">Client Accounts</div>
        <div class="kpi-value">${kpis.total_accounts}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Registered Associates</div>
        <div class="kpi-value">${kpis.total_associates}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Assessments Completed</div>
        <div class="kpi-value">${kpis.assessments_completed}</div>
      </div>
      <div class="kpi-card success">
        <div class="kpi-label">Ready Associates</div>
        <div class="kpi-value">${kpis.ready_associates}</div>
      </div>
      <div class="kpi-card warning">
        <div class="kpi-label">Needs Improvement</div>
        <div class="kpi-value">${kpis.needs_improvement}</div>
      </div>
    `;
  },

  renderCharts(breakdown, performance) {
    if (typeof Chart === "undefined") return;

    // 1. Readiness Doughnut Chart
    const rCtx = document.getElementById("readinessChart").getContext("2d");
    if (this.readinessChartInstance) this.readinessChartInstance.destroy();
    this.readinessChartInstance = new Chart(rCtx, {
      type: "doughnut",
      data: {
        labels: ["Ready", "Needs Improvement"],
        datasets: [
          {
            data: [breakdown.ready, breakdown.needs_improvement],
            backgroundColor: ["#16a34a", "#f59e0b"],
            borderWidth: 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom" },
        },
      },
    });

    // 2. Associate Performance Bar Chart
    const pCtx = document.getElementById("performanceChart").getContext("2d");
    if (this.performanceChartInstance) this.performanceChartInstance.destroy();
    this.performanceChartInstance = new Chart(pCtx, {
      type: "bar",
      data: {
        labels: performance.map((p) => p.name),
        datasets: [
          {
            label: "Assessment (%)",
            data: performance.map((p) => p.assessment_score),
            backgroundColor: "#3b82f6",
            borderRadius: 5,
          },
          {
            label: "Mock Interview (%)",
            data: performance.map((p) => p.interview_score),
            backgroundColor: "#93c5fd",
            borderRadius: 5,
          },
          {
            label: "Overall Readiness (%)",
            data: performance.map((p) => p.overall_score),
            backgroundColor: "#1d4ed8",
            borderRadius: 5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: { beginAtZero: true, max: 100 },
        },
        plugins: {
          legend: { position: "bottom" },
        },
      },
    });
  },

  renderRecentActivities(activities) {
    const tbody = document.getElementById("recentActivitiesBody");
    if (!activities || activities.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" class="empty-state">No assessments submitted yet.</td></tr>`;
      return;
    }

    tbody.innerHTML = activities
      .map((act) => {
        const passed = act.score_percentage >= act.pass_mark;
        const badge = passed
          ? `<span class="badge badge-success">Passed</span>`
          : `<span class="badge badge-danger">Below Pass Mark</span>`;
        return `
          <tr>
            <td><strong>${escapeHtml(act.associate_name)}</strong></td>
            <td>${escapeHtml(act.account_name)}</td>
            <td><strong>${act.score_percentage}%</strong></td>
            <td>${act.correct_answers} / ${act.total_questions}</td>
            <td>${act.pass_mark}%</td>
            <td>${badge}</td>
            <td>${escapeHtml(act.created_at.replace("T", " "))}</td>
          </tr>
        `;
      })
      .join("");
  },
};

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("refreshDashboardBtn").addEventListener("click", () => {
    DashboardModule.load().then(() => showToast("Dashboard refreshed", "info"));
  });
});
