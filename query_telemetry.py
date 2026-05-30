"""
query_telemetry.py
------------------
Sample analytics queries against the telemetry_readings table.
Run this after data has been ingested to verify and explore the dataset.

Usage:
  python src/query_telemetry.py
"""

import os
from dotenv import load_dotenv
from sqlalchemy import text
from database import get_engine

load_dotenv()


QUERIES = {
    "Total readings per device & protocol": """
        SELECT device_id, protocol, COUNT(*) AS readings
        FROM telemetry_readings
        GROUP BY device_id, protocol
        ORDER BY device_id, protocol;
    """,

    "Average power & temperature per device (last 100 rows)": """
        SELECT device_id,
               ROUND(AVG(power)::numeric, 2)       AS avg_power_w,
               ROUND(AVG(temperature)::numeric, 2) AS avg_temp_c
        FROM (
            SELECT * FROM telemetry_readings
            ORDER BY timestamp DESC LIMIT 100
        ) recent
        GROUP BY device_id
        ORDER BY device_id;
    """,

    "Max power spike per device": """
        SELECT device_id,
               MAX(power)      AS max_power_w,
               MIN(voltage)    AS min_voltage_v,
               MAX(temperature) AS max_temp_c
        FROM telemetry_readings
        GROUP BY device_id
        ORDER BY max_power_w DESC;
    """,

    "Readings with temperature > 60°C (overheating alerts)": """
        SELECT id, timestamp, device_id, temperature, power, protocol
        FROM telemetry_readings
        WHERE temperature > 60
        ORDER BY temperature DESC
        LIMIT 20;
    """,

    "Hourly average power (time-series)": """
        SELECT DATE_TRUNC('hour', timestamp) AS hour,
               device_id,
               ROUND(AVG(power)::numeric, 2) AS avg_power_w
        FROM telemetry_readings
        GROUP BY hour, device_id
        ORDER BY hour, device_id;
    """,
}


def run_queries():
    engine = get_engine()
    with engine.connect() as conn:
        for title, sql in QUERIES.items():
            print(f"\n{'='*60}")
            print(f"  {title}")
            print('='*60)
            try:
                result = conn.execute(text(sql))
                rows = result.fetchall()
                if rows:
                    headers = result.keys()
                    col_widths = [max(len(str(h)), max(len(str(r[i])) for r in rows))
                                  for i, h in enumerate(headers)]
                    header_line = " | ".join(str(h).ljust(w) for h, w in zip(headers, col_widths))
                    print(header_line)
                    print("-" * len(header_line))
                    for row in rows:
                        print(" | ".join(str(v).ljust(w) for v, w in zip(row, col_widths)))
                else:
                    print("  (no rows returned)")
            except Exception as e:
                print(f"  ERROR: {e}")

    print("\n[queries] Done.")


if __name__ == "__main__":
    run_queries()