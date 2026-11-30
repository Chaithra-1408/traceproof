/**
 * TraceProof - Forensic Evidence Verification Controller
 */

async function loadVerifierView() {
  await populateVerifierDropdown();
  setupVerifierDropzone();
}

async function populateVerifierDropdown() {
  const select = document.getElementById("verifier-existing-select");
  if (!select) return;

  try {
    const res = await fetch("/api/evidence");
    const evidenceList = await res.json();

    select.innerHTML = `<option value="">-- Choose from Registered Evidence Archive --</option>`;
    evidenceList.forEach(ev => {
      const opt = document.createElement("option");
      opt.value = ev.evidence_id;
      opt.textContent = `${ev.evidence_id} - ${ev.title} (${ev.file_name})`;
      select.appendChild(opt);
    });

    select.onchange = () => {
      if (select.value) {
        verifyExistingEvidence(select.value);
      }
    };
  } catch (err) {
    console.error("Failed to populate verifier evidence list:", err);
  }
}

function setupVerifierDropzone() {
  const dropzone = document.getElementById("verifier-dropzone");
  const fileInput = document.getElementById("verifier-file-input");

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
      handleVerificationUpload(e.dataTransfer.files[0]);
    }
  };

  fileInput.onchange = () => {
    if (fileInput.files.length > 0) {
      handleVerificationUpload(fileInput.files[0]);
    }
  };
}

// Client-side fast SHA-256 computation using browser Web Crypto API
async function computeClientSha256(file) {
  const buffer = await file.arrayBuffer();
  const digestBuffer = await crypto.subtle.digest("SHA-256", buffer);
  const hashArray = Array.from(new Uint8Array(digestBuffer));
  return hashArray.map(b => b.toString(16).padStart(2, "0")).join("");
}

async function handleVerificationUpload(file) {
  const resultsContainer = document.getElementById("verifier-results-container");
  if (!resultsContainer) return;

  resultsContainer.innerHTML = `<div class="mining-spinner"></div><p style="text-align: center; color: var(--text-muted); font-size: 0.85rem;">Calculating SHA-256 hash & searching blockchain ledger...</p>`;

  try {
    const formData = new FormData();
    formData.append("file", file);

    const res = await fetch("/api/verify", {
      method: "POST",
      body: formData
    });

    const data = await res.json();
    renderVerificationResults(data);
  } catch (err) {
    resultsContainer.innerHTML = `<p style="color: var(--danger); text-align: center;">Error running verification.</p>`;
  }
}

async function verifyExistingEvidence(evidenceId) {
  const resultsContainer = document.getElementById("verifier-results-container");
  if (!resultsContainer) return;

  resultsContainer.innerHTML = `<div class="mining-spinner"></div><p style="text-align: center; color: var(--text-muted); font-size: 0.85rem;">Checking disk integrity against Block #${evidenceId}...</p>`;

  try {
    const res = await fetch("/api/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ evidence_id: evidenceId })
    });

    const data = await res.json();
    renderVerificationResults(data);
  } catch (err) {
    resultsContainer.innerHTML = `<p style="color: var(--danger); text-align: center;">Verification failed.</p>`;
  }
}

function renderVerificationResults(data) {
  const container = document.getElementById("verifier-results-container");
  if (!container) return;

  let stateBanner = "";
  let detailsHtml = "";

  if (data.status === "VERIFIED") {
    stateBanner = `
      <div class="verification-result-banner verified">
        <div class="verification-icon">🛡️</div>
        <div class="verification-title" style="color: #34d399;">INTEGRITY VERIFIED: CRYPTOGRAPHIC MATCH</div>
        <div class="verification-subtitle">
          The calculated SHA-256 digest precisely matches the immutable ledger record anchored on Block #${data.registration_block ? data.registration_block.index : data.evidence.registration_block_index}.
        </div>
      </div>
    `;
  } else if (data.status === "TAMPERED") {
    stateBanner = `
      <div class="verification-result-banner tampered">
        <div class="verification-icon">🚨</div>
        <div class="verification-title" style="color: #f87171;">TAMPERING DETECTED: HASH MISMATCH!</div>
        <div class="verification-subtitle">
          CRITICAL FORENSIC ALERT: The file has undergone bit-level modification or forgery since its on-chain registration. This evidence cannot be admitted in court!
        </div>
      </div>
    `;
  } else {
    stateBanner = `
      <div class="verification-result-banner unregistered">
        <div class="verification-icon">⚠️</div>
        <div class="verification-title" style="color: #fbbf24;">UNREGISTERED: NO MATCH FOUND</div>
        <div class="verification-subtitle">
          The cryptographic hash of this file does not exist anywhere within the TraceProof blockchain ledger.
        </div>
      </div>
    `;
  }

  // Render side-by-side hash comparison with character-by-character diff
  let hashComparisonHtml = "";
  if (data.original_hash && data.current_hash) {
    let origColored = "";
    let currColored = "";

    for (let i = 0; i < 64; i++) {
      const chOrig = data.original_hash[i] || "";
      const chCurr = data.current_hash[i] || "";
      if (chOrig === chCurr) {
        origColored += `<span class="char-match">${chOrig}</span>`;
        currColored += `<span class="char-match">${chCurr}</span>`;
      } else {
        origColored += `<span class="char-diff">${chOrig}</span>`;
        currColored += `<span class="char-diff">${chCurr}</span>`;
      }
    }

    hashComparisonHtml = `
      <div class="card" style="margin-top: 1.25rem;">
        <h4 style="font-size: 0.95rem; margin-bottom: 0.85rem; color: var(--text-primary);">Forensic SHA-256 Digest Comparison</h4>
        <div style="margin-bottom: 0.85rem;">
          <div style="font-size: 0.75rem; color: var(--text-muted); text-transform: uppercase;">Original Blockchain Hash (Anchored at registration)</div>
          <div class="hash-diff-display">${origColored}</div>
        </div>
        <div>
          <div style="font-size: 0.75rem; color: var(--text-muted); text-transform: uppercase;">Current Computed Hash (Presented Candidate)</div>
          <div class="hash-diff-display">${currColored}</div>
        </div>
      </div>
    `;
  } else if (data.current_hash) {
    hashComparisonHtml = `
      <div class="card" style="margin-top: 1.25rem;">
        <div style="font-size: 0.75rem; color: var(--text-muted); text-transform: uppercase;">Computed SHA-256 Digest</div>
        <div class="hash-diff-display">${data.current_hash}</div>
      </div>
    `;
  }

  // Forensic legal distinction callout
  const legalCallout = `
    <div class="forensic-notice-box">
      <strong>⚖️ Forensic Integrity vs Source Truth Distinction:</strong>
      <p style="margin-top: 0.35rem;">
        This cryptographic verification mathematically proves <em>data integrity</em>—confirming that the exact bit sequence recorded at timestamp <code>${data.registration_timestamp || 'N/A'}</code> has remained uncompromised.
        Blockchain proves that evidence has not been tampered with <strong>after registration</strong>; it does not claim to prove whether the evidence submitter told the truth or whether the physical source was authentic prior to seizure.
      </p>
    </div>
  `;

  container.innerHTML = stateBanner + hashComparisonHtml + legalCallout;
}
