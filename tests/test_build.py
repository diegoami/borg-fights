"""Regression coverage for import validation and release packaging."""
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_db import TABLES, build, validate
from pack_release import pack


def insert_run(connection):
    connection.execute("""
        INSERT INTO run (run_id, cohort, arm, receipt_url, core_commit, engine_commit,
                         settings_ref, seed, trace_complete, completeness)
        VALUES ('run', 'ordinary_birth', 'ship', 'receipt', 'core', 'engine',
                'settings', 1, 1, 'birth_to_cap')
    """)


def insert_fight(connection, case, outcome="unresolved"):
    connection.execute("""
        INSERT INTO fight (fight_id, run_id, first_think, last_think, first_engine_turn,
                           outcome_turn, reference_case, depth, outcome, evidence_ref)
        VALUES (?, 'run', 3, 5, 11, 12, ?, 1, ?, 'messages')
    """, (case, case, outcome))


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


class ValidationTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript((ROOT / "db/schema.sql").read_text())
        insert_run(self.db)

    def test_decision_must_be_inside_fight(self):
        insert_fight(self.db, "fang")
        self.db.execute("""
            INSERT INTO decision (fight_id, think, engine_turn, evidence_ref)
            VALUES ('fang', 6, 11, 'trace')
        """)
        with self.assertRaisesRegex(ValueError, "decision outside fight bounds"):
            validate(self.db)
        self.db.execute("UPDATE decision SET think = 5, engine_turn = 10")
        with self.assertRaisesRegex(ValueError, "decision outside fight bounds"):
            validate(self.db)
        self.db.execute("UPDATE decision SET engine_turn = 11")
        validate(self.db)

    def test_resolved_outcome_needs_matching_engine_evidence(self):
        insert_fight(self.db, "fang", "won")
        self.db.execute("INSERT INTO artifact VALUES ('artifact', 'url', 'original', 'rev', ?, 1, 'complete')",
                        ("a" * 64,))
        self.db.execute("INSERT INTO source VALUES ('messages', 'artifact', '', ?, 1)", ("a" * 64,))
        self.db.execute("""
            INSERT INTO event (fight_id, source_id, source_line, engine_turn, kind, assertion, text)
            VALUES ('fang', 'messages', 1, 12, 'kill', 'borg', 'Fang dies.')
        """)
        with self.assertRaisesRegex(ValueError, "terminal outcome without engine evidence: fang"):
            validate(self.db)
        self.db.execute("UPDATE event SET assertion = 'engine', engine_turn = 13")
        with self.assertRaisesRegex(ValueError, "terminal outcome without engine evidence: fang"):
            validate(self.db)
        self.db.execute("UPDATE event SET engine_turn = 12")
        validate(self.db)


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.database = self.root / "fights.sqlite"
        build(self.database)
        with sqlite3.connect(self.database) as connection:
            insert_run(connection)
            for case in ("fang", "kobold", "mage"):
                insert_fight(connection, case)
        self.cache = self.root / "cache"
        self.cache.mkdir()
        self.cached_asset = self.cache / "native.tgz"
        self.cached_asset.write_bytes(b"pinned evidence")
        self.manifest = self.root / "evidence" / "manifest.json"
        self.manifest.parent.mkdir()
        self.manifest.write_text(json.dumps({"artifacts": [{
            "file": self.cached_asset.name, "mirror": True, "bytes": self.cached_asset.stat().st_size,
            "sha256": hashlib.sha256(self.cached_asset.read_bytes()).hexdigest(),
        }]}))
        patch_root = patch("pack_release.ROOT", self.root)
        patch_root.start()
        self.addCleanup(patch_root.stop)

    def test_packages_deterministically_and_checksums_every_asset(self):
        first, second = self.root / "first", self.root / "second"
        pack(self.database, self.cache, first)
        pack(self.database, self.cache, second)
        compressed = (first / "fights.sqlite.gz").read_bytes()
        self.assertEqual(compressed, (second / "fights.sqlite.gz").read_bytes())
        self.assertEqual(gzip.decompress(compressed), self.database.read_bytes())
        self.assertEqual((first / "source-manifest.json").read_bytes(), self.manifest.read_bytes())
        self.assertEqual((first / self.cached_asset.name).read_bytes(), self.cached_asset.read_bytes())
        listed = {}
        for line in (first / "SHA256SUMS").read_text().splitlines():
            sha256, filename = line.split("  ", 1)
            listed[filename] = sha256
        expected = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in first.iterdir() if p.name != "SHA256SUMS"}
        self.assertEqual(listed, expected)

    def test_rejects_bad_evidence_before_creating_output(self):
        self.cached_asset.write_bytes(b"PINNED evidence")
        output = self.root / "release"
        with self.assertRaisesRegex(ValueError, "evidence size or SHA-256 differs"):
            pack(self.database, self.cache, output)
        self.assertFalse(output.exists())

    def test_rejects_database_that_fails_outcome_validation(self):
        with sqlite3.connect(self.database) as connection:
            connection.execute("UPDATE fight SET outcome = 'won' WHERE fight_id = 'fang'")
        output = self.root / "release"
        with self.assertRaisesRegex(ValueError, "terminal outcome without engine evidence"):
            pack(self.database, self.cache, output)
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
