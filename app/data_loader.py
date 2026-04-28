"""Data loader utilities for reading sample data."""

import hashlib
import logging
from pathlib import Path
from typing import Optional

import pandas as pd

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent.parent / 'data'


def _normalize_transport_schema(df: pd.DataFrame) -> pd.DataFrame:
    """Map the source CSV columns into the validator's expected schema."""

    aliases = {
        'trip_id': ['trip_id', 'tripId', 'trip', 'trip_id_str'],
        'line_id': ['line_id', 'route_id', 'line', 'lineId'],
        'stop_id': ['stop_id', 'stopId', 'stop'],
        'arrival': ['arrival', 'arrival_ts', 'arrival_time', 'arrival_seconds'],
        'departure': ['departure', 'departure_ts', 'departure_time', 'departure_seconds'],
        'trip_departure': ['trip_departure', 'trip_start', 'trip_departure_ts', 'block_departure'],
        'trip_arrival': ['trip_arrival', 'trip_end', 'trip_arrival_ts', 'block_arrival'],
        'operating_day': ['operating_day', 'service_date', 'operatingDay'],
    }

    cols = {c: None for c in aliases}
    existing = set(df.columns)
    for target, opts in aliases.items():
        for opt in opts:
            if opt in existing:
                cols[target] = opt
                break

    rename_map = {v: k for k, v in cols.items() if v is not None and v != k}
    if rename_map:
        logger.info("Renaming columns: %s", rename_map)
        df = df.rename(columns=rename_map)

    for tcol in ['arrival', 'departure', 'trip_departure', 'trip_arrival']:
        if tcol in df.columns:
            df[tcol] = pd.to_numeric(df[tcol], errors='coerce')

    if 'trip_id' not in df.columns:
        trip_key_columns = [
            column
            for column in ['operating_day', 'line_id', 'trip_departure', 'trip_arrival', 'trip_direction', 'block_departure', 'block_arrival']
            if column in df.columns
        ]

        if trip_key_columns:
            trip_key_frame = df[trip_key_columns].astype(str).fillna('')

            def _build_trip_id(row: pd.Series) -> str:
                raw_key = '|'.join(row.tolist())
                digest = hashlib.sha1(raw_key.encode('utf-8')).hexdigest()[:12]
                return f"trip_{digest}"

            df['trip_id'] = trip_key_frame.apply(_build_trip_id, axis=1)
        else:
            df['trip_id'] = [f"trip_{index:08d}" for index in range(len(df))]

    return df


def load_sample_data() -> Optional[pd.DataFrame]:
    """Load sample CSV file (public_transport.csv) from data folder."""

    csv_file = DATA_DIR / 'public_transport.csv'

    if not csv_file.exists():
        logger.warning(f"CSV data not found at {csv_file}")
        return None

    try:
        df = pd.read_csv(csv_file)
        logger.info(f"Loaded CSV data: {len(df)} records")
        return _normalize_transport_schema(df)
    except Exception as e:
        logger.error(f"Failed to load CSV data: {e}")
        return None


def list_data_files() -> dict:
    """List available data files in data folder."""
    
    files = {
        'csv': [],
    }
    
    if not DATA_DIR.exists():
        return files
    
    for file in DATA_DIR.iterdir():
        if file.is_file():
            if file.suffix.lower() == '.csv':
                files['csv'].append(file.name)
    
    return files
