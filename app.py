"""Flask dashboard for the public transportation analysis project."""

from __future__ import annotations

import os
import sqlite3
import csv
import io
from datetime import date
from pathlib import Path
from typing import Any

from flask import Flask, Response, jsonify, render_template, request


ROOT = Path(__file__).resolve().parent
DATABASE = Path(os.environ.get("DATABASE_PATH", str(ROOT / "transport.db")))
app = Flask(__name__)


def query_one(sql: str, parameters: tuple[Any, ...] = ()) -> sqlite3.Row:
    connection = sqlite3.connect(DATABASE)
    try:
        connection.row_factory = sqlite3.Row
        row = connection.execute(sql, parameters).fetchone()
    finally:
        connection.close()
    if row is None:
        raise RuntimeError("The project database returned no result.")
    return row


def query_all(
    sql: str,
    parameters: tuple[Any, ...] = (),
) -> list[dict[str, Any]]:
    connection = sqlite3.connect(DATABASE)
    try:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(sql, parameters).fetchall()
    finally:
        connection.close()
    return [dict(row) for row in rows]


def dashboard_data(filters: dict[str, Any] | None = None) -> dict[str, Any]:
    date_limits = query_one(
        "SELECT MIN(operating_date) AS first_day, "
        "MAX(operating_date) AS last_day FROM daily_summary"
    )
    filters = filters or {}
    date_from = filters.get("date_from") or date_limits["first_day"]
    date_to = filters.get("date_to") or date_limits["last_day"]
    line_id = filters.get("line_id")
    stop_id = filters.get("stop_id")
    parameters: list[Any] = [date_from, date_to]
    where = ["operating_date BETWEEN ? AND ?"]
    if line_id is not None:
        where.append("line_id = ?")
        parameters.append(line_id)
    if stop_id is not None:
        where.append("stop_id = ?")
        parameters.append(stop_id)
    where_sql = " AND ".join(where)

    is_unfiltered = (
        date_from == date_limits["first_day"]
        and date_to == date_limits["last_day"]
        and line_id is None
        and stop_id is None
    )

    if is_unfiltered:
        kpis = query_one(
            """
            SELECT SUM(observation_count) AS observations,
                   COUNT(*) AS operating_days,
                   (SELECT COUNT(*) FROM line_summary) AS active_lines,
                   SUM(avg_passengers * observation_count)
                       / SUM(observation_count) AS avg_passengers,
                   SUM(avg_load_pct * observation_count)
                       / SUM(observation_count) AS avg_load_pct,
                   SUM(flagged_outliers) AS flagged_outliers,
                   SUM(capacity_exceedances) AS capacity_exceedances,
                   MIN(operating_date) AS first_day,
                   MAX(operating_date) AS last_day
            FROM daily_summary
            """
        )
        monthly = query_all(
            """
            SELECT operating_month, observation_count, avg_passengers,
                   avg_load_pct
            FROM monthly_summary ORDER BY operating_month
            """
        )
        hourly = query_all(
            """
            SELECT operating_hour, observation_count, avg_passengers,
                   avg_load_pct
            FROM hourly_summary ORDER BY operating_hour
            """
        )
        lines = query_all(
            """
            SELECT line_id, observation_count, avg_passengers, avg_load_pct
            FROM line_summary
            WHERE observation_count >= 1000
            ORDER BY avg_passengers DESC
            LIMIT 10
            """
        )
        stops = query_all(
            """
            SELECT stop_id, observation_count, avg_passengers
            FROM stop_summary
            WHERE observation_count >= 1000
            ORDER BY avg_passengers DESC
            LIMIT 10
            """
        )
        directions = query_all(
            """
            SELECT trip_direction, observation_count, avg_passengers,
                   avg_load_pct
            FROM direction_summary ORDER BY trip_direction
            """
        )
    else:
        parameters_tuple = tuple(parameters)
        kpis = query_one(
            f"""
            SELECT COUNT(*) AS observations,
                   COUNT(DISTINCT operating_date) AS operating_days,
                   COUNT(DISTINCT line_id) AS active_lines,
                   COALESCE(AVG(passengers), 0) AS avg_passengers,
                   COALESCE(AVG(load_factor_pct), 0) AS avg_load_pct,
                   COALESCE(SUM(passenger_outlier), 0) AS flagged_outliers,
                   COALESCE(SUM(capacity_exceeded), 0) AS capacity_exceedances,
                   MIN(operating_date) AS first_day,
                   MAX(operating_date) AS last_day
            FROM transport_records WHERE {where_sql}
            """,
            parameters_tuple,
        )
        monthly = query_all(
            f"""
            SELECT substr(operating_date, 1, 7) AS operating_month,
                   COUNT(*) AS observation_count,
                   AVG(passengers) AS avg_passengers,
                   AVG(load_factor_pct) AS avg_load_pct
            FROM transport_records WHERE {where_sql}
            GROUP BY operating_month ORDER BY operating_month
            """,
            parameters_tuple,
        )
        hourly = query_all(
            f"""
            SELECT operating_hour, COUNT(*) AS observation_count,
                   AVG(passengers) AS avg_passengers,
                   AVG(load_factor_pct) AS avg_load_pct
            FROM transport_records WHERE {where_sql}
            GROUP BY operating_hour ORDER BY operating_hour
            """,
            parameters_tuple,
        )
        lines = query_all(
            f"""
            SELECT line_id, COUNT(*) AS observation_count,
                   AVG(passengers) AS avg_passengers,
                   AVG(load_factor_pct) AS avg_load_pct
            FROM transport_records WHERE {where_sql}
            GROUP BY line_id HAVING COUNT(*) >= 1000
            ORDER BY avg_passengers DESC LIMIT 10
            """,
            parameters_tuple,
        )
        stops = query_all(
            f"""
            SELECT stop_id, COUNT(*) AS observation_count,
                   AVG(passengers) AS avg_passengers
            FROM transport_records WHERE {where_sql}
            GROUP BY stop_id HAVING COUNT(*) >= 1000
            ORDER BY avg_passengers DESC LIMIT 10
            """,
            parameters_tuple,
        )
        directions = query_all(
            f"""
            SELECT trip_direction, COUNT(*) AS observation_count,
                   AVG(passengers) AS avg_passengers,
                   AVG(load_factor_pct) AS avg_load_pct
            FROM transport_records WHERE {where_sql}
            GROUP BY trip_direction ORDER BY trip_direction
            """,
            parameters_tuple,
        )

    return {
        "kpis": dict(kpis),
        "monthly": monthly,
        "hourly": hourly,
        "lines": lines,
        "stops": stops,
        "directions": directions,
        "filters": {
            "date_from": date_from,
            "date_to": date_to,
            "line_id": line_id,
            "stop_id": stop_id,
        },
        "date_limits": dict(date_limits),
        "line_options": query_all(
            "SELECT line_id FROM line_summary ORDER BY line_id"
        ),
        "stop_options": query_all(
            "SELECT stop_id FROM stop_summary ORDER BY stop_id"
        ),
    }


