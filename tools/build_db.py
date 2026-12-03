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


def build(output, inputs=None, evidence=None, manifest=None, expanded_ordinary=False,
          zoo917=False, ladder=False, observation_manifest=None, observation_cache=None):
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        candidate = Path(scratch) / "build.sqlite"
        connection = sqlite3.connect(candidate)
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.executescript((ROOT / "db/schema.sql").read_text(encoding="utf-8"))
            if expanded_ordinary or zoo917 or ladder:
                connection.executescript((ROOT / "db/ordinary_schema.sql").read_text(encoding="utf-8"))
            if zoo917 or ladder:
                connection.executescript((ROOT / "db/zoo917_schema.sql").read_text(encoding="utf-8"))
            connection.executescript((ROOT / "db/observation_schema.sql").read_text(encoding="utf-8"))
            with connection:
                if inputs is not None:
                    for table in TABLES:
                        load_rows(connection, inputs, table)
                if zoo917 or ladder:
                    from import_zoo917 import import_zoo917

                    import_zoo917(connection, Path(scratch), evidence, manifest, ladder=ladder)
                elif evidence is not None:
                    from import_native import import_native

                    import_native(connection, Path(scratch), evidence, manifest, expanded_ordinary)
                if observation_manifest is not None:
                    from import_observations import import_observations

                    import_observations(connection, observation_manifest,
                                        observation_cache or evidence or output.parent / "evidence")
                validate(connection)
            if connection.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise ValueError("SQLite integrity check failed")
        finally:
            connection.close()
        os.replace(candidate, output)


def validate(connection):
    if connection.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("foreign key check failed")
    outside = connection.execute("""
        SELECT d.fight_id, d.think
        FROM decision d JOIN fight f USING (fight_id)
        WHERE d.think < f.first_think OR d.think > f.last_think
           OR d.engine_turn < f.first_engine_turn
    """).fetchone()
    if outside:
        raise ValueError(f"decision outside fight bounds: {outside}")
    unsupported = connection.execute("""
        SELECT f.fight_id
        FROM fight f JOIN run r USING (run_id)
        WHERE r.completeness IS NOT NULL AND f.outcome <> 'unresolved'
          AND NOT EXISTS (
            SELECT 1 FROM event e
            WHERE e.fight_id = f.fight_id AND e.assertion = 'engine'
              AND e.engine_turn = f.outcome_turn
              AND e.kind = CASE f.outcome WHEN 'won' THEN 'kill'
                  WHEN 'escaped' THEN 'escape' WHEN 'dead' THEN 'death' END
          )
    """).fetchone()
    if unsupported:
        raise ValueError(f"terminal outcome without engine evidence: {unsupported[0]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--inputs", type=Path, help="directory with one JSONL file per table")
    mode.add_argument("--pilot", action="store_true", help="build the pinned reference and zoo evidence")
    mode.add_argument("--zoo-917", action="store_true", dest="zoo917", help="build the paired Track P Zoo #917 evidence")
    mode.add_argument("--zoo-917-ladder", action="store_true", dest="ladder", help="include Zoo #922 and #923 for all 360 births")
    parser.add_argument("--ordinary-v2", action="store_true", help="use expanded ordinary encounter detection with --pilot")
    parser.add_argument("--cache", type=Path, help="directory for verified evidence downloads")
    parser.add_argument("--manifest", type=Path, help="override the selected evidence manifest")
    parser.add_argument("--observation-manifest", type=Path,
                        help="additional manifest of pinned fight-observation@1 JSONL")
    args = parser.parse_args()
    if args.ordinary_v2 and not args.pilot:
        parser.error("--ordinary-v2 requires --pilot")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    evidence = (args.cache or args.output.parent / "evidence") if args.pilot or args.zoo917 or args.ladder else None
    manifest_name = "zoo-917.json" if args.zoo917 else "zoos-922-923.json" if args.ladder else "manifest.json"
    manifest = args.manifest or ROOT / "evidence" / manifest_name
    build(args.output, args.inputs, evidence, manifest, args.ordinary_v2, args.zoo917, args.ladder,
          observation_manifest=args.observation_manifest, observation_cache=args.cache)
