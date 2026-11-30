/**
 * TraceProof - Dashboard View Controller
 */

async function loadDashboard() {
  try {
    const res = await fetch("/api/dashboard/stats");
    const data = await res.json();
    AppState.stats = data;

    // Render KPI Metrics
    document.getElementById("stat-total-evidence").textContent = data.total_evidence;
    document.getElementById("stat-total-blocks").textContent = data.total_blocks;
    document.getElementById("stat-verified").textContent = data.verified_evidence;
    document.getElementById("stat-tampered").textContent = data.tampered_evidence;
    document.getElementById("stat-transfers").textContent = data.total_transfers;
    document.getElementById("stat-investigators").textContent = data.active_investigators;

    // Update Blockchain status panel in Dashboard
    const bStatus = data.blockchain_status;
    const chainHealthLabel = document.getElementById("dash-chain-health");
    if (chainHealthLabel) {
      if (bStatus.is_valid) {
        chainHealthLabel.innerHTML = `<span class="badge badge-verified">Cryptographically Sound</span>`;
      } else {
        chainHealthLabel.innerHTML = `<span class="badge badge-tampered">Integrity Violated (Block #${bStatus.first_broken_index})</span>`;
      }
    }

    const diffEl = document.getElementById("dash-chain-difficulty");
    if (diffEl) diffEl.textContent = `PoW Difficulty: ${bStatus.difficulty} leading zeros`;

    const latestHashEl = document.getElementById("dash-latest-hash");
    if (latestHashEl && bStatus.latest_hash) {
      latestHashEl.innerHTML = `
        <span class="hash-pill" title="${bStatus.latest_hash}">
          ${bStatus.latest_hash.substring(0, 20)}...
        </span>
        <button class="btn-copy" onclick="copyToClipboard('${bStatus.latest_hash}', 'Block Hash')">📋</button>
      `;
    }

    // Render Category Distribution
    renderCategoryDistribution(data.category_counts, data.total_evidence);

    // Render Recent Activity Feed
    renderRecentActivity(data.recent_activity);

    // Render Latest Evidence Table
    renderLatestEvidenceTable(data.latest_evidence);

  } catch (err) {
    console.error("Error loading dashboard stats:", err);
  }
}

function renderCategoryDistribution(catCounts, total) {
  const container = document.getElementById("dash-categories-container");
  if (!container) return;

  const categories = [
    { key: "disk_image", label: "RAM & Disk Images", icon: "💾", color: "#00f2fe" },
    { key: "document", label: "Documents & Logs", icon: "📄", color: "#38bdf8" },
    { key: "network_pcap", label: "Network Packet PCAPs", icon: "🌐", color: "#818cf8" },
    { key: "image", label: "Digital Images / CCTV", icon: "🖼️", color: "#34d399" },
    { key: "audio", label: "Audio Recordings", icon: "🎙️", color: "#f59e0b" },
    { key: "other", label: "Other Artifacts", icon: "📦", color: "#94a3b8" }
  ];

  let html = "";
  categories.forEach(cat => {
    const count = catCounts[cat.key] || 0;
    const pct = total > 0 ? Math.round((count / total) * 100) : 0;
    html += `
      <div style="margin-bottom: 0.85rem;">
        <div style="display: flex; justify-content: space-between; font-size: 0.8rem; margin-bottom: 0.2rem;">
          <span>${cat.icon} ${cat.label}</span>
          <span style="font-family: var(--font-mono); color: ${cat.color}; font-weight: bold;">${count} (${pct}%)</span>
        </div>
        <div class="progress-bar-bg">
          <div class="progress-bar-fill" style="width: ${pct}%; background: ${cat.color};"></div>
        </div>
      </div>
    `;
  });

  container.innerHTML = html;
}

function renderRecentActivity(logs) {
  const container = document.getElementById("dash-activity-feed");
  if (!container) return;

  if (!logs || logs.length === 0) {
    container.innerHTML = `<p style="color: var(--text-muted); font-size: 0.85rem;">No recent activities recorded.</p>`;
    return;
  }

  let html = "";
  logs.forEach(log => {
    let badgeClass = "badge-info";
    if (log.severity === "SUCCESS") badgeClass = "badge-verified";
    if (log.severity === "WARNING") badgeClass = "badge-warning";
    if (log.severity === "CRITICAL") badgeClass = "badge-tampered";

    html += `
      <div style="padding: 0.75rem 0; border-bottom: 1px solid rgba(255,255,255,0.05); display: flex; gap: 0.75rem; align-items: flex-start;">
        <span class="badge ${badgeClass}" style="font-size: 0.65rem; margin-top: 2px;">${escapeHtml(log.event_type)}</span>
        <div style="flex: 1;">
          <div style="font-size: 0.82rem; color: var(--text-primary);">${escapeHtml(log.details)}</div>
          <div style="font-size: 0.72rem; color: var(--text-muted); margin-top: 0.2rem;">
            <span>By: <strong>${escapeHtml(log.actor_name)}</strong> (${escapeHtml(log.actor_role)})</span> • 
            <span>${formatTime(log.timestamp)}</span>
          </div>
        </div>
      </div>
    `;
  });

  container.innerHTML = html;
}

function renderLatestEvidenceTable(evidenceList) {
  const tbody = document.getElementById("dash-latest-evidence-tbody");
  if (!tbody) return;

  if (!evidenceList || evidenceList.length === 0) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted);">No evidence files registered yet.</td></tr>`;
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
          <div style="font-size: 0.75rem; color: var(--text-muted);">${escapeHtml(ev.case_id)}</div>
        </td>
        <td>
          <div style="font-weight: 600;">${escapeHtml(ev.title)}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted);">${escapeHtml(ev.file_name)} (${formatBytes(ev.file_size)})</div>
        </td>
        <td>
          <span class="hash-pill" title="${ev.file_hash}">
            ${ev.file_hash.substring(0, 14)}...
          </span>
          <button class="btn-copy" onclick="copyToClipboard('${ev.file_hash}', 'Hash')">📋</button>
        </td>
        <td>
          <span style="font-size: 0.8rem;">${escapeHtml(ev.current_custodian)}</span>
          <div style="font-size: 0.7rem; color: var(--accent-cyan);">${escapeHtml(ev.current_custodian_role)}</div>
        </td>
        <td>${statusBadge}</td>
      </tr>
    `;
  });

  tbody.innerHTML = html;
}
