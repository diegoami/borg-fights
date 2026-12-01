"""Regenerate the archived Warrior native-reload comparison."""
import argparse
from itertools import zip_longest
import json
from pathlib import Path

from audit_checkpoint_pilot import RECEIPTS, STREAMS, identify, read_json
from import_native import read_native_config
from zoo_evidence import json_rows


def keys_before(path, horizon, already_consumed=0):
    rows = path.read_text(encoding="utf-8").splitlines()[already_consumed:]
    return [row for row in rows if int(row.split(maxsplit=1)[0]) < horizon]


def first_think(root, path, turn):
    for line, row in json_rows(root / path):
        if row["turn"] >= turn:
            fields = ("think", "turn", "depth", "check", "keys")
            return {"path": path.as_posix(), "line": line, **{key: row[key] for key in fields}}
    raise ValueError(f"{path}: no core think at or after turn {turn}")


def audit_reload(root):
    primary = read_json(root / "primary/audit.json")
    warrior = next((run for run in primary["runs"] if run["id"] == "warrior27"), None)
    if warrior is None or warrior["samples"].get("won") is None:
        raise ValueError("primary/audit.json: missing the Warrior win checkpoint")
    point = warrior["samples"]["won"]["checkpoint"]
    turn = point["game_turn"]
    original = Path("primary/warrior27/on")
    fresh = Path("native-reload")
    summary = read_json(root / fresh / "summary.json")
    process = read_json(root / fresh / "process.json")
    config = read_native_config(root / fresh / "config.txt")
    if (not summary["loaded"] or summary["loaded_turn"] != turn or process["status"] != "success"
            or config["save_sha256"] != point["save_sha256"] or "-keep-load-rng" not in process["command"]):
        raise ValueError("the reload receipt does not match the retained checkpoint and RNG policy")

    horizon = summary["game_turns"]
    original_keys = keys_before(root / original / "keys.log", horizon, point["keys"])
    fresh_keys = keys_before(root / fresh / "keys.log", horizon)
    difference = next(((old, new) for old, new in zip_longest(original_keys, fresh_keys) if old != new), None)
    root_choice = first_think(root, original / "trace-core.jsonl", turn)
    reload_choice = first_think(root, fresh / "trace-core.jsonl", turn)
    if (root_choice["turn"] != turn or reload_choice["turn"] != turn
            or root_choice["check"] == reload_choice["check"] or root_choice["keys"] != reload_choice["keys"]):
        raise ValueError("the archived probe must show differing checks with the same queued key at the load turn")
    return {
        "schema": "borg-fights/checkpoint-native-reload@1",
        "checkpoint": point,
        "status": "diverged",
        "reason": "The first core check differs even though the same key is queued.",
        "root_continuation": root_choice,
        "fresh_borg": reload_choice,
        "loaded_turn": turn,
        "comparison_stop_turn_exclusive": horizon,
        "keys_until_horizon": {
            "original": len(original_keys), "fresh": len(fresh_keys), "first_difference": difference,
        },
        "streams": {file: identify(root / fresh / file) for file in (*STREAMS, *RECEIPTS)},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="directory containing the extracted checkpoint evidence")
    args = parser.parse_args()
    print(json.dumps(audit_reload(args.archive), indent=2))
