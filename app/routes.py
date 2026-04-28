from io import BytesIO
from typing import Any, Dict

import pandas as pd
from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse

from app.data_loader import list_data_files
from app.ingestion import ingest_csv_into_database
from app.validators import validate_and_clean_data
from app.visuals import (
    generate_daily_volume_chart,
    generate_duration_distribution_chart,
    generate_dashboard_html,
    generate_error_distribution_chart,
    generate_peak_hours_chart,
    generate_quality_metrics_chart,
    generate_top_stops_chart,
    generate_route_utilization_chart,
)

router = APIRouter(tags=["pipeline"])


def _read_dataframe(upload: UploadFile) -> pd.DataFrame:
    filename = (upload.filename or "").lower()
    raw = upload.file.read()

    if filename.endswith(".csv"):
        return pd.read_csv(BytesIO(raw))

    raise HTTPException(status_code=400, detail="Upload a .csv file")


@router.get("/health")
async def health() -> Dict[str, str]:
    return {"status": "ok"}


@router.get("/data-files")
async def data_files() -> Dict[str, Any]:
    """List available data files in data folder."""
    files = list_data_files()
    return {
        "available_files": files,
        "usage": {
            "csv": "Loaded automatically at server startup from data/public_transport.csv, or POST /ingest to upload CSV files"
        },
        "notes": "CSV is auto-loaded on startup when the database is empty. Use /load-sample-data to reload it manually."
    }


@router.post("/load-sample-data")
async def load_sample_data_endpoint(request: Request, sample: int | None = None) -> Dict[str, Any]:
    """Reload sample data from public_transport.csv file in data folder for analytics.

    Optional query param `sample` limits how many rows to validate/insert (useful for testing).
    """
    result = await ingest_csv_into_database(request.app.state.db, sample_rows=sample)
    if not result.get("loaded"):
        raise HTTPException(status_code=404, detail="public_transport.csv file not found in data folder")

    result["status"] = "loaded"
    result["message"] = "CSV data loaded successfully! Visit /dashboard for analytics."
    return result


@router.post("/ingest")
async def ingest(request: Request, file: UploadFile = File(...)) -> Dict[str, Any]:
    """Ingest data from CSV file upload."""
    try:
        df = _read_dataframe(file)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {exc}") from exc

    clean_records, rejected_records, stats = validate_and_clean_data(df)

    db = request.app.state.db
    inserted_clean = await db.insert_clean_records(clean_records)
    inserted_rejected = await db.insert_rejected_records(rejected_records)

    total = stats["total_records"]
    rejected_pct = (inserted_rejected / total * 100) if total else 0

    return {
        "total_records": total,
        "clean_inserted": inserted_clean,
        "rejected_inserted": inserted_rejected,
        "rejected_percentage": round(rejected_pct, 2),
        "quality_report": stats,
        "message": "Data ingested successfully! Includes both valid and rejected records. Visit /dashboard for analytics."
    }


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request) -> str:
    """Get interactive analytics dashboard with visualizations."""
    db = request.app.state.db
    
    peak_hours = await db.get_peak_hours()
    route_util = await db.get_route_utilization()
    top_stops = await db.get_top_stops()
    daily_volume = await db.get_daily_volume()
    duration_distribution = await db.get_duration_distribution()
    
    # Get stats from database
    clean_count = await db.clean_collection.count_documents({})
    rejected_count = await db.rejected_collection.count_documents({})
    
    stats = {
        "total_records": clean_count + rejected_count,
        "clean_records": clean_count,
        "rejected_records": rejected_count,
        "error_counts": {
            "NULL_VALUE": 0,
            "INVALID_TYPE": 0,
            "INVALID_TIME": 0,
            "INVALID_TRIP": 0,
            "OUT_OF_RANGE": 0,
            "DUPLICATE": 0
        }
    }
    
    return generate_dashboard_html(stats, peak_hours, route_util, top_stops, daily_volume, duration_distribution)


@router.get("/visualizations/quality-metrics", response_class=HTMLResponse)
async def quality_metrics_viz(request: Request) -> str:
    """Get quality metrics visualization."""
    db = request.app.state.db
    
    clean_count = await db.clean_collection.count_documents({})
    rejected_count = await db.rejected_collection.count_documents({})
    
    stats = {
        "total_records": clean_count + rejected_count,
        "clean_records": clean_count,
        "rejected_records": rejected_count,
    }
    
    return generate_quality_metrics_chart(stats)


@router.get("/visualizations/top-stops", response_class=HTMLResponse)
async def top_stops_viz(request: Request) -> str:
    """Get top stops visualization."""
    data = await request.app.state.db.get_top_stops()
    return generate_top_stops_chart(data)


@router.get("/visualizations/daily-volume", response_class=HTMLResponse)
async def daily_volume_viz(request: Request) -> str:
    """Get daily volume visualization."""
    data = await request.app.state.db.get_daily_volume()
    return generate_daily_volume_chart(data)


@router.get("/visualizations/trip-duration", response_class=HTMLResponse)
async def trip_duration_viz(request: Request) -> str:
    """Get trip duration distribution visualization."""
    data = await request.app.state.db.get_duration_distribution()
    return generate_duration_distribution_chart(data)


@router.get("/visualizations/peak-hours", response_class=HTMLResponse)
async def peak_hours_viz(request: Request) -> str:
    """Get peak hours visualization."""
    data = await request.app.state.db.get_peak_hours()
    return generate_peak_hours_chart(data)


@router.get("/visualizations/route-utilization", response_class=HTMLResponse)
async def route_utilization_viz(request: Request) -> str:
    """Get route utilization visualization."""
    data = await request.app.state.db.get_route_utilization()
    return generate_route_utilization_chart(data)


@router.get("/visualizations/error-distribution", response_class=HTMLResponse)
async def error_distribution_viz(request: Request) -> str:
    """Get error distribution visualization."""
    db = request.app.state.db
    rejected_records = await db.rejected_collection.find({}).to_list(length=None)
    
    error_counts = {
        "NULL_VALUE": 0,
        "INVALID_TYPE": 0,
        "INVALID_TIME": 0,
        "INVALID_TRIP": 0,
        "OUT_OF_RANGE": 0,
        "DUPLICATE": 0
    }
    
    for record in rejected_records:
        if "error_type" in record:
            error_type = record["error_type"]
            if error_type in error_counts:
                error_counts[error_type] += 1
    
    stats = {"error_counts": error_counts}
    return generate_error_distribution_chart(stats)


@router.get("/peak-hours")
async def peak_hours(request: Request) -> Dict[str, Any]:
    """Get peak hours analytics data."""
    data = await request.app.state.db.get_peak_hours()
    return {"peak_hours": data}


@router.get("/route-utilization")
async def route_utilization(request: Request) -> Dict[str, Any]:
    """Get route utilization analytics data."""
    data = await request.app.state.db.get_route_utilization()
    return {"route_utilization": data}


@router.get("/avg-trip-duration")
async def avg_trip_duration(request: Request) -> Dict[str, Any]:
    """Get average trip duration analytics data."""
    data = await request.app.state.db.get_avg_trip_duration()
    return data
