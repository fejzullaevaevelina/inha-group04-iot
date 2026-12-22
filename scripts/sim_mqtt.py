import json
import os
import random
import time
import urllib.request

BROKER_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
BROKER_PORT = int(os.getenv("MQTT_PORT", "1883"))
INGEST_URL = os.getenv("INGEST_URL", "http://127.0.0.1:5000/api/ingest")
RUN_ID = os.getenv("RUN_ID", "run-demo")

LINES = {
    "line01": {"temperature": 69.0, "vibration": 1.2, "rpm": 1400, "throughput": 110, "latency_ms": 24, "defect_count": 1},
    "line02": {"temperature": 65.0, "vibration": 1.0, "rpm": 1350, "throughput": 98, "latency_ms": 20, "defect_count": 0},
    "line03": {"temperature": 71.0, "vibration": 1.4, "rpm": 1420, "throughput": 115, "latency_ms": 30, "defect_count": 2},
}


def publish_via_mqtt_tcp(topic: str, payload: dict) -> bool:
    try:
        import paho.mqtt.publish as publish
        publish.single(topic, payload=json.dumps(payload), hostname=BROKER_HOST, port=BROKER_PORT, timeout=2)
        return True
    except Exception:
        return False


def post_ingest(topic: str, payload: dict) -> None:
    body = json.dumps({"topic": topic, "payload": json.dumps(payload)}).encode("utf-8")
    req = urllib.request.Request(INGEST_URL, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=3) as resp:
        resp.read()


def main() -> None:
    seq = 1
    while True:
        for dev, state in LINES.items():
            state["temperature"] = round(max(55.0, min(86.0, state["temperature"] + random.uniform(-2.0, 4.5))), 1)
            state["vibration"] = round(max(0.5, min(3.5, state["vibration"] + random.uniform(-0.2, 0.3))), 2)
            state["rpm"] = int(max(1100, min(1700, state["rpm"] + random.randint(-40, 60))))
            state["throughput"] = int(max(60, min(180, state["throughput"] + random.randint(-8, 15))))
            state["latency_ms"] = int(max(10, min(160, state["latency_ms"] + random.randint(-10, 35))))
            state["defect_count"] = int(max(0, min(10, state["defect_count"] + random.choice([-1, 0, 0, 1, 2]))))

            payload = {
                "device_id": dev,
                "run_id": RUN_ID,
                "sequence_number": seq,
                **state,
                "power_kw": round(16.0 + state["throughput"] * 0.03, 2),
                "pressure_bar": round(5.8 + random.uniform(-0.2, 0.4), 2),
                "humidity_pct": random.randint(40, 55),
                "queue_depth": random.randint(1, 9),
                "voltage_v": random.randint(395, 405),
                "uptime_s": 1000 + seq * 15,
            }
            topic = f"group04/{RUN_ID}/0/{dev}/telemetry"
            sent_mqtt = publish_via_mqtt_tcp(topic, payload)
            if not sent_mqtt:
                post_ingest(topic, payload)
            print(f"seq={seq} dev={dev} mqtt={sent_mqtt} temp={payload['temperature']} lat={payload['latency_ms']} def={payload['defect_count']}")
        seq += 1
        time.sleep(2)


if __name__ == "__main__":
    main()
