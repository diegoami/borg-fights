"""Load pinned, normalized fight observations alongside their indexed decisions."""
import json
import sqlite3

from evidence import Evidence, open_text

SCHEMA = "borg-fights/fight-observation@1"
ARRAYS = ("checks", "candidates", "available_responses", "commands", "monster_events")
OBJECTS = ("prediction", "hp_window")
FLAGS = {"checks_complete": "checks", "availability_complete": "available_responses"}
FIELDS = {"schema", "fight_id", "run_id", "think", "engine_turn", "decision_id", *ARRAYS, *OBJECTS, *FLAGS}
RESPONSE_KINDS = {"attack", "defence", "heal", "cure", "escape"}


def optional_integer(record, key, minimum=0):
    value = record.get(key)
    if value is not None and (type(value) is not int or value < minimum):
        raise ValueError(f"{key} must be an integer >= {minimum}")
    return value


def require_string(record, key):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a nonempty string")
    return value


def validate_record(row):
    if not isinstance(row, dict) or row.keys() - FIELDS or row.get("schema") != SCHEMA:
        raise ValueError("expected a fight-observation@1 object with known fields")
    for field in ("fight_id", "run_id"):
        require_string(row, field)
    if row.get("decision_id") is not None:
        require_string(row, "decision_id")
    for field in ("think", "engine_turn"):
        if optional_integer(row, field) is None:
            raise ValueError(f"{field} is required")
    for field in ARRAYS:
        value = row.get(field)
        if value is not None and (
            not isinstance(value, list) or not all(isinstance(item, dict) for item in value)
        ):
            raise ValueError(f"{field} must be an array of objects")
    for flag, field in FLAGS.items():
        value = row.get(flag)
        if value is not None and (type(value) is not bool or row.get(field) is None):
            raise ValueError(f"{flag} must be a boolean paired with {field}")
    for check in row.get("checks") or ():
        require_string(check, "check_id")
        if check.get("result") not in (None, "acted", "declined", "skipped"):
            raise ValueError("invalid check result")
    for field in ("available_responses", "candidates"):
        for response in row.get(field) or ():
            if require_string(response, "kind") not in RESPONSE_KINDS:
                raise ValueError(f"unknown kind in {field}")
            if response.get("eligible") is not None and type(response["eligible"]) is not bool:
                raise ValueError(f"eligible in {field} must be true, false or null")
    for field in OBJECTS:
        if row.get(field) is not None and not isinstance(row[field], dict):
            raise ValueError(f"{field} must be an object")
    prediction = row.get("prediction")
    if prediction is not None:
        require_string(prediction, "model")
        require_string(prediction, "horizon_unit")
        if not optional_integer(prediction, "horizon", 1):
            raise ValueError("a prediction requires a horizon")
        hp = prediction.get("predicted_hp_loss")
        if hp is not None and (type(hp) not in (int, float) or not 0 <= hp < float("inf")):
            raise ValueError("predicted_hp_loss must be a finite nonnegative number")
    window = row.get("hp_window")
    if window is not None:
        if type(window.get("complete")) is not bool:
            raise ValueError("hp_window.complete must be true or false")
        start, end = (optional_integer(window, field) for field in ("start_turn", "end_turn"))
        if start != row["engine_turn"] or (end is not None and end < start):
            raise ValueError("HP window start must equal engine_turn and end must follow start")
        # Angband can retain negative HP on a fatal reply.
        hp_before = optional_integer(window, "hp_before")
        hp_after = window.get("hp_after")
        if hp_after is not None and type(hp_after) is not int:
            raise ValueError("hp_after must be an integer")
        if window["complete"] and (None in (end, hp_before, hp_after)
                                   or window.get("end_boundary") not in ("next_think", "terminal_event")):
            raise ValueError("complete HP window requires both endpoints and an observed end boundary")
        lost = optional_integer(window, "hp_lost")
        gained = optional_integer(window, "hp_gained")
        if (window["complete"] and lost is not None and gained is not None
                and hp_before - hp_after != lost - gained):
            raise ValueError("gross HP events disagree with the observed HP change")


def import_observations(connection, manifest, cache):
    evidence = Evidence(manifest, cache, connection)
    for artifact in evidence.items:
        if connection.execute("SELECT 1 FROM artifact WHERE artifact_id = ?", (artifact,)).fetchone():
            raise ValueError(f"{manifest}: observation artifact ID already exists: {artifact}")
        source_id, path = evidence.source(artifact)
        with open_text(path) as stream:
            for number, line in enumerate(stream, 1):
                try:
                    row = json.loads(line)
                    validate_record(row)
                    match = connection.execute("""
                        SELECT f.run_id, d.engine_turn, f.outcome_turn
                        FROM decision d JOIN fight f USING (fight_id)
                        WHERE d.fight_id = ? AND d.think = ?
                    """, (row["fight_id"], row["think"])).fetchone()
                    if match is None or match[:2] != (row["run_id"], row["engine_turn"]):
                        raise ValueError("observation does not match an indexed run and decision turn")
                    window = row.get("hp_window")
                    if window and window["complete"]:
                        following = connection.execute("""
                            SELECT think, engine_turn FROM decision
                            WHERE fight_id = ? AND think > ? ORDER BY think LIMIT 1
                        """, (row["fight_id"], row["think"])).fetchone()
                        end, boundary, terminal = window["end_turn"], window["end_boundary"], match[2]
                        if terminal is not None and (end > terminal or
                                                     (boundary == "terminal_event" and end != terminal)):
                            raise ValueError("HP window disagrees with the indexed terminal turn")
                        if following and (end > following[1] or
                                          (boundary == "next_think" and following[0] == row["think"] + 1
                                           and end != following[1])):
                            raise ValueError("HP window disagrees with the following indexed think")
                    payload = {
                        field: json.dumps(row[field], allow_nan=False) if row.get(field) is not None else None
                        for field in (*ARRAYS, *OBJECTS)
                    }
                    connection.execute("""
                        INSERT INTO fight_observation
                        VALUES (:fight_id, :think, :schema, :source_id, :source_line, :decision_id,
                                :checks, :checks_complete, :candidates, :available_responses,
                                :availability_complete, :prediction, :hp_window, :commands, :monster_events)
                    """, {
                        **row, **payload,
                        **{field: row.get(field) for field in (*FLAGS, "decision_id")},
                        "source_id": source_id, "source_line": number,
                    })
                except (ValueError, OverflowError, sqlite3.Error) as error:
                    raise ValueError(f"{path}:{number}: {error}") from error
