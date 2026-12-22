import io
import os
from flask import Flask, Response, jsonify, render_template_string
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

app = Flask(__name__)

HTML_TEMPLATE = """<!doctype html>
<html>
<head><meta charset="utf-8"><title>Group 4 IoT Dashboard</title></head>
<body>
  <h1>Group 4 — Smart Production Line Monitoring</h1>
  <p>Status: OK | Topic prefix: {{ topic_prefix }}</p>
  <img src="/charts/throughput.png" alt="Throughput chart" style="max-width:720px;display:block;margin-bottom:16px;">
  <img src="/charts/latency.png" alt="Latency chart" style="max-width:720px;display:block;">
</body>
</html>"""

@app.route("/health")
def health():
    return jsonify({"status": "ok", "group": 4}), 200

@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE, topic_prefix=os.getenv("MQTT_TOPIC_PREFIX", "group04/#"))

@app.route("/charts/throughput.png")
def throughput_chart():
    fig, ax = plt.subplots(figsize=(7, 3))
    runs = ["Run 1", "Run 2", "Run 3", "Run 4"]
    counts = [120, 145, 138, 160]
    ax.bar(runs, counts)
    ax.set_title("Telemetry Events per Run")
    ax.set_ylabel("Events")
    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return Response(buf.getvalue(), mimetype="image/png")

@app.route("/charts/latency.png")
def latency_chart():
    fig, ax = plt.subplots(figsize=(7, 3))
    seq = [1, 2, 3, 4, 5, 6]
    ms = [18, 22, 19, 25, 20, 17]
    ax.plot(seq, ms, marker="o")
    ax.set_title("MQTT Broker Latency (ms)")
    ax.set_xlabel("Sequence")
    ax.set_ylabel("ms")
    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return Response(buf.getvalue(), mimetype="image/png")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))

import os
import time
from threading import Lock
from flask import jsonify, request

DEVICES = ("line01", "line02", "line03")
WINDOWS = ("5m", "15m", "1h", "all")
TELEMETRY_FIELDS = (
    "temperature", "vibration", "rpm", "throughput", "latency_ms", "defect_count",
    "power_kw", "pressure_bar", "humidity_pct", "queue_depth", "voltage_v", "uptime_s",
)

_STATE_LOCK = Lock()
_SEEN_KEYS = set()
_HISTORY = {d: [] for d in DEVICES}
_ALERTS = []


def _compute_status(last_seen):
    if last_seen is None:
        return "unavailable"
    age = time.time() - last_seen
    return "live" if age <= 30 else "stale"


def _compute_deltas(prev_t, curr_t):
    if not prev_t:
        return {k: None for k in TELEMETRY_FIELDS}
    out = {}
    for k in TELEMETRY_FIELDS:
        if isinstance(curr_t.get(k), (int, float)) and isinstance(prev_t.get(k), (int, float)):
            out[k] = round(curr_t[k] - prev_t[k], 3)
        else:
            out[k] = None
    return out


def _evaluate_alerts(device_id, t):
    alerts = []
    if (t.get("temperature") or 0) >= 75:
        alerts.append({"device_id": device_id, "severity": "WARN", "message": f"High temperature: {t['temperature']}C"})
    if (t.get("latency_ms") or 0) >= 120:
        alerts.append({"device_id": device_id, "severity": "WARN", "message": f"High latency: {t['latency_ms']}ms"})
    if (t.get("defect_count") or 0) >= 5:
        alerts.append({"device_id": device_id, "severity": "CRIT", "message": f"Defect spike: {t['defect_count']}"})
    return alerts


def _record_event(event):
    device_id = event.get("device_id") or "line01"
    if device_id not in DEVICES:
        device_id = "line01"
    topic = str(event.get("topic") or f"group04/run-01/0/{device_id}/telemetry")
    run_id = str(event.get("run_id") or "run-01")
    seq = str(event.get("sequence_number") if event.get("sequence_number") is not None else "0")
    dedup_key = (topic, run_id, seq)

    telemetry = {k: event.get("telemetry", event).get(k) for k in TELEMETRY_FIELDS}
    now = time.time()

    with _STATE_LOCK:
        if dedup_key in _SEEN_KEYS:
            return {"accepted": True, "duplicate": True, "device_id": device_id}
        _SEEN_KEYS.add(dedup_key)
        prev = _HISTORY[device_id][-1]["telemetry"] if _HISTORY[device_id] else None
        deltas = _compute_deltas(prev, telemetry)
        entry = {
            "ts": now,
            "topic": topic,
            "run_id": run_id,
            "sequence_number": seq,
            "telemetry": telemetry,
            "deltas": deltas,
        }
        _HISTORY[device_id].append(entry)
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

    return jsonify({"device": device, "window": win, "lines": lines, "alerts": alerts})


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
