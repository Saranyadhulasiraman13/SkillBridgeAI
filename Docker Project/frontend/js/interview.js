/**
 * Module 7: Mock Interview & Trainer Evaluation.
 */
const InterviewModule = {
  questions: [],

  async load() {
    await Promise.all([this.loadQuestions(), this.loadSubmissions()]);
  },

  async loadQuestions() {
    const assoc = getActiveAssociate();
    const container = document.getElementById("interviewQuestionsContainer");
    const submitBtn = document.getElementById("submitInterviewBtn");

    if (!assoc || !assoc.account_id) {
      container.innerHTML = `<div class="empty-state">Select an active associate with an assigned client account to load interview questions.</div>`;
      submitBtn.style.display = "none";
      return;
    }

    const data = await API.get(`/api/interviews/questions/${assoc.account_id}`);
    this.questions = data.questions || [];

    if (this.questions.length === 0) {
      container.innerHTML = `<div class="empty-state">No interview questions found for this account.</div>`;
      submitBtn.style.display = "none";
      return;
    }

    container.innerHTML = this.questions
      .map(
        (q, idx) => `
        <div class="question-card">
          <div style="display:flex; justify-content:space-between; margin-bottom:6px;">
            <span class="badge badge-info">${escapeHtml(q.technology)}</span>
            <span style="font-size:0.78rem; color:var(--text-muted);">Expected: ${escapeHtml(q.required_level)}</span>
          </div>
          <p style="font-weight:600; margin-bottom:8px;">${idx + 1}. ${escapeHtml(q.question_text)}</p>
          <textarea class="interview-answer-input" rows="3" placeholder="Type your detailed technical explanation..." required></textarea>
        </div>
      `
      )
      .join("");

    submitBtn.style.display = "inline-flex";
  },

  async loadSubmissions() {
    const listEl = document.getElementById("interviewSubmissionsList");
    const interviews = await API.get("/api/interviews");

    if (!interviews || interviews.length === 0) {
      listEl.innerHTML = `<div class="empty-state">No mock interviews submitted yet.</div>`;
      return;
    }

    listEl.innerHTML = interviews
      .map((item) => {
        const isEvaluated = item.status === "Evaluated";
        const badge = isEvaluated
          ? `<span class="badge badge-success">Evaluated: ${item.score}/100</span>`
          : `<span class="badge badge-warning">Pending Review</span>`;

        const qaHtml = item.answers
          .map(
            (a) => `
            <div style="margin-bottom:8px; padding:8px 10px; background:#f8fafc; border-radius:6px; border:1px solid var(--border);">
              <div style="font-size:0.8rem; font-weight:700; color:var(--primary-dark);">[${escapeHtml(a.technology)}] ${escapeHtml(a.question_text)}</div>
              <div style="font-size:0.85rem; margin-top:4px;">${escapeHtml(a.associate_answer)}</div>
            </div>
          `
          )
          .join("");

        return `
          <div style="border:1px solid var(--border); border-radius:10px; padding:14px; margin-bottom:14px; background:#fff;">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:10px;">
              <div>
                <strong>${escapeHtml(item.associate_name)}</strong>
                <span style="font-size:0.82rem; color:var(--text-muted);">(${escapeHtml(item.account_name)})</span>
              </div>
              ${badge}
            </div>

            ${qaHtml}

            <form class="trainer-eval-form" data-interview-id="${item.id}" style="margin-top:10px; padding-top:10px; border-top:1px solid var(--border);">
              <div class="form-grid" style="grid-template-columns: 120px 1fr; gap:10px;">
                <div class="form-group" style="margin-bottom:8px;">
                  <label>Score (0-100)</label>
                  <input type="number" class="eval-score" min="0" max="100" step="1" value="${isEvaluated ? item.score : ""}" placeholder="80" required />
                </div>
                <div class="form-group" style="margin-bottom:8px;">
                  <label>Trainer Feedback</label>
                  <input type="text" class="eval-feedback" value="${escapeHtml(item.trainer_feedback || "")}" placeholder="Enter constructive feedback..." required />
                </div>
              </div>
              <button type="submit" class="btn btn-primary btn-sm">${isEvaluated ? "Update Evaluation" : "Submit Evaluation"}</button>
            </form>
          </div>
        `;
      })
      .join("");

    listEl.querySelectorAll(".trainer-eval-form").forEach((form) => {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const interviewId = form.dataset.interviewId;
        const score = Number(form.querySelector(".eval-score").value);
        const trainer_feedback = form.querySelector(".eval-feedback").value.trim();

        try {
          await API.put(`/api/interviews/${interviewId}/evaluate`, {
            score,
            trainer_feedback,
          });
          showToast("Trainer evaluation saved!", "success");
          await this.loadSubmissions();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  },
};

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("loadInterviewQuestionsBtn").addEventListener("click", () => {
    InterviewModule.loadQuestions();
  });

  document.getElementById("mockInterviewForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const assoc = getActiveAssociate();
    if (!assoc || !assoc.account_id) {
      showToast("Select an active associate with an account first.", "error");
      return;
    }

    const answerInputs = Array.from(document.querySelectorAll(".interview-answer-input"));
    const answers = InterviewModule.questions.map((q, idx) => ({
      technology: q.technology,
      question_text: q.question_text,
      associate_answer: answerInputs[idx].value.trim(),
    }));

    if (answers.some((a) => !a.associate_answer)) {
      showToast("Please answer all interview questions.", "error");
      return;
    }

    try {
      await API.post("/api/interviews/submit", {
        associate_id: assoc.id,
        account_id: assoc.account_id,
        answers,
      });
      showToast("Mock interview submitted for trainer review!", "success");
      await InterviewModule.load();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
});
