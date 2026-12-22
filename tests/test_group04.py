import json
from app.dashboard import app
from app.mqtt_client import parse_payload

def test_parse_payload():
    sample = {
        "run_id": "run-01",
        "sequence_number": 7,
        "device_id": "plc-01",
        "event_timestamp": "2026-12-22T10:00:00Z",
        "temp": 42.5,
    }
    parsed = parse_payload("group04/run-01/7/plc-01/telemetry", json.dumps(sample).encode("utf-8"))
    assert parsed["topic"] == "group04/run-01/7/plc-01/telemetry"
    assert parsed["run_id"] == "run-01"
    assert str(parsed["sequence_number"]) == "7"
    assert parsed["device_id"] == "plc-01"

def test_health_and_charts():
    client = app.test_client()
    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.get_json()["status"] == "ok"
    assert client.get("/").status_code == 200
    assert client.get("/charts/throughput.png").status_code == 200
    assert client.get("/charts/latency.png").status_code == 200
