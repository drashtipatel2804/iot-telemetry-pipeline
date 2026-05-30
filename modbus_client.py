"""
modbus_client.py  (fixed for pymodbus 3.x)
"""

import os
import struct
import time
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymodbus.client import ModbusTcpClient

from database import get_session, init_db, insert_reading

load_dotenv()

HOST = os.getenv("MODBUS_HOST", "localhost")
PORT = int(os.getenv("MODBUS_PORT", 5020))
INTERVAL = float(os.getenv("PUBLISH_INTERVAL_SECONDS", 2))
DEVICE_ID = "DEV-MODBUS-001"


def registers_to_float(high: int, low: int) -> float:
    raw = struct.pack(">HH", high, low)
    return struct.unpack(">f", raw)[0]


def decode_registers(regs: list) -> dict:
    return {
        "voltage":      round(registers_to_float(regs[0],  regs[1]),  3),
        "current":      round(registers_to_float(regs[2],  regs[3]),  3),
        "power":        round(registers_to_float(regs[4],  regs[5]),  2),
        "power_factor": round(registers_to_float(regs[6],  regs[7]),  4),
        "frequency":    round(registers_to_float(regs[8],  regs[9]),  3),
        "temperature":  round(registers_to_float(regs[10], regs[11]), 2),
    }


def run_client():
    init_db()
    session = get_session()

    # pymodbus 3.x client
    client = ModbusTcpClient(host=HOST, port=PORT)

    print(f"[Modbus client] Connecting to {HOST}:{PORT} ...")
    if not client.connect():
        print("[Modbus client] X Could not connect — is the server running?")
        return

    print(f"[Modbus client] Connected — polling every {INTERVAL}s")
    try:
        while True:
            # pymodbus 3.x: slave= instead of unit=
            result = client.read_holding_registers(address=0, count=12, slave=1)
            if result.isError():
                print(f"[Modbus client] Read error: {result}")
            else:
                data = decode_registers(result.registers)
                data["timestamp"] = datetime.now(timezone.utc)
                data["device_id"] = DEVICE_ID
                record = insert_reading(session, data, protocol="Modbus")
                print(
                    f"[Modbus client] Stored id={record.id} | "
                    f"{DEVICE_ID} | {data['power']:.1f} W | {data['temperature']:.1f} C"
                )
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        print("\n[Modbus client] Stopped.")
    finally:
        client.close()
        session.close()


if __name__ == "__main__":
    run_client()