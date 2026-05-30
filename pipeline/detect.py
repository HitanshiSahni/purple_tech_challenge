import cv2
import uuid
import requests
from datetime import datetime, timezone
from ultralytics import YOLO
import urllib.request

# --- CONFIGURATION ---
API_URL = "http://localhost:8000/events/ingest"
STORE_ID = "STORE_BLR_002"
CAMERA_ID = "CAM_ENTRY_01"
VIDEO_PATH = "CCTV Footage/CAM 5.mp4"

# --- INITIALIZE AI MODELS ---
# We use YOLOv8 Nano for rapid dev. Can upgrade to YOLOv8m/l for final run.
print("🧠 Loading YOLOv8 Model...")
model = YOLO('yolov8n.pt') 

def generate_timestamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def emit_events(events_batch):
    """Sends a batch of events to our FastAPI backend."""
    if not events_batch:
        return
    try:
        response = requests.post(API_URL, json=events_batch)
        if response.status_code == 202:
            print(f"✅ Ingested {len(events_batch)} events")
        else:
            print(f"❌ API Error: {response.text}")
    except Exception as e:
        print(f"🚨 Connection failed: {e}")

def run_pipeline():
    cap = cv2.VideoCapture(VIDEO_PATH)
    events_batch = []
    
    # We will load actual polygon zones from store_layout.json later
    # Format: {"SKINCARE": [(x1,y1), ...], "BILLING": [(x1,y1), ...]}
    zones = {} 

    print("🎥 Starting stream processing...")
    
    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            break

        # Run YOLOv8 tracking with built-in ByteTrack
        # classes=[0] ensures we ONLY detect people
        # conf=0.35 gives us the 'Confidence calibration' points (don't silently drop everything)
        results = model.track(frame, persist=True, tracker="bytetrack.yaml", classes=[0], conf=0.35, verbose=False)
        
        if results[0].boxes.id is not None:
            boxes = results[0].boxes.xyxy.cpu().numpy()
            track_ids = results[0].boxes.id.int().cpu().tolist()
            confidences = results[0].boxes.conf.cpu().tolist()

            for box, track_id, conf in zip(boxes, track_ids, confidences):
                
                # --- AI ENGINEERING HOOK (Staff Detection) ---
                # TODO: Every X frames, crop this 'box' and send to Gemini/Claude VLM 
                # to determine if is_staff=True based on uniform. 
                is_staff = False 
                
                # --- ZONE LOGIC HOOK ---
                # TODO: Check if the center of this 'box' falls inside any polygon in 'zones'
                current_zone = None 

                # Construct the Event JSON
                # In the real script, we will track state to emit ENTRY vs ZONE_DWELL
                event = {
                    "event_id": str(uuid.uuid4()),
                    "store_id": STORE_ID,
                    "camera_id": CAMERA_ID,
                    "visitor_id": f"VIS_{track_id}", # ByteTrack handles the unique Re-ID!
                    "event_type": "ZONE_DWELL",      # Placeholder
                    "timestamp": generate_timestamp(),
                    "zone_id": current_zone,
                    "dwell_ms": 0,
                    "is_staff": is_staff,
                    "confidence": round(conf, 2),
                    "metadata": {
                        "queue_depth": None,
                        "sku_zone": current_zone,
                        "session_seq": 1
                    }
                }
                
                events_batch.append(event)
                
                # Batch send to API to avoid overwhelming it (Max 500 per instructions)
                if len(events_batch) >= 100:
                    emit_events(events_batch)
                    events_batch = []

        # Optional: Render the tracking on screen for Part E (Live Dashboard Bonus)
        annotated_frame = results[0].plot()
        cv2.imshow("Purplle Store Intelligence - Live Feed", annotated_frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    # Flush remaining events
    emit_events(events_batch)
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    run_pipeline() # Uncomment this once we have the video!
    print("🚧 Pipeline built and ready. Waiting for dataset.")