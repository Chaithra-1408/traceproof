/**
 * TraceProof - Case Management, Evidence Registration & Audit Logs Controller
 */

// --- Evidence Registry Functions ---

async function loadEvidenceRegistryView() {
  await populateCaseDropdownForRegistration();
  loadAllRegisteredEvidenceTable();
  setupRegistrationDropzone();
}

async function populateCaseDropdownForRegistration() {
  const select = document.getElementById("reg-case-id");
  if (!select) return;

  try {
    const res = await fetch("/api/cases");
    const cases = await res.json();
    AppState.cases = cases;

    select.innerHTML = `<option value="">-- Associate with Investigation Case --</option>`;
    cases.forEach(c => {
      const opt = document.createElement("option");
      opt.value = c.case_id;
      opt.textContent = `${c.case_id}: ${c.title}`;
      select.appendChild(opt);
    });

    if (cases.length > 0) {
      select.selectedIndex = 1;
    }
  } catch (err) {
    console.error("Failed to fetch cases for registration:", err);
  }
}

function setupRegistrationDropzone() {
  const dropzone = document.getElementById("reg-file-dropzone");
  const fileInput = document.getElementById("reg-file-input");
  const previewBox = document.getElementById("reg-file-preview");

  if (!dropzone || !fileInput) return;

  dropzone.onclick = () => fileInput.click();

  dropzone.ondragover = e => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  };

  dropzone.ondragleave = () => {
    dropzone.classList.remove("dragover");
  };

  dropzone.ondrop = e => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files.length > 0) {
      fileInput.files = e.dataTransfer.files;
      updateFilePreview(e.dataTransfer.files[0]);
    }
  };

  fileInput.onchange = () => {
    if (fileInput.files.length > 0) {
      updateFilePreview(fileInput.files[0]);
    }
  };
}

async function updateFilePreview(file) {
  const previewBox = document.getElementById("reg-file-preview");
  if (!previewBox) return;

  previewBox.style.display = "block";
  previewBox.innerHTML = `
    <div style="background: rgba(0,0,0,0.3); border: 1px solid var(--border-color); border-radius: 8px; padding: 0.85rem; font-size: 0.8rem;">
      <div style="display: flex; justify-content: space-between; margin-bottom: 0.25rem;">
        <span><strong>Selected File:</strong> ${escapeHtml(file.name)}</span>
        <span>${formatBytes(file.size)}</span>
      </div>
      <div id="reg-live-hash-calc" style="color: var(--accent-cyan); font-family: var(--font-mono);">
        Computing SHA-256 pre-hash...
      </div>
    </div>
  `;

  // Compute live client pre-hash
  try {
    const hash = await computeClientSha256(file);
    const hashEl = document.getElementById("reg-live-hash-calc");
    if (hashEl) {
      hashEl.innerHTML = `SHA-256 Digest: <span style="color: #34d399;">${hash}</span>`;
    }
  } catch (e) {
    // If large file or browser security restricts, backend will compute
  }
}

async function submitEvidenceRegistration(event) {
  if (event) event.preventDefault();

  const fileInput = document.getElementById("reg-file-input");
  const title = document.getElementById("reg-title").value.trim();
  const caseId = document.getElementById("reg-case-id").value;
  const category = document.getElementById("reg-category").value;
  const description = document.getElementById("reg-description").value.trim();
  const submitterName = AppState.currentUser.name;
  const submitterRole = AppState.currentUser.role;

  if (!fileInput.files || fileInput.files.length === 0) {
    showToast("Please select a digital evidence file to upload.", "warning");
    return;
  }
  if (!title) {
    showToast("Evidence title is required.", "warning");
    return;
  }
  if (!caseId) {
    showToast("Please associate evidence with a case.", "warning");
    return;
  }

  const formData = new FormData();
  formData.append("file", fileInput.files[0]);
  formData.append("title", title);
  formData.append("case_id", caseId);
  formData.append("category", category);
  formData.append("description", description);
  formData.append("submitted_by", submitterName);
  formData.append("submitter_role", submitterRole);

  showToast("Computing cryptographic digest & mining blockchain block...", "info", 3000);

  try {
    const res = await fetch("/api/evidence/register", {
      method: "POST",
      body: formData
    });

    const data = await res.json();
    if (!res.ok) {
      const msg = data.smart_contract_result ? data.smart_contract_result.message : data.error;
      showToast(`Registration Denied: ${msg}`, "danger", 6000);
      return;
    }

    showToast(`Evidence ${data.evidence.evidence_id} successfully minted on Block #${data.block.index}!`, "success", 5000);

    // Reset form
    document.getElementById("evidence-reg-form").reset();
    const preview = document.getElementById("reg-file-preview");
    if (preview) preview.style.display = "none";

    loadAllRegisteredEvidenceTable();
    refreshGlobalHealth();
  } catch (err) {
    showToast("Error during evidence registration.", "danger");
  }
}

