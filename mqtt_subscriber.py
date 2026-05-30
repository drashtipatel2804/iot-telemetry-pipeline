"""
mqtt_subscriber.py
------------------
Subscribes to the MQTT telemetry topic and persists every received message
into the PostgreSQL `telemetry_readings` table.

Flow:
  MQTT Broker → on_message callback → parse JSON → insert_reading() → PostgreSQL

Run this BEFORE starting the publisher so no messages are missed.
"""

import json
import os
from datetime import datetime

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

from database import get_session, init_db, insert_reading

load_dotenv()

BROKER = os.getenv("MQTT_BROKER", "localhost")
PORT = int(os.getenv("MQTT_PORT", 1883))
TOPIC = os.getenv("MQTT_TOPIC", "iot/energy/telemetry")


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"[MQTT subscriber] Connected — subscribing to '{TOPIC}'")
        client.subscribe(TOPIC, qos=1)
    else:
        print(f"[MQTT subscriber] Connection failed rc={rc}")


def on_message(client, userdata, msg):
    session = userdata["session"]
    try:
        data = json.loads(msg.payload.decode("utf-8"))
        # Parse timestamp string back to datetime
        data["timestamp"] = datetime.fromisoformat(data["timestamp"])
        record = insert_reading(session, data, protocol="MQTT")
        print(
            f"[MQTT subscriber] ✓ Stored id={record.id} | "
            f"{record.device_id} | {record.power} W | {record.temperature} °C"
        )
    except Exception as exc:
        print(f"[MQTT subscriber] ✗ Error processing message: {exc}")
        session.rollback()


def run_subscriber():
    init_db()
    session = get_session()

    client = mqtt.Client(client_id="energy-subscriber-001", userdata={"session": session})
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, PORT, keepalive=60)

    print(f"[MQTT subscriber] Waiting for messages on {BROKER}:{PORT} …")
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\n[MQTT subscriber] Stopped.")
    finally:
        session.close()
        client.disconnect()


if __name__ == "__main__":
    run_subscriber()