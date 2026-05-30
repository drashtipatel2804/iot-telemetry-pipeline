"""
dataset_generator.py
--------------------
Generates a realistic industrial energy dataset simulating IoT sensor readings.
Mimics data similar to UCI's 'Individual household electric power consumption' dataset
(https://archive.ics.uci.edu/ml/datasets/individual+household+electric+power+consumption)

Columns produced:
  timestamp, device_id, voltage (V), current (A), power (W),
  power_factor, frequency (Hz), temperature (°C)
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

DEVICES = ["DEV-001", "DEV-002", "DEV-003"]
ROWS_PER_DEVICE = 1000  # ~33 minutes of data at 2s intervals


def _sine_noise(length: int, period: int, amplitude: float, offset: float) -> np.ndarray:
    t = np.linspace(0, 2 * np.pi * (length / period), length)
    return offset + amplitude * np.sin(t) + np.random.normal(0, amplitude * 0.05, length)


def generate_device_data(device_id: str, start_time: datetime, rows: int) -> pd.DataFrame:
    np.random.seed(abs(hash(device_id)) % (2**31))

    timestamps = [start_time + timedelta(seconds=2 * i) for i in range(rows)]

    # Voltage: ~230V with slow drift and small noise
    voltage = _sine_noise(rows, period=300, amplitude=3.5, offset=230.0)
    voltage = np.clip(voltage, 210.0, 250.0)

    # Current: 0–16A with load spikes
    base_current = _sine_noise(rows, period=120, amplitude=2.0, offset=8.0)
    spikes = np.random.choice([0, 1], size=rows, p=[0.97, 0.03]) * np.random.uniform(3, 6, rows)
    current = np.clip(base_current + spikes, 0.5, 16.0)

    # Power = V * I * power_factor
    power_factor = np.clip(np.random.normal(0.92, 0.03, rows), 0.80, 1.0)
    power = voltage * current * power_factor

    # Frequency: 50Hz ±0.2Hz
    frequency = np.clip(np.random.normal(50.0, 0.08, rows), 49.5, 50.5)

    # Temperature: ambient + load-correlated rise
    temperature = 22.0 + (current / 16.0) * 18.0 + np.random.normal(0, 0.5, rows)
    temperature = np.clip(temperature, 15.0, 75.0)

    return pd.DataFrame(
        {
            "timestamp": timestamps,
            "device_id": device_id,
            "voltage": np.round(voltage, 3),
            "current": np.round(current, 3),
            "power": np.round(power, 2),
            "power_factor": np.round(power_factor, 4),
            "frequency": np.round(frequency, 3),
            "temperature": np.round(temperature, 2),
        }
    )


def generate_dataset(output_path: str = "data/energy_telemetry.csv") -> pd.DataFrame:
    start = datetime(2024, 1, 1, 8, 0, 0)
    frames = [generate_device_data(dev, start, ROWS_PER_DEVICE) for dev in DEVICES]
    df = pd.concat(frames, ignore_index=True).sort_values("timestamp").reset_index(drop=True)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"[dataset] Generated {len(df)} rows → {output_path}")
    return df


if __name__ == "__main__":
    generate_dataset()