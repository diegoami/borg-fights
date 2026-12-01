"""Regression coverage for malformed evidence and unconfirmed turn outcomes."""
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from evidence import Evidence
from import_native import extract_member, read_native_config, reviewed_message, reviewed_state, reviewed_trace
from zoo_evidence import Message, State, ordinary_episodes, rankings


class EvidenceTest(unittest.TestCase):
    def test_native_config_error_names_file_and_line(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = Path(temporary) / "config.txt"
            config.write_text("command=option=value\n")
            self.assertEqual(read_native_config(config), {"command": "option=value"})
            config.write_text("command=option=value\ninvalid\n")
            with self.assertRaisesRegex(ValueError, "config.txt:2: expected a key=value setting"):
                read_native_config(config)

    def test_missing_attack_candidate_names_the_source(self):
        row = {"attacks": [{"winner": 17, "candidates": [{"attack_id": 1, "attack_name": "melee"}]}]}
        with self.assertRaisesRegex(ValueError, "trace line 39: winning attack 17 is missing"):
            rankings(row, "trace line 39")

    def test_missing_reviewed_source_positions(self):
        message = Message(1, 1, 11, "Fang dies.")
        with self.assertRaisesRegex(ValueError, "reviewed message line 0"):
            reviewed_message([message], 0, message.text)
        with self.assertRaisesRegex(ValueError, "state.log: reviewed state frame 2 is missing"):
            reviewed_state([None, State("1,1", 1, 1, 1, 11, "")], 2, "state.log")
        with self.assertRaisesRegex(ValueError, "trace-core.jsonl: reviewed think 7 is missing"):
            reviewed_trace({}, 7, "trace-core.jsonl")

    def test_missing_archive_member_names_the_member(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            with zipfile.ZipFile(directory / "archive.zip", "w") as archive:
                with self.assertRaisesRegex(ValueError, "archive.zip:cells.jsonl"):
                    extract_member(archive, "cells.jsonl", directory)
            self.assertFalse((directory / "cells.jsonl").exists())

    def test_source_registration_accepts_identical_bytes_and_rejects_conflict(self):
        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        connection.executescript((ROOT / "db/schema.sql").read_text())
        connection.execute("INSERT INTO artifact VALUES ('artifact', 'url', 'original', 'rev', ?, 1, 'complete')",
                           ("a" * 64,))
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            manifest = directory / "manifest.json"
            manifest.write_text(json.dumps({"schema": "borg-fights/source-manifest@1", "artifacts": []}))
            evidence = Evidence(manifest, directory, connection)
            data = directory / "messages.log"
            data.write_bytes(b"a")
            source_id, _ = evidence.source("artifact", data.name, data)
            self.assertEqual(evidence.source("artifact", data.name, data)[0], source_id)
            before = connection.execute("SELECT sha256 FROM source").fetchone()
            data.write_bytes(b"b")
            with self.assertRaisesRegex(ValueError, "artifact:messages.log: conflicting source registration"):
                evidence.source("artifact", data.name, data)
            self.assertEqual(connection.execute("SELECT sha256 FROM source").fetchone(), before)

    def test_unconfirmed_exit_is_reported_without_resolving_episode(self):
        attack = Message(40, 1, 10, "You miss the wild dog.")
        leave = Message(41, 2, 20, "You enter a maze of up staircases.")
        states = [None, State("1,1", 1, 1, 1, 10, ""), State("1,2", 1, 1, 1, 20, "")]
        for next_state in ([], [State("1,2", 1, 1, 1, 20, "")]):
            with self.subTest(next_state=next_state):
                diagnostics = []
                fights = list(ordinary_episodes(
                    [attack, leave], states + next_state, range(0), 30,
                    lambda *details: diagnostics.append(details),
                ))
                self.assertEqual(fights, [([("action", "wild dog", attack)], None)])
                self.assertEqual(diagnostics, [(leave, 1, 1 if next_state else None)])
