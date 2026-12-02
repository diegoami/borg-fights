"""Build the first library from the pinned zoo, smoke and Cemetery sources."""
from collections import Counter
import json
import logging
from pathlib import Path
import re
import tarfile
import zipfile

from evidence import Evidence, evidence_record, open_text
from zoo_evidence import (
    Message, completed_recall_waits, decision_for_frame, json_rows, key_rows,
    message_rows, ordinary_episodes, ordinary_outcome, rankings, state_rows, trace_rows,
    trace_state, traces_in_window,
)

ROOT = Path(__file__).resolve().parents[1]
LOGGER = logging.getLogger(__name__)
PILOT_CORE = "69f1288393571305be3bc66529956a30463ca151"
FANG_FRAME = 19214
MAGE_CORE = "e1ce74903424b381a5d49f08bb1416b036204fb7"
ENGINE = "c14fa18b0c94c29904ce834f243a5d2af1152935"
PILOT_FILES = {
    "trace": "trace-core.jsonl", "messages": "messages.log", "state": "state.log",
    "keys": "keys.log", "settings": "settings-resolved.json", "summary": "summary.json",
}
FANG_SEED = 515721089
PILOT_PROFILE = "reborn-hopeless-fight-1678-69f12883-pilot-"


def encode(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False) if value is not None else None


def insert(connection, table, **row):
    columns = ", ".join(row)
    marks = ", ".join("?" for _ in row)
    connection.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})", tuple(row.values()))


def add_sources(connection, run_id, sources):
    for role, (source_id, _) in sources.items():
        insert(connection, "run_source", run_id=run_id, role=role, source_id=source_id)


def add_decision(connection, fight_id, source_id, trace, **extra):
    line, row, start, end = trace
    location = f"{source_id} line {line}"
    invocations, winner = rankings(row, location)
    with evidence_record(location):
        insert(connection, "decision", fight_id=fight_id, think=row["think"],
               engine_turn=row["turn"], hp=row["hp"], sp=row["sp"], borg_turn=row["borg_turn"],
               trace_schema=row["schema"], trace_state=encode(trace_state(row)),
               root_check=row["check"], source_location=row["check_source"], attack_winner=winner,
               attack_rankings=encode(invocations), queued_keys=encode(row["keys"]),
               source_id=source_id, source_line=line, key_start_frame=start, key_end_frame=end,
               evidence_ref=location, **extra)


def add_event(connection, fight_id, source_id, message, kind, think=None):
    insert(connection, "event", fight_id=fight_id, source_id=source_id, source_line=message.line,
           engine_turn=message.turn, frame=message.frame, think=think, kind=kind,
           assertion="borg" if message.borg else "engine", text=message.text)


def selected_cells(ledger):
    cells = []
    counts = Counter()
    for line, receipt in json_rows(ledger):
        arm = receipt["profile"].removeprefix(PILOT_PROFILE)
        counts[arm] += 1
        if receipt["specimen_ref"] != PILOT_CORE or not receipt["evidence"]["complete"]:
            raise ValueError(f"unexpected reviewed pilot receipt at line {line}")
        if arm == "ship" or (arm == "hopeless" and receipt["seed"] == FANG_SEED):
            cells.append((receipt["evidence"]["cell"], line, arm, receipt))
    if counts != {"ship": 18, "hopeless": 18, "race-only": 18} or len({c[0] for c in cells}) != 19:
        raise ValueError(f"reviewed pilot inventory differs: {counts}")
    return sorted(cells)


def extract_pilot(evidence, scratch, cells):
    wanted = {f"{cell}/{name}" for cell, *_ in cells for name in PILOT_FILES.values()}
    extracted = {}
    for shard in range(3):
        artifact_id = f"pilot-raw-{shard}"
        with tarfile.open(evidence.get(artifact_id), "r|gz") as archive:
            extract_native_members(archive, scratch, wanted, artifact_id, extracted)
    if missing := wanted - extracted.keys():
        raise ValueError(f"pilot archive members missing: {sorted(missing)}")
    return extracted


def extract_native_members(archive, scratch, wanted, artifact_id, extracted):
    for item in archive:
        member = item.name.removeprefix("./")
        if member not in wanted:
            continue
        if not item.isfile() or member in extracted:
            raise ValueError(f"invalid or duplicate pilot member {member}")
        path = member_path(scratch, member)
        path.parent.mkdir(parents=True, exist_ok=True)
        with archive.extractfile(item) as source, path.open("wb") as target:
            while chunk := source.read(1024 * 1024):
                target.write(chunk)
        extracted[member] = (artifact_id, path)


