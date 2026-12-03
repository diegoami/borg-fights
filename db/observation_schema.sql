PRAGMA user_version = 5;

CREATE TABLE fight_observation (
    fight_id TEXT NOT NULL,
    think INTEGER NOT NULL,
    observation_schema TEXT NOT NULL CHECK (observation_schema = 'borg-fights/fight-observation@1'),
    source_id TEXT NOT NULL REFERENCES source,
    source_line INTEGER NOT NULL CHECK (source_line > 0),
    decision_id TEXT,
    checks TEXT CHECK (json_type(checks) = 'array'),
    checks_complete INTEGER CHECK (checks_complete IS NULL OR (checks_complete IN (0, 1) AND checks IS NOT NULL)),
    candidates TEXT CHECK (json_type(candidates) = 'array'),
    available_responses TEXT CHECK (json_type(available_responses) = 'array'),
    availability_complete INTEGER CHECK (availability_complete IS NULL OR (availability_complete IN (0, 1) AND available_responses IS NOT NULL)),
    prediction TEXT CHECK (json_type(prediction) = 'object'),
    hp_window TEXT CHECK (json_type(hp_window) = 'object'),
    commands TEXT CHECK (json_type(commands) = 'array'),
    monster_events TEXT CHECK (json_type(monster_events) = 'array'),
    PRIMARY KEY (fight_id, think),
    UNIQUE (source_id, source_line),
    FOREIGN KEY (fight_id, think) REFERENCES decision (fight_id, think)
);

CREATE VIEW fight_observation_sources AS
SELECT o.*, a.original_url, a.url AS download_url, a.revision, s.member, s.sha256
FROM fight_observation o JOIN source s USING (source_id) JOIN artifact a USING (artifact_id);

-- Keep a same-tick decision unknown if no frames establish its ordering.
-- Older traces can also contain decisions after the confirmed combat outcome.
CREATE VIEW fight_decision_timing AS
SELECT d.fight_id, d.think,
       CASE
         WHEN f.outcome_turn IS NULL OR d.engine_turn < f.outcome_turn THEN 1
         WHEN d.engine_turn > f.outcome_turn THEN 0
         ELSE d.key_start_frame <= (
             SELECT max(e.frame) FROM event e
             WHERE e.fight_id = f.fight_id AND e.engine_turn = f.outcome_turn
               AND e.assertion = 'engine'
               AND e.kind = CASE f.outcome WHEN 'won' THEN 'kill'
                              WHEN 'escaped' THEN 'escape' WHEN 'dead' THEN 'death' END
         )
       END AS before_outcome
FROM decision d JOIN fight f USING (fight_id);
