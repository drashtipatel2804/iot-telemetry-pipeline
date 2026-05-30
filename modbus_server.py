import os
import struct
import threading
import time

import pandas as pd
from dotenv import load_dotenv
from pymodbus.datastore import ModbusSequentialDataBlock, ModbusServerContext, ModbusSlaveContext
from pymodbus.server import StartTcpServer

load_dotenv()

HOST = os.getenv("MODBUS_HOST", "localhost")
PORT = int(os.getenv("MODBUS_PORT", 5020))
CSV_PATH = os.getenv("DATASET_PATH", "data/energy_telemetry.csv")
UPDATE_INTERVAL = float(os.getenv("PUBLISH_INTERVAL_SECONDS", 2))


def float_to_registers(value):
    raw = struct.pack(">f", float(value))
    high, low = struct.unpack(">HH", raw)
    return [high, low]


def build_register_block(row):
    regs = []
    regs += float_to_registers(row["voltage"])
    regs += float_to_registers(row["current"])
    regs += float_to_registers(row["power"])
    regs += float_to_registers(row["power_factor"])
    regs += float_to_registers(row["frequency"])
    regs += float_to_registers(row["temperature"])
    return regs


def update_loop(context, df):
    idx = 0
    while True:
        row = df.iloc[idx % len(df)]
        regs = build_register_block(row)
        context[0x00].setValues(3, 0, regs)
        print(f"[Modbus server] {row['device_id']} | {row['power']:.1f} W | {row['temperature']:.1f} C")
        idx += 1
        time.sleep(UPDATE_INTERVAL)


def run_server():
    if not os.path.exists(CSV_PATH):
        print(f"[Modbus server] Dataset not found. Run: python src/dataset_generator.py")
        return

    df = pd.read_csv(CSV_PATH)
    print(f"[Modbus server] Loaded {len(df)} rows — starting on {HOST}:{PORT}")

    store = ModbusSlaveContext(hr=ModbusSequentialDataBlock(0, [0] * 12))
    context = ModbusServerContext(slaves=store, single=True)

    t = threading.Thread(target=update_loop, args=(context, df), daemon=True)
    t.start()

    StartTcpServer(context=context, address=(HOST, PORT))


if __name__ == "__main__":
    run_server()