def read_native_trace(path, states, keys, run_id, forced=None):
    traces = {}
    reviewed = {}
    trace_count = 0
    for trace in trace_rows(path, states, keys, forced):
        trace_count += 1
        if trace[1]["think"] != trace_count:
            raise ValueError(f"{run_id}: gap in native core trace")
        if trace[2] is not None and trace[1]["depth"] > 0:
            # A nested think may report the same queued input. Suppress ambiguous joins.
            traces[trace[2]] = None if trace[2] in traces else trace
        if forced and trace[1]["think"] in forced:
            reviewed[trace[1]["think"]] = trace
    return {frame: trace for frame, trace in traces.items() if trace is not None}, reviewed, trace_count


def add_ordinary(connection, run_id, sources, messages, states, traces, reserved, terminal_turn, expanded=False,
                 *, delayed_recall=False, unclassified_types=None):
    source_id = sources["messages"][0]

    def report_unconfirmed_exit(message, depth, next_depth):
        LOGGER.warning(
            "%s: %s line %d, turn %d, frame %d: unconfirmed level exit (depth %d, next depth %s): %s",
            run_id, source_id, message.line, message.turn, message.frame, depth,
            next_depth if next_depth is not None else "unavailable", message.text,
        )

    starts = sorted(traces)
    waits = list(completed_recall_waits(messages)) if expanded else []
    used_starts = set()
    used_thinks = set()
    for episode, terminal in ordinary_episodes(messages, states, reserved, terminal_turn, report_unconfirmed_exit,
                                               expanded=expanded, delayed_recall=delayed_recall,
                                               unclassified_types=unclassified_types):
        first = episode[0][2]
        state = states[first.frame]
        last = terminal[1] if terminal else episode[-1][2]
        outcome, outcome_message, participants = ordinary_outcome(episode, terminal)
        outcome_turn = outcome_message.turn if outcome_message else None
        encounter_traces = [
            trace for trace in traces_in_window(traces, starts, first.frame, last.frame)
            if states[trace[2]].visit == state.visit and trace[3] >= first.frame
            and trace[1]["think"] not in used_thinks
        ]
        used_thinks.update(trace[1]["think"] for trace in encounter_traces)
        first_think = encounter_traces[0][1]["think"] if encounter_traces else None
        last_think = encounter_traces[-1][1]["think"] if encounter_traces else None
        fight_id = f"{run_id}/v{state.visit}/k{first.frame}"
        start_message_line = first.line if fight_id in used_starts else None
        used_starts.add(fight_id)
        if start_message_line is not None:
            fight_id += f"/m{start_message_line}"
        escape = None
        if outcome == "escaped":
            escape = "recall" if "yanked" in last.text else "stairs"
        insert(connection, "fight", fight_id=fight_id, run_id=run_id, level_visit=state.visit,
               first_frame=first.frame, start_message_line=start_message_line, last_frame=last.frame, first_think=first_think,
               last_think=last_think, first_engine_turn=min(first.turn, encounter_traces[0][1]["turn"])
               if encounter_traces else first.turn, outcome_turn=outcome_turn, depth=state.depth,
               character_level=state.level, outcome=outcome, escape_method=escape,
               boundary="observed_exchange_v2" if expanded else "observed_exchange", participants=encode(participants),
               evidence_ref=f"{source_id} lines {first.line}-{last.line}")
        fight_starts = [trace[2] for trace in encounter_traces]
        events = [(kind, message) for kind, _, message in episode]
        if terminal:
            events.append(terminal)
        by_frame = {}
        linked = {}
        for kind, message in events:
            frame = decision_for_frame(message.frame, fight_starts)
            if frame is not None and not message.borg and message.frame <= traces[frame][3]:
                by_frame.setdefault(frame, []).append((kind, message))
                linked[message.line] = traces[frame][1]["think"]
        for trace in encounter_traces:
            observed = by_frame.get(trace[2], [])
            hits = [msg.text for kind, msg in observed if kind in {"action", "kill"}]
            replies = [msg.text for kind, msg in observed if kind == "reply"]
            add_decision(connection, fight_id, sources["trace"][0], trace,
                         executed_action="\n".join(hits) if hits else None,
                         reply="\n".join(replies) if replies else None)
        for kind, message in events:
            add_event(connection, fight_id, source_id, message, kind, linked.get(message.line))
        end = outcome_message or last
        for charged, arrived in waits:
            if charged.line < end.line and first.line <= arrived.line:
                insert(connection, "ordinary_recall_overlap", fight_id=fight_id, source_id=source_id,
                       charged_line=charged.line, arrival_line=arrived.line,
                       charged_turn=charged.turn, arrival_turn=arrived.turn)


