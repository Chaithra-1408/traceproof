/**
 * TraceProof - Attack Simulation Lab Controller
 * Scenarios A, B, C, D & Environment Reset
 */

async function loadAttackLabView() {
  await populateAttackLabEvidenceDropdowns();
}

async function populateAttackLabEvidenceDropdowns() {
  try {
    const res = await fetch("/api/evidence");
    const evidenceList = await res.json();

    const selectA = document.getElementById("attack-a-evidence-select");
    const selectB = document.getElementById("attack-b-evidence-select");
    const selectD = document.getElementById("attack-d-evidence-select");

    [selectA, selectB, selectD].forEach(select => {
      if (!select) return;
      select.innerHTML = `<option value="">-- Choose Target Evidence --</option>`;
      evidenceList.forEach(ev => {
        const opt = document.createElement("option");
        opt.value = ev.evidence_id;
        opt.textContent = `${ev.evidence_id} - ${ev.title} (${ev.file_name})`;
        select.appendChild(opt);
      });
      if (evidenceList.length > 0 && !select.value) {
        select.selectedIndex = 1;
      }
    });

    // Populate block selector for Scenario C
    const selectC = document.getElementById("attack-c-block-select");
    if (selectC) {
      const bcRes = await fetch("/api/blockchain");
      const bcData = await bcRes.json();
      selectC.innerHTML = "";
      bcData.chain.forEach(b => {
        if (b.index > 0) { // Keep genesis untouched by default
          const opt = document.createElement("option");
          opt.value = b.index;
          opt.textContent = `Block #${b.index} (${b.transactions.length} txs, Hash: ${b.hash.substring(0, 10)}...)`;
          selectC.appendChild(opt);
        }
      });
      if (selectC.options.length > 0) selectC.selectedIndex = 0;
    }
  } catch (err) {
    console.error("Failed to populate attack dropdowns:", err);
  }
}

// SCENARIO A: File Tampering
async function executeScenarioA() {
  const select = document.getElementById("attack-a-evidence-select");
  const payloadInput = document.getElementById("attack-a-tamper-text");
  const output = document.getElementById("attack-a-output");
  if (!select || !output) return;

  const evidenceId = select.value;
  if (!evidenceId) {
    showToast("Please choose an evidence file first.", "warning");
    return;
  }

  const tamperText = payloadInput ? payloadInput.value : " [CORRUPTED_BYTES]";
  output.innerHTML = `<div class="mining-spinner"></div><p style="text-align: center; color: var(--text-muted);">Simulating file tampering and computing Avalanche effect...</p>`;

  try {
    const res = await fetch("/api/attack/tamper-file", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        evidence_id: evidenceId,
        tamper_payload: tamperText
      })
    });

    const data = await res.json();
    if (!res.ok) {
      output.innerHTML = `<p style="color: var(--danger);">${data.error}</p>`;
      return;
    }

    showToast("CRITICAL ALERT: Tampering detected and flagged!", "danger", 5000);
    refreshGlobalHealth();

    output.innerHTML = `
      <div style="background: rgba(239,68,68,0.12); border: 1px solid var(--danger); border-radius: 8px; padding: 1.25rem; margin-top: 1rem;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem;">
          <h4 style="color: #f87171; font-size: 1.1rem; display: flex; align-items: center; gap: 0.5rem;">
            <span>🚨</span> Tampering Confirmed on ${escapeHtml(data.evidence_id)}
          </h4>
          <span class="badge badge-tampered">STATUS: TAMPERED</span>
        </div>
        <p style="font-size: 0.85rem; color: #fca5a5; margin-bottom: 0.75rem;">
          ${escapeHtml(data.message)}
        </p>

        <div style="margin-bottom: 0.75rem;">
          <div style="font-size: 0.72rem; color: var(--text-muted); text-transform: uppercase;">Original Hash (On-Chain)</div>
          <div class="hash-diff-display" style="color: #34d399;">${data.original_hash}</div>
        </div>

        <div style="margin-bottom: 0.75rem;">
          <div style="font-size: 0.72rem; color: var(--text-muted); text-transform: uppercase;">Tampered Hash (After Altering ${data.bytes_altered} bytes)</div>
          <div class="hash-diff-display" style="color: #f87171;">${data.tampered_hash}</div>
        </div>

        <div style="background: rgba(0,0,0,0.3); padding: 0.75rem; border-radius: 6px; font-size: 0.8rem; color: var(--text-secondary); display: flex; justify-content: space-between;">
          <span>SHA-256 Avalanche Effect: <strong style="color: var(--primary);">${data.avalanche_percentage}%</strong> of hash bits flipped</span>
          <span>Security Audit Log: <strong style="color: #f87171;">LOGGED</strong></span>
        </div>
      </div>
    `;
  } catch (err) {
    output.innerHTML = `<p style="color: var(--danger);">Simulation failed.</p>`;
  }
}

