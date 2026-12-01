PRAGMA user_version = 4;

CREATE TABLE zoo917_run (
    run_id TEXT PRIMARY KEY REFERENCES run,
    start_id TEXT NOT NULL,
    binary_sha256 TEXT NOT NULL CHECK (length(binary_sha256) = 64),
    horde_wait INTEGER NOT NULL CHECK (horde_wait IN (0, 1)),
    max_character_level INTEGER NOT NULL CHECK (max_character_level > 0),
    deepest_observed_depth INTEGER NOT NULL CHECK (deepest_observed_depth >= 0),
    last_sample_depth INTEGER NOT NULL CHECK (last_sample_depth >= 0),
    unsampled_tail_turns INTEGER NOT NULL CHECK (unsampled_tail_turns >= 0),
    town_entries INTEGER NOT NULL CHECK (town_entries >= 0),
    UNIQUE (start_id, horde_wait)
);

CREATE TABLE zoo917_observation (
    run_id TEXT NOT NULL REFERENCES zoo917_run,
    source_id TEXT NOT NULL REFERENCES source,
    source_line INTEGER NOT NULL CHECK (source_line > 0),
    engine_turn INTEGER NOT NULL CHECK (engine_turn >= 0),
    frame INTEGER NOT NULL CHECK (frame >= 0),
    kind TEXT NOT NULL CHECK (kind IN ('recall_charge', 'recall_town', 'recall_dungeon',
                 'recall_cancel', 'recall_destination_unknown', 'horde_fire', 'cure_potion', 'phase_scroll')),
    related_line INTEGER CHECK (related_line > 0 AND related_line < source_line),
    observed_state_line INTEGER CHECK (observed_state_line > frame),
    text TEXT NOT NULL,
    PRIMARY KEY (run_id, source_line)
);

CREATE VIEW zoo917_run_metrics AS
WITH observed AS (
    SELECT run_id,
           count(*) FILTER (WHERE kind = 'horde_fire') AS observed_fires,
           count(*) FILTER (WHERE kind = 'recall_charge') AS recall_starts,
           count(*) FILTER (WHERE kind = 'recall_town') AS recall_town_arrivals,
           count(*) FILTER (WHERE kind = 'recall_dungeon') AS recall_dungeon_arrivals,
           count(*) FILTER (WHERE kind = 'recall_cancel') AS recall_cancellations,
           count(*) FILTER (WHERE kind = 'recall_destination_unknown') AS recall_arrivals_unknown_depth,
           count(*) FILTER (WHERE kind = 'cure_potion') AS observed_cure_potions,
           count(*) FILTER (WHERE kind = 'phase_scroll') AS observed_phase_scrolls
    FROM zoo917_observation GROUP BY run_id
)
SELECT z.*, r.cohort, r.arm, r.seed, r.character_class, r.race, r.terminal_outcome,
       r.dungeon_turns, r.receipt_url, r.receipt_line,
       coalesce(o.observed_fires, 0) AS observed_fires,
       coalesce(o.recall_starts, 0) AS recall_starts,
       coalesce(o.recall_town_arrivals, 0) AS recall_town_arrivals,
       coalesce(o.recall_dungeon_arrivals, 0) AS recall_dungeon_arrivals,
       coalesce(o.recall_cancellations, 0) AS recall_cancellations,
       coalesce(o.recall_arrivals_unknown_depth, 0) AS recall_arrivals_unknown_depth,
       coalesce(o.recall_starts - o.recall_town_arrivals - o.recall_dungeon_arrivals
                - o.recall_cancellations - o.recall_arrivals_unknown_depth, 0) AS recall_unresolved,
       coalesce(o.observed_cure_potions, 0) AS observed_cure_potions,
       coalesce(o.observed_phase_scrolls, 0) AS observed_phase_scrolls
FROM zoo917_run z JOIN run r USING (run_id) LEFT JOIN observed o USING (run_id);
