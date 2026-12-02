PRAGMA user_version = 2;

CREATE TABLE artifact (
    artifact_id TEXT PRIMARY KEY NOT NULL,
    url TEXT NOT NULL,
    original_url TEXT NOT NULL,
    revision TEXT NOT NULL,
    sha256 TEXT NOT NULL CHECK (length(sha256) = 64),
    bytes INTEGER NOT NULL CHECK (bytes > 0),
    completeness TEXT NOT NULL
);

CREATE TABLE source (
    source_id TEXT PRIMARY KEY NOT NULL,
    artifact_id TEXT NOT NULL REFERENCES artifact,
    member TEXT NOT NULL,
    sha256 TEXT NOT NULL CHECK (length(sha256) = 64),
    bytes INTEGER NOT NULL CHECK (bytes >= 0),
    UNIQUE (artifact_id, member)
);

CREATE TABLE run (
    run_id TEXT PRIMARY KEY NOT NULL,
    cohort TEXT NOT NULL CHECK (cohort IN ('ordinary_birth', 'selected_save', 'constructed', 'smoke')),
    arm TEXT NOT NULL,
    receipt_url TEXT NOT NULL,
    core_commit TEXT NOT NULL,
    engine_commit TEXT NOT NULL,
    settings_ref TEXT NOT NULL,
    seed INTEGER,
    start_save_sha256 TEXT,
    character_class TEXT,
    race TEXT,
    trace_complete INTEGER NOT NULL CHECK (trace_complete IN (0, 1)),
    completeness TEXT CHECK (completeness IN ('birth_to_cap', 'birth_to_death', 'terminal_excerpt', 'smoke_complete', 'reload_summary', 'selected_save_to_cap', 'constructed_summary')),
    terminal_turn INTEGER CHECK (terminal_turn >= 0),
    terminal_outcome TEXT CHECK (terminal_outcome IN ('alive_at_cap', 'dead', 'stopped')),
    trace_rows INTEGER CHECK (trace_rows >= 0),
    message_rows INTEGER CHECK (message_rows >= 0),
    source_receipt TEXT REFERENCES source,
    receipt_line INTEGER CHECK (receipt_line > 0),
    classification TEXT,
    dungeon_turns INTEGER CHECK (dungeon_turns >= 0),
    CHECK (seed IS NOT NULL OR start_save_sha256 IS NOT NULL)
);

CREATE TABLE run_source (
    run_id TEXT NOT NULL REFERENCES run,
    role TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES source,
    PRIMARY KEY (run_id, role)
);

CREATE TABLE checkpoint (
    run_id TEXT NOT NULL REFERENCES run,
    think INTEGER NOT NULL,
    engine_turn INTEGER NOT NULL,
    save_sha256 TEXT NOT NULL CHECK (length(save_sha256) = 64),
    save_url TEXT NOT NULL,
    core_state_ref TEXT,
    replay_status TEXT NOT NULL CHECK (replay_status IN ('untested', 'reconstructed', 'diverged', 'verified')),
    verification_ref TEXT,
    save_member TEXT,
    loaded INTEGER CHECK (loaded IN (0, 1)),
    saved_rng_policy TEXT,
    original_source_url TEXT,
    PRIMARY KEY (run_id, think),
    CHECK (replay_status <> 'verified' OR verification_ref IS NOT NULL)
);

CREATE TABLE fight (
    fight_id TEXT PRIMARY KEY NOT NULL,
    run_id TEXT NOT NULL REFERENCES run,
    level_visit INTEGER,
    first_think INTEGER,
    last_think INTEGER CHECK (last_think >= first_think),
    first_engine_turn INTEGER,
    outcome_turn INTEGER CHECK (outcome_turn >= first_engine_turn),
    first_frame INTEGER,
    start_message_line INTEGER CHECK (start_message_line > 0),
    last_frame INTEGER CHECK (last_frame >= first_frame),
    reference_case TEXT,
    boundary TEXT,
    participants TEXT CHECK (participants IS NULL OR json_valid(participants)),
    depth INTEGER NOT NULL,
    character_level INTEGER,
    outcome TEXT NOT NULL CHECK (outcome IN ('won', 'escaped', 'dead', 'unresolved')),
    escape_method TEXT,
    evidence_ref TEXT NOT NULL,
    selection_reason TEXT,
    checkpoint_think INTEGER,
    CHECK (outcome = 'escaped' OR escape_method IS NULL),
    CHECK (checkpoint_think IS NULL OR checkpoint_think <= first_think),
    FOREIGN KEY (run_id, checkpoint_think) REFERENCES checkpoint (run_id, think)
);

