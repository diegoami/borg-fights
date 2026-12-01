WITH keys AS (
    SELECT run_id, sha256 FROM run_sources WHERE role = 'keys'
)
SELECT s.cohort, s.start_id, s.character_class, s.race,
       s.run_id AS ship_run_id, c.run_id AS off_run_id,
       k1.sha256 = k2.sha256 AS identical_key_streams,
       s.terminal_outcome AS ship_outcome, c.terminal_outcome AS off_outcome,
       s.max_character_level AS ship_max_cl, c.max_character_level AS off_max_cl,
       s.deepest_observed_depth AS ship_max_sampled_dl, c.deepest_observed_depth AS off_max_sampled_dl,
       s.observed_fires, s.recall_starts, s.recall_town_arrivals,
       s.observed_cure_potions - c.observed_cure_potions AS extra_observed_cures,
       s.observed_phase_scrolls - c.observed_phase_scrolls AS extra_observed_phase_scrolls,
       s.town_entries - c.town_entries AS extra_town_entries,
       s.receipt_url AS ship_receipt, s.receipt_line AS ship_receipt_line,
       c.receipt_url AS off_receipt, c.receipt_line AS off_receipt_line
FROM zoo917_run_metrics s JOIN zoo917_run_metrics c USING (start_id)
JOIN keys k1 ON s.run_id = k1.run_id JOIN keys k2 ON c.run_id = k2.run_id
WHERE s.horde_wait = 1 AND c.horde_wait = 0
ORDER BY s.cohort, s.character_class, s.start_id;
