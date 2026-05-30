from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum
from datetime import datetime

class EventType(str, Enum):
    ENTRY = "ENTRY"
    EXIT = "EXIT"
    ZONE_ENTER = "ZONE_ENTER"
    ZONE_EXIT = "ZONE_EXIT"
    ZONE_DWELL = "ZONE_DWELL"
    BILLING_QUEUE_JOIN = "BILLING_QUEUE_JOIN"
    BILLING_QUEUE_ABANDON = "BILLING_QUEUE_ABANDON"
    REENTRY = "REENTRY"

class EventMetadata(BaseModel):
    queue_depth: Optional[int] = Field(None, description="Populated for BILLING_QUEUE_JOIN")
    sku_zone: Optional[str] = Field(None, description="Zone label from store_layout.json")
    session_seq: int = Field(..., description="Ordinal position of this event in visitor session")

class StoreEvent(BaseModel):
    event_id: str = Field(..., description="Globally unique UUID-v4")
    store_id: str
    camera_id: str
    visitor_id: str = Field(..., description="Re-ID token - unique per visit session")
    event_type: EventType
    timestamp: datetime = Field(..., description="ISO-8601 UTC")
    zone_id: Optional[str] = Field(None, description="Null for ENTRY/EXIT events")
    dwell_ms: int = Field(0, description="Duration; 0 for instantaneous events")
    is_staff: bool = Field(False, description="Model classification for staff")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Detection confidence")
    metadata: EventMetadata