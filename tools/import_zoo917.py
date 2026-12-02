"""Import the pinned Track P ordinary births and original saved starts."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import tarfile
from tempfile import TemporaryDirectory
import zipfile

from evidence import Evidence, digest, evidence_record
from import_native import (
    PILOT_FILES, add_depth_exposure, add_ordinary, add_sources, extract_member,
    extract_native_members, insert, ordinary_roster, read_native_trace, register_ordinary_starts,
    report_unclassified_message_types,
    ROOT,
)
from zoo_evidence import (
    RECALL_ARRIVALS, json_rows, key_rows, message_rows, recall_destination_frame, recall_waits, state_rows,
)

CORE = "122ca21134e124ae1c0e3cd4e91a6e0a775eb15b"
ENGINE = "c14fa18b0c94c29904ce834f243a5d2af1152935"
BINARY = "3f4c6f8fb7873102df7b76eac4bcb5b12aaa5e53d5eccf4ffe3e8082b6f0b806"
LADDER_BINARY = "bfb64cbf131d58cbd3bc4dfc517f3b01fc1bb55c31dfdbe167df81e09fdf5ff5"
SOURCE_HASH = "a053f9c255b532582daef4ba1943436f8fba21ccf7b09076fe731f121f80a1c4"
TIERS = {"pilot": (0, 18, 3, BINARY), "small": (18, 90, 6, LADDER_BINARY),
         "medium": (90, 360, 12, LADDER_BINARY)}
PROFILE = "reborn-horde-wait-1678-pilot-"
SWITCH = "caution_recall_horde_wait"
THRESHOLDS = {"caution_recall_horde_count": 7, "caution_recall_horde_radius": 3,
              "caution_recall_horde_area_hits": 2}
FILES = {**PILOT_FILES, "params": "params-core.json"}
PAIR_STREAMS = ("keys", "state", "messages", "trace")
SUPPLY = re.compile(r"^# (?:Quaffing|Reading) (?:.* )?(Cure (?:Light|Serious|Critical) Wounds|Phase Door)\.$")
FIRE = re.compile(
    r"^# Horde waiting for Recall: (\d+) awake monsters within (\d+) grids, "
    r"no group attack \(best hits (\d+)\) \(#1678\)$"
)


def native_settings(path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    values = {row["name"]: row["value"] for row in rows}
    if len(values) != len(rows):
        raise ValueError(f"{path}: duplicate native parameter")
    return values


def evaluate_messages(messages, states):
    for charge, resolved in recall_waits(messages):
        yield "recall_charge", charge, None, None
        if resolved is None:
            continue
        destination = None
        if resolved.text in RECALL_ARRIVALS:
            destination = recall_destination_frame(resolved, states)
            if destination is not None:
                kind = "recall_town" if states[destination].depth == 0 else "recall_dungeon"
            else:
                kind = "recall_destination_unknown"
        else:
            kind = "recall_cancel"
        yield kind, resolved, charge.line, destination

    pending = None
    for message in messages:
        if message.borg:
            if message.text.startswith("# Horde waiting for Recall:"):
                match = FIRE.fullmatch(message.text)
                if match is None:
                    raise ValueError(f"unexpected horde activation at message line {message.line}")
                count, radius, best_hits = map(int, match.groups())
                if count < 7 or radius != 3 or best_hits >= 2:
                    raise ValueError(f"horde activation does not match pinned thresholds at line {message.line}")
                yield "horde_fire", message, None, None
            if match := SUPPLY.fullmatch(message.text):
                pending = match[1], message
            elif message.text.startswith(("# Quaffing ", "# Reading ")):
                pending = None
        elif pending:
            supply, note = pending
            if message.turn != note.turn:
                pending = None
            elif message.text.startswith("You have ") and supply in message.text:
                yield ("phase_scroll" if supply == "Phase Door" else "cure_potion"), message, note.line, None
                pending = None


def index_run(connection, run_id, start_id, identity, arm, sources, ledger, line, expected_turns=None, *,
              unclassified_types, saved_turn=None, saved_sha=None, tier="pilot", final_turn=None, death_cause=None):
    settings = native_settings(sources["params"][1])
    enabled = int(arm == "ship")
    if settings.pop(SWITCH) != enabled or any(settings[key] != value for key, value in THRESHOLDS.items()):
        raise ValueError(f"{run_id}: native horde switch or thresholds differ")
    seed, race, character_class = identity
    keys, states = key_rows(sources["keys"][1]), state_rows(sources["state"][1])
    summary = json.loads(sources["summary"][1].read_text(encoding="utf-8"))
    cap = 200000 if saved_turn is None else saved_turn + 150000
    terminal_turn = final_turn if final_turn is not None else cap
    dead = death_cause is not None
    if (len(keys) != len(states) or len(keys) - 1 != summary["keys"] or summary["seed"] != seed
            or (summary["race"], summary["class"]) != (race, character_class)
            or summary["game_turns"] != terminal_turn or summary["stop_reason"] != ("death" if dead else "turns")
            or summary["dead"] != dead or (dead and summary["death_cause"] != death_cause)
            or summary["loaded"] != (saved_turn is not None) or summary.get("loaded_turn") != saved_turn):
        raise ValueError(f"{run_id}: native logs or terminal summary differ from the pinned run")
    messages = list(message_rows(sources["messages"][1]))
    traces, _, trace_count = read_native_trace(sources["trace"][1], states, keys, run_id)
    if not trace_count or not messages:
        raise ValueError(f"{run_id}: empty native trace or messages")
    birth = saved_turn is None
    completeness = "selected_save_to_cap" if not birth else "birth_to_death" if dead else "birth_to_cap"
    ledger_source, receipt_url = ledger
    insert(connection, "run", run_id=run_id, cohort="ordinary_birth" if birth else "selected_save", arm=arm,
           receipt_url=receipt_url, core_commit=CORE, engine_commit=ENGINE, settings_ref=sources["params"][0],
           seed=seed, character_class=character_class, race=race, start_save_sha256=saved_sha,
           trace_complete=1, completeness=completeness,
           terminal_turn=terminal_turn, terminal_outcome="dead" if dead else "alive_at_cap",
           trace_rows=trace_count, message_rows=len(messages), source_receipt=ledger_source,
           receipt_line=line, classification=f"ordinary_{tier}" if birth else "selected_save_pilot")
    add_sources(connection, run_id, sources)
    dungeon_turns = add_depth_exposure(connection, run_id, states, expected_turns)
    connection.execute("UPDATE run SET dungeon_turns = ? WHERE run_id = ?", (dungeon_turns, run_id))
    town_entries = sum(previous.depth > 0 and current.depth == 0 for previous, current in zip(states[1:], states[2:]))
    insert(connection, "zoo917_run", run_id=run_id, start_id=start_id, binary_sha256=TIERS[tier][3], horde_wait=enabled,
           max_character_level=summary["max_clevel"], deepest_observed_depth=max(state.depth for state in states[1:]),
           last_sample_depth=states[-1].depth, unsampled_tail_turns=terminal_turn - states[-1].turn, town_entries=town_entries)
    source_id = sources["messages"][0]
    for kind, message, related_line, state_line in evaluate_messages(messages, states):
        if kind == "horde_fire" and not enabled:
            raise ValueError(f"{run_id}: horde activation in the control arm")
        insert(connection, "zoo917_observation", run_id=run_id, source_id=source_id, source_line=message.line,
               engine_turn=message.turn, frame=message.frame, kind=kind, related_line=related_line,
               observed_state_line=state_line, text=message.text)
    add_ordinary(connection, run_id, sources, messages, states, traces, range(0), terminal_turn,
                 expanded=True, delayed_recall=True, unclassified_types=unclassified_types)
    return settings


def birth_receipts(ledger_path, tier):
    first, end, _, binary = TIERS[tier]
    expected = {r["seed"]: (r["race"], r["character_class"]) for r in ordinary_roster()[first:end]}
    with evidence_record(str(ledger_path)):
        receipts = list(json_rows(ledger_path))
        starts = defaultdict(set)
        for line, row in receipts:
            arm = row["profile"].removeprefix(PROFILE)
            seed = row["seed"]
            outcome, final_turn = row["outcome"], row["final"]["turn"]
            valid_end = (outcome == "turn_cap" and final_turn == 200000) or (
                tier == "medium" and outcome == "death" and 0 < final_turn <= 200000 and row["cause"]
            )
            if (arm not in ("ship", "horde-wait-off") or arm in starts[seed]
                    or expected.get(seed) != (row["played_race"], row["played_class"])
                    or row["suite"] != f"classes-1800-200k-{tier}" or row["cap"] != 200000
                    or row["specimen_ref"] != CORE or row["config_error"] is not None or not valid_end
                    or row["binary_sha256"] != binary or row["source_sha256"] != SOURCE_HASH
                    or row["engine_upstream"] != ENGINE or not row["evidence"]["complete"]):
                raise ValueError(f"{ledger_path}:{line}: unexpected {tier} receipt")
            starts[seed].add(arm)
    if starts.keys() != expected.keys() or any(len(arms) != 2 for arms in starts.values()):
        raise ValueError(f"{ledger_path}: expected {len(expected)} complete {tier} pairs")
    return receipts


def shard_members(evidence, scratch, artifact_id, shard, wanted, extracted):
    inner = f"raw-4.2.6-reborn-rust-trackp-122ca211-{shard}.tgz"
    with zipfile.ZipFile(evidence.get(artifact_id)) as outer, outer.open(inner) as payload:
        with tarfile.open(fileobj=payload, mode="r|gz") as archive:
            extract_native_members(archive, scratch, wanted, artifact_id, extracted)


def index_births(connection, evidence, scratch, unclassified_types, tier="pilot"):
    prefix = "zoo917" if tier == "pilot" else f"zoo917-{tier}"
    ledger_key = f"{prefix}-cells"
    ledger, ledger_path = evidence.source(ledger_key)
    receipts = birth_receipts(ledger_path, tier)
    wanted = {f"{row['evidence']['cell']}/{file}" for _, row in receipts for file in FILES.values()}
    shards = TIERS[tier][2]
    scratch.mkdir(parents=True, exist_ok=True)
    pairs, seen = defaultdict(dict), set()

    def index_cell(line, row, extracted):
        with evidence_record(f"{ledger} line {line}"):
            arm = row["profile"].removeprefix(PROFILE)
            seed = row["seed"]
            run_id = f"zoo-917-birth-{arm}-{seed}"
            print(f"Indexing {run_id}", flush=True)
            sources = {}
            hashes = {}
            for role, name in FILES.items():
                member = f"{row['evidence']['cell']}/{name}"
                artifact_id, path = extracted[member]
                shard = artifact_id.rsplit("-", 1)[1]
                inner = f"raw-4.2.6-reborn-rust-trackp-122ca211-{shard}.tgz"
                expected = row["evidence"]["files"][name]
                sources[role] = evidence.source(artifact_id, f"{inner}!{member}", path, expected)
                hashes[role] = expected["sha256"]
            identity = (seed, row["played_race"], row["played_class"])
            receipt = ledger, evidence.items[ledger_key]["original_url"] + f"#L{line}"
            sampled_turns = row["return_activity"]["sampled_dungeon_turns"]
            death_cause = row["cause"] if row["outcome"] == "death" else None
            values = index_run(connection, run_id, str(seed), identity, arm, sources, receipt, line, sampled_turns,
                               unclassified_types=unclassified_types, tier=tier, final_turn=row["final"]["turn"],
                               death_cause=death_cause)
            pairs[seed][arm] = (*identity, values, death_cause, row["final"], *(hashes[role] for role in PAIR_STREAMS))

    # Release each expanded shard before extracting the next. Keep pilot import order stable.
    groups = [range(shards)] if tier == "pilot" else [(shard,) for shard in range(shards)]
    for group in groups:
        with TemporaryDirectory(dir=scratch) as staged:
            extracted = {}
            for shard in group:
                shard_members(evidence, Path(staged), f"{prefix}-raw-{shard}", shard, wanted, extracted)
            if repeated := seen.intersection(extracted):
                raise ValueError(f"{tier}: duplicate ordinary archive members {sorted(repeated)}")
            seen.update(extracted)
            for line, row in receipts:
                cell = row["evidence"]["cell"]
                if f"{cell}/summary.json" in extracted:
                    index_cell(line, row, extracted)
    if missing := wanted - seen:
        raise ValueError(f"{tier}: missing ordinary archive members {sorted(missing)}")
    verify_pair_identity(pairs)


def verify_pair_identity(pairs):
    for start_id, arms in pairs.items():
        if arms.keys() != {"ship", "horde-wait-off"} or arms["ship"] != arms["horde-wait-off"]:
            raise ValueError(f"Zoo #917 {start_id}: paired identity, settings or observed streams differ")


def index_saved_starts(connection, evidence, scratch, unclassified_types):
    _, roster_path = evidence.source("zoo917-saved-cohort")
    roster = json.loads(roster_path.read_text(encoding="utf-8"))
    if roster["source"] != CORE or roster["turn_budget"] != 150000:
        raise ValueError("unexpected Zoo #917 saved-start roster")
    cases = {case["id"]: case for case in roster["cases"]}
    pairs = defaultdict(dict)
    for shard in range(2):
        artifact_id = f"zoo917-saved-{shard}"
        with zipfile.ZipFile(evidence.get(artifact_id)) as archive:
            shard_scratch = scratch / str(shard)
            ledger, path = evidence.source(artifact_id, "cells.jsonl", extract_member(archive, "cells.jsonl", shard_scratch))
            for line, row in json_rows(path):
                with evidence_record(f"{ledger} line {line}"):
                    case = row["case"]
                    name = case["id"]
                    arm = {"ship": "ship", "off": "horde-wait-off"}[row["arm"]]
                    run_id = f"zoo-917-save-{arm}-{name}"
                    process = row["process"]
                    if (case != cases[name] or arm in pairs[name] or row["exit_code"] != 0
                            or row["turn_cap"] != case["turn"] + 150000
                            or process["executable_sha256_before"] != BINARY or process["executable_sha256_after"] != BINARY):
                        raise ValueError(f"{run_id}: unexpected saved-start receipt")
                    print(f"Indexing {run_id}", flush=True)
                    sources = {}
                    for role, filename in FILES.items():
                        member = f"{row['trace']}/{filename}"
                        sources[role] = evidence.source(artifact_id, member, extract_member(archive, member, shard_scratch))
                    save = f"{name}.save"
                    save_path = extract_member(archive, save, shard_scratch)
                    if digest(save_path) != case["save_sha256"] or digest(sources["keys"][1]) != row["keys_sha256"]:
                        raise ValueError(f"{run_id}: saved start or key stream differs from the receipt")
                    sources["start_save"] = evidence.source(artifact_id, save, save_path)
                    identity = (case["seed"], case["race"], case["class"])
                    receipt = (ledger, evidence.items[artifact_id]["original_url"])
                    values = index_run(connection, run_id, name, identity, arm, sources, receipt, line,
                                       unclassified_types=unclassified_types, saved_turn=case["turn"],
                                       saved_sha=case["save_sha256"])
                    pairs[name][arm] = (values, *(digest(sources[role][1]) for role in PAIR_STREAMS))
    if len(cases) != 5 or pairs.keys() != cases.keys():
        raise ValueError("Zoo #917 does not cover the five original saved starts")
    verify_pair_identity(pairs)


def import_zoo917(connection, scratch, cache, manifest, *, ladder=False):
    evidence = Evidence(ROOT / "evidence/zoo-917.json" if ladder else manifest, cache, connection)
    unclassified_types = Counter()
    index_births(connection, evidence, scratch / "births", unclassified_types)
    if ladder:
        tier_evidence = Evidence(manifest, cache, connection)
        for tier in ("small", "medium"):
            index_births(connection, tier_evidence, scratch / tier, unclassified_types, tier)
    register_ordinary_starts(connection, CORE, covered=360 if ladder else 18)
    index_saved_starts(connection, evidence, scratch / "saved", unclassified_types)
    report_unclassified_message_types(unclassified_types)
