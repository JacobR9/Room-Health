"""
simulated sensor readings
publishes readings in batches - real sensors would do same
'sleep mode' builds up readings and a batch is sent to the hub
simulates shower and duplicated batch
"""
import json
import os
import random
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
NODE_ID = os.environ.get("NODE_ID", "bathroom")
INTERVAL_S = float(os.environ.get("INTERVAL_S", "2"))   # 2s sleep time
BATCH_SIZE = int(os.environ.get("BATCH_SIZE", "5"))
TOPIC = f"roomhealth/{NODE_ID}/readings"

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"sim-{NODE_ID}")

while True:
    try:
        client.connect(MQTT_HOST, MQTT_PORT)
        break
    except OSError as e:
        print(f"MQTT not ready ({e}), retrying in 2s")
        time.sleep(2)
client.loop_start()

# room state initially
rh, temp, co2 = 55.0, 19.0, 600.0
shower_left = 0
batch = []

while True:
    if shower_left == 0 and random.random() < 0.02:
        shower_left = 8
        print("Shower started")

    if shower_left > 0:
        rh = min(95.0, rh + random.uniform(4, 7))
        temp += 0.3
        shower_left -= 1
    else:
        # return towards rooms normal level
        rh += (55.0 - rh) * 0.1 + random.uniform(-0.3, 0.3)
        temp += (19.0 - temp) * 0.05 + random.uniform(-0.05, 0.05)
    co2 += (600.0 - co2) * 0.05 + random.uniform(-10, 10)

    batch.append({
        "measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "co2_ppm": round(co2),
        "temp_c": round(temp, 2),
        "rh_pct": round(rh, 2),
    })

    # only send once batch contains enough readings
    if len(batch) >= BATCH_SIZE:
        payload = json.dumps({"readings": batch})
        client.publish(TOPIC, payload, qos=1)
        print(f"Sent {len(batch)} readings, latest RH {batch[-1]['rh_pct']}%")

        if random.random() < 0.1:
            client.publish(TOPIC, payload, qos=1)
            print("Repeat the same batch (duplicate test)")
        batch = []

    time.sleep(INTERVAL_S)
