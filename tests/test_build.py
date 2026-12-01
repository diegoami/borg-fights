"""Regression coverage for rejecting an import after it has started."""
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build_db import TABLES, build


class BuildTest(unittest.TestCase):
    def test_bad_decision_preserves_populated_database(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            output = directory / "fights.sqlite"
            run = {"run_id": "original", "cohort": "ordinary_birth", "arm": "ship",
                   "receipt_url": "receipt", "core_commit": "core", "engine_commit": "engine",
                   "settings_ref": "settings", "seed": 1, "trace_complete": 1}
            for table in TABLES:
                (directory / f"{table}.jsonl").write_text("")
            run_path = directory / "run.jsonl"
            run_path.write_text(json.dumps(run) + "\n")
            build(output, inputs=directory)
            before = output.read_bytes()
            run_path.write_text(json.dumps({**run, "run_id": "would-replace"}) + "\n")
            decision = {"fight_id": "absent", "think": 7, "engine_turn": 11, "evidence_ref": "trace"}
            (directory / "decision.jsonl").write_text(json.dumps(decision) + "\n")
            with self.assertRaisesRegex(ValueError, "FOREIGN KEY constraint failed"):
                build(output, inputs=directory)
            self.assertEqual(before, output.read_bytes())
            with sqlite3.connect(output) as connection:
                self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone(), ("ok",))
                self.assertEqual(connection.execute("SELECT run_id FROM run").fetchall(), [("original",)])


if __name__ == "__main__":
    unittest.main()
