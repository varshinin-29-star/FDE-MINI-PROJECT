"""Clean transport data and build the SQLite project database."""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
REQUIRED_COLUMNS = {
    "operating_day",
    "line_id",
    "stop_id",
    "block_departure",
    "block_arrival",
    "trip_departure",
    "trip_arrival",
    "trip_stop_sum",
    "pattern_index",
    "pattern_departure_index",
    "pattern_end_index",
    "arrival",
    "departure",
    "stop_id_departure",
    "stop_id_end",
    "stop_position",
    "trip_direction",
    "vehicle_seats",
    "passengers",
}


def build_summaries(connection: sqlite3.Connection) -> None:
    """Create compact aggregate tables used by the dashboard."""
    statements = (
        """
        CREATE TABLE daily_summary AS
        SELECT operating_date,
               COUNT(*) AS observation_count,
               AVG(passengers) AS avg_passengers,
               AVG(load_factor_pct) AS avg_load_pct,
               SUM(passenger_outlier) AS flagged_outliers,
               SUM(capacity_exceeded) AS capacity_exceedances
        FROM transport_records
        GROUP BY operating_date
        """,
        """
        CREATE TABLE monthly_summary AS
        SELECT substr(operating_date, 1, 7) AS operating_month,
               SUM(observation_count) AS observation_count,
               SUM(avg_passengers * observation_count)
                   / SUM(observation_count) AS avg_passengers,
               SUM(avg_load_pct * observation_count)
                   / SUM(observation_count) AS avg_load_pct
        FROM daily_summary
        GROUP BY operating_month
        ORDER BY operating_month
        """,
        """
        CREATE TABLE hourly_summary AS
        SELECT operating_hour,
               COUNT(*) AS observation_count,
               AVG(passengers) AS avg_passengers,
               AVG(load_factor_pct) AS avg_load_pct
        FROM transport_records
        GROUP BY operating_hour
        """,
        """
        CREATE TABLE line_summary AS
        SELECT line_id,
               COUNT(*) AS observation_count,
               AVG(passengers) AS avg_passengers,
               AVG(load_factor_pct) AS avg_load_pct
        FROM transport_records
        GROUP BY line_id
        """,
        """
        CREATE TABLE stop_summary AS
        SELECT stop_id,
               COUNT(*) AS observation_count,
               AVG(passengers) AS avg_passengers
        FROM transport_records
        GROUP BY stop_id
        """,
        """
        CREATE TABLE direction_summary AS
        SELECT trip_direction,
               COUNT(*) AS observation_count,
               AVG(passengers) AS avg_passengers,
               AVG(load_factor_pct) AS avg_load_pct
        FROM transport_records
        GROUP BY trip_direction
        """,
    )
    for statement in statements:
        connection.execute(statement)

    for statement in (
        "CREATE INDEX idx_transport_operating_date "
        "ON transport_records(operating_date)",
        "CREATE INDEX idx_transport_hour ON transport_records(operating_hour)",
        "CREATE INDEX idx_transport_line ON transport_records(line_id)",
        "CREATE INDEX idx_transport_stop ON transport_records(stop_id)",
        "CREATE INDEX idx_transport_direction "
        "ON transport_records(trip_direction)",
    ):
        connection.execute(statement)


