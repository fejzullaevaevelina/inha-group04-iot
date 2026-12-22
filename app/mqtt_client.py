import json
from datetime import datetime, timezone

def parse_payload(topic, raw_bytes):
    try:
        # Extract run_id and device_id from topic: group04/{run_id}/0/{device_id}/telemetry
        parts = topic.split('/')
        if len(parts) != 5 or parts[0] != 'group04':
            raise ValueError("Invalid topic format")
        run_id = parts[1]
        device_id = parts[3]

        # Parse payload JSON
        payload_json = json.loads(raw_bytes.decode('utf-8'))

        raw_seq = payload_json.get('sequence_number', parts[2])
        try:
            sequence_number = int(raw_seq)
        except (TypeError, ValueError):
            sequence_number = raw_seq

        event_timestamp = (
            payload_json.get('event_timestamp')
            or payload_json.get('timestamp')
            or parts[4]
            or datetime.now(timezone.utc).isoformat()
        )

        return {
            'topic': topic,
            'run_id': run_id,
            'sequence_number': sequence_number,
            'device_id': device_id,
            'event_timestamp': event_timestamp,
            'telemetry': payload_json
        }
    except json.JSONDecodeError:
        print("Invalid JSON payload")
        return None
    except ValueError as e:
        print(f"Invalid topic: {e}")
        return None
