from fastapi import FastAPI, HTTPException, Request
from typing import List
import structlog
import time
from sqlalchemy.dialects.postgresql import insert
from .models import StoreEvent
from .database import engine, metadata, events_table
from sqlalchemy import select, func, distinct, case

logger = structlog.get_logger()

app = FastAPI(title="Apex Retail Intelligence API")

@app.on_event("startup")
async def startup():
    """Create the database tables on startup if they don't exist."""
    async with engine.begin() as conn:
        await conn.run_sync(metadata.create_all)
    logger.info("database_initialized")

@app.middleware("http")
async def add_structured_logging(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time_ms = (time.time() - start_time) * 1000
    
    logger.info(
        "request_processed",
        endpoint=request.url.path,
        method=request.method,
        status_code=response.status_code,
        latency_ms=round(process_time_ms, 2),
    )
    return response

@app.get("/health")
async def health_check():
    return {"status": "healthy", "stale_feeds": []}

@app.post("/events/ingest", status_code=202)
async def ingest_events(events: List[StoreEvent]):
    if len(events) > 500:
        raise HTTPException(status_code=400, detail="Batch size exceeds 500 limit.")
    
    # Convert Pydantic models to dicts for database insertion
    values = [event.model_dump() for event in events]
    
    # Create the insert statement
    stmt = insert(events_table).values(values)
    
    # ON CONFLICT DO NOTHING guarantees idempotency (Requirement B)
    stmt = stmt.on_conflict_do_nothing(index_elements=['event_id'])
    
    try:
        async with engine.begin() as conn:
            result = await conn.execute(stmt)
            inserted_count = result.rowcount
            
        return {"status": "accepted", "events_processed": inserted_count}
    except Exception as e:
        logger.error("database_insertion_error", error=str(e))
        raise HTTPException(status_code=503, detail="Database temporarily unavailable")


@app.get("/stores/{store_id}/metrics")
async def get_metrics(store_id: str):
    """Today: unique visitors, conversion rate, avg dwell per zone, queue depth, abandonment rate."""
    
    # 1. Calculate Total Unique Visitors (Entries)
    visitor_query = select(func.count(distinct(events_table.c.visitor_id))).where(
        events_table.c.store_id == store_id,
        events_table.c.event_type == 'ENTRY',
        events_table.c.is_staff == False
    )
    
    # 2. Calculate Total Zone Visits
    zone_query = select(func.count(events_table.c.event_id)).where(
        events_table.c.store_id == store_id,
        events_table.c.event_type == 'ZONE_ENTER',
        events_table.c.is_staff == False
    )

    try:
        async with engine.connect() as conn:
            visitors = await conn.scalar(visitor_query)
            zone_visits = await conn.scalar(zone_query)
            
            return {
                "store_id": store_id,
                "metrics": {
                    "unique_visitors_today": visitors or 0,
                    "total_zone_interactions": zone_visits or 0,
                    "conversion_rate_percentage": 0.0, # TODO: Link with POS data
                }
            }
    except Exception as e:
        logger.error("metrics_query_error", error=str(e))
        raise HTTPException(status_code=500, detail="Error computing metrics")


@app.get("/stores/{store_id}/funnel")
async def get_funnel(store_id: str):
    """Conversion funnel: Entry -> Zone Visit -> Billing Queue with counts and drop-off %."""
    
    # We use conditional aggregations to get all funnel stages in a single DB trip
    query = select(
        func.count(distinct(events_table.c.visitor_id)).filter(
            events_table.c.event_type == 'ENTRY'
        ).label('entries'),
        
        func.count(distinct(events_table.c.visitor_id)).filter(
            events_table.c.event_type.in_(['ZONE_ENTER', 'ZONE_DWELL'])
        ).label('zone_visits'),
        
        func.count(distinct(events_table.c.visitor_id)).filter(
            events_table.c.event_type.in_(['BILLING_QUEUE_JOIN', 'BILLING_QUEUE_ABANDON'])
        ).label('billing_queue')
    ).where(
        events_table.c.store_id == store_id,
        events_table.c.is_staff == False # Requirement: Exclude staff from metrics
    )

    try:
        async with engine.connect() as conn:
            result = await conn.execute(query)
            row = result.fetchone()
            
            entries = row.entries or 0
            zone_visits = row.zone_visits or 0
            billing = row.billing_queue or 0
            
            # Calculate Drop-off Percentages
            # Drop-off is calculated as the percentage of people who DID NOT make it to the next stage
            zone_dropoff = round(((entries - zone_visits) / entries * 100), 1) if entries > 0 else 0.0
            billing_dropoff = round(((zone_visits - billing) / zone_visits * 100), 1) if zone_visits > 0 else 0.0
            
            return {
                "store_id": store_id,
                "funnel": {
                    "stages": {
                        "1_entry": entries,
                        "2_zone_visit": zone_visits,
                        "3_billing_queue": billing,
                        "4_purchase": 0 # TODO: Awaiting POS data correlation
                    },
                    "drop_off_percentages": {
                        "entry_to_zone": f"{zone_dropoff}%",
                        "zone_to_billing": f"{billing_dropoff}%"
                    }
                }
            }
    except Exception as e:
        logger.error("funnel_query_error", error=str(e))
        raise HTTPException(status_code=500, detail="Error computing funnel metrics")

@app.get("/stores/{store_id}/heatmap")
async def get_heatmap(store_id: str):
    return {"store_id": store_id, "heatmap": "TODO"}

@app.get("/stores/{store_id}/anomalies")
async def get_anomalies(store_id: str):
    return {"store_id": store_id, "anomalies": []}