/**
 * TraceProof - Core Application State & Navigation Engine
 */

const AppState = {
  currentUser: {
    role: "Forensic Investigator",
    name: "Det. Marcus Vance (Cyber Division)",
    badge_id: "INV-78401"
  },
  availableRoles: [],
  rolePresets: {},
  stats: {},
  currentView: "dashboard",
  cases: [],
  evidenceList: [],
  blockchain: []
};

// Notification Toast Utility
function showToast(message, type = "info", duration = 4000) {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  
  let icon = "ℹ️";
  if (type === "success") icon = "✅";
  if (type === "danger") icon = "🚨";
  if (type === "warning") icon = "⚠️";

  toast.innerHTML = `
    <span style="font-size: 1.2rem;">${icon}</span>
    <div class="toast-message">${escapeHtml(message)}</div>
  `;

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateX(30px)";
    toast.style.transition = "all 0.3s ease";
    setTimeout(() => toast.remove(), 300);
  }, duration);
}

// Copy to Clipboard Utility
function copyToClipboard(text, label = "Hash") {
  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(text).then(() => {
      showToast(`${label} copied to clipboard!`, "success", 2000);
    }).catch(() => fallbackCopy(text, label));
  } else {
    fallbackCopy(text, label);
  }
}

function fallbackCopy(text, label) {
  const textArea = document.createElement("textarea");
  textArea.value = text;
  textArea.style.position = "fixed";
  textArea.style.left = "-9999px";
  document.body.appendChild(textArea);
  textArea.select();
  try {
    document.execCommand("copy");
    showToast(`${label} copied to clipboard!`, "success", 2000);
  } catch (err) {
    showToast("Failed to copy", "danger", 2000);
  }
  document.body.removeChild(textArea);
}

function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function formatBytes(bytes, decimals = 2) {
  if (bytes === 0) return "0 Bytes";
  const k = 1024;
  const dm = decimals < 0 ? 0 : decimals;
  const sizes = ["Bytes", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + " " + sizes[i];
}

function formatTime(isoString) {
  if (!isoString) return "N/A";
  try {
    const d = new Date(isoString);
    return d.toLocaleString("en-US", {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false
    });
  } catch (e) {
    return isoString;
  }
}

// Navigation View Switcher
function switchView(viewName) {
  AppState.currentView = viewName;

  // Update nav link active states
  document.querySelectorAll(".nav-item").forEach(item => {
    if (item.dataset.view === viewName) {
      item.classList.add("active");
    } else {
      item.classList.remove("active");
    }
  });

  // Update view sections
  document.querySelectorAll(".view-section").forEach(sec => {
    if (sec.id === `view-${viewName}`) {
      sec.classList.add("active");
    } else {
      sec.classList.remove("active");
    }
  });

  // Trigger view-specific loads
  if (viewName === "dashboard") loadDashboard();
  if (viewName === "evidence") loadEvidenceRegistryView();
  if (viewName === "blockchain") loadBlockchainView();
  if (viewName === "custody") loadCustodyView();
  if (viewName === "verifier") loadVerifierView();
  if (viewName === "attack-lab") loadAttackLabView();
  if (viewName === "cases") loadCasesView();
  if (viewName === "audit-logs") loadAuditLogsView();
}

// Role Management
async function fetchRoles() {
  try {
    const res = await fetch("/api/roles");
    const data = await res.parseJSON ? await res.parseJSON() : await res.json();
    AppState.currentUser = data.current_user;
    AppState.availableRoles = data.available_roles;
    AppState.rolePresets = data.role_presets;
    updateUserBadgeUI();
  } catch (err) {
    console.error("Failed to fetch roles:", err);
  }
}

function updateUserBadgeUI() {
  const roleEl = document.getElementById("nav-user-role");
  const nameEl = document.getElementById("nav-user-name");
  const badgeEl = document.getElementById("nav-user-badge");
  const avatarEl = document.getElementById("nav-user-avatar");

  if (roleEl) roleEl.textContent = AppState.currentUser.role;
  if (nameEl) nameEl.textContent = AppState.currentUser.name;
  if (badgeEl) badgeEl.textContent = AppState.currentUser.badge_id || "DEMO";

  // Emoji avatar by role
  let avatar = "🕵️";
  if (AppState.currentUser.role.includes("Citizen")) avatar = "👤";
  if (AppState.currentUser.role.includes("Police")) avatar = "👮";
  if (AppState.currentUser.role.includes("Investigator")) avatar = "🕵️";
  if (AppState.currentUser.role.includes("Lab")) avatar = "🔬";
  if (AppState.currentUser.role.includes("Court")) avatar = "⚖️";
  if (avatarEl) avatarEl.textContent = avatar;

  // Auto-populate submitter inputs across all forms
  document.querySelectorAll(".auto-submitter-name").forEach(el => {
    el.value = AppState.currentUser.name;
  });
  document.querySelectorAll(".auto-submitter-role").forEach(el => {
    el.value = AppState.currentUser.role;
  });
}

function openRoleModal() {
  const modal = document.getElementById("role-modal");
  const select = document.getElementById("modal-role-select");
  const nameInput = document.getElementById("modal-role-name");

  if (!modal || !select) return;

  select.innerHTML = "";
  AppState.availableRoles.forEach(r => {
    const opt = document.createElement("option");
    opt.value = r;
    opt.textContent = r;
    if (r === AppState.currentUser.role) opt.selected = true;
    select.appendChild(opt);
  });

  if (nameInput) {
    nameInput.value = AppState.currentUser.name;
  }

  select.onchange = () => {
    const preset = AppState.rolePresets[select.value];
    if (preset && nameInput) {
      nameInput.value = preset.default_name;
    }
  };

  modal.classList.add("active");
}

function closeRoleModal() {
  const modal = document.getElementById("role-modal");
  if (modal) modal.classList.remove("active");
}

async function submitRoleSwitch() {
  const select = document.getElementById("modal-role-select");
  const nameInput = document.getElementById("modal-role-name");
  if (!select) return;

  const role = select.value;
  const name = nameInput ? nameInput.value : "";

  try {
    const res = await fetch("/api/roles/switch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ role, name })
    });
    const data = await res.json();
    if (data.success) {
      AppState.currentUser = data.current_user;
      updateUserBadgeUI();
      closeRoleModal();
      showToast(`Simulated Role switched to ${role}`, "info");
      // Refresh current active view to adapt permissions
      switchView(AppState.currentView);
    }
  } catch (err) {
    showToast("Failed to switch role", "danger");
  }
}