function filterEvidenceTable() {
  const searchInput = document.getElementById("evidence-search-input");
  const statusSelect = document.getElementById("evidence-status-filter");
  const search = searchInput ? searchInput.value.trim() : "";
  const status = statusSelect ? statusSelect.value : "ALL";
  loadAllRegisteredEvidenceTable(search, status);
}

async function loadAllRegisteredEvidenceTable(search = "", status = "ALL") {
  const tbody = document.getElementById("evidence-catalog-tbody");
  if (!tbody) return;

  try {
    let url = `/api/evidence?status=${encodeURIComponent(status)}`;
    if (search) {
      url += `&search=${encodeURIComponent(search)}`;
    }
    const res = await fetch(url);
    const evidenceList = await res.json();

    if (evidenceList.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-muted);">No evidence registered.</td></tr>`;
      return;
    }

    let html = "";
    evidenceList.forEach(ev => {
      let statusBadge = `<span class="badge badge-verified">VERIFIED</span>`;
      if (ev.status === "TAMPERED") {
        statusBadge = `<span class="badge badge-tampered">TAMPERED</span>`;
      }

      html += `
        <tr>
          <td>
            <strong style="color: var(--primary);">${escapeHtml(ev.evidence_id)}</strong>
            <div style="font-size: 0.72rem; color: var(--text-muted);">${escapeHtml(ev.case_id)}</div>
          </td>
          <td>
            <div style="font-weight: 600;">${escapeHtml(ev.title)}</div>
            <div style="font-size: 0.75rem; color: var(--text-secondary);">${escapeHtml(ev.file_name)} (${formatBytes(ev.file_size)})</div>
          </td>
          <td><span class="badge badge-info">${escapeHtml(ev.category)}</span></td>
          <td>
            <span class="hash-pill" title="${ev.file_hash}">
              ${ev.file_hash.substring(0, 14)}...
            </span>
            <button class="btn-copy" onclick="copyToClipboard('${ev.file_hash}', 'Hash')">📋</button>
          </td>
          <td>
            <div style="font-size: 0.8rem;">${escapeHtml(ev.current_custodian)}</div>
            <div style="font-size: 0.7rem; color: var(--accent-cyan);">${escapeHtml(ev.current_custodian_role)}</div>
          </td>
          <td>
            <div style="display: flex; gap: 0.4rem; align-items: center;">
              ${statusBadge}
              <button class="btn btn-secondary btn-sm" onclick="downloadEvidenceFile('${ev.evidence_id}')" title="Download Authentic Off-Chain File">
                📥
              </button>
            </div>
          </td>
        </tr>
      `;
    });

    tbody.innerHTML = html;
  } catch (err) {
    console.error("Failed to load evidence table:", err);
  }
}

function downloadEvidenceFile(evidenceId) {
  window.open(`/api/evidence/${evidenceId}/download`, "_blank");
}


// --- Case Management ---

