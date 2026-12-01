"""Decode the native zoo logs without conflating the core queue and the engine."""
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
import json
import re

from evidence import evidence_record, open_text

DEPTH = re.compile(r"^\d+ (\S+) d(\d+)/\d+ hp\S+ sp\S+ f\S+ au\S+ xp\S+ lv(\d+)")
TARGET = re.compile(r"^# (?:Targeting (.+?) who has |Facing (.+?) at \()")
PROJECTILE = re.compile(r"^Your .+? (?:hits|misses) (.+?)\.")
RANGED_REPLY = re.compile(r"^(.+?)[,]? (?:fires an? (?:small |large )?(?:arrow|bolt|shot)|casts a spell at you)\b")
HIT = re.compile(r"^You (?:hit|miss|bite|claw|slash|punch|kick|strike|shoot|smite) (.+?)\.")
REPLY = re.compile(r"^(.+?)[,]? (?:hits|bites|claws|touches|kicks|punches|stings|butts|crushes|engulfs|crawls on|misses|gazes at|drools on) you\b")
KILL = re.compile(r"^(?:You have (?:slain|killed|destroyed) (.+?)|(.+?) (?:dies|is destroyed))\.")
LEVEL_EXIT = re.compile(r"^You (?:enter a maze of (?:up|down) staircases|feel yourself yanked (?:upwards|downwards))")
ATTACK = re.compile(r"^# Performing attack type ([1-9]\d*)\b")
THREAT_STAIRS = re.compile(r"^# Leaving by the stairs: a monster in stair scum \(danger \d+, (up|down)\)\.")
STAIR_EXIT = re.compile(r"^You enter a maze of (up|down) staircases\.")
SPECIAL_REPLY = re.compile(r"^(.+?),? (?:releases spores at you|makes a high-pitched shriek|conjures up scary horrors)\b")
ELEMENTAL_HIT = re.compile(r"^You (?:freeze|burn|shock|corrode|poison) (.+?)\.")
# Native message IDs from the pilot engine's list-message.h.
ENGINE_KILLS = {6, 148, 149}
ENGINE_HITS = {2, 3, 85, 141, 142, 143, 144, 145}
MONSTER_ATTACKS = {*range(34, 53), *range(92, 125), 138, 139, 140}
TRACE_VERSIONS = {"borg-reborn-rs/core-trace@1", "borg-reborn-rs/core-trace@2"}
ANONYMOUS_MONSTERS = {"it", "something"}
RECALL_ARRIVALS = {"You feel yourself yanked upwards!", "You feel yourself yanked downwards!"}


@dataclass(frozen=True)
class Message:
    line: int
    frame: int
    turn: int
    text: str
    type_id: int | None = None

    @property
    def borg(self):
        return self.text.startswith("#")


@dataclass(frozen=True)
class State:
    grid: str
    depth: int
    level: int
    visit: int
    turn: int
    raw: str


def message_rows(path):
    with open_text(path) as stream:
        for line, raw in enumerate(stream, 1):
            frame, turn, kind, *content = raw.rstrip("\n").split(" ", 3)
            yield Message(line, int(frame), int(turn), content[0] if content else "", int(kind))


def json_rows(path):
    with open_text(path) as stream:
        for line, raw in enumerate(stream, 1):
            try:
                row = json.loads(raw)
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{line}: {error.msg}") from error
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line}: expected a JSON object")
            yield line, row


def state_rows(path):
    states = [None]
    visit = 0
    previous_depth = 0
    with open_text(path) as stream:
        for line, raw in enumerate(stream, 1):
            match = DEPTH.match(raw)
            if not match:
                raise ValueError(f"{path}:{line}: unknown state log format")
            grid, depth, level = match.groups()
            depth = int(depth)
            if depth and depth != previous_depth:
                visit += 1
            states.append(State(grid, depth, int(level), visit if depth else 0,
                                int(raw.split(maxsplit=1)[0]), raw.rstrip()))
            previous_depth = depth
    return states


def key_rows(path):
    keys = [(0, None)]
    with open_text(path) as stream:
        for raw in stream:
            turn, _, key, _ = raw.split()
            keys.append((int(turn), int(key, 16)))
    return keys