def add_depth_exposure(connection, run_id, states, expected_turns=None):
    elapsed = Counter({state.depth: 0 for state in states[1:] if state.depth > 0})
    for previous, current in zip(states[1:], states[2:]):
        if previous.depth > 0:
            elapsed[previous.depth] += max(0, current.turn - previous.turn)
    observed_turns = sum(elapsed.values())
    if expected_turns is not None and observed_turns != expected_turns:
        raise ValueError(f"{run_id}: per-depth turns differ from the Zoo dungeon-turn receipt")
    connection.executemany("INSERT INTO ordinary_depth_exposure VALUES (?, ?, ?)",
                           ((run_id, depth, ticks) for depth, ticks in sorted(elapsed.items())))
    return observed_turns


def report_unclassified_message_types(counts):
    print(f"Unclassified dungeon engine messages by native type (includes routine messages) "
          f"{json.dumps(dict(sorted(counts.items())))}", flush=True)


def ordinary_roster():
    path = ROOT / "evidence/ordinary-roster.json"
    roster = json.loads(path.read_text())
    starts = roster["starts"]
    if len(starts) != 360 or [start["ordinal"] for start in starts] != list(range(1, 361)):
        raise ValueError(f"{path}: invalid ordinary suite roster")
    return starts


def register_ordinary_starts(connection, core=PILOT_CORE, covered=18):
    starts = ordinary_roster()
    indexed = {}
    for seed, race, cls, run_id, revision in connection.execute("""
        SELECT seed, race, character_class, run_id, core_commit
        FROM run WHERE classification IN ('ordinary_pilot', 'ordinary_small', 'ordinary_medium') AND arm = 'ship'
    """):
        if revision != core or seed in indexed:
            raise ValueError(f"{run_id}: wrong specimen or repeated ordinary birth")
        indexed[seed] = race, cls, run_id
    expected = {start["seed"] for start in starts[:covered]}
    if indexed.keys() != expected:
        raise ValueError(f"the Zoo evidence does not cover exactly starts 1–{covered}")
    for start in starts:
        run = indexed.get(start["seed"])
        if run and run[:2] != (start["race"], start["character_class"]):
            raise ValueError(f"{run[2]}: Zoo race or class differs from the pinned suite")
        insert(connection, "ordinary_start", **start, run_id=run[2] if run else None)


def import_pilot(connection, evidence, scratch, references, expanded_ordinary):
    ledger_id, ledger = evidence.source("pilot-cells")
    cells = selected_cells(ledger)
    extracted = extract_pilot(evidence, scratch, cells)
    fang_prefixes = {}
    unclassified_types = Counter() if expanded_ordinary else None
    for cell, line, arm, receipt in cells:
        seed = receipt["seed"]
        run_id = f"zoo-904-{arm}-{seed}"
        print(f"Indexing {run_id}", flush=True)
        sources = {}
        for role, name in PILOT_FILES.items():
            member = f"{cell}/{name}"
            artifact_id, path = extracted[member]
            sources[role] = evidence.source(artifact_id, member, path, receipt["evidence"]["files"][name])
        states = state_rows(sources["state"][1])
        keys = key_rows(sources["keys"][1])
        summary = json.loads(sources["summary"][1].read_text())
        settings = json.loads(sources["settings"][1].read_text())["effective_settings"]
        if (len(states) != len(keys) or len(keys) - 1 != summary["keys"]
                or settings.get("hopeless_fight", 0) != (arm == "hopeless")
                or summary["game_turns"] != receipt["final"]["turn"] or summary["dead"]):
            raise ValueError(f"{run_id}: native logs, settings or summary differ from the expected receipt")
        messages = list(message_rows(sources["messages"][1]))
        reference = references["fang"].get(arm) if seed == FANG_SEED else None
        forced = {item["think"]: item["key_start"] for item in reference["decisions"]} if reference else None
        traces, reviewed, trace_count = read_native_trace(sources["trace"][1], states, keys, run_id, forced)
        insert(connection, "run", run_id=run_id, cohort="ordinary_birth", arm=arm,
               receipt_url=evidence.items["pilot-cells"]["original_url"] + f"#L{line}",
               core_commit=PILOT_CORE, engine_commit=receipt["engine_upstream"],
               settings_ref=sources["settings"][0], seed=seed, character_class=receipt["played_class"],
               race=receipt["played_race"], trace_complete=1, completeness="birth_to_cap",
               terminal_turn=summary["game_turns"], terminal_outcome="alive_at_cap",
               trace_rows=trace_count, message_rows=len(messages), source_receipt=ledger_id,
               receipt_line=line, classification="ordinary_pilot",
               dungeon_turns=receipt["return_activity"]["sampled_dungeon_turns"])
        add_sources(connection, run_id, sources)
        reserved = range(0)
        if reference:
            fang_prefixes[arm] = (keys[:FANG_FRAME + 1], states[:FANG_FRAME + 1], messages[:42196])
            reserved = add_fang(connection, run_id, sources, states, messages, reviewed, reference)
        # Index the ordinary cohort, plus only the designated reference on the enabled arm.
        if arm == "ship":
            add_ordinary(connection, run_id, sources, messages, states, traces, reserved,
                         summary["game_turns"], expanded_ordinary, unclassified_types=unclassified_types)
            if expanded_ordinary:
                add_depth_exposure(connection, run_id, states, receipt["return_activity"]["sampled_dungeon_turns"])
    if fang_prefixes["ship"] != fang_prefixes["hopeless"]:
        raise ValueError("the Fang pair differs in keys, state or messages before the first choice")
    if unclassified_types is not None:
        report_unclassified_message_types(unclassified_types)


