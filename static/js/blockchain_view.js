/**
 * TraceProof - Blockchain Visualizer & Explorer Controller
 */

let cachedBlockchainData = null;

async function loadBlockchainView() {
  const container = document.getElementById("blockchain-chain-container");
  if (!container) return;

  container.innerHTML = `<div class="mining-spinner"></div><p style="text-align: center; color: var(--text-muted); font-size: 0.85rem;">Traversing cryptographic ledger blocks...</p>`;

  try {
    const res = await fetch("/api/blockchain");
    const data = await res.json();
    cachedBlockchainData = data;

    renderBlockchainVisualizer(data);
  } catch (err) {
    container.innerHTML = `<p style="color: var(--danger); text-align: center;">Failed to load blockchain ledger data.</p>`;
  }
}

function renderBlockchainVisualizer(data) {
  const container = document.getElementById("blockchain-chain-container");
  const metaCount = document.getElementById("bc-total-blocks-count");
  const validationBanner = document.getElementById("bc-validation-banner");
  if (!container) return;

  const blocks = data.chain;
  const val = data.validation;

  if (metaCount) metaCount.textContent = `${blocks.length} Blocks Mined`;

  // Render validation alert banner if tampered
  if (validationBanner) {
    if (val.is_valid) {
      validationBanner.innerHTML = `
        <div style="background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.35); border-radius: 8px; padding: 0.85rem 1.25rem; display: flex; align-items: center; justify-content: space-between;">
          <div style="display: flex; align-items: center; gap: 0.75rem;">
            <span style="font-size: 1.5rem;">🛡️</span>
            <div>
              <div style="font-weight: 700; color: #34d399;">Ledger Cryptographic Integrity: 100% Valid</div>
              <div style="font-size: 0.8rem; color: var(--text-secondary);">All block headers, Merkle trees, and hash pointer links conform strictly to SHA-256 invariants.</div>
            </div>
          </div>
          <button class="btn btn-sm btn-secondary" onclick="runLiveChainValidation()">Re-verify Chain</button>
        </div>
      `;
    } else {
      validationBanner.innerHTML = `
        <div style="background: rgba(239, 68, 68, 0.15); border: 1px solid var(--danger); border-radius: 8px; padding: 0.85rem 1.25rem; display: flex; align-items: center; justify-content: space-between;">
          <div style="display: flex; align-items: center; gap: 0.75rem;">
            <span style="font-size: 1.5rem;">🚨</span>
            <div>
              <div style="font-weight: 800; color: #f87171;">CRITICAL INTEGRITY BREACH: Tampering Detected at Block #${val.first_broken_index}!</div>
              <div style="font-size: 0.8rem; color: #fca5a5;">Chain continuity severed. Blocks ${val.cascade_affected_indices.join(", ")} cannot be verified.</div>
            </div>
          </div>
          <button class="btn btn-sm btn-danger" onclick="runLiveChainValidation()">View Diagnostics</button>
        </div>
      `;
    }
  }

  let html = `<div class="blockchain-chain-scroll">`;

  blocks.forEach((block, idx) => {
    const isGenesis = block.index === 0;
    const isDirectlyInvalid = val.invalid_block_indices.includes(block.index);
    const isCascadeBroken = val.cascade_affected_indices && val.cascade_affected_indices.includes(block.index) && !isDirectlyInvalid;

    let cardClass = "block-card";
    if (isGenesis) cardClass += " genesis";
    if (isDirectlyInvalid) cardClass += " tampered";
    else if (isCascadeBroken) cardClass += " cascade-invalid";

    let statusPill = `<span class="badge badge-verified">VALID</span>`;
    if (isDirectlyInvalid) statusPill = `<span class="badge badge-tampered">ALTERED</span>`;
    else if (isCascadeBroken) statusPill = `<span class="badge badge-warning">BROKEN LINK</span>`;

    html += `
      <div class="${cardClass}" onclick="openBlockDetailsModal(${block.index})">
        <div class="block-header">
          <span class="block-index">#${block.index} ${isGenesis ? "(Genesis)" : ""}</span>
          ${statusPill}
        </div>
        
        <div class="block-prop">
          <div class="block-prop-label">Block Hash</div>
          <div class="block-prop-value" title="${block.hash}">
            ${block.hash.substring(0, 16)}...${block.hash.substring(58)}
          </div>
        </div>

        <div class="block-prop">
          <div class="block-prop-label">Previous Hash</div>
          <div class="block-prop-value" title="${block.previous_hash}">
            ${block.previous_hash.substring(0, 16)}...
          </div>
        </div>

        <div class="block-prop">
          <div class="block-prop-label">Merkle Root</div>
          <div class="block-prop-value" title="${block.merkle_root}">
            ${block.merkle_root.substring(0, 16)}...
          </div>
        </div>

        <div style="display: flex; justify-content: space-between; font-size: 0.72rem; color: var(--text-muted); margin-top: 0.75rem; padding-top: 0.5rem; border-top: 1px solid rgba(255,255,255,0.06);">
          <span>Nonce: <strong style="color: var(--primary);">${block.nonce}</strong></span>
          <span>Txs: <strong style="color: var(--text-primary);">${block.transactions.length}</strong></span>
          <span>${formatTime(block.timestamp)}</span>
        </div>
      </div>
    `;

    // Add connector arrow between blocks
    if (idx < blocks.length - 1) {
      const nextBlock = blocks[idx + 1];
      const isBrokenLink = nextBlock.previous_hash !== block.hash;
      const connectorClass = isBrokenLink ? "chain-link-connector broken" : "chain-link-connector";
      html += `
        <div class="${connectorClass}" title="${isBrokenLink ? 'Broken Hash Pointer Link!' : 'Cryptographic Hash Link Valid'}">
          ${isBrokenLink ? "⚡❌⚡" : "🔗 ➔"}
        </div>
      `;
    }
  });

  html += `</div>`;
  container.innerHTML = html;
}

