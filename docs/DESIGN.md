# System Design Architecture

The pipeline is intentionally designed to prioritize low latency, batch processing, and idempotency over complex ORM abstractions.

## Architecture Flow
1. **The Vision Layer (`pipeline/detect.py`):** Uses Ultralytics YOLOv8 combined with native ByteTrack. This avoids complex distance-matrix calculations for Re-ID and handles partial occlusions (e.g., the billing queue) natively. 
2. **The Ingestion Layer (`app/main.py`):** A FastAPI asynchronous server utilizing Pydantic for strict schema validation. Events are accepted in batches of up to 500.
3. **The Storage Layer (`app/database.py`):** A PostgreSQL database accessed via SQLAlchemy Core and `asyncpg`. To guarantee idempotency, inserts utilize a strict `ON CONFLICT DO NOTHING` constraint keyed to the UUID-v4 `event_id`.
4. **The Intelligence Layer (`app/main.py`):** Analytics endpoints do not rely on pre-calculated batch jobs. Endpoints like `/funnel` use highly optimized SQL conditional aggregations (`func.count(distinct())` with filters) to return live drop-off percentages in under 20ms.

## AI-Assisted Decisions

Throughout the development lifecycle, LLMs were utilized as sounding boards for architectural constraints:

* **Handling Idempotency:** I initially considered using Redis to cache `event_ids` for deduplication before hitting the database. I prompted an LLM to evaluate this. It agreed, suggesting a Redis TTL approach. I *overrode* the AI, realizing that introducing a Redis container was unnecessary bloat for this scale. I opted instead for a PostgreSQL unique constraint on `event_id` using SQLAlchemy's `on_conflict_do_nothing()`. It is cleaner and reduces deployment complexity.
* **Structuring the Funnel Query:** I used an LLM to help translate my raw SQL logic for the `/funnel` drop-off calculation into SQLAlchemy Core syntax. The AI suggested executing three separate database queries (one for each stage) and performing the math in Python. I *disagreed* and restructured it into a single database trip using conditional `case` and `filter` aggregates to minimize network overhead.
* **Test Case Generation:** I utilized AI heavily in the `tests/` directory to quickly generate edge-case payloads (empty stores, 100% staff clips, zero purchases) to ensure the FastAPI endpoints gracefully handled division-by-zero errors.