def reviewed_message(messages, line, text):
    if not isinstance(line, int) or not 1 <= line <= len(messages):
        raise ValueError(f"reviewed message line {line!r} is outside the {len(messages)} retained lines")
    message = messages[line - 1]
    if message.line != line or text not in message.text:
        raise ValueError(f"reviewed message {line} differs: expected {text!r}, got {message.text!r}")
    return message


def reviewed_state(states, frame, source):
    if not isinstance(frame, int) or not 0 < frame < len(states):
        raise ValueError(f"{source}: reviewed state frame {frame!r} is missing")
    return states[frame]


def reviewed_trace(traces, think, source):
    if think not in traces:
        raise ValueError(f"{source}: reviewed think {think} is missing")
    return traces[think]


def add_fang(connection, run_id, sources, states, messages, reviewed, reference):
    first = reviewed_message(messages, *reference["contact"])
    terminal = reviewed_message(messages, *reference["terminal"])
    end = reviewed_message(messages, *reference.get("follow_up", reference["terminal"]))
    state_id = sources["state"][0]
    trace_id = sources["trace"][0]
    state = reviewed_state(states, first.frame, state_id)
    after_exit = reviewed_state(states, end.frame + 1, state_id)
    if state.depth != 1 or after_exit.depth != 0:
        raise ValueError(f"{run_id}: reviewed arrival differs from per-key engine state")
    items = reference["decisions"]
    if not items:
        raise ValueError(f"{run_id}: reviewed Fang decisions are empty")
    fight_id = f"{run_id}/v{state.visit}/t{items[0]['think']}"
    message_id = sources["messages"][0]
    insert(connection, "fight", fight_id=fight_id, run_id=run_id, level_visit=state.visit,
           first_frame=first.frame, last_frame=end.frame, first_think=items[0]["think"],
           last_think=items[-1]["think"], first_engine_turn=first.turn, outcome_turn=terminal.turn,
           depth=state.depth, character_level=state.level, outcome=reference["outcome"],
           escape_method=reference.get("escape_method"), reference_case="fang", boundary="reviewed",
           participants=encode(["Fang, Farmer Maggot's Dog"]),
           evidence_ref=f"{message_id} lines {first.line}-{end.line}")
    add_event(connection, fight_id, message_id, first, "contact")
    for item in items:
        think = item["think"]
        observed = [(kind, reviewed_message(messages, line, text)) for kind, line, text in item["events"]]
        reply = [msg.text for kind, msg in observed if kind == "reply"]
        action = item.get("action")
        if "movement" in item:
            before, after = (reviewed_state(states, index, state_id) for index in item["movement"])
            if before.grid == after.grid or before.depth != after.depth:
                raise ValueError(f"{fight_id}: reviewed movement does not match state log")
        add_decision(connection, fight_id, trace_id, reviewed_trace(reviewed, think, trace_id),
                     pre_action_state=encode(item.get("pre_action")), inner_branch=item.get("branch"),
                     executed_action=action, reply="\n".join(reply) if reply else None,
                     resource_change=encode(item.get("cost")))
        for kind, msg in observed:
            add_event(connection, fight_id, message_id, msg, kind, think)
        if "movement" in item:
            add_state_event(connection, fight_id, state_id, item["movement"][1], after, think)
    return range(first.frame, end.frame + 1)


def add_state_event(connection, fight_id, source_id, frame, state, think):
    insert(connection, "event", fight_id=fight_id, source_id=source_id, source_line=frame,
           engine_turn=state.turn, frame=frame, think=think, kind="effect",
           assertion="state", text=state.raw)


