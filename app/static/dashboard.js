const FIELDS = [
  "temperature", "vibration", "rpm", "throughput", "latency_ms", "defect_count",
  "power_kw", "pressure_bar", "humidity_pct", "queue_depth", "voltage_v", "uptime_s"
];

function badgeClass(status) {
  if (status === "live") return "badge badge-live";
  if (status === "stale") return "badge badge-stale";
  return "badge badge-unavailable";
}

async function refreshDashboard() {
  const device = document.getElementById("deviceFilter").value;
  const win = document.getElementById("windowFilter").value;

  const stateRes = await fetch(`/api/state?device=${encodeURIComponent(device)}&window=${encodeURIComponent(win)}`);
  if (!stateRes.ok) return;
  const data = await stateRes.json();

  const cardsEl = document.getElementById("lineCards");
  cardsEl.innerHTML = "";
  for (const line of data.lines || []) {
    const t = line.telemetry || {};
    const d = line.deltas || {};
    const rows = FIELDS.map((k) => {
      const val = t[k] ?? "-";
      const delta = d[k] !== undefined && d[k] !== null ? d[k] : "-";
      return `<tr><td>${k}</td><td>${val}</td><td>${delta}</td></tr>`;
    }).join("");

    const card = document.createElement("div");
    card.className = "card";
    card.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong>${line.device_id}</strong>
        <span class="${badgeClass(line.status)}">${line.status}</span>
      </div>
      <div style="font-size:12px;color:#94a3b8;margin-top:4px;">run: ${line.run_id || "-"} | seq: ${line.sequence_number ?? "-"}</div>
      <table>
        <thead><tr><th>Metric</th><th>Value</th><th>Delta</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;
    cardsEl.appendChild(card);
  }

  const alertsEl = document.getElementById("alertsList");
  const alerts = data.alerts || [];
  alertsEl.innerHTML = alerts.length
    ? alerts.map((a) => `<div class="alert-item">[${a.severity}] ${a.device_id}: ${a.message}</div>`).join("")
    : `<div class="alert-item">No active alerts</div>`;

  const chartsRes = await fetch(`/api/charts?device=${encodeURIComponent(device)}&window=${encodeURIComponent(win)}`);
  if (chartsRes.ok) {
    const c = await chartsRes.json();
    document.getElementById("chartMeta").textContent =
      `Window: ${c.window} | Points: ${(c.series?.throughput || []).length}`;
  }
}

document.getElementById("deviceFilter").addEventListener("change", refreshDashboard);
document.getElementById("windowFilter").addEventListener("change", refreshDashboard);
document.getElementById("refreshBtn").addEventListener("click", refreshDashboard);

refreshDashboard();
setInterval(refreshDashboard, 3000);
