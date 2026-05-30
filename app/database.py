import os
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import MetaData, Table, Column, String, Integer, Boolean, Float, DateTime, JSON

# Fetch DB URL from docker-compose environment
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql+asyncpg://user:password@db:5432/store_intelligence"
)

# Async engine for high-throughput, non-blocking inserts
engine = create_async_engine(DATABASE_URL, echo=False, pool_size=20, max_overflow=10)
metadata = MetaData()

# Define the exact schema from the Purplle prompt
events_table = Table(
    "store_events",
    metadata,
    Column("event_id", String, primary_key=True),
    Column("store_id", String, index=True, nullable=False),
    Column("camera_id", String, nullable=False),
    Column("visitor_id", String, index=True, nullable=False),
    Column("event_type", String, nullable=False),
    Column("timestamp", DateTime(timezone=True), nullable=False),
    Column("zone_id", String, nullable=True),
    Column("dwell_ms", Integer, default=0),
    Column("is_staff", Boolean, default=False),
    Column("confidence", Float, nullable=False),
    Column("metadata", JSON, nullable=False)
)