def member_path(scratch, member):
    relative = Path(member)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"invalid evidence member: {member}")
    return scratch / relative


def extract_member(archive, member, scratch):
    """Read only explicitly named regular evidence members."""
    path = member_path(scratch, member)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(archive, zipfile.ZipFile):
        archive_name = archive.filename
        with evidence_record(f"{archive_name}:{member}"):
            entry = archive.getinfo(member)
        if entry.is_dir():
            raise ValueError(f"{archive_name}:{member}: expected a file")
        stream = archive.open(entry)
    else:
        archive_name = archive.name
        with evidence_record(f"{archive_name}:{member}"):
            entry = archive.getmember(member)
        if not entry.isfile():
            raise ValueError(f"{archive_name}:{member}: expected a regular file")
        stream = archive.extractfile(entry)
    with stream as source, path.open("wb") as target:
        while chunk := source.read(1024 * 1024):
            target.write(chunk)
    return path


def add_reference(connection, run_id, case, sources, traces, messages, items, outcome, terminal,
                  depth, level, first, participants, level_visit=None):
    if not items:
        raise ValueError(f"{run_id}: reviewed {case} decisions are empty")
    first_think, last_think = items[0]["think"], items[-1]["think"]
    fight_id = f"{run_id}/t{first_think}"
    source_id = sources["messages"][0]
    trace_id = sources["trace"][0]
    first_trace = reviewed_trace(traces, first_think, trace_id)
    insert(connection, "fight", fight_id=fight_id, run_id=run_id, level_visit=level_visit,
           first_frame=first.frame, last_frame=terminal.frame, first_think=first_think, last_think=last_think,
           first_engine_turn=first_trace[1]["turn"], outcome_turn=terminal.turn,
           depth=depth, character_level=level, outcome=outcome, reference_case=case, boundary="reviewed",
           participants=encode(participants), evidence_ref=f"{source_id} lines {first.line}-{terminal.line}")
    if not any(first.line == line for item in items for _, line, _ in item["events"]):
        add_event(connection, fight_id, source_id, first, "contact")
    for item in items:
        observed = [(kind, reviewed_message(messages, line, text)) for kind, line, text in item["events"]]
        reply = [msg.text for kind, msg in observed if kind == "reply"]
        think = item["think"]
        add_decision(connection, fight_id, trace_id, reviewed_trace(traces, think, trace_id),
                     pre_action_state=encode(item.get("pre_action")), inner_branch=item.get("branch"),
                     executed_action=item["action"], reply="\n".join(reply) if reply else None,
                     resource_change=encode(item.get("cost")))
        for kind, msg in observed:
            add_event(connection, fight_id, source_id, msg, kind, think)


def import_smoke(connection, evidence, scratch, references):
    paths = {
        **PILOT_FILES, "params": "params-core.json", "config": "config.txt",
        "trace_off_summary": "trace-off-summary.json",
    }
    artifact_id = "smoke-replay"
    with tarfile.open(evidence.get(artifact_id)) as archive:
        build_id = evidence.source(artifact_id, "BUILD_ID", extract_member(archive, "BUILD_ID", scratch))
        for arm, reference in references.items():
            sources = {"build": build_id}
            for role, name in paths.items():
                member = f"{arm}/{name}"
                sources[role] = evidence.source(artifact_id, member, extract_member(archive, member, scratch))
            for role in ("keys", "messages", "state"):
                original = evidence.source(f"smoke-{arm}-original-{role}")
                sources[f"original_{role}"] = original
                member = f"{arm}/trace-off-{paths[role]}"
                trace_off_source = evidence.source(artifact_id, member, extract_member(archive, member, scratch))
                sources[f"trace_off_{role}"] = trace_off_source
                reproduced = sources[role][1].read_text()
                with open_text(original[1]) as recorded:
                    if recorded.read() != reproduced or trace_off_source[1].read_text() != reproduced:
                        raise ValueError(f"{arm}: historical or trace-off {role} stream did not reproduce")
            summary = json.loads(sources["summary"][1].read_text())
            trace_off = json.loads(sources["trace_off_summary"][1].read_text())
            params = {row["name"]: row["value"] for row in json.loads(sources["params"][1].read_text())
                      if row["name"] == "hopeless_fight"}
            if (params.get("hopeless_fight") != (arm == "on") or not summary["game_options"]["birth_no_recall"]
                    or summary["dead"] != (arm == "on") or summary["seed"] != 592754909
                    or any(summary[field] != trace_off[field] for field in ("game_turns", "keys", "dead", "death_cause"))):
                raise ValueError(f"unexpected smoke settings or result for {arm}")
            messages = list(message_rows(sources["messages"][1]))
            states, keys = state_rows(sources["state"][1]), key_rows(sources["keys"][1])
            forced = {item["think"]: item["key_start"] for item in reference["decisions"] if "key_start" in item}
            traces = {trace[1]["think"]: trace for trace in trace_rows(sources["trace"][1], states, keys, forced)}
            run_id = f"smoke-mage-overexert-4-{arm}"
            insert(connection, "run", run_id=run_id, cohort="smoke", arm=arm,
                   receipt_url=evidence.items[artifact_id]["url"], source_receipt=sources["summary"][0],
                   core_commit=evidence.items[artifact_id]["revision"], engine_commit=ENGINE,
                   settings_ref=sources["config"][0], seed=summary["seed"], character_class=summary["class"],
                   race=summary["race"], trace_complete=1, completeness="smoke_complete",
                   terminal_turn=summary["game_turns"], terminal_outcome="dead" if summary["dead"] else "alive_at_cap",
                   trace_rows=len(traces), message_rows=len(messages), classification="synthetic_smoke")
            add_sources(connection, run_id, sources)
            add_reference(connection, run_id, "kobold", sources, traces, messages, reference["decisions"],
                          "dead" if summary["dead"] else "won", reviewed_message(messages, *reference["terminal"]),
                          2, 1, reviewed_message(messages, *reference["contact"]), ["kobold"], 1)


