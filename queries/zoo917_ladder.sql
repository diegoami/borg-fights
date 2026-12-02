WITH fights AS (
    SELECT f.run_id, count(*) AS fights,
           count(*) FILTER (WHERE f.outcome = 'won') AS won,
           count(*) FILTER (WHERE f.outcome = 'escaped') AS escaped,
           count(*) FILTER (WHERE f.outcome = 'dead') AS dead_fights,
           count(*) FILTER (WHERE f.outcome = 'unresolved') AS unresolved,
           count(*) FILTER (WHERE EXISTS (
               SELECT 1 FROM ordinary_recall_overlap w WHERE w.fight_id = f.fight_id
           )) AS recall_overlap_fights
    FROM fight f JOIN ordinary_start USING (run_id) GROUP BY f.run_id
), births AS (
    SELECT CASE WHEN s.ordinal <= 18 THEN 'pilot'
                WHEN s.ordinal <= 90 THEN 'small' ELSE 'medium' END AS tier,
           s.ordinal, m.*, f.fights, f.won, f.escaped, f.dead_fights, f.unresolved, f.recall_overlap_fights
    FROM ordinary_start s JOIN zoo917_run_metrics m USING (run_id) LEFT JOIN fights f USING (run_id)
), cohorts AS (
    SELECT tier AS scope, births.* FROM births
    UNION ALL SELECT 'all' AS scope, births.* FROM births
)
SELECT scope, min(ordinal) AS first_start, max(ordinal) AS last_start, count(*) AS starts,
       count(*) FILTER (WHERE terminal_outcome = 'dead') AS deaths,
       sum(dungeon_turns) AS sampled_dungeon_turns,
       coalesce(sum(fights), 0) AS fights, coalesce(sum(won), 0) AS won,
       coalesce(sum(escaped), 0) AS escaped, coalesce(sum(dead_fights), 0) AS dead_fights,
       coalesce(sum(unresolved), 0) AS unresolved,
       sum(recall_starts) AS recall_starts, sum(recall_town_arrivals) AS recall_town_arrivals,
       coalesce(sum(recall_overlap_fights), 0) AS recall_overlap_fights,
       count(*) FILTER (WHERE recall_overlap_fights > 0) AS recall_overlap_lives,
       sum(observed_cure_potions) AS cures, sum(observed_phase_scrolls) AS phase_scrolls,
       sum(observed_fires) AS observed_fires,
       count(*) FILTER (WHERE observed_fires > 0) AS lives_with_observed_fire,
       round(1000.0 * sum(observed_fires) / nullif(sum(dungeon_turns), 0), 6) AS fires_per_1000_turns,
       round(1000.0 * count(*) FILTER (WHERE observed_fires > 0) / nullif(sum(dungeon_turns), 0), 6)
           AS first_fires_per_1000_turns,
       NULL AS predicate_true_total, NULL AS hook_reached_total
FROM cohorts GROUP BY scope
ORDER BY scope = 'all', min(ordinal);
