import mysql.connector
import os
import json

def init_db():
    config = {
        'user': os.getenv('DB_USER'),
        'password': os.getenv('DB_PASSWORD'),
        'host': os.getenv('DB_HOST'),
        'port': os.getenv('DB_PORT'),
        'database': os.getenv('DB_NAME', 'group04_iot')
    }
    cnx = mysql.connector.connect(**config)
    cursor = cnx.cursor()
    with open('sql/init.sql', 'r') as f:
        sql_script = f.read()
        cursor.execute(sql_script)
    cnx.commit()
    cursor.close()
    cnx.close()

def insert_event(event_dict):
    config = {
        'user': os.getenv('DB_USER'),
        'password': os.getenv('DB_PASSWORD'),
        'host': os.getenv('DB_HOST'),
        'port': os.getenv('DB_PORT'),
        'database': os.getenv('DB_NAME', 'group04_iot')
    }
    cnx = mysql.connector.connect(**config)
    cursor = cnx.cursor()
    query = """
    INSERT IGNORE INTO telemetry_events (
        topic, run_id, sequence_number, device_id, event_timestamp, payload_json
    ) VALUES (%s, %s, %s, %s, %s, %s)
    """
    values = (
        event_dict['topic'],
        event_dict['run_id'],
        event_dict['sequence_number'],
        event_dict['device_id'],
        event_dict['event_timestamp'],
        json.dumps(event_dict['payload_json'])
    )
    cursor.execute(query, values)
    cnx.commit()
    cursor.close()
    cnx.close()
