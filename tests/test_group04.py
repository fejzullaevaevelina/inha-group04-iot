import json
from app.dashboard import app
from app.mqtt_client import parse_payload


def test_parse_payload_valid():
    topic = "group04/run-01/7/plc-01/2026-12-22T10:00:00Z"
    sample = {
        "run_id": "run-01",
        "sequence_number": 7,
        "device_id": "plc-01",
        "event_timestamp": "2026-12-22T10:00:00Z",
        "temp": 42.5,
    }
    parsed = parse_payload(topic, json.dumps(sample).encode("utf-8"))
    assert parsed is not None
    assert parsed["topic"] == topic
    assert parsed["run_id"] == "run-01"
    assert str(parsed["sequence_number"]) == "7"
    assert parsed["device_id"] == "plc-01"
    assert parsed["event_timestamp"] == "2026-12-22T10:00:00Z"
    assert parsed["telemetry"] == sample


def test_invalid_topic():
    assert parse_payload("other/run-01/7/plc-01/2026-12-22T10:00:00Z", b"{}") is None


def test_invalid_json():
    assert parse_payload("group04/run-01/7/plc-01/2026-12-22T10:00:00Z", b"{bad") is None


def test_empty_payload():
    assert parse_payload("group04/run-01/7/plc-01/2026-12-22T10:00:00Z", b"") is None


def test_short_topic_rejected():
    assert parse_payload("group04/run-01/plc-01", b"{}") is None


def test_health_and_charts():
    client = app.test_client()
    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.get_json()["status"] == "ok"
    assert client.get("/").status_code == 200
    assert client.get("/charts/throughput.png").status_code == 200
    assert client.get("/charts/latency.png").status_code == 200


def test_nonexistent_route_404():
    client = app.test_client()
    assert client.get("/does-not-exist").status_code == 404


def test_api_state_if_present():
    client = app.test_client()
    resp = client.get("/api/state")
    assert resp.status_code in (200, 404)


def test_api_charts_if_present():
    client = app.test_client()
    resp = client.get("/api/charts")
    assert resp.status_code in (200, 404)


def test_parse_payload_preserves_telemetry_dict():
    topic = "group04/run-02/1/line01/2026-12-22T10:05:00Z"
    payload = {"temperature": 61.0, "defects": 2}
    parsed = parse_payload(topic, json.dumps(payload).encode("utf-8"))
    assert parsed is not None
    assert parsed["telemetry"]["defects"] == 2
