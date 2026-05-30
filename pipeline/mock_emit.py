import time
import uuid
import random
import requests
from datetime import datetime, timezone

# API Endpoint from our FastAPI app
API_URL = "http://localhost:8000/events/ingest"

# Constants from the store layout mentioned in the doc
STORE_ID = "STORE_BLR_002"
ZONES = ["SKINCARE", "MAKEUP", "FRAGRANCE", "HAIRCARE", "BILLING"]
CAMERAS = ["CAM_ENTRY_01", "CAM_FLOOR_01", "CAM_BILLING_01"]

def generate_timestamp():
    """Returns current UTC time in ISO-8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def create_base_event(visitor_id, event_type, camera_id, zone_id=None, dwell_ms=0, metadata=None):
    """Constructs an event matching the exact required schema."""
    if metadata is None:
        metadata = {"queue_depth": None, "sku_zone": zone_id, "session_seq": 1}
        
    return {
        "event_id": str(uuid.uuid4()),
        "store_id": STORE_ID,
        "camera_id": camera_id,
        "visitor_id": visitor_id,
        "event_type": event_type,
        "timestamp": generate_timestamp(),
        "zone_id": zone_id,
        "dwell_ms": dwell_ms,
        "is_staff": False,  # Simulating standard customers for now
        "confidence": round(random.uniform(0.85, 0.99), 2),
        "metadata": metadata
    }

def simulate_visitor_session():
    """Simulates a full end-to-end visitor journey."""
    visitor_id = f"VIS_{uuid.uuid4().hex[:6]}"
    session_events = []
    seq = 1
    
    # 1. ENTRY Event
    session_events.append(create_base_event(
        visitor_id, "ENTRY", "CAM_ENTRY_01", 
        metadata={"queue_depth": None, "sku_zone": None, "session_seq": seq}
    ))
    
    # 2. Browsing (ZONE_ENTER -> ZONE_DWELL -> ZONE_EXIT)
    zone = random.choice(ZONES[:-1]) # Pick a random product zone
    seq += 1
    
    # Enter Zone
    session_events.append(create_base_event(
        visitor_id, "ZONE_ENTER", "CAM_FLOOR_01", zone_id=zone, 
        metadata={"queue_depth": None, "sku_zone": zone, "session_seq": seq}
    ))
    
    # Dwell in Zone (Simulate 30+ seconds)
    seq += 1
    dwell_time = random.randint(30000, 120000)
    session_events.append(create_base_event(
        visitor_id, "ZONE_DWELL", "CAM_FLOOR_01", zone_id=zone, dwell_ms=dwell_time,
        metadata={"queue_depth": None, "sku_zone": zone, "session_seq": seq}
    ))
    
    # 3. EXIT Event
    seq += 1
    session_events.append(create_base_event(
        visitor_id, "EXIT", "CAM_ENTRY_01",
        metadata={"queue_depth": None, "sku_zone": None, "session_seq": seq}
    ))
    
    return session_events

def run_synthetic_stream(num_visitors=5):
    """Generates visitors and streams them to the API."""
    print(f"🚀 Starting synthetic stream for {num_visitors} visitors...")
    
    for i in range(num_visitors):
        print(f"\n🚶 Generating session for Visitor {i+1}/{num_visitors}...")
        events = simulate_visitor_session()
        
        # Send batch to the Intelligence API
        try:
            response = requests.post(API_URL, json=events)
            if response.status_code == 202:
                print(f"✅ Successfully ingested {len(events)} events for visitor {events[0]['visitor_id']}")
            else:
                print(f"❌ API Error: {response.status_code} - {response.text}")
        except requests.exceptions.ConnectionError:
            print("🚨 Connection Error! Make sure your FastAPI server is running (docker compose up).")
            break
            
        time.sleep(2) # Brief pause between visitors to simulate real-time flow

if __name__ == "__main__":
    run_synthetic_stream(10) # Change this number to pump more data