def import_mage(connection, evidence, references):
    sources = {role: evidence.source(f"mage-{role}") for role in
               ("decisions", "frames", "messages", "recording", "seed", "settings", "reload", "save")}
    sources["trace"] = sources.pop("decisions")
    messages = []
    for line, row in json_rows(sources["messages"][1]):
        with evidence_record(f"{sources['messages'][0]} line {line}"):
            messages.append(Message(line, row["frame"], row["turn"], row["text"]))
    traces = {trace[1]["think"]: trace for trace in trace_rows(sources["trace"][1])}
    terminal = reviewed_message(messages, 1991, "You die.")
    frame_id, frame_path = sources["frames"]
    frames = list(json_rows(frame_path))
    if not frames:
        raise ValueError(f"{frame_id}: missing final Mage frame")
    frame_line, death = frames[-1]
    with evidence_record(f"{frame_id} line {frame_line}"):
        if (terminal.turn != death["turn"] or not death["dead"] or death["depth"] != 12
                or death["cause"] != "a snaga"):
            raise ValueError("the final Mage frame does not corroborate the death message")
    seed = json.loads(sources["seed"][1].read_text())["seed"]
    original = "mage-1677-recording"
    insert(connection, "run", run_id=original, cohort="ordinary_birth", arm="recorded",
           receipt_url=evidence.items["mage-recording"]["original_url"], source_receipt=sources["recording"][0],
           core_commit=MAGE_CORE, engine_commit=ENGINE, settings_ref=sources["settings"][0],
           seed=seed, character_class="Mage", race="Gnome", trace_complete=0, completeness="terminal_excerpt",
           terminal_turn=terminal.turn, terminal_outcome="dead", trace_rows=len(traces), message_rows=len(messages),
           classification="watched_ordinary_birth")
    add_sources(connection, original, {key: value for key, value in sources.items() if key != "reload"})
    add_reference(connection, original, "mage", sources, traces, messages, references, "dead",
                  terminal, 12, 18, reviewed_message(messages, 1831, "(8/2)"), ["snaga", "other orcs"])
    reload = json.loads(sources["reload"][1].read_text())
    save = evidence.items["mage-save"]
    if not reload["loaded"] or reload["dead"] or reload["game_turns"] <= terminal.turn:
        raise ValueError("Mage fresh-memory reload receipt differs")
    run_id = "mage-1677-fresh-memory-reload"
    insert(connection, "run", run_id=run_id, cohort="selected_save", arm="fresh_memory",
           receipt_url=evidence.items["mage-reload"]["original_url"], source_receipt=sources["reload"][0],
           core_commit=MAGE_CORE, engine_commit=ENGINE, settings_ref=sources["settings"][0],
           start_save_sha256=save["sha256"], character_class="Mage", race="Gnome", trace_complete=0,
           completeness="reload_summary", terminal_turn=reload["game_turns"], terminal_outcome="alive_at_cap",
           classification="original_checkpoint_reload")
    add_sources(connection, run_id, {role: sources[role] for role in ("save", "reload", "settings")})
    insert(connection, "checkpoint", run_id=run_id, think=0, engine_turn=reload["loaded_turn"],
           save_sha256=save["sha256"], save_url=save["url"], original_source_url=save["original_url"],
           loaded=1, saved_rng_policy="keep-load-rng", replay_status="diverged",
           verification_ref="Original recording ends dead; fresh-memory reload receipt ends alive one tick later.")