// SCENARIO B: Unauthorized Custody Transfer
async function executeScenarioB() {
  const select = document.getElementById("attack-b-evidence-select");
  const senderRole = document.getElementById("attack-b-sender-role").value;
  const receiverRole = document.getElementById("attack-b-receiver-role").value;
  const output = document.getElementById("attack-b-output");
  if (!select || !output) return;

  const evidenceId = select.value;
  if (!evidenceId) {
    showToast("Please choose an evidence file first.", "warning");
    return;
  }

  output.innerHTML = `<div class="mining-spinner"></div><p style="text-align: center; color: var(--text-muted);">Executing Smart Contract rule check on illicit transfer...</p>`;

  try {
    const res = await fetch("/api/attack/unauthorized-transfer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        evidence_id: evidenceId,
        sender_role: senderRole,
        sender_name: "Mallory (Unauthorized Actor)",
        receiver_role: receiverRole,
        receiver_name: "Judge Harrison (Direct Court Delivery)",
        reason: "Circumventing police evidence locker and forensic lab triage"
      })
    });

    const data = await res.json();
    const cr = data.contract_result;

    output.innerHTML = `
      <div style="background: rgba(245,158,11,0.1); border: 1px solid var(--warning); border-radius: 8px; padding: 1.25rem; margin-top: 1rem;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem;">
          <h4 style="color: #fbbf24; font-size: 1.1rem; display: flex; align-items: center; gap: 0.5rem;">
            <span>🛡️</span> Smart Contract Enforcement: Transfer Blocked!
          </h4>
          <span class="badge badge-warning">REJECTED BY INVARIANT</span>
        </div>
        
        <p style="font-size: 0.85rem; color: #fde68a; margin-bottom: 0.75rem;">
          ${escapeHtml(cr.message)}
        </p>

        <div class="contract-trace-box">
          <div style="font-size: 0.75rem; color: var(--accent-cyan); margin-bottom: 0.25rem;">SMART CONTRACT EXECUTION TRACE:</div>
          ${cr.execution_trace.map(line => {
            const isFail = line.startsWith("FAILED") || line.startsWith("REJECTED") || line.startsWith("CRITICAL");
            return `<div class="contract-trace-line ${isFail ? 'fail' : 'pass'}">${escapeHtml(line)}</div>`;
          }).join("")}
        </div>

        <div style="margin-top: 0.75rem; font-size: 0.8rem; color: var(--text-muted);">
          Result: Zero blockchain blocks minted. Security event recorded in Audit Ledger.
        </div>
      </div>
    `;
    showToast("Smart Contract halted unauthorized transfer!", "warning");
  } catch (err) {
    output.innerHTML = `<p style="color: var(--danger);">Scenario execution failed.</p>`;
  }
}

