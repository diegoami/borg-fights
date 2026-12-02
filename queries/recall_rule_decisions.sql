SELECT f.fight_id, d.think, d.engine_turn, json_extract(d.trace_state, '$.depth') AS depth,
       CASE WHEN d.trace_schema = 'borg-reborn-rs/core-trace@2'
             AND json_type(d.trace_state, '$.depth') = 'integer'
             AND json_extract(d.trace_state, '$.depth') < 2 THEN 0 END AS predicate_true,
       NULL AS hook_reached, NULL AS engine_recall_countdown, NULL AS borg_recall_countdown, NULL AS awake_within_radius,
       NULL AS best_available_group_hits, d.attack_winner AS recorded_rank_winner,
       EXISTS (SELECT 1 FROM ordinary_recall_overlap w WHERE w.fight_id = f.fight_id
               AND d.engine_turn > w.charged_turn AND d.engine_turn < w.arrival_turn) AS inside_completed_engine_wait,
       d.root_check, d.queued_keys, f.outcome, f.outcome_turn, d.original_url,
       d.download_url, d.member, d.source_line
FROM fight f JOIN ordinary_start s USING (run_id) JOIN run r USING (run_id)
JOIN decision_sources d USING (fight_id)
WHERE f.fight_id = :fight AND r.core_commit = '122ca21134e124ae1c0e3cd4e91a6e0a775eb15b'
      AND (f.outcome_turn IS NULL OR d.engine_turn < f.outcome_turn
           OR (d.engine_turn = f.outcome_turn AND d.key_start_frame <= (
               SELECT max(e.frame) FROM event e WHERE e.fight_id = f.fight_id
               AND e.engine_turn = f.outcome_turn AND e.assertion = 'engine'
               AND e.kind = CASE f.outcome WHEN 'won' THEN 'kill' WHEN 'escaped' THEN 'escape' WHEN 'dead' THEN 'death' END
           )))
ORDER BY d.think;
