import io
import os
import time
from threading import Lock

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from flask import Flask, Response, jsonify, request

app = Flask(__name__)

DEVICES = ("line01", "line02", "line03")
WINDOWS = ("5m", "15m", "1h", "all")
TELEMETRY_FIELDS = (
    "temperature",
    "vibration",
    "throughput",
    "defect_count",
    "power_kw",
    "pressure_bar",
    "queue_depth",
    "cycle_time_s",
    "conveyor_speed_m_s",
    "produced_total",
    "good_total",
    "machine_running",
    "synthetic",
)

_STATE_LOCK = Lock()
_SEEN_KEYS = set()
_HISTORY = {d: [] for d in DEVICES}
_ALERTS = []


def _compute_status(last_seen):
    if last_seen is None:
        return "unavailable"
    return "live" if (time.time() - last_seen) <= 30 else "stale"


def _compute_deltas(prev_t, curr_t):
    if not prev_t:
        return {k: None for k in TELEMETRY_FIELDS}
    out = {}
    for k in TELEMETRY_FIELDS:
        prev_v = prev_t.get(k)
        curr_v = curr_t.get(k)
        if isinstance(prev_v, (int, float)) and isinstance(curr_v, (int, float)):
            out[k] = round(curr_v - prev_v, 3)
        else:
            out[k] = None
    return out


_LAST_DEFECTS = {}

def _collapse_alerts(alerts):
    collapsed = {}
    for a in alerts or []:
        msg = str(a.get("message", ""))
        if msg.startswith("High temperature"):
            kind = "temp"
        elif msg == "Line stopped":
            kind = "stop"
        elif msg.startswith("Defect"):
            kind = "defect"
        else:
            kind = msg
        key = (a.get("device_id"), a.get("severity"), kind)
        collapsed[key] = a
    return list(collapsed.values())

def _evaluate_alerts(device_id, t):
    alerts = []
    temp = t.get("temperature")
    latency = t.get("latency_ms")
    defects = t.get("defect_count")
    running = t.get("machine_running")

    if isinstance(temp, (int, float)) and temp >= 75:
        alerts.append({"device_id": device_id, "severity": "WARN", "message": f"High temperature: {temp}C"})
    if isinstance(latency, (int, float)) and latency >= 120:
        alerts.append({"device_id": device_id, "severity": "WARN", "message": f"High latency: {latency}ms"})
    if running is False or running == 0:
        alerts.append({"device_id": device_id, "severity": "WARN", "message": "Line stopped"})

    if isinstance(defects, (int, float)):
        prev = _LAST_DEFECTS.get(device_id)
        _LAST_DEFECTS[device_id] = defects
        if prev is not None and defects > prev:
            delta = defects - prev
            if delta >= 3:
                alerts.append({"device_id": device_id, "severity": "CRIT", "message": f"Defect spike: +{delta}"})

    return alerts


def _record_event(event):
    device_id = event.get("device_id") or "line01"
    if device_id not in DEVICES:
        device_id = "line01"
    topic = str(event.get("topic") or f"group04/run-01/0/{device_id}/telemetry")
    run_id = str(event.get("run_id") or "run-01")
    seq_raw = event.get("sequence_number")
    seq = str(seq_raw if seq_raw is not None else "0")
    dedup_key = (topic, run_id, seq)

    src = event.get("telemetry") if isinstance(event.get("telemetry"), dict) else event
    telemetry = {k: src.get(k) for k in TELEMETRY_FIELDS}
    now = time.time()

    with _STATE_LOCK:
        if dedup_key in _SEEN_KEYS:
            return {"accepted": True, "duplicate": True, "device_id": device_id}
        _SEEN_KEYS.add(dedup_key)
        prev = _HISTORY[device_id][-1]["telemetry"] if _HISTORY[device_id] else None
        deltas = _compute_deltas(prev, telemetry)
        _HISTORY[device_id].append({
            "ts": now,
            "topic": topic,
            "run_id": run_id,
            "sequence_number": seq,
            "telemetry": telemetry,
            "deltas": deltas,
        })
        _HISTORY[device_id] = _HISTORY[device_id][-200:]
        for al in _evaluate_alerts(device_id, telemetry):
            _ALERTS.insert(0, al)
        del _ALERTS[50:]

    if os.getenv("MYSQL_ENABLED", "0") == "1":
        try:
            from app.db import insert_event
            insert_event({
                "topic": topic,
                "run_id": run_id,
                "sequence_number": seq,
                "device_id": device_id,
                "event_timestamp": event.get("event_timestamp"),
                "telemetry": telemetry,
            })
        except Exception:
            pass

    return {"accepted": True, "duplicate": False, "device_id": device_id}


@app.route("/health")
def health():
    return jsonify({"group": 4, "status": "ok"})


@app.route("/")
def index():
    html = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Group 4 — Smart Production Line Monitoring</title>
  <link rel="stylesheet" href="/static/dashboard.css">
</head>
<body>
  <header class="top">
    <div>
      <h1>Group 4 — Smart Production Line Monitoring</h1>
      <div class="meta">Status: OK | Topic prefix: group04/# | Auto-refresh: 3s</div>
    </div>
    <div class="controls">
      <select id="deviceFilter" aria-label="Device filter">
        <option value="all">all</option>
        <option value="line01">line01</option>
        <option value="line02">line02</option>
        <option value="line03">line03</option>
      </select>
      <select id="windowFilter" aria-label="Window filter">
        <option value="5m">5m</option>
        <option value="15m" selected>15m</option>
        <option value="1h">1h</option>
        <option value="all">all</option>
      </select>
      <button id="refreshBtn" type="button">Refresh</button>
    </div>
  </header>

  <section id="lineCards" class="grid"></section>

  <section class="panel">
    <div class="panel-head">
      <h2>Charts & Telemetry Series</h2>
      <div id="chartMeta" class="meta"></div>
    </div>
    <div class="charts">
      <img src="/charts/throughput.png" alt="Telemetry Events per Run">
      <img src="/charts/latency.png" alt="MQTT Broker Latency">
    </div>
  </section>

  <section class="panel">
    <h2>Alerts</h2>
    <div id="alertsList"></div>
  </section>

  <script src="/static/dashboard.js"></script>
