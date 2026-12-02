"""Check that native messages establish the reported #917 effects."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from import_zoo917 import CORE, ENGINE, LADDER_BINARY, PROFILE, SOURCE_HASH, TIERS, birth_receipts, evaluate_messages
from zoo_evidence import Message, State, ordinary_episodes, ordinary_outcome, recall_destination_frame


class Zoo917Test(unittest.TestCase):
    def test_medium_ledger_accepts_complete_births_ending_before_cap(self):
        start = {"seed": 64, "race": "Human", "character_class": "Warrior"}
        shared = {
            "seed": start["seed"], "played_race": start["race"], "played_class": start["character_class"],
            "suite": "classes-1800-200k-medium", "cap": 200000, "final": {"turn": 700},
            "outcome": "death", "cause": "poison", "config_error": None, "specimen_ref": CORE,
            "engine_upstream": ENGINE, "binary_sha256": LADDER_BINARY, "source_sha256": SOURCE_HASH,
            "evidence": {"complete": True},
        }
        arms = [{**shared, "profile": PROFILE + arm} for arm in ("ship", "horde-wait-off")]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "cells.jsonl"
            with patch.dict(TIERS, {"medium": (0, 1, 1, LADDER_BINARY)}), patch(
                "import_zoo917.ordinary_roster", return_value=[start]
            ):
                path.write_text("\n".join(map(json.dumps, arms)), encoding="utf-8")
                self.assertEqual(len(birth_receipts(path, "medium")), 2)
                arms[-1]["played_class"] = "Rogue"
                path.write_text("\n".join(map(json.dumps, arms)), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "unexpected medium receipt"):
                    birth_receipts(path, "medium")

    def test_arrival_after_same_tick_message_display(self):
        charge = Message(10, 1, 200, "The air about you becomes charged...")
        contact = Message(11, 2, 203, "The orc hits you.", 34)
        recall = Message(12, 2, 204, "You feel yourself yanked upwards!", 25)
        dungeon = State("1,1", 12, 18, 1, 203, "")
        display = State("1,1", 12, 18, 1, 204, "")
        town = State("1,1", 0, 18, 0, 205, "")
        states = [None, dungeon, dungeon, display, town]
        self.assertEqual(list(evaluate_messages([charge, contact, recall], states)), [
            ("recall_charge", charge, None, None), ("recall_town", recall, 10, 4),
        ])
        ((episode, terminal),) = ordinary_episodes([contact, recall], states, range(0), 300, delayed_recall=True)
        self.assertEqual(ordinary_outcome(episode, terminal), ("escaped", recall, ["orc"]))
        later = State("1,1", 0, 18, 0, 206, "")
        self.assertIsNone(recall_destination_frame(recall, states[:-1] + [later]))
        wrong = State("1,1", 13, 18, 2, 205, "")
        self.assertIsNone(recall_destination_frame(recall, states[:-1] + [wrong]))

    def test_supply_cost_requires_engine_inventory_confirmation(self):
        attempt = Message(1, 1, 200, "# Quaffing Potions of Cure Serious Wounds.")
        next_turn = Message(2, 4, 201, "You have a Potion of Cure Serious Wounds (c).")
        read = Message(3, 5, 202, "# Reading Scrolls of Phase Door.")
        remains = Message(4, 6, 202, "You have no more Scrolls of Phase Door (d).")
        self.assertEqual(list(evaluate_messages([attempt, next_turn, read, remains], [])), [
            ("phase_scroll", remains, 3, None),
        ])

    def test_horde_fire_note_has_all_three_pinned_thresholds(self):
        fire = "# Horde waiting for Recall: 7 awake monsters within 3 grids, no group attack (best hits 1) (#1678)"
        note = Message(1, 1, 200, fire)
        self.assertEqual(list(evaluate_messages([note], [])), [("horde_fire", note, None, None)])
        for invalid in [fire.replace("7 awake", "6 awake"), fire.replace("3 grids", "2 grids"),
                        fire.replace("hits 1", "hits 2")]:
            with self.assertRaisesRegex(ValueError, "thresholds"):
                list(evaluate_messages([Message(1, 1, 200, invalid)], []))
