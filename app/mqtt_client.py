import paho.mqtt.client as mqtt
import os
import json

def parse_payload(topic, raw_bytes):
    try:
        # Extract run_id, sequence_number, device_id, event_timestamp from topic
        parts = topic.split('/')
        if len(parts) != 5 or parts[0] != 'group04':
            raise ValueError("Invalid topic format")
        run_id = parts[1]
        sequence_number = parts[2]
        device_id = parts[3]
        event_timestamp = parts[4]
        
        # Parse payload JSON
        payload_json = json.loads(raw_bytes.decode('utf-8'))
        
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

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connected to MQTT Broker!")
        client.subscribe(os.getenv('MQTT_TOPIC_PREFIX') + '#')

def on_message(client, userdata, msg):
    event_dict = parse_payload(msg.topic, msg.payload)
    if event_dict:
        insert_event(event_dict)

def init_mqtt_client():
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    client.username_pw_set(os.getenv('MQTT_USERNAME'), os.getenv('MQTT_PASSWORD'))
    client.tls_set_context(mqtt.ssl.CERT_REQUIRED, ca_certs=os.getenv('MQTT_CA_CERTS'))
    client.connect(os.getenv('MQTT_HOST'), int(os.getenv('MQTT_PORT')), 60)
    client.loop_forever()