// Global Blockchain Health Bar Check
async function refreshGlobalHealth() {
  try {
    const res = await fetch("/api/blockchain/validate");
    const data = await res.json();
    const pill = document.getElementById("global-health-pill");
    const text = document.getElementById("global-health-text");

    if (pill && text) {
      if (data.is_valid) {
        pill.className = "health-pill";
        text.textContent = "LEDGER: SECURE (100%)";
      } else {
        pill.className = "health-pill danger";
        text.textContent = `CHAIN BROKEN (BLOCK #${data.first_broken_index})`;
      }
    }
  } catch (err) {
    console.error("Health check error:", err);
  }
}

// Modal generic closer
function setupModalClosers() {
  document.querySelectorAll(".modal-overlay").forEach(modal => {
    modal.addEventListener("click", e => {
      if (e.target === modal) {
        modal.classList.remove("active");
      }
    });
  });
  document.querySelectorAll(".btn-close-modal").forEach(btn => {
    btn.addEventListener("click", () => {
      const modal = btn.closest(".modal-overlay");
      if (modal) modal.classList.remove("active");
    });
  });
}

// Document Ready Initialization
document.addEventListener("DOMContentLoaded", () => {
  setupModalClosers();
  fetchRoles();
  refreshGlobalHealth();
  switchView("dashboard");

  // Navigation click listeners
  document.querySelectorAll(".nav-item").forEach(item => {
    item.addEventListener("click", e => {
      e.preventDefault();
      const view = item.dataset.view;
      if (view) switchView(view);
    });
  });

  // Switch Role button click
  const btnSwitchRole = document.getElementById("btn-open-role-modal");
  if (btnSwitchRole) btnSwitchRole.addEventListener("click", openRoleModal);

  const btnConfirmRole = document.getElementById("btn-confirm-role-switch");
  if (btnConfirmRole) btnConfirmRole.addEventListener("click", submitRoleSwitch);

  // Poll ledger health periodically
  setInterval(refreshGlobalHealth, 15000);
});
