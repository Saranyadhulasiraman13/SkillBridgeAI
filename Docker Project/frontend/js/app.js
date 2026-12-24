/**
 * Global application state, navigation, toast notifications, and active associate selector.
 */
const AppState = {
  currentModule: "dashboard",
  activeAssociateId: null,
  associates: [],
  accounts: [],
};

const MODULE_TITLES = {
  dashboard: "Dashboard",
  accounts: "Account Configuration (Admin)",
  associates: "Associate Profile",
  "skill-gap": "Skill Gap Analysis",
  learning: "Quick Learning",
  assessment: "Technical Assessment",
  interview: "Mock Interview",
  report: "Readiness Report",
};

function showToast(message, type = "info") {
  const container = document.getElementById("toastContainer");
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);

  setTimeout(() => {
    toast.remove();
  }, 3500);
}

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function getActiveAssociate() {
  return AppState.associates.find((a) => a.id === Number(AppState.activeAssociateId)) || null;
}

async function refreshGlobalData() {
  const [accounts, associates] = await Promise.all([
    API.get("/api/accounts"),
    API.get("/api/associates"),
  ]);
  AppState.accounts = accounts;
  AppState.associates = associates;

  const select = document.getElementById("globalAssociateSelect");
  const prevId = AppState.activeAssociateId;

  if (associates.length === 0) {
    select.innerHTML = `<option value="">No associates registered</option>`;
    AppState.activeAssociateId = null;
  } else {
    select.innerHTML = associates
      .map(
        (a) =>
          `<option value="${a.id}">${escapeHtml(a.name)} (${escapeHtml(a.account_name || "No Account")})</option>`
      )
      .join("");

    const stillExists = associates.some((a) => a.id === Number(prevId));
    AppState.activeAssociateId = stillExists ? Number(prevId) : associates[0].id;
    select.value = String(AppState.activeAssociateId);
  }
}

function navigateTo(moduleName) {
  AppState.currentModule = moduleName;

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.module === moduleName);
  });

  document.querySelectorAll(".module-section").forEach((sec) => {
    sec.classList.toggle("active", sec.id === `module-${moduleName}`);
  });

  document.getElementById("pageHeading").textContent = MODULE_TITLES[moduleName] || "Portal";
  document.getElementById("sidebar").classList.remove("open");

  loadCurrentModule();
}

async function loadCurrentModule() {
  try {
    switch (AppState.currentModule) {
      case "dashboard":
        await DashboardModule.load();
        break;
      case "accounts":
        await AccountsModule.load();
        break;
      case "associates":
        await AssociatesModule.load();
        break;
      case "skill-gap":
        await SkillGapModule.loadGapAnalysis();
        break;
      case "learning":
        await SkillGapModule.loadLearningResources();
        break;
      case "assessment":
        await AssessmentModule.load();
        break;
      case "interview":
        await InterviewModule.load();
        break;
      case "report":
        await ReportModule.load();
        break;
    }
  } catch (err) {
    showToast(err.message || "Error loading module", "error");
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  // Sidebar navigation clicks
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => navigateTo(btn.dataset.module));
  });

  // Mobile menu toggle
  document.getElementById("menuToggle").addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("open");
  });

  // Global active associate change
  document.getElementById("globalAssociateSelect").addEventListener("change", (e) => {
    AppState.activeAssociateId = e.target.value ? Number(e.target.value) : null;
    loadCurrentModule();
  });

  try {
    await refreshGlobalData();
    await loadCurrentModule();
  } catch (err) {
    showToast("Failed to initialize portal: " + err.message, "error");
  }
});
