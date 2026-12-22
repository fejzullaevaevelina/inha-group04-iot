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
