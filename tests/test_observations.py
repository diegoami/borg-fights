"""Regression cases for normalized observations and unknown historical fields."""
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_db import build
from evidence import digest


class ObservationTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.output = self.directory / "fights.sqlite"
        self.artifact = self.directory / "observations.jsonl"
        self.manifest = self.directory / "observation-manifest.json"
        run = {"run_id": "bird", "cohort": "smoke", "arm": "ship", "receipt_url": "receipt",
               "core_commit": "core", "engine_commit": "engine", "settings_ref": "settings",
               "seed": 1, "character_class": "Mage", "trace_complete": 1}
        fights = [{"fight_id": fight, "run_id": "bird", "first_think": think,
                   "last_think": think + int(fight == "a"), "depth": 12, "outcome": "unresolved",
                   "evidence_ref": "messages"}
                  for fight, think in (("a", 1), ("b", 3), ("c", 4), ("d", 5), ("e", 6))]
        decisions = [{"fight_id": fight, "think": think, "engine_turn": self.turn(think),
                      "evidence_ref": "trace"}
                     for fight, think in (("a", 1), ("a", 2), ("b", 3), ("c", 4), ("d", 5))]
        for table, rows in (("run", [run]), ("checkpoint", []), ("fight", fights),
                            ("decision", decisions)):
            self.write_rows(self.directory / f"{table}.jsonl", rows)

    @staticmethod
    def write_rows(path, rows):
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    @staticmethod
    def turn(think):
        return 103 if think == 2 else 100 + think

    def record(self, fight, think, **fields):
        return {"schema": "borg-fights/fight-observation@1", "fight_id": fight, "run_id": "bird",
                "think": think, "engine_turn": self.turn(think), **fields}

    def write_manifest(self, *rows):
        self.write_rows(self.artifact, rows)
        artifact = {
            "id": "observation-example", "file": self.artifact.name, "revision": "test",
            "url": "https://example.invalid/retained", "original_url": "https://example.invalid/original",
            "sha256": digest(self.artifact), "bytes": self.artifact.stat().st_size,
            "completeness": "test fixture",
        }
        self.manifest.write_text(json.dumps({
            "schema": "borg-fights/source-manifest@1", "artifacts": [artifact],
        }), encoding="utf-8")

    def build(self, manifest=None):
        build(self.output, inputs=self.directory, observation_manifest=manifest,
              observation_cache=self.directory)

    def query(self, name, fight=None):
        with sqlite3.connect(self.output) as connection:
            connection.row_factory = sqlite3.Row
            sql = (ROOT / f"queries/observation_{name}.sql").read_text(encoding="utf-8")
            return [dict(row) for row in connection.execute(sql, {"case": None, "fight": fight})]

    def test_denominator_distinguishes_known_zero_partial_and_legacy_evidence(self):
        declined = [{"check_id": "heal", "result": "declined"}]
        usable = [{"kind": "cure", "eligible": True, "units": 2}]
        self.write_manifest(
            self.record("a", 1, checks=declined, available_responses=usable, decision_id="core-1",
                        commands=[{"kind": "read", "status": "executed", "effect": "no_op"}]),
            self.record("b", 3, checks=[], checks_complete=True,
                        available_responses=[], availability_complete=True),
            self.record("c", 4, checks=declined, availability_complete=True,
                        available_responses=[{"kind": "cure", "eligible": None}]),
            self.record("d", 5, checks=[], available_responses=usable),
        )
        self.build()
        [legacy] = self.query("declines")
        self.assertEqual((legacy["fights_with_evaluable_think"],
                          legacy["fights_without_evaluable_think"]), (0, 5))
        self.build(self.manifest)
        [row] = self.query("declines")
        keys = ("fights", "fights_with_evaluable_think", "fights_with_observed_cooccurrence",
                "fights_without_evaluable_think", "fights_with_unknown_coverage")
        self.assertEqual(tuple(row[key] for key in keys), (5, 2, 1, 3, 4))
        observed, missing = self.query("turns", fight="a")
        self.assertEqual(observed["observation_line"], 1)
        self.assertEqual(observed["observation_sha256"], digest(self.artifact))
        self.assertEqual(observed["observation_original_url"], "https://example.invalid/original")
        self.assertEqual(json.loads(observed["commands"])[0]["effect"], "no_op")
        self.assertIsNone(missing["observation_schema"])

    def test_danger_compares_gross_damage_only_at_the_same_horizon(self):
        prediction = {"model": "danger", "horizon_unit": "engine_ticks", "horizon": 2,
                      "predicted_hp_loss": 7, "native_score": 30}
        window = {"start_turn": 101, "end_turn": 103, "complete": True, "hp_before": 15,
                  "hp_after": 12, "hp_lost": 5, "hp_gained": 2, "end_boundary": "next_think"}
        references = {"start_ref": "frames.jsonl:7", "end_ref": "frames.jsonl:10",
                      "hp_event_refs": ["events.jsonl:4", "events.jsonl:5"]}
        self.write_manifest(
            self.record("a", 1, prediction=prediction, hp_window={**window, **references}),
            self.record("a", 2, prediction=prediction, hp_window={
                **window, "start_turn": 103, "end_turn": 106, "hp_after": 8, "hp_lost": 9,
            }),
            self.record("b", 3, prediction=prediction, hp_window={
                "start_turn": 103, "end_turn": 104, "complete": False,
            }),
            self.record("c", 4, prediction={**prediction, "predicted_hp_loss": None}),
        )
        self.build(self.manifest)
        unknown, model = self.query("danger")
        self.assertEqual(unknown["missing_prediction"], 1)
        self.assertEqual(model["thinks"], 4)
        self.assertEqual(model["censored_hp_window"], 1)
        self.assertEqual(model["missing_hp_window"], 1)
        self.assertEqual(model["prediction_without_hp"], 1)
        self.assertEqual(model["mean_net_hp_lost"], 5)
        self.assertEqual(model["mean_gross_hp_lost"], 7)
        self.assertEqual(model["mean_gross_hp_gained"], 2)
        self.assertEqual(model["comparable_thinks"], 1)
        self.assertEqual(model["mean_comparable_observed_hp_lost"], 5)
        self.assertEqual(model["mean_absolute_hp_error"], 2)
        observed, _ = self.query("turns", fight="a")
        self.assertEqual(json.loads(observed["hp_window"]), {**window, **references})

    def test_terminal_frame_bounds_same_tick_decisions(self):
        self.build()
        with sqlite3.connect(self.output) as connection:
            connection.execute("UPDATE fight SET outcome = 'won', outcome_turn = 101 WHERE fight_id = 'a'")
            connection.execute("INSERT INTO artifact VALUES ('a', 'url', 'original', 'rev', ?, 1, 'complete')",
                               ("a" * 64,))
            connection.execute("INSERT INTO source VALUES ('messages', 'a', '', ?, 1)", ("a" * 64,))
            connection.execute("""
                INSERT INTO event (fight_id, source_id, source_line, engine_turn, frame, kind, assertion, text)
                VALUES ('a', 'messages', 2, 101, 19, 'kill', 'engine', 'Fang dies.')
            """)
        [row] = self.query("danger", fight="a")
        self.assertEqual(row["thinks"], 1)
        self.assertEqual(row["terminal_order_unknown"], 1)
        with sqlite3.connect(self.output) as connection:
            connection.execute("UPDATE decision SET key_start_frame = 18 WHERE fight_id = 'a' AND think = 1")
        [row] = self.query("danger", fight="a")
        self.assertEqual(row["terminal_order_unknown"], 0)
        with sqlite3.connect(self.output) as connection:
            connection.execute("UPDATE decision SET key_start_frame = 20 WHERE fight_id = 'a' AND think = 1")
        self.assertEqual(self.query("danger", fight="a"), [])

    def test_bad_rows_leave_previous_database_intact(self):
        self.build()
        original = self.output.read_bytes()
        valid = self.record("a", 1)
        wrong_window = {"start_turn": 101, "end_turn": 104, "complete": True,
                        "hp_before": 15, "hp_after": 12, "end_boundary": "next_think"}
        for row, error in (
            (self.record("a", 1, hp_window=wrong_window), "HP window disagrees with the following indexed think"),
            (self.record("a", 2, run_id="different"), "does not match an indexed run and decision turn"),
            (self.record("a", 2, schema="borg-fights/fight-observation@2"), "fight-observation@1"),
            (self.record("a", 2, available_responses=[{"kind": "cure", "eligible": 1}]), "true, false or null"),
            (valid, "UNIQUE constraint failed"),
        ):
            with self.subTest(error=error):
                self.write_manifest(valid, row)
                with self.assertRaisesRegex(ValueError, "observations.jsonl:2: .*" + error):
                    self.build(self.manifest)
                self.assertEqual(self.output.read_bytes(), original)
        self.artifact.write_text("bad hash", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "evidence size or SHA-256 differs"):
            self.build(self.manifest)
        self.assertEqual(self.output.read_bytes(), original)
