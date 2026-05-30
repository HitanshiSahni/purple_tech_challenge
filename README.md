# Apex Retail - Store Intelligence API

An end-to-end computer vision and real-time analytics pipeline built for the Purplle Engineering Challenge.

## Quickstart (The 5 Commands)
Ensure Docker and Docker Compose are installed on your machine.

1. **Clone the repository:**
   `git clone <your-repo-link>`
2. **Navigate into the directory:**
   `cd purple`
3. **Spin up the Intelligence API & Database:**
   `docker compose up --build -d`
4. **Install the Vision Pipeline dependencies locally:**
   `pip install -r requirements.txt` (or specifically `pip install ultralytics opencv-python requests`)
5. **Run the Detection Engine against the clips:**
   `python pipeline/detect.py`

*(Note: The detection script is pre-configured to batch events and stream them directly to the local API at `http://localhost:8000/events/ingest`).*

## API Endpoints Overview
Once the Docker containers are running, you can view the live Swagger documentation at:
`http://localhost:8000/docs`

* `GET /health` - Service status and stale feed detection.
* `POST /events/ingest` - Idempotent, batch-optimized ingestion endpoint.
* `GET /stores/{id}/metrics` - Real-time unique visitor and zone interaction aggregations.
* `GET /stores/{id}/funnel` - Cross-stage drop-off calculations (Entry -> Zone -> Billing).