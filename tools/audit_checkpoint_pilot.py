"""Audit capture parity and select pre-contact snapshots from native pilot runs."""
import argparse
import json
from pathlib import Path

from evidence import digest
from import_native import read_native_config
from zoo_evidence import (
    json_rows, key_rows, message_rows, ordinary_episodes, ordinary_outcome, state_rows, trace_rows,
)

STREAMS = ("keys.log", "state.log", "messages.log", "trace-core.jsonl", "settings-resolved.json")
RECEIPTS = ("config.txt", "summary.json", "process.json")
OUTCOMES = ("won", "escaped")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def identify(path):
    return {"sha256": digest(path), "bytes": path.stat().st_size}


def describe_message(message):
    return {field: getattr(message, field) for field in ("line", "frame", "turn", "text")}


def audit_pair(path, run, cadence, build):
    on, off = path / "on", path / "off"
    records = {arm.name: {file: identify(arm / file) for file in (*STREAMS, *RECEIPTS)}
               for arm in (on, off)}
    for file in STREAMS:
        if records["on"][file] != records["off"][file]:
            raise ValueError(f"{path.name}: capture changed {file}")
    on_config, off_config = (read_native_config(arm / "config.txt") for arm in (on, off))
    if (on_config.pop("checkpoint_every", None) != str(cadence) or on_config != off_config
            or off_config.get("save_sha256") != run.get("save_sha256")):
        raise ValueError(f"{path.name}: capture arms differ in cadence or effective configuration")
    on_summary, off_summary = (read_json(arm / "summary.json") for arm in (on, off))
    on_summary.pop("wall_seconds", None)
    off_summary.pop("wall_seconds", None)
    if (on_summary != off_summary or on_summary["seed"] != run["seed"]
            or on_summary["race_idx"] != run["race_idx"] or on_summary["class_idx"] != run["class_idx"]
            or on_summary.get("loaded_turn") != run.get("start_turn")):
        raise ValueError(f"{path.name}: capture arms differ in start or terminal state")
    processes = [read_json(arm / "process.json") for arm in (on, off)]
    for process in processes:
        if (process["status"] != "success" or process.get("checkpoint_errors")
                or process["executable_sha256_before"] != build["binary_sha256"]
                or process["executable_sha256_after"] != build["binary_sha256"]):
            raise ValueError(f"{path.name}: unsuccessful run or binary changed")
    captured = read_json(on / "checkpoints.json")
    points = captured["captures"]
    index = on / "checkpoints/index.jsonl"
    raw = [row for _, row in json_rows(index)]
    if (captured["errors"] or processes[0]["checkpoint_count"] != len(points)
            or processes[1]["checkpoint_count"] != 0
            or [{key: value for key, value in point.items() if key not in {"size_bytes", "save_sha256"}}
                for point in points] != raw):
        raise ValueError(f"{path.name}: checkpoint inventory differs from the native index")
    return records, on_summary, points


def pick_checkpoint(points, first, states, plan):
    contact_state = states[first.frame]
    for point in reversed(points):
        key = point["keys"]
        if key >= first.frame or not 0 < first.turn - point["game_turn"] <= plan["max_pre_contact_ticks"]:
            continue
        observed = states[key + 1]
        if (observed.turn, observed.depth) != (point["game_turn"], point["depth"]):
            continue
        same_visit = observed.depth == contact_state.depth and observed.visit == contact_state.visit
        if same_visit or plan.get("allow_earlier_visit", False):
            return point, "same_visit" if same_visit else "earlier_visit"
    return None, None


def select_samples(path, points, terminal_turn, plan):
    states = state_rows(path / "state.log")
    messages = list(message_rows(path / "messages.log"))
    keys = key_rows(path / "keys.log")
    if len(keys) != len(states):
        raise ValueError(f"{path}: key and state frames differ")
    outcomes = plan.get("outcomes", OUTCOMES)
    samples = dict.fromkeys(outcomes)
    for episode, terminal in ordinary_episodes(messages, states, range(0), terminal_turn):
        outcome, result, participants = ordinary_outcome(episode, terminal)
        if outcome not in samples or samples[outcome] is not None:
            continue
        first = episode[0][2]
        point, relation = pick_checkpoint(points, first, states, plan)
        if point is None:
            continue
        file = Path(point["file"])
        if file.name != str(file):
            raise ValueError(f"{path}: invalid checkpoint filename {file}")
        if identify(path / "checkpoints" / file) != {"sha256": point["save_sha256"], "bytes": point["size_bytes"]}:
            raise ValueError(f"{path}: retained checkpoint bytes differ for {file}")
        state = states[first.frame]
        samples[outcome] = {
            "checkpoint": point,
            "checkpoint_relation": relation,
            "depth": state.depth,
            "level_visit": state.visit,
            "participants": participants,
            "contact": describe_message(first),
            "decisive_event": describe_message(result),
        }

    sample_rows = [sample for sample in samples.values() if sample is not None]
    for sample in sample_rows:
        sample["contact_turn_thinks"] = []
        sample["decisive_thinks"] = []
    for line, row, start, end in trace_rows(path / "trace-core.jsonl", states, keys):
        for sample in sample_rows:
            if row["depth"] != sample["depth"]:
                continue
            contact = sample["contact"]
            event = sample["decisive_event"]
            for included, field in (
                (row["turn"] == contact["turn"], "contact_turn_thinks"),
                (start is not None and start <= event["frame"] <= end and row["turn"] >= contact["turn"],
                 "decisive_thinks"),
            ):
                if not included:
                    continue
                sample[field].append({
                    "line": line, "think": row["think"], "turn": row["turn"],
                    "root_check": row["check"], "queued_keys": row["keys"],
                    "first_key": start, "last_key": end,
                })
    return samples


def audit(root, plan_path):
    plan = read_json(plan_path)
    build_path = root / "BUILD_ID"
    build = read_native_config(build_path)
    if build["git_rev"] != plan["core_commit"] or build["engine_upstream"] != plan["engine_upstream"]:
        raise ValueError(f"{build_path}: pins differ from the plan")
    runs = []
    for run in plan["runs"]:
        path = root / run["id"]
        streams, terminal, points = audit_pair(path, run, plan["cadence"], build)
        root_save = None
        if run["cohort"] == "selected_save":
            save = root / "inputs" / (run["id"] + ".save")
            root_save = identify(save)
            if root_save["sha256"] != run["save_sha256"]:
                raise ValueError(f"{save}: archived starting save differs from the plan")
        samples = select_samples(path / "on", points, terminal["game_turns"], plan)
        runs.append({
            "id": run["id"], "cohort": run["cohort"], "race": terminal["race"], "class": terminal["class"],
            "root_save": root_save,
            "streams": streams, "stop_turn": terminal["game_turns"], "stop_reason": terminal["stop_reason"],
            "max_depth": terminal["max_depth"], "terminal_depth": terminal["depth"],
            "native_capture_count": len(points),
            "native_save_bytes": sum(point["size_bytes"] for point in points),
            "native_index": identify(path / "on/checkpoints/index.jsonl"),
            "native_inventory": identify(path / "on/checkpoints.json"),
            "samples": samples,
        })
    return {"schema": "borg-fights/checkpoint-audit@1", "plan_sha256": digest(plan_path),
            "build": build, "runs": runs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("runs", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.runs, args.plan), indent=2))


if __name__ == "__main__":
    main()
