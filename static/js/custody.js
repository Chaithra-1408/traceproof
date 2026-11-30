/**
 * TraceProof - Chain of Custody Controller
 */

let selectedCustodyEvidenceId = null;

async function loadCustodyView() {
  await populateCustodyEvidenceDropdown();
  if (selectedCustodyEvidenceId) {
    loadCustodyHistoryForEvidence(selectedCustodyEvidenceId);
  }
}

async function populateCustodyEvidenceDropdown() {
  const select = document.getElementById("custody-evidence-select");
  if (!select) return;

  try {
    const res = await fetch("/api/evidence");
    const evidenceList = await res.json();
    AppState.evidenceList = evidenceList;

    select.innerHTML = `<option value="">-- Select Registered Evidence Item --</option>`;
    evidenceList.forEach(ev => {
      const opt = document.createElement("option");
      opt.value = ev.evidence_id;
      opt.textContent = `${ev.evidence_id} - ${ev.title} (${ev.current_custodian_role})`;
      if (selectedCustodyEvidenceId && selectedCustodyEvidenceId === ev.evidence_id) {
        opt.selected = true;
      }
      select.appendChild(opt);
    });

    if (!selectedCustodyEvidenceId && evidenceList.length > 0) {
      selectedCustodyEvidenceId = evidenceList[0].evidence_id;
      select.value = selectedCustodyEvidenceId;
      loadCustodyHistoryForEvidence(selectedCustodyEvidenceId);
    }

    select.onchange = () => {
      selectedCustodyEvidenceId = select.value;
      if (selectedCustodyEvidenceId) {
        loadCustodyHistoryForEvidence(selectedCustodyEvidenceId);
      }
    };
  } catch (err) {
    console.error("Failed to populate custody evidence:", err);
  }
}