function openBlockDetailsModal(index) {
  if (!cachedBlockchainData) return;
  const block = cachedBlockchainData.chain.find(b => b.index === index);
  if (!block) return;

  const modal = document.getElementById("block-detail-modal");
  const title = document.getElementById("block-modal-title");
  const body = document.getElementById("block-modal-body");

  if (!modal || !title || !body) return;

  title.innerHTML = `Block #${block.index} Forensic Payload`;

  let txHtml = "";
  block.transactions.forEach((tx, idx) => {
    txHtml += `
      <div style="background: rgba(0,0,0,0.3); border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; padding: 1rem; margin-bottom: 0.75rem;">
        <div style="display: flex; justify-content: space-between; margin-bottom: 0.4rem;">
          <span style="font-weight: 700; color: var(--accent-cyan);">${escapeHtml(tx.tx_id || `TX-${idx+1}`)}</span>
          <span class="badge badge-info">${escapeHtml(tx.tx_type || 'TRANSACTION')}</span>
        </div>
        <div style="font-size: 0.8rem; color: var(--text-secondary); margin-bottom: 0.4rem;">
          <strong>Actor:</strong> ${escapeHtml(tx.actor || tx.sender || 'System')} (${escapeHtml(tx.actor_role || tx.sender_role || 'Root')})
        </div>
        ${tx.evidence_id ? `<div style="font-size: 0.8rem;"><strong>Evidence ID:</strong> <span style="color: var(--primary);">${escapeHtml(tx.evidence_id)}</span></div>` : ''}
        ${tx.file_hash ? `<div style="font-size: 0.8rem; margin-top: 0.2rem;"><strong>Payload Digest:</strong> <code style="font-family: var(--font-mono); color: #38bdf8;">${escapeHtml(tx.file_hash)}</code></div>` : ''}
        ${tx.description ? `<div style="font-size: 0.8rem; color: var(--text-muted); margin-top: 0.3rem;"><em>"${escapeHtml(tx.description)}"</em></div>` : ''}
        ${tx.smart_contract_rule ? `<div style="font-size: 0.75rem; color: #34d399; margin-top: 0.3rem;">✓ Smart Contract Enacted: ${escapeHtml(tx.smart_contract_rule)}</div>` : ''}
      </div>
    `;
  });

  body.innerHTML = `
    <div style="margin-bottom: 1.25rem;">
      <table class="cyber-table">
        <tr><td style="width: 140px; color: var(--text-muted);">Block Index</td><td><strong style="color: var(--primary);">#${block.index}</strong></td></tr>
        <tr><td style="color: var(--text-muted);">Timestamp (UTC)</td><td>${block.timestamp}</td></tr>
        <tr><td style="color: var(--text-muted);">Proof-of-Work Nonce</td><td><code>${block.nonce}</code></td></tr>
        <tr>
          <td style="color: var(--text-muted);">Block Hash</td>
          <td>
            <code style="word-break: break-all; color: var(--accent-cyan);">${block.hash}</code>
            <button class="btn-copy" onclick="copyToClipboard('${block.hash}', 'Block Hash')">📋</button>
          </td>
        </tr>
        <tr>
          <td style="color: var(--text-muted);">Previous Block Hash</td>
          <td>
            <code style="word-break: break-all;">${block.previous_hash}</code>
            <button class="btn-copy" onclick="copyToClipboard('${block.previous_hash}', 'Previous Hash')">📋</button>
          </td>
        </tr>
        <tr>
          <td style="color: var(--text-muted);">Transactions Merkle Root</td>
          <td><code style="word-break: break-all;">${block.merkle_root}</code></td>
        </tr>
      </table>
    </div>

    <h4 style="font-size: 0.95rem; margin-bottom: 0.75rem; color: var(--text-primary);">Transactions in Block (${block.transactions.length})</h4>
    ${txHtml}
  `;

  modal.classList.add("active");
}