def trace_rows(path, states=None, keys=None, forced=None):
    """Align only unique consumed queue matches. A pinned reviewed span can resolve a tie."""
    if forced is None:
        forced = {}
    frames_by_start = defaultdict(list)
    if keys:
        for frame, (turn, key) in enumerate(keys[1:], 1):
            frames_by_start[turn, states[frame].depth, key].append(frame)
    previous = 0
    for line, row in json_rows(path):
        with evidence_record(f"{path}:{line}"):
            think, schema, turn, depth = (row[field] for field in ("think", "schema", "turn", "depth"))
            if think <= previous or schema not in TRACE_VERSIONS:
                raise ValueError(f"{path}:{line}: unexpected trace sequence or version")
            queue = [key for key in row["keys"] if key != 57344]
        previous = think
        start, end = None, None
        if keys and queue:
            matches = []
            for frame in frames_by_start[turn, depth, queue[0]]:
                current = frame
                for index, key in enumerate(queue):
                    while current < len(keys) and keys[current][1] == 57344:
                        current += 1
                    if current >= len(keys) or keys[current][1] != key:
                        break
                    if states[current].visit != states[frame].visit:
                        break
                    if index == len(queue) - 1:
                        matches.append((frame, current))
                    current += 1
            if think in forced:
                target = forced[think]
                matches = [pair for pair in matches if pair[0] == target]
                if not matches:
                    raise ValueError(f"{path}:{line}: reviewed queue span does not match keys")
            if len(matches) == 1:
                start, end = matches[0]
        yield line, row, start, end


def monster(match):
    return next(group.lower().removeprefix("the ").removeprefix("an ").removeprefix("a ")
                for group in match.groups() if group is not None)


def contact(message, expanded=False):
    for pattern, kind in ((TARGET, "contact"), (HIT, "action"), (PROJECTILE, "action"),
                          (REPLY, "reply"), (RANGED_REPLY, "reply"), (KILL, "kill")):
        if match := pattern.match(message.text):
            return kind, monster(match)
    if ATTACK.match(message.text):
        return "action", None
    if expanded and not message.borg:
        if message.type_id in ENGINE_KILLS:
            return "kill", None
        if message.type_id in MONSTER_ATTACKS:
            match = SPECIAL_REPLY.match(message.text)
            return "reply", monster(match) if match else None
        if message.type_id in ENGINE_HITS:
            match = ELEMENTAL_HIT.match(message.text)
            return "action", monster(match) if match else None
    return None, None


def recall_destination_frame(message, states):
    """Both Recall destinations commit by the next engine tick."""
    frame = message.frame
    if not 0 < frame < len(states) or message.text not in RECALL_ARRIVALS:
        return None
    depth = states[frame].depth
    upward = message.text == "You feel yourself yanked upwards!"
    for following in range(frame + 1, len(states)):
        state = states[following]
        if state.turn > message.turn + 1:
            break
        if state.depth != depth:
            if state.turn >= message.turn and ((upward and state.depth == 0) or (not upward and depth == 0)):
                return following
            break
    return None


