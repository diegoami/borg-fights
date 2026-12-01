"""Protect strict pre-contact selection and the earlier-visit supplement."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from audit_checkpoint_pilot import pick_checkpoint
from zoo_evidence import Message, State


class CheckpointSelectionTest(unittest.TestCase):
    def test_selects_latest_strictly_earlier_point_in_same_visit(self):
        plan = {"max_pre_contact_ticks": 30}
        states = [None, State("1,1", 1, 1, 1, 10, ""), State("1,2", 1, 1, 2, 20, ""),
                  State("1,3", 1, 1, 2, 30, ""), State("1,4", 1, 1, 2, 40, "")]
        earlier_visit = {"keys": 0, "game_turn": 10, "depth": 1}
        same_visit = {"keys": 1, "game_turn": 20, "depth": 1}
        latest = {"keys": 2, "game_turn": 30, "depth": 1}
        at_contact = {"keys": 3, "game_turn": 40, "depth": 1}
        contact = Message(10, 4, 40, "The wild dog hits you.")
        self.assertEqual(pick_checkpoint([earlier_visit, same_visit, latest, at_contact], contact, states, plan),
                         (latest, "same_visit"))
        self.assertEqual(pick_checkpoint([earlier_visit], contact, states, plan), (None, None))
        self.assertEqual(pick_checkpoint([earlier_visit], contact, states, {**plan, "allow_earlier_visit": True}),
                         (earlier_visit, "earlier_visit"))
        self.assertEqual(pick_checkpoint([earlier_visit], contact, states,
                                         {"max_pre_contact_ticks": 29, "allow_earlier_visit": True}),
                         (None, None))
