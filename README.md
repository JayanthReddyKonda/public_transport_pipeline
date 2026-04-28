# Automated Data Engineering Pipeline for Public Transport

This project is intentionally simple and focused on your problem statement.

It does four things:

1. Ingests public transport data from CSV.
2. Validates and cleans records.
3. Stores clean and rejected records in MongoDB.
4. Runs basic analytics with MongoDB aggregations.

## Final Dataset Selection

Primary dataset:

- <https://www.kaggle.com/datasets/ifuurh/public-transportation-passenger-counts>

Why this dataset fits:

- Stop-level transport data
- Time fields for sequence checks and peak-hour analysis
- Structured rows that suit validation + cleaning pipelines

## Other Aligned Data Sources

Use these as backup or extension sources:

1. GTFS feeds directory: <https://gtfs.org/community/>
2. UK transport open data: <https://data.gov.uk/>
3. US transport open data: <https://www.transportation.gov/data>
4. EU open data portal: <https://data.europa.eu/>
5. OpenStreetMap transit context: <https://www.openstreetmap.org/>

## Simple Architecture

CSV -> FastAPI /ingest -> Validation -> Clean + Rejected -> MongoDB -> Aggregation APIs

## Validation Rules

1. Null check for required fields
2. Duplicate check by (trip_id, stop_id, arrival)
3. Time check arrival <= departure
4. Trip check trip_departure <= trip_arrival
5. Range check 0 <= time <= 86400

## MongoDB Collections

1. transport_clean
2. transport_rejected

## API Endpoints

1. GET /health
2. POST /ingest
3. GET /peak-hours
4. GET /route-utilization
5. GET /avg-trip-duration

## Minimal Project Structure

1. main.py
2. app/db.py
3. app/validators.py
4. app/routes.py
5. tests/test_validators.py

## Quick Start (Local)

1. Install uv.
2. Sync dependencies with uv.
3. Start MongoDB.
4. Run FastAPI with uv.

Commands:

1. uv sync
2. uv run uvicorn main:app --reload

Set environment variables if needed:

1. MONGODB_URL (default: mongodb://localhost:27017)
2. MONGODB_DATABASE (default: transport_db)

## Quick Start (Docker)

Mongo image used:

- mongodb/mongodb-community-server:8.2.7-ubuntu2204-slim

1. docker compose up --build

API will be available at:

- <http://localhost:8000>
- Swagger docs: <http://localhost:8000/docs>

## Ingest Example

Use Swagger UI at /docs and upload a CSV file to POST /ingest.

Response includes:

1. Total records
2. Clean inserted
3. Rejected inserted
4. Rejected percentage
5. Quality report with error counts

## Simple Testing

Run:

1. uv run pytest

Current tests validate:

1. Duplicate rejection
2. Invalid time rejection
3. Out-of-range rejection
4. Clean record retention