async function runLiveChainValidation() {
  showToast("Scanning blockchain headers & Merkle trees...", "info", 2000);
  try {
    const res = await fetch("/api/blockchain/validate");
    const val = await res.json();
    
    let diagHtml = "";
    if (val.is_valid) {
      diagHtml = `<div style="color: #34d399; font-weight: 700;">Zero anomalies detected. All ${val.total_blocks} blocks valid.</div>`;
      showToast("Ledger verification passed with 100% integrity!", "success");
    } else {
      diagHtml = `
        <div style="color: #f87171; font-weight: 700; margin-bottom: 0.5rem;">
          Ledger Corrupted! First broken link at Block #${val.first_broken_index}.
        </div>
        <ul style="padding-left: 1.25rem; font-size: 0.85rem; color: #fca5a5;">
          ${val.diagnostics.map(d => `<li>Block #${d.block_index || '?'}: ${escapeHtml(d.issue)}</li>`).join("")}
        </ul>
      `;
      showToast(`Chain Validation Failed: Block #${val.first_broken_index} altered!`, "danger");
    }

    const modal = document.getElementById("block-detail-modal");
    const title = document.getElementById("block-modal-title");
    const body = document.getElementById("block-modal-body");

    if (modal && title && body) {
      title.innerHTML = `Blockchain Forensic Validation Report`;
      body.innerHTML = `
        <div class="card" style="margin-bottom: 0;">
          ${diagHtml}
          <div style="margin-top: 1rem; font-size: 0.8rem; color: var(--text-muted);">
            Forensic Rule: Because blocks are linked via SHA-256 hash pointers, altering any transaction invalidates its Merkle root and block hash, breaking every subsequent block's <code>previous_hash</code> reference.
          </div>
        </div>
      `;
      modal.classList.add("active");
    }

    loadBlockchainView();
    refreshGlobalHealth();
  } catch (err) {
    showToast("Validation check failed", "danger");
  }
}