CREATE UNIQUE INDEX observed_fight_start
    ON fight(run_id, level_visit, first_frame, coalesce(start_message_line, 0)) WHERE first_frame IS NOT NULL;

CREATE TABLE decision (
    fight_id TEXT NOT NULL REFERENCES fight,
    think INTEGER NOT NULL,
    engine_turn INTEGER NOT NULL,
    hp INTEGER,
    sp INTEGER,
    borg_turn INTEGER,
    trace_schema TEXT,
    trace_state TEXT CHECK (trace_state IS NULL OR json_valid(trace_state)),
    attack_rankings TEXT CHECK (attack_rankings IS NULL OR json_valid(attack_rankings)),
    source_id TEXT REFERENCES source,
    source_line INTEGER CHECK (source_line > 0),
    key_start_frame INTEGER,
    key_end_frame INTEGER CHECK (key_end_frame >= key_start_frame),
    pre_action_state TEXT CHECK (pre_action_state IS NULL OR json_valid(pre_action_state)),
    root_check TEXT,
    inner_branch TEXT,
    source_location TEXT,
    attack_winner TEXT,
    queued_keys TEXT,
    -- Reviewed fights use an annotated action label. Ordinary indexed fights
    -- use engine action or kill message text. See event for the observed effect.
    executed_action TEXT,
    reply TEXT,
    resource_change TEXT CHECK (resource_change IS NULL OR json_valid(resource_change)),
    evidence_ref TEXT NOT NULL,
    PRIMARY KEY (fight_id, think)
);

CREATE UNIQUE INDEX normalized_fight_start
    ON fight(run_id, level_visit, first_think) WHERE first_frame IS NULL;

CREATE INDEX fight_by_depth_outcome ON fight(depth, outcome);
CREATE INDEX decision_by_branch ON decision(inner_branch);

CREATE TABLE event (
    fight_id TEXT NOT NULL REFERENCES fight,
    source_id TEXT NOT NULL REFERENCES source,
    source_line INTEGER NOT NULL CHECK (source_line > 0),
    engine_turn INTEGER NOT NULL,
    frame INTEGER,
    think INTEGER,
    kind TEXT NOT NULL CHECK (kind IN ('contact', 'branch', 'action', 'reply', 'effect', 'kill', 'escape', 'death')),
    assertion TEXT NOT NULL CHECK (assertion IN ('engine', 'borg', 'state')),
    text TEXT NOT NULL,
    PRIMARY KEY (fight_id, source_id, source_line),
    FOREIGN KEY (fight_id, think) REFERENCES decision (fight_id, think)
);

CREATE INDEX event_by_think ON event(fight_id, think);
CREATE INDEX fight_by_reference ON fight(reference_case);

CREATE VIEW event_sources AS
SELECT e.*, a.original_url, a.url AS download_url, s.member, s.sha256
FROM event e JOIN source s USING (source_id) JOIN artifact a USING (artifact_id);

CREATE VIEW decision_sources AS
SELECT d.*, a.original_url, a.url AS download_url, s.member, s.sha256
FROM decision d LEFT JOIN source s USING (source_id) LEFT JOIN artifact a USING (artifact_id);

CREATE VIEW run_sources AS
SELECT rs.run_id, rs.role, a.original_url, a.url AS download_url, a.revision,
       s.member, s.sha256, s.bytes, a.completeness
FROM run_source rs JOIN source s USING (source_id) JOIN artifact a USING (artifact_id);