async function loadCasesView() {
  const container = document.getElementById("cases-grid-container");
  if (!container) return;

  container.innerHTML = `<div class="mining-spinner"></div>`;

  try {
    const res = await fetch("/api/cases");
    const cases = await res.json();
    AppState.cases = cases;

    if (cases.length === 0) {
      container.innerHTML = `<p style="color: var(--text-muted); text-align: center;">No cases on file.</p>`;
      return;
    }

    let html = `<div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 1.5rem;">`;

    cases.forEach(c => {
      html += `
        <div class="card" style="margin-bottom: 0; display: flex; flex-direction: column; justify-content: space-between;">
          <div>
            <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 0.75rem;">
              <span class="badge badge-info" style="font-size: 0.72rem;">${escapeHtml(c.case_id)}</span>
              <span class="badge badge-verified" style="font-size: 0.72rem;">${escapeHtml(c.status)}</span>
            </div>
            
            <h3 style="font-size: 1.15rem; color: var(--text-primary); margin-bottom: 0.4rem;">
              ${escapeHtml(c.title)}
            </h3>
            
            <div style="font-size: 0.8rem; color: var(--accent-cyan); margin-bottom: 0.75rem; font-weight: 600;">
              Type: ${escapeHtml(c.incident_type)}
            </div>

            <p style="font-size: 0.82rem; color: var(--text-secondary); margin-bottom: 1rem; line-height: 1.4;">
              ${escapeHtml(c.description || 'No description provided.')}
            </p>
          </div>

          <div style="padding-top: 0.85rem; border-top: 1px solid rgba(255,255,255,0.06); display: flex; justify-content: space-between; align-items: center;">
            <div style="font-size: 0.75rem; color: var(--text-muted);">
              Lead: <strong style="color: #fff;">${escapeHtml(c.lead_investigator)}</strong>
            </div>
            <div style="display: flex; gap: 0.5rem;">
              <button class="btn btn-secondary btn-sm" onclick="openCaseDossier('${c.case_id}')">
                📂 Dossier
              </button>
              <a href="/report/case/${c.case_id}" target="_blank" class="btn btn-primary btn-sm">
                🖨️ PDF Report
              </a>
            </div>
          </div>
        </div>
      `;
    });

    html += `</div>`;
    container.innerHTML = html;
  } catch (err) {
    container.innerHTML = `<p style="color: var(--danger);">Failed to load cases.</p>`;
  }
}

async function openCaseDossier(caseId) {
  const modal = document.getElementById("case-dossier-modal");
  const title = document.getElementById("case-dossier-title");
  const body = document.getElementById("case-dossier-body");

  if (!modal || !title || !body) return;

  body.innerHTML = `<div class="mining-spinner"></div>`;
  modal.classList.add("active");

  try {
    const res = await fetch(`/api/cases/${caseId}`);
    const data = await res.json();
    const c = data.case;
    const evidenceList = data.evidence_items;

    title.innerHTML = `Case Dossier: ${c.case_id}`;

    let evRows = "";
    evidenceList.forEach(ev => {
      evRows += `
        <tr>
          <td><strong style="color: var(--primary);">${escapeHtml(ev.evidence_id)}</strong></td>
          <td>${escapeHtml(ev.title)}</td>
          <td><span class="badge badge-info">${escapeHtml(ev.category)}</span></td>
          <td><code style="font-size: 0.75rem; color: #38bdf8;">${ev.file_hash.substring(0, 16)}...</code></td>
          <td>${escapeHtml(ev.current_custodian)} (${escapeHtml(ev.current_custodian_role)})</td>
          <td><span class="badge ${ev.status === 'VERIFIED' ? 'badge-verified' : 'badge-tampered'}">${ev.status}</span></td>
        </tr>
      `;
    });

    body.innerHTML = `
      <div style="margin-bottom: 1.25rem;">
        <h3 style="font-size: 1.3rem; color: #fff; margin-bottom: 0.3rem;">${escapeHtml(c.title)}</h3>
        <div style="font-size: 0.85rem; color: var(--accent-cyan); margin-bottom: 0.75rem;">
          ${escapeHtml(c.incident_type)} | Status: <strong style="color: #34d399;">${escapeHtml(c.status)}</strong> | Lead: <strong>${escapeHtml(c.lead_investigator)}</strong>
        </div>
        <p style="font-size: 0.85rem; color: var(--text-secondary); background: rgba(0,0,0,0.3); padding: 0.75rem; border-radius: 6px;">
          ${escapeHtml(c.description)}
        </p>
      </div>

      <h4 style="font-size: 1rem; color: var(--text-primary); margin-bottom: 0.75rem;">
        Associated Digital Evidence (${evidenceList.length})
      </h4>
      <div class="table-responsive">
        <table class="cyber-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Title</th>
              <th>Category</th>
              <th>Hash Digest</th>
              <th>Current Custodian</th>
              <th>Integrity</th>
            </tr>
          </thead>
          <tbody>
            ${evRows || '<tr><td colspan="6" style="text-align: center;">No evidence assigned to this case yet.</td></tr>'}
          </tbody>
        </table>
      </div>

      <div style="margin-top: 1.5rem; text-align: right;">
        <a href="/report/case/${c.case_id}" target="_blank" class="btn btn-primary">
          🖨️ Export Official Forensic PDF Investigation Report
        </a>
      </div>
    `;
  } catch (err) {
    body.innerHTML = `<p style="color: var(--danger);">Failed to load case dossier.</p>`;
  }
}

