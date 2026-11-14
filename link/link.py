import json
import logging
import os
import time
from datetime import datetime

import paho.mqtt.client as mqtt
import psycopg

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("link")

DATABASE_URL = os.environ["DATABASE_URL"]
MQTT_HOST = os.environ.get("MQTT_HOST", "mosquitto")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
TOPIC = "roomhealth/+/readings"

INSERT_SQL = """
    INSERT INTO readings (node_id, measured_at, co2_ppm, temp_c, rh_pct)
    VALUES (%s, %s, %s, %s, %s)
    ON CONFLICT (node_id, measured_at) DO NOTHING
"""

conn = psycopg.connect(DATABASE_URL, autocommit=True)


def parse_rows(node_id, raw):
    payload = json.loads(raw)
    rows = []
    for r in payload["readings"]:
        measured_at = datetime.fromisoformat(r["measured_at"])
        if measured_at.tzinfo is None:
            raise ValueError("measured_at has no timezone")
        rows.append((node_id, measured_at, r.get("co2_ppm"), r.get("temp_c"), r.get("rh_pct")))
    return rows


def on_connect(client, userdata, flags, reason_code, properties):
    log.info("Connected to MQTT (%s), subscribing to %s", reason_code, TOPIC)
    client.subscribe(TOPIC, qos=1)


def on_message(client, userdata, msg):
    node_id = msg.topic.split("/")[1]
    try:
        rows = parse_rows(node_id, msg.payload)
    except (ValueError, KeyError, TypeError) as e:
        log.warning("Skipping bad message on %s: %s", msg.topic, e)
        return

    inserted = 0
    with conn.transaction():
        with conn.cursor() as cur:
            for row in rows:
                cur.execute(INSERT_SQL, row)
                inserted += cur.rowcount
    log.info("%s: %d readings received, %d new, %d duplicates",
             node_id, len(rows), inserted, len(rows) - inserted)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="roomhealth-ingest")
client.on_connect = on_connect
client.on_message = on_message

while True:
    try:
        client.connect(MQTT_HOST, MQTT_PORT)
        break
    except OSError as e:
        log.info("MQTT not ready (%s), retrying in 2s", e)
        time.sleep(2)

client.loop_forever()
