"""
database.py
-----------
PostgreSQL schema definition and connection management using SQLAlchemy.

Schema
------
Table: telemetry_readings
  id              SERIAL PRIMARY KEY
  timestamp       TIMESTAMPTZ NOT NULL
  device_id       VARCHAR(32) NOT NULL
  voltage         NUMERIC(8,3)   — volts
  current         NUMERIC(8,3)   — amperes
  power           NUMERIC(10,2)  — watts
  power_factor    NUMERIC(6,4)
  frequency       NUMERIC(7,3)   — hertz
  temperature     NUMERIC(6,2)   — celsius
  protocol        VARCHAR(16)    — 'MQTT' | 'Modbus'
  created_at      TIMESTAMPTZ DEFAULT NOW()

Index: idx_telemetry_device_time  ON (device_id, timestamp DESC)
"""

import os
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Numeric,
    DateTime,
    Index,
    text,
)
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

Base = declarative_base()


class TelemetryReading(Base):
    __tablename__ = "telemetry_readings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    device_id = Column(String(32), nullable=False)
    voltage = Column(Numeric(8, 3))
    current = Column(Numeric(8, 3))
    power = Column(Numeric(10, 2))
    power_factor = Column(Numeric(6, 4))
    frequency = Column(Numeric(7, 3))
    temperature = Column(Numeric(6, 2))
    protocol = Column(String(16))
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    __table_args__ = (
        Index("idx_telemetry_device_time", "device_id", "timestamp"),
    )

    def __repr__(self):
        return (
            f"<TelemetryReading device={self.device_id} "
            f"ts={self.timestamp} power={self.power}W>"
        )


def get_engine():
    url = (
        f"postgresql+psycopg2://{os.getenv('DB_USER', 'postgres')}:"
        f"{os.getenv('DB_PASSWORD', 'password')}@"
        f"{os.getenv('DB_HOST', 'localhost')}:"
        f"{os.getenv('DB_PORT', '5432')}/"
        f"{os.getenv('DB_NAME', 'iot_telemetry')}"
    )
    return create_engine(url, pool_pre_ping=True, echo=False)


def get_session():
    engine = get_engine()
    Session = sessionmaker(bind=engine)
    return Session()


def init_db():
    """Create all tables if they don't exist."""
    engine = get_engine()
    Base.metadata.create_all(engine)
    print("[db] Schema initialised — table 'telemetry_readings' ready.")


def insert_reading(session, data: dict, protocol: str):
    """Insert a single telemetry record."""
    record = TelemetryReading(
        timestamp=data.get("timestamp", datetime.utcnow()),
        device_id=data["device_id"],
        voltage=data.get("voltage"),
        current=data.get("current"),
        power=data.get("power"),
        power_factor=data.get("power_factor"),
        frequency=data.get("frequency"),
        temperature=data.get("temperature"),
        protocol=protocol,
    )
    session.add(record)
    session.commit()
    return record


if __name__ == "__main__":
    init_db()