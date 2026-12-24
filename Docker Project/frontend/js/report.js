/**
 * Module 8: Deployment Readiness Report & Print Support.
 */
const ReportModule = {
  async load() {
    const assoc = getActiveAssociate();
    const container = document.getElementById("readinessReportContainer");

    if (!assoc || !assoc.account_id) {
      container.innerHTML = `
        <div class="card">
          <div class="empty-state">Please select an active associate with an assigned client account to generate their readiness report.</div>
        </div>
      `;
      return;
    }

    const report = await API.get(`/api/reports/readiness/${assoc.id}`);
    const isReady = report.status === "READY";
    const bannerClass = isReady ? "ready" : "needs-improvement";
    const statusBadge = isReady
      ? `<span class="badge badge-success" style="font-size:1rem; padding:6px 16px;">READY</span>`
      : `<span class="badge badge-danger" style="font-size:1rem; padding:6px 16px;">NEEDS IMPROVEMENT</span>`;

    const skillRows = report.skill_gap.comparisons
      .map((c) => {
        const bClass =
          c.status === "Matched" ? "badge-success" : c.status === "Weak" ? "badge-warning" : "badge-danger";
        return `
          <tr>
            <td><strong>${escapeHtml(c.technology)}</strong></td>
            <td>${escapeHtml(c.required_level)} ${c.is_mandatory ? "(Mandatory)" : "(Optional)"}</td>
            <td>${escapeHtml(c.associate_level)}</td>
            <td><span class="badge ${bClass}">${escapeHtml(c.status)}</span></td>
          </tr>
        `;
      })
      .join("");

    const weakTopicsHtml =
      report.skill_gap.weak_topics.length > 0
        ? report.skill_gap.weak_topics
            .map((t) => `<span class="badge badge-danger" style="margin:2px;">${escapeHtml(t)}</span>`)
            .join("")
        : `<span class="badge badge-success">None</span>`;

    container.innerHTML = `
      <div class="report-banner ${bannerClass}">
        <div>
          <div style="font-size:0.82rem; font-weight:700; color:var(--text-muted); text-transform:uppercase;">Final Deployment Status</div>
          <h2 style="font-size:1.5rem; margin:4px 0;">${escapeHtml(report.associate.name)} &mdash; ${escapeHtml(report.account.name)}</h2>
          <p style="font-size:0.9rem; color:#334155;">${escapeHtml(report.explanation)}</p>
        </div>
        <div style="text-align:right;">
          ${statusBadge}
          <div style="font-size:1.7rem; font-weight:800; margin-top:8px;">${report.overall_score}%</div>
          <div style="font-size:0.78rem; color:var(--text-muted);">Required Pass Mark: ${report.account.pass_mark}%</div>
        </div>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">Assessment Score (60%)</div>
          <div class="kpi-value">${report.assessment.score}%</div>
          <div style="font-size:0.78rem; color:var(--text-muted); margin-top:4px;">
            ${report.assessment.attempted ? `${report.assessment.correct_answers}/${report.assessment.total_questions} correct` : "Not attempted"}
          </div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Mock Interview (40%)</div>
          <div class="kpi-value">${report.mock_interview.score}%</div>
          <div style="font-size:0.78rem; color:var(--text-muted); margin-top:4px;">
            ${report.mock_interview.evaluated ? "Evaluated by trainer" : "Pending trainer evaluation"}
          </div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Skill Match</div>
          <div class="kpi-value">${report.skill_gap.overall_skill_match}%</div>
          <div style="font-size:0.78rem; color:var(--text-muted); margin-top:4px;">
            ${report.skill_gap.matched_count} of ${report.skill_gap.total_required} skills matched
          </div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Learning Progress</div>
          <div class="kpi-value">${report.learning_progress.completed_resources}/${report.learning_progress.total_resources}</div>
          <div style="font-size:0.78rem; color:var(--text-muted); margin-top:4px;">
            Weak-topic guides: ${report.learning_progress.recommended_completed}/${report.learning_progress.recommended_total}
          </div>
        </div>
      </div>

      <div class="grid-2">
        <div class="card">
          <div class="card-header">
            <div class="card-title">Associate &amp; Account Summary</div>
          </div>
          <p><strong>Name:</strong> ${escapeHtml(report.associate.name)}</p>
          <p><strong>Email:</strong> ${escapeHtml(report.associate.email)}</p>
          <p><strong>Target Account:</strong> ${escapeHtml(report.account.name)}</p>
          <p><strong>Account Pass Mark:</strong> ${report.account.pass_mark}%</p>
          <p style="margin-top:10px;"><strong>Weak / Missing Topics:</strong> ${weakTopicsHtml}</p>
          <p style="margin-top:10px;"><strong>Trainer Feedback:</strong> ${escapeHtml(report.mock_interview.trainer_feedback)}</p>
          <p style="margin-top:10px; font-size:0.8rem; color:var(--text-muted);">Report Generated: ${escapeHtml(report.generated_at.replace("T", " "))}</p>
        </div>

        <div class="card">
          <div class="card-header">
            <div class="card-title">Skill Gap Breakdown</div>
          </div>
          <div class="table-responsive">
            <table>
              <thead>
                <tr>
                  <th>Technology</th>
                  <th>Required</th>
                  <th>Associate</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>${skillRows}</tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  },
};

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("refreshReportBtn").addEventListener("click", () => {
    ReportModule.load().then(() => showToast("Readiness report recalculated", "info"));
  });

  document.getElementById("printReportBtn").addEventListener("click", () => {
    window.print();
  });
});
