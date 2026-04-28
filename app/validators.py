from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import pandas as pd

REQUIRED_FIELDS = [
    "trip_id",
    "line_id",
    "stop_id",
    "arrival",
    "departure",
    "trip_departure",
    "trip_arrival",
    "operating_day",
]

TIME_FIELDS = ["arrival", "departure", "trip_departure", "trip_arrival"]


def _is_missing(value: Any) -> bool:
    return value is None or pd.isna(value)


def _to_int(value: Any) -> int:
    if isinstance(value, bool):
        raise ValueError("boolean is not a valid timestamp")
    return int(float(value))


def validate_transport_record(record: Dict[str, Any]) -> Tuple[bool, List[str], Dict[str, Any]]:
    errors: List[str] = []
    cleaned = dict(record)

    for field in REQUIRED_FIELDS:
        if _is_missing(cleaned.get(field)):
            errors.append(f"NULL_VALUE:{field}")

    if errors:
        return False, errors, cleaned

    for field in ["trip_id", "line_id", "stop_id", "operating_day"]:
        cleaned[field] = str(cleaned[field]).strip()
        if not cleaned[field]:
            errors.append(f"NULL_VALUE:{field}")

    for field in TIME_FIELDS:
        try:
            cleaned[field] = _to_int(cleaned[field])
        except (TypeError, ValueError):
            errors.append(f"INVALID_TYPE:{field}")

    if errors:
        return False, errors, cleaned

    if cleaned["arrival"] > cleaned["departure"]:
        errors.append("INVALID_TIME:arrival_after_departure")

    if cleaned["trip_departure"] > cleaned["trip_arrival"]:
        errors.append("INVALID_TRIP:trip_departure_after_trip_arrival")

    for field in TIME_FIELDS:
        value = cleaned[field]
        if value < 0 or value > 86400:
            errors.append(f"OUT_OF_RANGE:{field}")

    return len(errors) == 0, errors, cleaned


def validate_and_clean_data(
    df: pd.DataFrame,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    records = df.to_dict(orient="records")
    clean_records: List[Dict[str, Any]] = []
    rejected_records: List[Dict[str, Any]] = []
    seen_keys = set()

    stats = {
        "total_records": len(records),
        "clean_records": 0,
        "rejected_records": 0,
        "error_counts": {
            "NULL_VALUE": 0,
            "INVALID_TYPE": 0,
            "INVALID_TIME": 0,
            "INVALID_TRIP": 0,
            "OUT_OF_RANGE": 0,
            "DUPLICATE": 0,
        },
    }

    for record in records:
        is_valid, errors, cleaned = validate_transport_record(record)
        if not is_valid:
            primary_error = errors[0].split(":", 1)[0]
            if primary_error in stats["error_counts"]:
                stats["error_counts"][primary_error] += 1
            rejected_records.append(
                {
                    "record": cleaned,
                    "error_type": primary_error,
                    "errors": errors,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )
            continue

        duplicate_key = (cleaned["trip_id"], cleaned["stop_id"], cleaned["arrival"])
        if duplicate_key in seen_keys:
            stats["error_counts"]["DUPLICATE"] += 1
            rejected_records.append(
                {
                    "record": cleaned,
                    "error_type": "DUPLICATE",
                    "errors": ["DUPLICATE:trip_id_stop_id_arrival"],
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )
            continue

        seen_keys.add(duplicate_key)
        clean_records.append(cleaned)

    stats["clean_records"] = len(clean_records)
    stats["rejected_records"] = len(rejected_records)
    return clean_records, rejected_records, stats
