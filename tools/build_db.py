"""Build a SQLite fight library from normalized, newline-delimited JSON files."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TABLES = ("run", "checkpoint", "fight", "decision")


def load_rows(connection, directory, table):
    path = directory / (table + ".jsonl")
    columns = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
    with path.open(encoding="utf-8") as source:
        for number, line in enumerate(source, 1):
            try:
                row = json.loads(line)
                if not isinstance(row, dict) or not row or row.keys() - columns:
                    raise ValueError("expected an object with known column names")
                names = ", ".join(row)
                placeholders = ", ".join("?" for _ in row)
                connection.execute(
                    f"INSERT INTO {table} ({names}) VALUES ({placeholders})",
                    tuple(row.values()),
                )
            except (ValueError, sqlite3.Error) as error:
                raise ValueError(f"{path}:{number}: {error}") from error


def build(output, inputs):
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        candidate = Path(scratch) / "build.sqlite"
        connection = sqlite3.connect(candidate)
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.executescript((ROOT / "db/schema.sql").read_text(encoding="utf-8"))
            with connection:
                if inputs is not None:
                    for table in TABLES:
                        load_rows(connection, inputs, table)
            if connection.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise ValueError("SQLite integrity check failed")
        finally:
            connection.close()
        os.replace(candidate, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--inputs", type=Path, help="directory with one JSONL file per table")
    args = parser.parse_args()
    build(args.output, args.inputs)
