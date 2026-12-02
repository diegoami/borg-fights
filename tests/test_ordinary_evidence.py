"""Regression cases for native combat and flight evidence."""
from collections import Counter
from pathlib import Path
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from import_native import add_ordinary
from zoo_evidence import Message, State, completed_recall_waits, contact, ordinary_episodes, ordinary_outcome


class OrdinaryEvidenceTest(unittest.TestCase):
    def test_distinct_engine_turns_can_begin_fights_on_one_key_frame(self):
        state = State("85,29", 1, 8, 1194, 190681, "")
        messages = [Message(41782, 1, 190686, "The floating eye gazes at you.", 47),
                    Message(41784, 1, 190720, "The wild dog misses you.", 34)]
        root = Path(__file__).resolve().parents[1]
        with sqlite3.connect(":memory:") as db:
            for name in ("schema.sql", "ordinary_schema.sql"):
                db.executescript((root / "db" / name).read_text(encoding="utf-8"))
            add_ordinary(db, "run", {"messages": ("source", None)}, messages, [None, state], {}, range(0),
                         200000, expanded=True)
            actual = db.execute("SELECT fight_id, first_engine_turn, start_message_line FROM fight ORDER BY fight_id")
            self.assertEqual(actual.fetchall(), [("run/v1194/k1", 190686, None), ("run/v1194/k1/m41784", 190720, 41784)])

    def test_audit_counts_only_unclassified_engine_messages_in_scanned_dungeon_frames(self):
        town = State("1,1", 0, 1, 0, 10, "")
        dungeon = State("1,1", 2, 1, 1, 20, "")
        states = [None, town, dungeon, dungeon, dungeon]
        messages = [
            Message(10, 1, 10, "You see a Torch.", 201),
            Message(11, 2, 20, "You see a Torch.", 201),
            Message(12, 3, 20, "You see a Torch.", 201),
            Message(13, 3, 20, "# Combat note.", 0),
            Message(14, 3, 20, "The cave spider bites you.", 201),
            Message(15, 4, 20, "You enter a maze of up staircases.", 78),
        ]
        unclassified = Counter()
        list(ordinary_episodes(messages, states, range(2, 3), 30, expanded=True, unclassified_types=unclassified))
        self.assertEqual(unclassified, {201: 1})

    def test_explicit_threat_flight_requires_matching_engine_transition(self):
        note = Message(10, 1, 21, "# Leaving by the stairs: a monster in stair scum (danger 3, up).")
        arrival = Message(11, 2, 21, "You enter a maze of up staircases.", 78)
        states = [None, State("1,1", 1, 1, 1, 21, ""), State("1,1", 1, 1, 1, 21, "")]
        town = State("1,2", 0, 1, 0, 21, "")
        messages = [note, arrival]
        result = list(ordinary_episodes(messages, states + [town], range(0), 30, expanded=True))
        self.assertEqual(len(result), 1)
        episode, terminal = result[0]
        self.assertEqual(ordinary_outcome(episode, terminal), ("escaped", arrival, [None]))
        self.assertEqual(list(ordinary_episodes(messages, states, range(0), 30, expanded=True)), [])
        self.assertEqual(list(ordinary_episodes(messages, states + [town], range(0), 30)), [])

    def test_native_shriek_prevents_single_target_win(self):
        shriek = Message(10, 1, 21, "The shrieker mushroom patch makes a high-pitched shriek.", 139)
        kill = Message(11, 2, 23, "You have slain the wild dog.", 6)
        episode = [(*contact(message, expanded=True), message) for message in (shriek, kill)]
        self.assertEqual(ordinary_outcome(episode, None),
                         ("unresolved", None, ["shrieker mushroom patch", "wild dog"]))

    def test_grouped_kill_preserves_observed_multiplicity_and_unknown_participants(self):
        killed = Message(11, 2, 23, "2 soldier ants die.", 6)
        self.assertEqual(contact(killed, expanded=True), ("kill", None))
        self.assertEqual(ordinary_outcome([("kill", None, killed)], None),
                         ("unresolved", None, [None]))

    def test_native_elemental_hit_keeps_target_without_guessing_anonymous_hits(self):
        freeze = Message(10, 1, 21, "You freeze the cave spider.", 2)
        obscured = Message(11, 2, 22, "The Flask of oil finds a mark.", 85)
        killed = Message(12, 3, 23, "The cave spider dies.", 6)
        self.assertEqual(contact(freeze, expanded=True), ("action", "cave spider"))
        episode = [(*contact(message, expanded=True), message) for message in (freeze, obscured, killed)]
        self.assertEqual(ordinary_outcome(episode, None), ("unresolved", None, ["cave spider", None]))

    def test_recall_waits_need_observed_start_and_arrival_without_cancellation(self):
        charge = "The air about you becomes charged..."
        cancel = "A tension leaves the air around you..."
        arrive = "You feel yourself yanked upwards!"
        rows = [Message(i, i, 10 * i, text) for i, text in
                enumerate([arrive, charge, cancel, arrive, charge, arrive, charge], 1)]
        self.assertEqual(list(completed_recall_waits(rows)), [(rows[4], rows[5])])
