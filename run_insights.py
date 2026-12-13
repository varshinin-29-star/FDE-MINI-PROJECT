"""Execute and display the SQL insights defined in sql/insights.sql."""

from __future__ import annotations

import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DATABASE = ROOT / "transport.db"
QUERY_FILE = ROOT / "sql" / "insights.sql"


def main() -> None:
    if not DATABASE.is_file():
        raise FileNotFoundError("Run clean_data.py to create transport.db first.")

    queries = [
        statement.strip()
        for statement in QUERY_FILE.read_text(encoding="utf-8").split(";")
        if statement.strip() and not statement.strip().startswith("-- Execute")
    ]
    connection = sqlite3.connect(DATABASE)
    try:
        for number, statement in enumerate(queries, start=1):
            cursor = connection.execute(statement)
            if cursor.description is None:
                continue
            names = [column[0] for column in cursor.description]
            rows = cursor.fetchall()
            print(f"\nQuery {number}: {len(rows):,} result row(s)")
            print(" | ".join(names))
            for row in rows[:20]:
                print(" | ".join(str(value) for value in row))
            if len(rows) > 20:
                print(f"... {len(rows) - 20:,} more rows")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
