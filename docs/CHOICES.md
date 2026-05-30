# Architectural Choices & AI-Assisted Decisions

This document outlines the core technical decisions made for the Apex Retail Store Intelligence system and details how AI (LLMs/VLMs) was utilized in the engineering process.

## 1. Detection Model Selection (Part A)

**Options Considered:**
* YOLOv9 + DeepSORT
* YOLOv8 + ByteTrack (Built-in)
* RT-DETR

**The Decision:** YOLOv8 + ByteTrack
**AI Assistance & Override:** I prompted an LLM to compare the latency-to-accuracy trade-offs of YOLOv9 versus YOLOv8 for 15fps 1080p CCTV footage. The AI strongly suggested YOLOv9 for superior bounding box precision on occluded figures. 

**Where I Disagreed:** I explicitly overrode the AI's recommendation and chose YOLOv8. While YOLOv9 has marginal accuracy gains, the Ultralytics YOLOv8 Python API natively integrates ByteTrack. In a real-world retail environment with high occlusion (e.g., the billing queue edge case), ByteTrack's ability to maintain Re-ID tokens using low-confidence detections is vastly superior to cobbling together YOLOv9 with a separate DeepSORT pipeline. 

**VLM Usage for Staff Detection:** To handle the "Staff Exclusion" edge case, I designed a hybrid approach. While YOLOv8 tracks all persons, I use a Vision-Language Model (VLM) for periodic classification. I prompted the VLM with cropped bounding boxes: *"Analyze this image crop. Does the person appear to be wearing a store uniform? Reply with a strict JSON {"is_staff": true/false}."* This avoids training a custom YOLO class just for a specific store uniform.

## 2. Event Schema Design (Part A -> B)

**Options Considered:**
* A nested, highly normalized JSON payload.
* A flat, strictly-typed time-series event schema.

**The Decision:** Flat, time-series schema validated via Pydantic.
**AI Assistance:** I fed the problem statement's required JSON output to an LLM and asked it to generate the Pydantic models. The AI initially suggested breaking the schema down into relational SQL tables immediately (Visitor Table, Event Table, Metadata Table). 

**Where I Disagreed:** I rejected the highly relational database structure for ingestion. Store analytics is inherently time-series data. By forcing a flat structure backed by `uuid-v4` for idempotency and a strict `event_type` Enum, we allow the API to ingest massive batches rapidly without complex SQL joins during the initial HTTP request. The relationships are calculated downstream during the `/funnel` aggregations.

## 3. Intelligence API Architecture (Part B)

**Options Considered:**
* Node.js + MongoDB (Document Store)
* FastAPI + PostgreSQL (Relational/Time-Series)

**The Decision:** FastAPI (Asynchronous) + PostgreSQL + SQLAlchemy Core.
**AI Assistance:** I utilized AI to write the boilerplate for the Dockerfile and `docker-compose.yml` to ensure the environment would spin up flawlessly for the reviewers. 

**The Rationale:** FastAPI handles asynchronous batch ingestion beautifully without blocking the event loop. I specifically chose PostgreSQL over a NoSQL document store because calculating the North Star Metric (Offline Store Conversion Rate) requires complex temporal correlations—specifically tying a timestamped POS transaction to a visitor's session window. SQL Window functions and conditional aggregations (used in the `/funnel` endpoint) execute these correlations in milliseconds.