// SCENARIO C: Block Modification Attack
async function executeScenarioC() {
  const select = document.getElementById("attack-c-block-select");
  const output = document.getElementById("attack-c-output");
  if (!select || !output) return;

  const blockIndex = select.value;
  output.innerHTML = `<div class="mining-spinner"></div><p style="text-align: center; color: var(--text-muted);">Injecting malicious edit into Block #${blockIndex} transactions...</p>`;

  try {
    const res = await fetch("/api/attack/modify-block", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ block_index: blockIndex })
    });

    const data = await res.json();
    const val = data.tamper_details.validation_after_tamper;

    refreshGlobalHealth();
    showToast(`Block #${blockIndex} altered! Hash pointers severed downstream.`, "danger", 5000);

    output.innerHTML = `
      <div style="background: rgba(239,68,68,0.12); border: 1px solid var(--danger); border-radius: 8px; padding: 1.25rem; margin-top: 1rem;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem;">
          <h4 style="color: #f87171; font-size: 1.1rem;">
            💥 Ledger Tampering Executed on Block #${data.block_index}
          </h4>
          <span class="badge badge-tampered">CHAIN BROKEN</span>
        </div>

        <p style="font-size: 0.85rem; color: #fca5a5; margin-bottom: 0.75rem;">
          ${escapeHtml(data.message)}
        </p>

        <div style="background: rgba(0,0,0,0.3); border-radius: 6px; padding: 0.75rem; font-size: 0.82rem; margin-bottom: 0.75rem;">
          <div style="color: #fca5a5; margin-bottom: 0.4rem;"><strong>Cascade Failure Scope:</strong></div>
          <div>Altered Block: <span class="badge badge-tampered">Block #${val.first_broken_index}</span></div>
          <div style="margin-top: 0.3rem;">Severed Downstream Blocks: <strong style="color: #f97316;">${val.cascade_affected_indices.join(", ")}</strong></div>
        </div>

        <button class="btn btn-primary btn-sm" onclick="switchView('blockchain')">
          🔍 Inspect Visual Explorer
        </button>
      </div>
    `;
  } catch (err) {
    output.innerHTML = `<p style="color: var(--danger);">Attack execution failed.</p>`;
  }
}

// SCENARIO D: Duplicate Evidence Submission
async function executeScenarioD() {
  const select = document.getElementById("attack-d-evidence-select");
  const output = document.getElementById("attack-d-output");
  if (!select || !output) return;

  const evidenceId = select.value;
  if (!evidenceId) {
    showToast("Please choose an evidence file first.", "warning");
    return;
  }

  output.innerHTML = `<div class="mining-spinner"></div><p style="text-align: center; color: var(--text-muted);">Testing duplicate submission invariant...</p>`;

  try {
    const res = await fetch("/api/attack/duplicate-submission", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ evidence_id: evidenceId })
    });

    const data = await res.json();
    const cr = data.contract_result;

    output.innerHTML = `
      <div style="background: rgba(245,158,11,0.1); border: 1px solid var(--warning); border-radius: 8px; padding: 1.25rem; margin-top: 1rem;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem;">
          <h4 style="color: #fbbf24; font-size: 1.1rem;">
            ⚠️ Duplicate Hash Collision Detected!
          </h4>
          <span class="badge badge-warning">RULE_REG_03 TRIGGERED</span>
        </div>
        
        <p style="font-size: 0.85rem; color: #fde68a; margin-bottom: 0.75rem;">
          ${escapeHtml(cr.message)}
        </p>

        <div style="background: rgba(0,0,0,0.3); padding: 0.75rem; border-radius: 6px; font-size: 0.8rem; margin-bottom: 0.75rem;">
          <div>Collision SHA-256: <code style="color: var(--accent-cyan);">${data.existing_hash}</code></div>
          <div style="margin-top: 0.25rem;">Original Evidence Anchor: <strong style="color: var(--primary);">${data.matched_evidence.evidence_id}</strong> ("${data.matched_evidence.title}")</div>
        </div>

        <div style="font-size: 0.8rem; color: var(--text-muted);">
          Educational Takeaway: The blockchain prevents fraudulent re-submission of seized digital media under fake case identifiers.
        </div>
      </div>
    `;
    showToast("Duplicate submission blocked by Smart Contract!", "warning");
  } catch (err) {
    output.innerHTML = `<p style="color: var(--danger);">Execution failed.</p>`;
  }
}

// RESET SIMULATION ENVIRONMENT
async function resetDemoEnvironment() {
  if (!confirm("Are you sure you want to reset the demonstration blockchain and restore pristine authentic evidence files?")) {
    return;
  }

  showToast("Reinitializing genesis block & baseline evidence repository...", "info", 3000);

  try {
    const res = await fetch("/api/attack/reset", { method: "POST" });
    const data = await res.json();

    if (data.success) {
      showToast("TraceProof environment restored to 100% verified state!", "success", 4000);
      refreshGlobalHealth();
      loadAttackLabView();
      // Clear output panes
      ["attack-a-output", "attack-b-output", "attack-c-output", "attack-d-output"].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.innerHTML = "";
      });
    }
  } catch (err) {
    showToast("Failed to reset environment.", "danger");
  }
}
