"""Generate Matplotlib visualizations from the SQLite aggregate tables."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parent
DATABASE = ROOT / "transport.db"
CHART_DIR = ROOT / "static" / "charts"


def read_table(connection: sqlite3.Connection, query: str) -> pd.DataFrame:
    return pd.read_sql_query(query, connection)


def build_charts() -> None:
    if not DATABASE.is_file():
        raise FileNotFoundError("Run clean_data.py before generating charts.")
    plt.switch_backend("Agg")
    CHART_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE)
    try:
        monthly = read_table(
            connection,
            "SELECT * FROM monthly_summary ORDER BY operating_month",
        )
        hourly = read_table(
            connection,
            "SELECT * FROM hourly_summary ORDER BY operating_hour",
        )
        lines = read_table(
            connection,
            """
            SELECT line_id, avg_passengers FROM line_summary
            WHERE observation_count >= 1000
            ORDER BY avg_passengers DESC LIMIT 10
            """,
        )
        stops = read_table(
            connection,
            """
            SELECT stop_id, avg_passengers FROM stop_summary
            WHERE observation_count >= 1000
            ORDER BY avg_passengers DESC LIMIT 10
            """,
        )
        directions = read_table(
            connection,
            "SELECT * FROM direction_summary ORDER BY trip_direction",
        )
    finally:
        connection.close()

    plt.style.use("seaborn-v0_8-whitegrid")
    color = "#176b87"
    accent = "#f4a261"

    fig, axis = plt.subplots(figsize=(9, 3.8))
    axis.plot(
        monthly["operating_month"],
        monthly["avg_passengers"],
        color=color,
        marker="o",
        linewidth=2,
    )
    axis.set(
        title="Average passengers by month",
        xlabel="Operating month",
        ylabel="Average passengers per stop observation",
    )
    axis.tick_params(axis="x", rotation=35)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "monthly_trend.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(9, 3.8))
    axis.plot(
        hourly["operating_hour"],
        hourly["avg_passengers"],
        color=accent,
        marker="o",
        linewidth=2,
    )
    axis.set(
        title="Average passengers by hour of day",
        xlabel="Hour (24-hour clock)",
        ylabel="Average passengers per stop observation",
    )
    axis.set_xticks(range(0, 24, 2))
    fig.tight_layout()
    fig.savefig(CHART_DIR / "hourly_load.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(9, 4))
    axis.barh(
        lines["line_id"].astype(str)[::-1],
        lines["avg_passengers"][::-1],
        color=color,
    )
    axis.set(
        title="Top lines by average passenger load",
        xlabel="Average passengers per stop observation",
        ylabel="Line ID",
    )
    fig.tight_layout()
    fig.savefig(CHART_DIR / "top_lines.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(9, 4))
    axis.barh(
        stops["stop_id"].astype(str)[::-1],
        stops["avg_passengers"][::-1],
        color=accent,
    )
    axis.set(
        title="Top stops by average passenger load",
        xlabel="Average passengers per stop observation",
        ylabel="Stop ID",
    )
    fig.tight_layout()
    fig.savefig(CHART_DIR / "top_stops.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(7, 3.8))
    labels = [f"Direction {value}" for value in directions["trip_direction"]]
    axis.bar(
        labels,
        directions["avg_load_pct"],
        color=[color, accent][: len(labels)],
    )
    axis.set(
        title="Average seat capacity utilization by direction",
        ylabel="Average utilization (%)",
    )
    fig.savefig(
        CHART_DIR / "direction_utilization.png",
        dpi=150,
        bbox_inches="tight",
    )
    plt.close(fig)

    print(f"Created five Matplotlib charts in {CHART_DIR}")


if __name__ == "__main__":
    build_charts()
