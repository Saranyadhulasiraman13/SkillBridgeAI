/**
 * Module 6: Technical Assessment (MCQs, Auto-Scoring, Explanations, and History).
 */
const AssessmentModule = {
  questions: [],

  async load() {
    const assoc = getActiveAssociate();
    const container = document.getElementById("assessmentQuestionsContainer");
    const submitBtn = document.getElementById("submitAssessmentBtn");
    const resultBox = document.getElementById("assessmentResultBox");
    resultBox.style.display = "none";
    resultBox.innerHTML = "";

    if (!assoc || !assoc.account_id) {
      container.innerHTML = `<div class="empty-state">Please select an active associate with an assigned client account to take the assessment.</div>`;
      submitBtn.style.display = "none";
      this.renderHistory([]);
      return;
    }

    document.getElementById("assessmentSubtitle").textContent =
      `Assessment for ${assoc.name} (${assoc.account_name})`;

    const [questions, history] = await Promise.all([
      API.get(`/api/assessments/questions?account_id=${assoc.account_id}`),
      API.get(`/api/assessments/history/${assoc.id}`),
    ]);

    this.questions = questions;
    this.renderQuestions(questions);
    this.renderHistory(history);
  },

  renderQuestions(questions) {
    const container = document.getElementById("assessmentQuestionsContainer");
    const submitBtn = document.getElementById("submitAssessmentBtn");

    if (!questions || questions.length === 0) {
      container.innerHTML = `<div class="empty-state">No questions available.</div>`;
      submitBtn.style.display = "none";
      return;
    }

    container.innerHTML = questions
      .map(
        (q, idx) => `
        <div class="question-card" data-question-id="${q.id}">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <span class="badge badge-info">${escapeHtml(q.technology)}</span>
            <span style="font-size:0.8rem; color:var(--text-muted);">Question ${idx + 1} of ${questions.length}</span>
          </div>
          <p style="font-weight:600; margin-bottom:8px;">${escapeHtml(q.question_text)}</p>
          ${["A", "B", "C", "D"]
            .map(
              (opt) => `
              <label class="option-label">
                <input type="radio" name="q_${q.id}" value="${opt}" required />
                <span><strong>${opt}.</strong> ${escapeHtml(q["option_" + opt.toLowerCase()])}</span>
              </label>
            `
            )
            .join("")}
        </div>
      `
      )
      .join("");

    submitBtn.style.display = "inline-flex";
  },

  renderResult(result) {
    const resultBox = document.getElementById("assessmentResultBox");
    const bannerClass = result.passed ? "ready" : "needs-improvement";
    const statusBadge = result.passed
      ? `<span class="badge badge-success">PASSED (${result.score_percentage}%)</span>`
      : `<span class="badge badge-danger">BELOW PASS MARK (${result.score_percentage}%)</span>`;

    const detailsHtml = result.details
      .map(
        (d, idx) => `
        <div style="padding:12px; border:1px solid var(--border); border-left:4px solid ${d.is_correct ? "var(--success)" : "var(--danger)"}; border-radius:8px; margin-bottom:10px; background:#fff;">
          <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
            <strong>Q${idx + 1} (${escapeHtml(d.technology)}): ${escapeHtml(d.question_text)}</strong>
            <span class="badge ${d.is_correct ? "badge-success" : "badge-danger"}">${d.is_correct ? "Correct" : "Incorrect"}</span>
          </div>
          <div style="font-size:0.85rem; margin-bottom:4px;">
            Your Answer: <strong>${d.selected_option}</strong> (${escapeHtml(d.options[d.selected_option])})
            &nbsp;|&nbsp;
            Correct Answer: <strong>${d.correct_option}</strong> (${escapeHtml(d.options[d.correct_option])})
          </div>
          <div style="font-size:0.83rem; color:var(--text-muted);">
            <strong>Explanation:</strong> ${escapeHtml(d.explanation)}
          </div>
        </div>
      `
      )
      .join("");

    resultBox.innerHTML = `
      <div class="report-banner ${bannerClass}">
        <div>
          <h3 style="margin-bottom:4px;">Assessment Result: ${result.correct_answers} / ${result.total_questions} Correct</h3>
          <p style="font-size:0.88rem; color:var(--text-muted);">Account Pass Mark: ${result.pass_mark}%</p>
        </div>
        <div>${statusBadge}</div>
      </div>
      <h4 style="margin-bottom:10px;">Answer Review &amp; Explanations</h4>
      ${detailsHtml}
    `;
    resultBox.style.display = "block";
    window.scrollTo({ top: 0, behavior: "smooth" });
  },

  renderHistory(history) {
    const tbody = document.getElementById("assessmentHistoryBody");
    if (!history || history.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty-state">No previous attempts for this associate.</td></tr>`;
      return;
    }

    tbody.innerHTML = history
      .map((h) => {
        const passed = h.score_percentage >= h.pass_mark;
        return `
          <tr>
            <td>${escapeHtml(h.account_name)}</td>
            <td><strong>${h.score_percentage}%</strong></td>
            <td>${h.correct_answers} / ${h.total_questions}</td>
            <td><span class="badge ${passed ? "badge-success" : "badge-danger"}">${passed ? "Passed" : "Needs Improvement"}</span></td>
            <td>${escapeHtml(h.created_at.replace("T", " "))}</td>
          </tr>
        `;
      })
      .join("");
  },
};

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("reloadAssessmentBtn").addEventListener("click", () => {
    AssessmentModule.load();
  });

  document.getElementById("assessmentForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const assoc = getActiveAssociate();
    if (!assoc || !assoc.account_id) {
      showToast("Select an active associate with an account first.", "error");
      return;
    }

    const answers = AssessmentModule.questions.map((q) => {
      const checked = document.querySelector(`input[name="q_${q.id}"]:checked`);
      return {
        question_id: q.id,
        selected_option: checked ? checked.value : null,
      };
    });

    if (answers.some((a) => !a.selected_option)) {
      showToast("Please answer all questions before submitting.", "error");
      return;
    }

    try {
      const result = await API.post("/api/assessments/submit", {
        associate_id: assoc.id,
        account_id: assoc.account_id,
        answers,
      });
      showToast(`Assessment submitted! Score: ${result.score_percentage}%`, "success");
      document.getElementById("assessmentQuestionsContainer").innerHTML = "";
      document.getElementById("submitAssessmentBtn").style.display = "none";
      AssessmentModule.renderResult(result);

      const history = await API.get(`/api/assessments/history/${assoc.id}`);
      AssessmentModule.renderHistory(history);
    } catch (err) {
      showToast(err.message, "error");
    }
  });
});
