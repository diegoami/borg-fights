WITH ordinary AS (
    SELECT s.run_id, r.trace_rows, r.dungeon_turns, z.start_id, z.binary_sha256
    FROM ordinary_start s JOIN run r USING (run_id) JOIN zoo917_run z USING (run_id)
    WHERE r.core_commit = '122ca21134e124ae1c0e3cd4e91a6e0a775eb15b' AND z.horde_wait = 1
), pair_streams AS (
    SELECT o.run_id
    FROM ordinary o JOIN zoo917_run off ON off.start_id = o.start_id AND off.horde_wait = 0
        AND off.binary_sha256 = o.binary_sha256
    JOIN run_sources s ON s.run_id = o.run_id AND s.role IN ('keys', 'state', 'messages', 'trace')
    JOIN run_sources t ON t.run_id = off.run_id AND t.role = s.role AND t.sha256 = s.sha256
    GROUP BY o.run_id HAVING count(*) = 4
), decisions AS (
    SELECT f.run_id, f.fight_id, d.think,
           (f.outcome_turn IS NULL OR d.engine_turn < f.outcome_turn
            OR (d.engine_turn = f.outcome_turn AND d.key_start_frame <= (
                SELECT max(e.frame) FROM event e WHERE e.fight_id = f.fight_id
                AND e.engine_turn = f.outcome_turn AND e.assertion = 'engine'
                AND e.kind = CASE f.outcome WHEN 'won' THEN 'kill' WHEN 'escaped' THEN 'escape' WHEN 'dead' THEN 'death' END
            ))) AS through_outcome,
           CASE WHEN d.trace_schema = 'borg-reborn-rs/core-trace@2'
                 AND json_type(d.trace_state, '$.depth') = 'integer'
                 AND json_extract(d.trace_state, '$.depth') < 2 THEN 0 END AS predicate,
           EXISTS (SELECT 1 FROM ordinary_recall_overlap w WHERE w.fight_id = f.fight_id
                   AND d.engine_turn > w.charged_turn AND d.engine_turn < w.arrival_turn) AS inside_completed_wait,
           CASE WHEN p.run_id IS NOT NULL THEN 0 END AS paired_stream_changed
    FROM ordinary o JOIN fight f USING (run_id) JOIN decision d USING (fight_id)
    LEFT JOIN pair_streams p ON p.run_id = f.run_id
), fires AS (
    SELECT count(*) AS observed_fires, count(DISTINCT b.run_id) AS lives_with_first_fire
    FROM ordinary o JOIN zoo917_observation b USING (run_id) WHERE b.kind = 'horde_fire'
)
SELECT (SELECT count(*) FROM ordinary) AS ordinary_lives,
       (SELECT sum(dungeon_turns) FROM ordinary) AS sampled_dungeon_turns,
       (SELECT sum(trace_rows) FROM ordinary) AS full_core_trace_rows,
       count(*) AS fight_linked_decisions,
       count(*) FILTER (WHERE through_outcome) AS decisions_through_outcome,
       count(DISTINCT d.fight_id) FILTER (WHERE through_outcome) AS fights_with_decisions_through_outcome,
       count(*) FILTER (WHERE through_outcome AND predicate = 0) AS predicate_false_depth,
       count(*) FILTER (WHERE through_outcome AND predicate IS NULL) AS predicate_unknown_linked,
       (SELECT sum(trace_rows) FROM ordinary) - count(*) AS core_rows_outside_decision_index,
       count(*) FILTER (WHERE through_outcome AND inside_completed_wait) AS linked_decisions_inside_completed_wait,
       count(*) FILTER (WHERE through_outcome AND inside_completed_wait AND predicate IS NULL)
           AS unresolved_eligibility_inside_completed_wait,
       (SELECT observed_fires FROM fires) AS observed_fires,
       (SELECT observed_fires FROM fires) AS observed_successful_hook_checks,
       (SELECT lives_with_first_fire FROM fires) AS lives_with_observed_fire,
       round(1000.0 * (SELECT lives_with_first_fire FROM fires) /
                     nullif((SELECT sum(dungeon_turns) FROM ordinary), 0), 6) AS first_fires_per_1000_turns,
       (SELECT count(*) FROM pair_streams) AS pairs_with_four_equal_streams,
       count(*) FILTER (WHERE through_outcome AND paired_stream_changed = 0) AS evaluated_decisions_on_equal_streams,
       CASE WHEN (SELECT count(*) FROM ordinary) > 0
                 AND (SELECT count(*) FROM ordinary) = (SELECT count(*) FROM pair_streams)
            THEN 0 END AS pairs_with_changed_recorded_commands,
       CASE WHEN (SELECT count(*) FROM ordinary) > 0
                 AND (SELECT count(*) FROM ordinary) = (SELECT count(*) FROM pair_streams)
            THEN 0 END AS observed_affected_fights,
       NULL AS predicate_true_total, NULL AS hook_reached_total
FROM decisions d;
