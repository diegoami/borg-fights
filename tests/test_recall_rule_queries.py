"""Keep depth, the hook and engine-confirmed endings distinct in the audit."""
from pathlib import Path
import sqlite3
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RecallRuleQueriesTest(unittest.TestCase):
    def test_audit_censors_later_commands_and_leaves_the_hook_unknown(self):
        with sqlite3.connect(":memory:") as db:
            db.row_factory = sqlite3.Row
            for name in ("schema.sql", "ordinary_schema.sql", "zoo917_schema.sql"):
                db.executescript((ROOT / "db" / name).read_text(encoding="utf-8"))
            db.executescript("""
                INSERT INTO run (run_id, cohort, arm, receipt_url, core_commit, engine_commit,
                                 settings_ref, seed, trace_complete, trace_rows, dungeon_turns)
                VALUES ('ship', 'ordinary_birth', 'ship', 'receipt', '122ca21134e124ae1c0e3cd4e91a6e0a775eb15b',
                        'engine', 'settings', 1, 1, 5, 600);
                INSERT INTO ordinary_start VALUES (1, 1, 'Human', 'Mage', 'ship');
                INSERT INTO zoo917_run VALUES ('ship', '1', printf('%064x', 1), 1, 2, 2, 1, 0, 1);
                INSERT INTO fight (fight_id, run_id, depth, outcome, outcome_turn, evidence_ref)
                VALUES ('ship/fight', 'ship', 2, 'won', 100, 'record');
                INSERT INTO event (fight_id, source_id, source_line, engine_turn, frame, kind, assertion, text)
                VALUES ('ship/fight', 'messages', 15, 100, 12, 'kill', 'engine', 'You have slain the orc.');
            """)
            db.executemany("""
                INSERT INTO decision (fight_id, think, engine_turn, trace_schema, trace_state, key_start_frame, evidence_ref)
                VALUES ('ship/fight', ?, ?, 'borg-reborn-rs/core-trace@2', ?, ?, 'core');
            """, [(1, 98, '{"depth":1}', 10), (2, 100, '{"depth":2}', 12),
                  (3, 100, '{"depth":2}', 13), (4, 101, '{"depth":1}', 14)])
            run = db.execute((ROOT / "queries/recall_rule_audit.sql").read_text(encoding="utf-8")).fetchone()
            self.assertEqual((run["fight_linked_decisions"], run["decisions_through_outcome"]), (4, 2))
            self.assertEqual((run["predicate_false_depth"], run["predicate_unknown_linked"]), (1, 1))
            self.assertIsNone(run["hook_reached_total"])
            self.assertIsNone(run["pairs_with_changed_recorded_commands"])
            sql = (ROOT / "queries/recall_rule_decisions.sql").read_text(encoding="utf-8")
            rows = db.execute(sql, {"fight": "ship/fight"}).fetchall()
            self.assertEqual([(r["think"], r["predicate_true"], r["hook_reached"]) for r in rows],
                             [(1, 0, None), (2, None, None)])