def ordinary_episodes(messages, states, reserved, terminal_turn, unconfirmed_exit=None, *, expanded=False,
                      delayed_recall=False, unclassified_types=None):
    """Group observed dungeon exchanges within one visit and a 30-tick contact gap."""
    episode = []
    previous_visit = None
    previous_turn = None
    pending_stair = None
    for message in messages:
        frame = message.frame
        if not 0 < frame < len(states) or frame in reserved:
            pending_stair = None
            if episode:
                yield episode, None
                episode = []
            continue
        state = states[frame]
        if pending_stair and (state.visit, message.turn) != (pending_stair[2], pending_stair[0].turn):
            pending_stair = None
        if episode and (state.visit != previous_visit or message.turn - previous_turn > 30):
            yield episode, None
            episode = []
        if not state.depth:
            continue
        if expanded and not episode:
            if threat := THREAT_STAIRS.match(message.text):
                pending_stair = (message, threat[1], state.visit)
            elif pending_stair and (stairs := STAIR_EXIT.match(message.text)):
                next_depth = states[frame + 1].depth if frame + 1 < len(states) else None
                first, direction, _ = pending_stair
                pending_stair = None
                if stairs[1] == direction and next_depth is not None and (
                    (direction == "up" and next_depth < state.depth)
                    or (direction == "down" and next_depth > state.depth)
                ):
                    yield [("contact", None, first)], ("escape", message)
                elif unconfirmed_exit is not None:
                    unconfirmed_exit(message, state.depth, next_depth)
                continue
        if episode and message.text == "You die.":
            if message.turn == terminal_turn:
                yield episode, ("death", message)
                episode = []
            continue
        if episode and LEVEL_EXIT.match(message.text):
            following = frame + 1
            if delayed_recall and message.text in RECALL_ARRIVALS:
                following = recall_destination_frame(message, states)
            next_depth = states[following].depth if following is not None and following < len(states) else None
            if next_depth is not None and next_depth != state.depth:
                yield episode, ("escape", message)
                episode = []
            elif unconfirmed_exit is not None:
                unconfirmed_exit(message, state.depth, next_depth)
            continue
        kind, name = contact(message, expanded)
        if kind:
            pending_stair = None
            episode.append((kind, name, message))
            previous_visit, previous_turn = state.visit, message.turn
        elif (unclassified_types is not None and not message.borg and message.type_id is not None
              and message.text != "You die." and not LEVEL_EXIT.match(message.text)):
            unclassified_types[message.type_id] += 1
    if episode:
        yield episode, None


def ordinary_outcome(episode, terminal):
    """Return the published exchange outcome, its evidence, and named participants."""
    names = {name for _, name, _ in episode if name}
    has_unknown = bool(names & ANONYMOUS_MONSTERS) or any(
        name is None and (kind in {"contact", "reply", "kill"} or (kind == "action" and not message.borg))
        for kind, name, message in episode
    )
    participants = sorted(names - ANONYMOUS_MONSTERS)
    if has_unknown:
        participants.append(None)
    killed = {name for kind, name, _ in episode if kind == "kill"}
    if terminal and terminal[0] == "death":
        return "dead", terminal[1], participants
    if not has_unknown and len(names) == 1 and killed == names and episode[-1][0] == "kill":
        return "won", episode[-1][2], participants
    if terminal:
        return "escaped", terminal[1], participants
    return "unresolved", None, participants


def recall_waits(messages):
    """Yield native charges with their observed arrival or cancellation, if retained."""
    charged = None
    for message in messages:
        if message.borg:
            continue
        if message.text == "The air about you becomes charged...":
            if charged is not None:
                yield charged, None
            charged = message
        elif charged is not None and (message.text in RECALL_ARRIVALS
                                      or message.text == "A tension leaves the air around you..."):
            yield charged, message
            charged = None
    if charged is not None:
        yield charged, None


def completed_recall_waits(messages):
    for charged, resolved in recall_waits(messages):
        if resolved is not None and resolved.text in RECALL_ARRIVALS:
            yield charged, resolved


def trace_state(row):
    fields = ("depth", "context", "hp", "max_hp", "sp", "max_sp",
              "healing_potions", "danger", "avoidance", "goals", "trip_id", "acted")
    return {key: row[key] for key in fields if key in row}


def rankings(row, location="core trace"):
    invocations = row.get("attacks")
    if not invocations:
        return invocations, None
    with evidence_record(location):
        last = invocations[-1]
        winner_id = last["winner"]
        if winner_id is None:
            return invocations, None
        for candidate in last["candidates"]:
            if candidate["attack_id"] == winner_id:
                return invocations, candidate["attack_name"]
        raise ValueError(f"{location}: winning attack {winner_id!r} is missing from its candidates")


def decision_for_frame(frame, starts):
    index = bisect_right(starts, frame) - 1
    return starts[index] if index >= 0 else None


def traces_in_window(traces, starts, first_frame, last_frame):
    lower = max(0, bisect_right(starts, first_frame) - 1)
    upper = bisect_right(starts, last_frame)
    return [traces[frame] for frame in starts[lower:upper]]
