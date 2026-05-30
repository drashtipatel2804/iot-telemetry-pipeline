"""
mqtt_publisher.py
-----------------
Simulates an IoT energy-meter device publishing telemetry over MQTT.

Flow:
  1. Load the generated CSV dataset row by row.
  2. Connect to the Mosquitto broker (localhost:1883 by default).
  3. Publish each row as a JSON payload to topic  iot/energy/telemetry
     at the configured interval (default 2 s).

Payload example:
  {
    "timestamp": "2024-01-01T08:00:00",
    "device_id": "DEV-001",
    "voltage": 229.814,
    "current": 8.123,
    "power": 1521.7,
    "power_factor": 0.9201,
    "frequency": 50.012,
    "temperature": 31.45
  }

Why MQTT?
  MQTT is the de-facto standard for constrained IoT devices.
  It uses a pub/sub model over TCP, has minimal overhead (<2 B fixed header),
  and supports QoS levels 0/1/2 for delivery guarantees.
  Ideal for sensors that publish frequently and need low bandwidth.
"""

import json
import os
import time
from datetime import datetime

import pandas as pd
import paho.mqtt.client as mqtt
from dotenv import load_dotenv

load_dotenv()

BROKER = os.getenv("MQTT_BROKER", "localhost")
PORT = int(os.getenv("MQTT_PORT", 1883))
TOPIC = os.getenv("MQTT_TOPIC", "iot/energy/telemetry")
INTERVAL = float(os.getenv("PUBLISH_INTERVAL_SECONDS", 2))
CSV_PATH = os.getenv("DATASET_PATH", "data/energy_telemetry.csv")


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"[MQTT publisher] Connected to broker {BROKER}:{PORT}")
    else:
        print(f"[MQTT publisher] Connection failed — rc={rc}")


def run_publisher():
    if not os.path.exists(CSV_PATH):
        print(f"[MQTT publisher] Dataset not found at {CSV_PATH}.")
        print("  Run:  python src/dataset_generator.py")
        return

    df = pd.read_csv(CSV_PATH)
    print(f"[MQTT publisher] Loaded {len(df)} rows from {CSV_PATH}")

    client = mqtt.Client(client_id="energy-publisher-001")
    client.on_connect = on_connect
    client.connect(BROKER, PORT, keepalive=60)
    client.loop_start()

    try:
        for _, row in df.iterrows():
            payload = {
                "timestamp": str(row["timestamp"]),
                "device_id": str(row["device_id"]),
                "voltage": float(row["voltage"]),
                "current": float(row["current"]),
                "power": float(row["power"]),
                "power_factor": float(row["power_factor"]),
                "frequency": float(row["frequency"]),
                "temperature": float(row["temperature"]),
            }
            client.publish(TOPIC, json.dumps(payload), qos=1)
            print(
                f"[MQTT publisher] → {payload['device_id']} | "
                f"{payload['power']:.1f} W | {payload['temperature']:.1f} °C"
            )
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        print("\n[MQTT publisher] Stopped by user.")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    run_publisher()