def import_constructed_mage(connection, evidence):
    sources = {role: evidence.source(f"mage-constructed-{role}")
               for role in ("results", "recipe", "frontend", "variant")}
    result_id, result_path = sources["results"]
    arms = set()
    for line, row in json_rows(result_path):
        if row["crowd"] != "recorded" or row["seed"] != 1:
            continue
        arm = row["arm"]
        arms.add(arm)
        run_id = f"mage-1677-constructed-{arm.lower()}-recorded-crowd-1"
        outcome = {"turns": "alive_at_cap", "death": "dead"}.get(row["stop"], "stopped")
        insert(connection, "run", run_id=run_id, cohort="constructed", arm=arm,
               receipt_url=evidence.items["mage-constructed-results"]["original_url"] + f"#L{line}",
               source_receipt=result_id, receipt_line=line, core_commit=MAGE_CORE, engine_commit=ENGINE,
               settings_ref=sources["recipe"][0], seed=row["seed"], character_class="Mage", race="Gnome",
               trace_complete=0, completeness="constructed_summary", terminal_turn=row["end_turn"],
               terminal_outcome=outcome, classification="constructed_scratch_variant")
        add_sources(connection, run_id, sources)
    if arms != {"A", "B", "C"}:
        raise ValueError(f"constructed Mage receipt arms differ: {arms}")


def opening_prefix(path, role, horizon):
    prefix = []
    with open_text(path) as stream:
        for number, line in enumerate(stream, 1):
            with evidence_record(f"{path}:{number}"):
                if role == "trace":
                    turn = json.loads(line)["turn"]
                else:
                    turn_column = 1 if role == "messages" else 0
                    turn = int(line.split(maxsplit=2)[turn_column])
                if turn >= horizon:
                    break
                prefix.append(line)
    return prefix


def check_advanced_prefix(evidence, archive, scratch, name, case, hosted):
    artifact_id = "advanced-local"
    horizon = case["turn"] + 1000
    prefix_sources = {}
    for role, name_in_archive in {**PILOT_FILES, "config": "config.txt"}.items():
        if role == "settings":
            continue
        member = f"{name}/{name_in_archive}"
        prefix_sources[f"local_{role}"] = evidence.source(artifact_id, member,
                                                          extract_member(archive, member, scratch))
    summary_id, summary_path = prefix_sources["local_summary"]
    local = json.loads(summary_path.read_text())
    with evidence_record(summary_id):
        if not local["loaded"] or local["loaded_turn"] != case["turn"] or local["game_turns"] != horizon:
            raise ValueError(f"{summary_id}: local load receipt does not establish the verification window")
    for role in ("keys", "state", "messages", "trace"):
        expected = opening_prefix(hosted[role][1], role, horizon)
        actual = opening_prefix(prefix_sources[f"local_{role}"][1], role, horizon)
        if not actual or actual != expected:
            raise ValueError(f"{name}: local {role} differs within the {horizon}-tick comparison horizon")
    return prefix_sources, horizon


def import_advanced(connection, evidence, scratch):
    cohort_id, cohort_path = evidence.source("advanced-cohort")
    cohort = json.loads(cohort_path.read_text())
    expected = {case["id"]: case for case in cohort["cases"]}
    reviewed = set()
    with tarfile.open(evidence.get("advanced-local")) as local_archive:
        build_path = extract_member(local_archive, "BUILD_ID", scratch / "local")
        local_build = evidence.source("advanced-local", "BUILD_ID", build_path)
        if f"git_rev={cohort['source']}\n" not in build_path.read_text():
            raise ValueError("the local checkpoint replay build differs from the Zoo source pin")
        import_advanced_receipts(connection, evidence, scratch, cohort, cohort_id, cohort_path,
                                 expected, reviewed, local_archive, local_build)
    if reviewed != expected.keys():
        raise ValueError(f"selected saves missing: {sorted(expected.keys() - reviewed)}")


def read_native_config(path):
    settings = {}
    with open_text(path) as stream:
        for number, line in enumerate(stream, 1):
            key, separator, value = line.rstrip("\n").partition("=")
            if not key or not separator:
                raise ValueError(f"{path}:{number}: expected a key=value setting")
            settings[key] = value
    return settings


