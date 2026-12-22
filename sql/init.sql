CREATE DATABASE IF NOT EXISTS group04_iot;
USE group04_iot;
CREATE TABLE IF NOT EXISTS telemetry_events (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    topic VARCHAR(255) NOT NULL,
    run_id VARCHAR(128) NOT NULL,
    sequence_number BIGINT NOT NULL,
    device_id VARCHAR(128) NOT NULL,
    event_timestamp VARCHAR(64) NOT NULL,
    payload_json JSON NOT NULL,
    UNIQUE KEY uq_dedup (topic, run_id, sequence_number)
);