def clean_data(source: Path, database: Path) -> dict[str, int | float]:
    if not source.is_file():
        raise FileNotFoundError(f"Dataset not found: {source}")

    print(f"Loading source dataset: {source}", flush=True)
    frame = pd.read_parquet(source)
    print(f"Loaded {len(frame):,} rows", flush=True)
    missing_columns = REQUIRED_COLUMNS.difference(frame.columns)
    if missing_columns:
        raise ValueError(
            f"Dataset is missing required columns: {sorted(missing_columns)}"
        )

    original_rows = len(frame)
    frame = frame.replace([np.inf, -np.inf], np.nan)

    parsed_days = pd.to_datetime(
        frame["operating_day"],
        format="%d.%m.%y %H:%M:%S",
        errors="coerce",
    )
    invalid_days = int(parsed_days.isna().sum())
    if invalid_days:
        raise ValueError(f"Found {invalid_days} invalid operating_day values.")

    frame["operating_day"] = parsed_days.dt.strftime("%Y-%m-%d %H:%M:%S")
    frame["operating_date"] = parsed_days.dt.strftime("%Y-%m-%d")

    # A zero-seat vehicle cannot have a meaningful load factor, so treat its
    # capacity as missing before median imputation.
    invalid_capacities = int((frame["vehicle_seats"] <= 0).sum())
    frame.loc[frame["vehicle_seats"] <= 0, "vehicle_seats"] = np.nan
    invalid_passengers = int((frame["passengers"] < 0).sum())
    frame.loc[frame["passengers"] < 0, "passengers"] = np.nan

    duplicate_rows = int(frame.duplicated().sum())
    frame = frame.drop_duplicates().copy()

    numeric_columns = frame.select_dtypes(include="number").columns
    imputed_values = 0
    for column in numeric_columns:
        missing_count = int(frame[column].isna().sum())
        if missing_count:
            median = frame[column].median()
            if pd.isna(median):
                raise ValueError(
                    f"Cannot impute {column}: no valid numeric values."
                )
            frame[column] = frame[column].fillna(median)
            imputed_values += missing_count

    q1 = float(frame["passengers"].quantile(0.25))
    q3 = float(frame["passengers"].quantile(0.75))
    outlier_fence = q3 + 1.5 * (q3 - q1)
    frame["passenger_outlier"] = (
        frame["passengers"] > outlier_fence
    ).astype("int8")
    frame["operating_hour"] = (
        (frame["departure"].astype("int64") % 86400) // 3600
    ).astype("int8")

    invalid_hours = int(
        (
            (frame["operating_hour"] < 0)
            | (frame["operating_hour"] > 23)
        ).sum()
    )
    invalid_dates = int(parsed_days.isna().sum())
    if invalid_hours or invalid_dates:
        raise ValueError(
            "Invalid derived values: "
            f"{invalid_dates} dates and {invalid_hours} operating hours."
        )

    frame["load_factor_pct"] = (
        frame["passengers"] / frame["vehicle_seats"] * 100
    ).astype("float32")
    frame["capacity_exceeded"] = (
        frame["passengers"] > frame["vehicle_seats"]
    ).astype("int8")

    remaining_missing = int(frame.isna().sum().sum())
    invalid_passenger_rows = int((frame["passengers"] < 0).sum())
    invalid_seat_rows = int((frame["vehicle_seats"] <= 0).sum())
    nonfinite_loads = int(
        (~np.isfinite(frame["load_factor_pct"].to_numpy())).sum()
    )
    if (
        remaining_missing
        or invalid_passenger_rows
        or invalid_seat_rows
        or nonfinite_loads
    ):
        raise ValueError(
            "Cleaned data validation failed: "
            f"missing={remaining_missing}, "
            f"negative_passengers={invalid_passenger_rows}, "
            f"invalid_seats={invalid_seat_rows}, "
            f"nonfinite_loads={nonfinite_loads}"
        )

    database.parent.mkdir(parents=True, exist_ok=True)
    temporary_database = database.with_name(
        f"{database.stem}.tmp{database.suffix}"
    )
    for path in (
        temporary_database,
        Path(f"{temporary_database}-wal"),
        Path(f"{temporary_database}-shm"),
    ):
        if path.exists():
            path.unlink()

    connection = sqlite3.connect(temporary_database)
    try:
        connection.execute("PRAGMA journal_mode = DELETE")
        connection.execute("PRAGMA synchronous = NORMAL")
        connection.execute("PRAGMA temp_store = FILE")
        connection.execute("PRAGMA busy_timeout = 30000")

        batch_size = 100_000
        for start in range(0, len(frame), batch_size):
            batch = frame.iloc[start:start + batch_size]
            batch.to_sql(
                "transport_records",
                connection,
                if_exists="replace" if start == 0 else "append",
                index=False,
                chunksize=10_000,
            )
            connection.commit()
            print(
                f"Inserted {min(start + len(batch), len(frame)):,} / "
                f"{len(frame):,} records",
                flush=True,
            )

        build_summaries(connection)
        metadata = {
            "source_rows": original_rows,
            "cleaned_rows": len(frame),
            "duplicate_rows_removed": duplicate_rows,
            "invalid_capacities_imputed": invalid_capacities,
            "negative_passengers_imputed": invalid_passengers,
            "missing_numeric_values_imputed": imputed_values,
            "passenger_outlier_fence": outlier_fence,
            "passenger_outliers_flagged": int(
                frame["passenger_outlier"].sum()
            ),
            "capacity_exceedances": int(frame["capacity_exceeded"].sum()),
            "operating_days": int(frame["operating_date"].nunique()),
            "active_lines": int(frame["line_id"].nunique()),
        }
        connection.execute(
            "CREATE TABLE project_metadata "
            "(metric TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        connection.executemany(
            "INSERT INTO project_metadata(metric, value) VALUES (?, ?)",
            [(key, str(value)) for key, value in metadata.items()],
        )
        connection.commit()
    finally:
        connection.close()

    cleaned_csv = database.with_name("cleaned_transport.csv")
    temporary_csv = database.with_name("cleaned_transport.tmp.csv")
    frame.to_csv(temporary_csv, index=False)
    os.replace(temporary_csv, cleaned_csv)

    for sidecar in (
        Path(f"{database}-wal"),
        Path(f"{database}-shm"),
    ):
        if sidecar.exists():
            sidecar.unlink()
    os.replace(temporary_database, database)
    print(f"SQLite database created: {database}", flush=True)

    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=ROOT / "public_transport.parquet",
    )
    parser.add_argument("--database", type=Path, default=ROOT / "transport.db")
    args = parser.parse_args()

    try:
        metadata = clean_data(args.input, args.database)
    except (FileNotFoundError, ValueError, sqlite3.Error, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print("\nCleaning summary")
    for metric, value in metadata.items():
        print(f"{metric}: {value}")
    print(f"\nSQLite database created: {args.database}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
