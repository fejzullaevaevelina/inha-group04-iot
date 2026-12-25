const FIELDS = [
  "temperature", "vibration", "throughput", "defect_count",
  "power_kw", "pressure_bar", "queue_depth",
  "cycle_time_s", "conveyor_speed_m_s", "produced_total", "good_total",
  "machine_running", "synthetic"
];

function badgeClass(status) {
  if (status === "live") return "badge badge-live";
  if (status === "stale") return "badge badge-stale";
  return "badge badge-unavailable";
}

function formatDelta(val) {
  if (val === null || val === undefined) return "<span>-</span>";
  const num = Number(val);
  if (Number.isNaN(num)) return "<span>-</span>";
  if (num > 0) return `<span class="delta-pos">+${num}</span>`;
  if (num < 0) return `<span class="delta-neg">${num}</span>`;
  return "<span>0</span>";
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
    const rows = FIELDS.map((key) => {
      const val = t[key] !== null && t[key] !== undefined ? t[key] : "-";
      return `<tr><td>${key}</td><td>${val}</td><td>${formatDelta(d[key])}</td></tr>`;
    }).join("");

    const card = document.createElement("article");
    card.className = "card";
    card.innerHTML = `
      <div class="card-head">
        <strong>${line.device_id}</strong>
        <span class="${badgeClass(line.status)}">${line.status}</span>
      </div>
      <div class="meta">run: ${line.run_id || "-"} | seq: ${line.sequence_number ?? "-"} | samples: ${line.samples ?? 0}</div>
      <table>
        <thead><tr><th>Field</th><th>Value</th><th>Delta</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;
    cardsEl.appendChild(card);
  }

  const alertsEl = document.getElementById("alertsList");
  const alerts = data.alerts || [];
  alertsEl.innerHTML = alerts.length
    ? alerts.map((a) => {
        const cls = a.severity === "CRIT" ? "alert-item alert-crit" : "alert-item alert-warn";
        return `<div class="${cls}"><strong>[${a.severity}]</strong> ${a.device_id}: ${a.message}</div>`;
      }).join("")
    : `<div class="alert-item">No active alerts</div>`;

  const chartsRes = await fetch(`/api/charts?device=${encodeURIComponent(device)}&window=${encodeURIComponent(win)}`);
  if (chartsRes.ok) {
    const c = await chartsRes.json();
    const pts = (c.series && c.series.throughput) ? c.series.throughput.length : 0;
    document.getElementById("chartMeta").textContent = `Window: ${c.window} | Points: ${pts}`;
  }
}

document.getElementById("deviceFilter").addEventListener("change", refreshDashboard);
document.getElementById("windowFilter").addEventListener("change", refreshDashboard);
document.getElementById("refreshBtn").addEventListener("click", refreshDashboard);

refreshDashboard();
setInterval(refreshDashboard, 3000);
