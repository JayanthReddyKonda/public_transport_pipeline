import pandas as pd

from app.validators import validate_and_clean_data


def test_validate_and_clean_data_filters_bad_rows_and_duplicates():
    df = pd.DataFrame(
        [
            {
                "trip_id": "T1",
                "line_id": "L1",
                "stop_id": "S1",
                "arrival": 3600,
                "departure": 3650,
                "trip_departure": 3000,
                "trip_arrival": 7000,
                "operating_day": "2024-01-01",
            },
            {
                "trip_id": "T1",
                "line_id": "L1",
                "stop_id": "S1",
                "arrival": 3600,
                "departure": 3650,
                "trip_departure": 3000,
                "trip_arrival": 7000,
                "operating_day": "2024-01-01",
            },
            {
                "trip_id": "T2",
                "line_id": "L2",
                "stop_id": "S2",
                "arrival": 5000,
                "departure": 4900,
                "trip_departure": 4000,
                "trip_arrival": 6000,
                "operating_day": "2024-01-01",
            },
            {
                "trip_id": "T3",
                "line_id": "L3",
                "stop_id": "S3",
                "arrival": 90000,
                "departure": 91000,
                "trip_departure": 85000,
                "trip_arrival": 92000,
                "operating_day": "2024-01-01",
            },
        ]
    )

    clean_records, rejected_records, stats = validate_and_clean_data(df)

    assert len(clean_records) == 1
    assert len(rejected_records) == 3
    assert stats["error_counts"]["DUPLICATE"] == 1
    assert stats["error_counts"]["INVALID_TIME"] == 1
    assert stats["error_counts"]["OUT_OF_RANGE"] == 1