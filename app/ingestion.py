"""Shared ingestion helpers for startup and API endpoints."""

import logging
from typing import Any, Dict

from app.data_loader import load_sample_data
from app.validators import validate_and_clean_data

logger = logging.getLogger(__name__)


async def ingest_csv_into_database(db: Any, sample_rows: int | None = None) -> Dict[str, Any]:
    """Load the bundled CSV file, validate it, and write it to MongoDB."""
    df = load_sample_data()
    if df is None:
        return {"loaded": False, "reason": "csv_missing"}

    # support sampling to avoid loading huge CSV fully at startup
    if sample_rows is not None and len(df) > sample_rows:
        df = df.head(sample_rows)

    clean_records, rejected_records, stats = validate_and_clean_data(df)

    inserted_clean = await db.insert_clean_records(clean_records)
    inserted_rejected = await db.insert_rejected_records(rejected_records)

    total = stats["total_records"]
    rejected_pct = (inserted_rejected / total * 100) if total else 0

    result = {
        "loaded": True,
        "source": "public_transport.csv",
        "total_records": total,
        "clean_inserted": inserted_clean,
        "rejected_inserted": inserted_rejected,
        "rejected_percentage": round(rejected_pct, 2),
        "quality_report": stats,
    }
    logger.info("Loaded CSV into MongoDB: %s", result)
    return result


async def seed_csv_if_empty(db: Any, sample_rows: int | None = None) -> Dict[str, Any]:
    """Load the CSV file at startup only when the database is empty."""
    if await db.has_any_data():
        return {"loaded": False, "reason": "database_already_seeded"}
    return await ingest_csv_into_database(db, sample_rows=sample_rows)