def import_advanced_receipts(connection, evidence, scratch, cohort, cohort_id, cohort_path,
                             expected, reviewed, local_archive, local_build):
    for shard in range(2):
        artifact_id = f"advanced-{shard}"
        with zipfile.ZipFile(evidence.get(artifact_id)) as archive:
            scratch_shard = scratch / str(shard)
            ledger = extract_member(archive, "cells.jsonl", scratch_shard)
            ledger_id, _ = evidence.source(artifact_id, "cells.jsonl", ledger)
            for line, receipt in json_rows(ledger):
                location = f"{ledger_id} line {line}"
                with evidence_record(location):
                    if receipt["arm"] != "ship":
                        continue
                    case = receipt["case"]
                    name, summary = case["id"], receipt["summary"]
                    if (case != expected.get(name) or name in reviewed or receipt["exit_code"] != 0
                            or not summary["loaded"] or summary["loaded_turn"] != case["turn"] or summary["dead"]
                            or summary["game_turns"] - case["turn"] != cohort["turn_budget"]
                            or "-keep-load-rng" not in receipt["process"]["command"]
                            or receipt["hopeless_settings"] != {"hopeless_fight": 0, "hopeless_min_attackers": 3}):
                        raise ValueError(f"{location}: unexpected selected-save receipt for {name}")
                    path = receipt["trace"]
                reviewed.add(name)
                sources = {
                    "config": f"{path}/config.txt", "settings": f"{path}/settings-resolved.json",
                    "trace": f"{path}/trace-core.jsonl", "keys": f"{path}/keys.log",
                    "state": f"{path}/state.log", "messages": f"{path}/messages.log",
                    "save": f"{name}.save",
                }
                sources = {role: evidence.source(artifact_id, member, extract_member(archive, member, scratch_shard))
                           for role, member in sources.items()}
                _, save_path = sources["save"]
                config = read_native_config(sources["config"][1])
                expected_save = {"sha256": case["save_sha256"], "bytes": save_path.stat().st_size}
                evidence.verify(save_path, expected_save)
                if config.get("save_sha256") != case["save_sha256"]:
                    raise ValueError(f"native opening save hash differs: {name}")
                local_sources, horizon = check_advanced_prefix(evidence, local_archive, scratch / "local", name,
                                                               case, sources)
                run_id = f"zoo-904-advanced-ship-{name}"
                item = evidence.items[artifact_id]
                insert(connection, "run", run_id=run_id, cohort="selected_save", arm="ship",
                       receipt_url=item["original_url"], source_receipt=ledger_id, receipt_line=line,
                       core_commit=cohort["source"], engine_commit=ENGINE, settings_ref=sources["settings"][0],
                       start_save_sha256=case["save_sha256"], character_class=case["class"], race=case["race"],
                       trace_complete=1, completeness="selected_save_to_cap", terminal_turn=summary["game_turns"],
                       terminal_outcome="alive_at_cap", classification="selected_save_inventory")
                add_sources(connection, run_id, {
                    **sources, **local_sources, "cohort": (cohort_id, cohort_path), "local_build": local_build,
                })
                insert(connection, "checkpoint", run_id=run_id, think=0, engine_turn=case["turn"],
                       save_sha256=case["save_sha256"], save_url=item["url"], save_member=sources["save"][0].split(":", 1)[1],
                       original_source_url=f"https://github.com/diegoami/borg-cemetery/blob/{case['cemetery']}/{case['file']}",
                       replay_status="reconstructed", loaded=1, saved_rng_policy="keep-load-rng",
                       verification_ref=f"{ledger_id} line {line}; local logs matched for turns < {horizon}")


def import_native(connection, scratch, cache, manifest, expanded_ordinary=False):
    evidence = Evidence(manifest, cache, connection)
    references = json.loads((ROOT / "evidence/references.json").read_text())
    with evidence_record("Zoo pilot"):
        import_pilot(connection, evidence, scratch / "pilot", references, expanded_ordinary)
        if expanded_ordinary:
            register_ordinary_starts(connection)
    with evidence_record("kobold smoke"):
        import_smoke(connection, evidence, scratch / "smoke", references["smoke"])
    with evidence_record("original Mage recording or reload"):
        import_mage(connection, evidence, references["mage"])
    with evidence_record("constructed Mage receipts"):
        import_constructed_mage(connection, evidence)
    with evidence_record("advanced checkpoint evidence"):
        import_advanced(connection, evidence, scratch / "advanced")
    observed = dict(connection.execute("SELECT reference_case, count(*) FROM fight WHERE reference_case IS NOT NULL GROUP BY 1"))
    if observed != {"fang": 2, "kobold": 2, "mage": 1}:
        raise ValueError(f"reference fight coverage differs: {observed}")
