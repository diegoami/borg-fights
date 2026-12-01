PRAGMA user_version = 1;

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
    dungeon_turns INTEGER CHECK (dungeon_turns >= 0),
    CHECK (seed IS NOT NULL OR start_save_sha256 IS NOT NULL)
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
    PRIMARY KEY (run_id, think),
    CHECK (replay_status <> 'verified' OR verification_ref IS NOT NULL)
);

CREATE TABLE fight (
    fight_id TEXT PRIMARY KEY NOT NULL,
    run_id TEXT NOT NULL REFERENCES run,
    level_visit INTEGER NOT NULL,
    first_think INTEGER NOT NULL,
    last_think INTEGER NOT NULL CHECK (last_think >= first_think),
    depth INTEGER NOT NULL,
    character_level INTEGER,
    outcome TEXT NOT NULL CHECK (outcome IN ('won', 'escaped', 'dead', 'unresolved')),
    escape_method TEXT,
    evidence_ref TEXT NOT NULL,
    selection_reason TEXT,
    checkpoint_think INTEGER,
    CHECK (outcome = 'escaped' OR escape_method IS NULL),
    CHECK (checkpoint_think IS NULL OR checkpoint_think <= first_think),
    UNIQUE (run_id, level_visit, first_think),
    FOREIGN KEY (run_id, checkpoint_think) REFERENCES checkpoint (run_id, think)
);

CREATE TABLE decision (
    fight_id TEXT NOT NULL REFERENCES fight,
    think INTEGER NOT NULL,
    engine_turn INTEGER NOT NULL,
    hp INTEGER,
    sp INTEGER,
    pre_action_state TEXT CHECK (pre_action_state IS NULL OR json_valid(pre_action_state)),
    root_check TEXT,
    inner_branch TEXT,
    source_location TEXT,
    attack_winner TEXT,
    queued_keys TEXT,
    executed_action TEXT,
    reply TEXT,
    resource_change TEXT CHECK (resource_change IS NULL OR json_valid(resource_change)),
    evidence_ref TEXT NOT NULL,
    PRIMARY KEY (fight_id, think)
);

CREATE INDEX fight_by_depth_outcome ON fight(depth, outcome);
CREATE INDEX decision_by_branch ON decision(inner_branch);