</body>
</html>"""
    return Response(html, mimetype="text/html")


@app.route("/api/state")
def api_state():
    device = request.args.get("device", "all")
    win = request.args.get("window", "15m")
    if win not in WINDOWS:
        win = "15m"
    window_sec = {"5m": 300, "15m": 900, "1h": 3600, "all": None}[win]
    cutoff = (time.time() - window_sec) if window_sec else None

    target_devices = DEVICES if device == "all" else ((device,) if device in DEVICES else ())
    lines = []
    with _STATE_LOCK:
        for d in target_devices:
            items = _HISTORY[d]
            if cutoff is not None:
                items = [x for x in items if x["ts"] >= cutoff]
            last = items[-1] if items else None
            lines.append({
                "device_id": d,
                "status": _compute_status(last["ts"] if last else None),
                "run_id": last["run_id"] if last else None,
                "sequence_number": last["sequence_number"] if last else None,
                "telemetry": last["telemetry"] if last else {k: None for k in TELEMETRY_FIELDS},
                "deltas": last["deltas"] if last else {k: None for k in TELEMETRY_FIELDS},
                "samples": len(items),
            })
        alerts = list(_ALERTS)

    return jsonify({"device": device, "window": win, "lines": lines, "alerts": _collapse_alerts(alerts)})


@app.route("/api/charts")
def api_charts():
    device = request.args.get("device", "all")
    win = request.args.get("window", "15m")
    target_devices = DEVICES if device == "all" else ((device,) if device in DEVICES else DEVICES)
    throughput = []
    latency = []
    with _STATE_LOCK:
        for d in target_devices:
            for item in _HISTORY[d][-30:]:
                throughput.append({"device_id": d, "seq": item["sequence_number"], "value": item["telemetry"].get("throughput")})
                latency.append({"device_id": d, "seq": item["sequence_number"], "value": item["telemetry"].get("latency_ms")})
    return jsonify({
        "device": device,
        "window": win,
        "images": {"throughput": "/charts/throughput.png", "latency": "/charts/latency.png"},
        "series": {"throughput": throughput, "latency": latency},
    })


@app.route("/api/ingest", methods=["POST"])
def api_ingest():
    body = request.get_json(silent=True) or {}
    topic = body.get("topic")
    raw_payload = body.get("payload")
    if topic and isinstance(raw_payload, str):
        try:
            from app.mqtt_client import parse_payload
            parsed = parse_payload(topic, raw_payload.encode("utf-8"))
            if not parsed:
                return jsonify({"error": "invalid payload"}), 400
            return jsonify(_record_event(parsed)), 200
        except Exception:
            return jsonify({"error": "parse failed"}), 400
    return jsonify(_record_event(body)), 200


@app.route("/charts/throughput.png")
def throughput_chart():
    device = request.args.get("device", "all")
    targets = DEVICES if device == "all" else ((device,) if device in DEVICES else DEVICES)
    with _STATE_LOCK:
        snap = {d: list(_HISTORY.get(d, [])[-60:]) for d in targets}

    fig, ax = plt.subplots(figsize=(7, 3))
    labels, means = [], []
    for d in targets:
        vals = [
            float(it["telemetry"]["throughput"])
            for it in snap.get(d, [])
            if isinstance(it, dict)
            and isinstance(it.get("telemetry"), dict)
            and isinstance(it["telemetry"].get("throughput"), (int, float))
        ]
        if vals:
            labels.append(d)
            means.append(sum(vals) / len(vals))

    if labels:
        ax.bar(labels, means)
        ax.set_ylabel("Avg throughput")
    else:
        ax.text(0.5, 0.5, "Waiting for throughput telemetry", ha="center", va="center")

    ax.set_title(f"Throughput by Line ({device})")
    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return Response(buf.getvalue(), mimetype="image/png")


@app.route("/charts/latency.png")
def latency_chart():
    device = request.args.get("device", "all")
    targets = DEVICES if device == "all" else ((device,) if device in DEVICES else DEVICES)
    with _STATE_LOCK:
        snap = {d: list(_HISTORY.get(d, [])[-30:]) for d in targets}

    fig, ax = plt.subplots(figsize=(7, 3))
    plotted = False
    for d in targets:
        vals = [
            float(it["telemetry"]["temperature"])
            for it in snap.get(d, [])
            if isinstance(it, dict)
            and isinstance(it.get("telemetry"), dict)
            and isinstance(it["telemetry"].get("temperature"), (int, float))
        ]
        if vals:
            ax.plot(range(1, len(vals) + 1), vals, marker="o", label=d)
            plotted = True

    ax.axhline(75, linestyle="--", linewidth=1)
    if plotted and len(targets) > 1:
        ax.legend(loc="upper right", fontsize=8)
    if not plotted:
        ax.text(0.5, 0.5, "Waiting for temperature telemetry", ha="center", va="center")

    ax.set_title(f"Temperature Trend & 75C Threshold ({device})")
    ax.set_xlabel("Recent samples")
    ax.set_ylabel("C")
    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return Response(buf.getvalue(), mimetype="image/png")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