async function loadCustodyHistoryForEvidence(evidenceId) {
  const container = document.getElementById("custody-timeline-container");
  const metaContainer = document.getElementById("custody-meta-card");
  if (!container) return;

  container.innerHTML = `<div class="mining-spinner"></div><p style="text-align: center; color: var(--text-muted); font-size: 0.85rem;">Retrieving on-chain custody transfers...</p>`;

  try {
    const res = await fetch(`/api/custody/${evidenceId}`);
    const data = await res.json();
    const ev = data.evidence;
    const transfers = data.transfers;

    // Render metadata card
    if (metaContainer) {
      metaContainer.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 1rem;">
          <div>
            <div style="font-size: 0.8rem; color: var(--text-muted); text-transform: uppercase;">Active Dossier</div>
            <h3 style="color: var(--primary); font-size: 1.3rem; margin: 0.2rem 0;">${escapeHtml(ev.evidence_id)}: ${escapeHtml(ev.title)}</h3>
            <div style="font-size: 0.85rem; color: var(--text-secondary);">Case: <strong style="color: #fff;">${escapeHtml(ev.case_id)}</strong> | Category: <span class="badge badge-info">${escapeHtml(ev.category)}</span></div>
          </div>
          <div style="text-align: right;">
            <div style="font-size: 0.8rem; color: var(--text-muted); text-transform: uppercase;">Current Legal Custodian</div>
            <div style="font-size: 1.1rem; font-weight: 700; color: #38bdf8;">${escapeHtml(ev.current_custodian)}</div>
            <div style="font-size: 0.8rem; color: var(--accent-cyan); font-weight: 600;">(${escapeHtml(ev.current_custodian_role)})</div>
          </div>
        </div>

        <div style="margin-top: 1rem; padding-top: 0.85rem; border-top: 1px solid rgba(255,255,255,0.06); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.75rem;">
          <div>
            <span style="font-size: 0.75rem; color: var(--text-muted);">Registered Cryptographic Hash:</span>
            <span class="hash-pill" title="${ev.file_hash}">${ev.file_hash.substring(0, 24)}...</span>
            <button class="btn-copy" onclick="copyToClipboard('${ev.file_hash}', 'Hash')">📋</button>
          </div>
          <button class="btn btn-primary btn-sm" onclick="openTransferCustodyModal('${ev.evidence_id}')">
            🤝 Transfer Custody
          </button>
        </div>
      `;
    }

    // Render timeline steps
    let timelineHtml = `<div class="custody-timeline">`;

    // Step 0: Registration Anchor
    timelineHtml += `
      <div class="timeline-step validated">
        <div class="timeline-step-content">
          <div class="timeline-step-header">
            <span class="timeline-parties">📥 Initial Seizure & On-Chain Registration</span>
            <span class="badge badge-verified">Block #${ev.registration_block_index}</span>
          </div>
          <div style="font-size: 0.82rem; color: var(--text-secondary); margin-bottom: 0.4rem;">
            Registered by: <strong>${escapeHtml(ev.submitted_by)}</strong> (${escapeHtml(ev.submitter_role)})
          </div>
          <div style="font-size: 0.8rem; color: var(--text-muted);">
            Physical file anchored into immutable blockchain ledger. Hash computed and validated via Smart Contract.
          </div>
          <div style="font-size: 0.72rem; color: var(--text-muted); margin-top: 0.4rem;">
            ${formatTime(ev.registration_timestamp)}
          </div>
        </div>
      </div>
    `;

    // Subsequent transfer steps
    transfers.forEach((tr, idx) => {
      timelineHtml += `
        <div class="timeline-step validated">
          <div class="timeline-step-content">
            <div class="timeline-step-header">
              <span class="timeline-parties">
                ${escapeHtml(tr.sender)} <span style="color: var(--accent-cyan); font-weight: normal;">➔</span> ${escapeHtml(tr.receiver)}
              </span>
              <span class="badge badge-info">Block #${tr.block_index}</span>
            </div>
            <div style="font-size: 0.82rem; color: var(--text-secondary); margin-bottom: 0.4rem;">
              <span style="color: var(--accent-cyan);">${escapeHtml(tr.sender_role)}</span> ➔ <span style="color: #34d399;">${escapeHtml(tr.receiver_role)}</span>
            </div>
            <div style="font-size: 0.85rem; color: var(--text-primary); margin-bottom: 0.4rem;">
              <strong>Reason:</strong> <em>"${escapeHtml(tr.transfer_reason)}"</em>
            </div>
            <div style="font-size: 0.75rem; color: var(--text-muted); display: flex; gap: 1rem; align-items: center; flex-wrap: wrap;">
              <span>Digest at Handoff: <code style="color: #38bdf8;">${tr.evidence_hash.substring(0, 16)}...</code></span>
              <span>Rule: <code style="color: #34d399;">${escapeHtml(tr.smart_contract_rule || 'RULE_CUST_ACCEPT')}</code></span>
              <span>${formatTime(tr.timestamp)}</span>
            </div>
          </div>
        </div>
      `;
    });

    timelineHtml += `</div>`;
    container.innerHTML = timelineHtml;

  } catch (err) {
    container.innerHTML = `<p style="color: var(--danger); text-align: center;">Failed to load chain of custody timeline.</p>`;
  }
}

function openTransferCustodyModal(evidenceId) {
  const modal = document.getElementById("custody-transfer-modal");
  const evInput = document.getElementById("transfer-evidence-id");
  const senderInput = document.getElementById("transfer-sender-name");
  const senderRoleInput = document.getElementById("transfer-sender-role");
  const receiverRoleSelect = document.getElementById("transfer-receiver-role");
  const receiverNameInput = document.getElementById("transfer-receiver-name");

  if (!modal) return;

  const targetEv = AppState.evidenceList.find(e => e.evidence_id === evidenceId);
  if (targetEv) {
    if (evInput) evInput.value = targetEv.evidence_id;
    if (senderInput) senderInput.value = targetEv.current_custodian;
    if (senderRoleInput) senderRoleInput.value = targetEv.current_custodian_role;

    // Populate suggested receiver roles based on allowed matrix
    if (receiverRoleSelect) {
      receiverRoleSelect.innerHTML = "";
      AppState.availableRoles.forEach(r => {
        if (r !== targetEv.current_custodian_role) {
          const opt = document.createElement("option");
          opt.value = r;
          opt.textContent = r;
          receiverRoleSelect.appendChild(opt);
        }
      });

      // Default receiver name
      receiverRoleSelect.onchange = () => {
        const preset = AppState.rolePresets[receiverRoleSelect.value];
        if (preset && receiverNameInput) {
          receiverNameInput.value = preset.default_name;
        }
      };
      if (receiverRoleSelect.value) {
        const preset = AppState.rolePresets[receiverRoleSelect.value];
        if (preset && receiverNameInput) receiverNameInput.value = preset.default_name;
      }
    }
  }

  modal.classList.add("active");
}

async function submitCustodyTransfer(event) {
  if (event) event.preventDefault();

  const evidenceId = document.getElementById("transfer-evidence-id").value;
  const senderName = document.getElementById("transfer-sender-name").value;
  const senderRole = document.getElementById("transfer-sender-role").value;
  const receiverRole = document.getElementById("transfer-receiver-role").value;
  const receiverName = document.getElementById("transfer-receiver-name").value;
  const transferReason = document.getElementById("transfer-reason").value;

  if (!evidenceId || !receiverName || !transferReason) {
    showToast("Please provide all transfer details and reason.", "warning");
    return;
  }

  showToast("Evaluating Smart Contract & Mining Block...", "info", 2000);

  try {
    const res = await fetch("/api/custody/transfer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        evidence_id: evidenceId,
        sender_name: senderName,
        sender_role: senderRole,
        receiver_name: receiverName,
        receiver_role: receiverRole,
        transfer_reason: transferReason
      })
    });

    const data = await res.json();
    if (!res.ok) {
      const ruleMsg = data.smart_contract_result ? data.smart_contract_result.message : data.error;
      showToast(`Transfer Denied by Smart Contract: ${ruleMsg}`, "danger", 6000);
      return;
    }

    showToast(`Custody transferred & recorded on Block #${data.block.index}!`, "success");
    document.getElementById("custody-transfer-modal").classList.remove("active");
    await populateCustodyEvidenceDropdown();
    loadCustodyHistoryForEvidence(evidenceId);
    refreshGlobalHealth();
  } catch (err) {
    showToast("Network error executing custody transfer.", "danger");
  }
}