def parse_filters() -> dict[str, Any]:
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    line_value = request.args.get("line_id", "")
    stop_value = request.args.get("stop_id", "")

    for label, value in (("Start date", date_from), ("End date", date_to)):
        if value:
            try:
                date.fromisoformat(value)
            except ValueError as error:
                raise ValueError(
                    f"{label} must use YYYY-MM-DD format."
                ) from error
    if date_from and date_to and date_from > date_to:
        raise ValueError("Start date must not be later than end date.")

    try:
        line_id = int(line_value) if line_value else None
        stop_id = int(stop_value) if stop_value else None
    except ValueError as error:
        raise ValueError(
            "Line and stop filters must be numeric IDs."
        ) from error
    return {
        "date_from": date_from or None,
        "date_to": date_to or None,
        "line_id": line_id,
        "stop_id": stop_id,
    }


@app.get("/")
def index():
    if not DATABASE.is_file():
        return (
            "Project database not found. Run `python clean_data.py` first.",
            503,
            {"Content-Type": "text/plain; charset=utf-8"},
        )
    try:
        data = dashboard_data(parse_filters())
    except ValueError as error:
        return str(error), 400, {"Content-Type": "text/plain; charset=utf-8"}
    return render_template("index.html", **data)


@app.get("/api/summary")
def api_summary():
    if not DATABASE.is_file():
        message = (
            "Project database not found. "
            "Run `python clean_data.py` first."
        )
        return jsonify({"error": message}), 503
    try:
        return jsonify(dashboard_data(parse_filters()))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@app.get("/export.csv")
def export_csv():
    if not DATABASE.is_file():
        return jsonify({"error": "Project database not found."}), 503
    try:
        data = dashboard_data(parse_filters())
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(
        [
            "Section",
            "Date or ID",
            "Observations",
            "Average passengers",
            "Average seat utilization (%)",
            "Flagged outliers",
            "Capacity exceedances",
        ]
    )
    kpis = data["kpis"]
    first_day = (
        data["filters"]["date_from"] or data["date_limits"]["first_day"]
    )
    last_day = (
        data["filters"]["date_to"] or data["date_limits"]["last_day"]
    )
    writer.writerow(
        [
            "Summary",
            f"{first_day} to {last_day}",
            kpis["observations"],
            kpis["avg_passengers"],
            kpis["avg_load_pct"],
            kpis["flagged_outliers"],
            kpis["capacity_exceedances"],
        ]
    )
    sections = (
        ("Month", data["monthly"], "operating_month"),
        ("Hour", data["hourly"], "operating_hour"),
        ("Line", data["lines"], "line_id"),
        ("Stop", data["stops"], "stop_id"),
        ("Direction", data["directions"], "trip_direction"),
    )
    for section, rows, key in sections:
        for row in rows:
            writer.writerow(
                [
                    section,
                    row[key],
                    row["observation_count"],
                    row["avg_passengers"],
                    row.get("avg_load_pct", ""),
                    "",
                    "",
                ]
            )
    return Response(
        output.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": "attachment; filename=transit-dashboard.csv"
        },
    )


@app.get("/healthz")
def health_check():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", "5000")),
        debug=False,
    )