function openNewCaseModal() {
  const modal = document.getElementById("new-case-modal");
  if (modal) modal.classList.add("active");
}

async function submitNewCase(event) {
  if (event) event.preventDefault();

  const title = document.getElementById("new-case-title").value.trim();
  const incidentType = document.getElementById("new-case-type").value;
  const description = document.getElementById("new-case-desc").value.trim();
  const leadInvestigator = AppState.currentUser.name;

  if (!title) {
    showToast("Case title is required.", "warning");
    return;
  }

  try {
    const res = await fetch("/api/cases", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title,
        incident_type: incidentType,
        description,
        lead_investigator: leadInvestigator
      })
    });

    const data = await res.json();
    if (res.ok) {
      showToast(`Case ${data.case_id} registered successfully!`, "success");
      document.getElementById("new-case-form").reset();
      document.getElementById("new-case-modal").classList.remove("active");
      loadCasesView();
    }
  } catch (err) {
    showToast("Failed to create case.", "danger");
  }
}


// --- Audit Logs View ---

async function loadAuditLogsView() {
  const container = document.getElementById("audit-logs-table-tbody");
  if (!container) return;

  const severityFilter = document.getElementById("audit-filter-severity") ? document.getElementById("audit-filter-severity").value : "ALL";

  container.innerHTML = `<tr><td colspan="5" style="text-align: center;"><div class="mining-spinner"></div></td></tr>`;

  try {
    const res = await fetch(`/api/audit-logs?limit=50&severity=${severityFilter}`);
    const logs = await res.json();

    if (logs.length === 0) {
      container.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted);">No logs match filter.</td></tr>`;
      return;
    }

    let html = "";
    logs.forEach(l => {
      let badgeClass = "badge-info";
      if (l.severity === "SUCCESS") badgeClass = "badge-verified";
      if (l.severity === "WARNING") badgeClass = "badge-warning";
      if (l.severity === "CRITICAL") badgeClass = "badge-tampered";

      html += `
        <tr>
          <td><span style="font-size: 0.75rem; color: var(--text-muted); font-family: var(--font-mono);">${formatTime(l.timestamp)}</span></td>
          <td><span class="badge ${badgeClass}">${escapeHtml(l.severity)}</span></td>
          <td><strong style="color: var(--accent-cyan); font-size: 0.8rem;">${escapeHtml(l.event_type)}</strong></td>
          <td>
            <div style="font-size: 0.8rem;">${escapeHtml(l.actor_name)}</div>
            <div style="font-size: 0.7rem; color: var(--text-muted);">${escapeHtml(l.actor_role)}</div>
          </td>
          <td><div style="font-size: 0.82rem; color: var(--text-primary); line-height: 1.4;">${escapeHtml(l.details)}</div></td>
        </tr>
      `;
    });

    container.innerHTML = html;
  } catch (err) {
    container.innerHTML = `<tr><td colspan="5" style="color: var(--danger); text-align: center;">Failed to load logs.</td></tr>`;
  }
}
