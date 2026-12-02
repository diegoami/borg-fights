WITH fights AS (
    SELECT run_id, count(*) AS fights,
           count(*) FILTER (WHERE outcome = 'won') AS won,
           count(*) FILTER (WHERE outcome = 'escaped') AS escaped,
           count(*) FILTER (WHERE outcome = 'dead') AS dead_fights,
           count(*) FILTER (WHERE outcome = 'unresolved') AS unresolved,
           count(*) FILTER (WHERE EXISTS (
               SELECT 1 FROM ordinary_recall_overlap w WHERE w.fight_id = f.fight_id
           )) AS recall_overlap_fights
    FROM fight f GROUP BY run_id
)
SELECT m.cohort, m.arm, count(*) AS starts,
       count(*) FILTER (WHERE m.terminal_outcome = 'dead') AS deaths,
       sum(m.dungeon_turns) AS sampled_dungeon_turns,
       sum(m.dungeon_turns + CASE WHEN m.last_sample_depth > 0 THEN m.unsampled_tail_turns ELSE 0 END)
           AS dungeon_turns_if_final_sample_held,
       sum(m.town_entries) AS town_entries,
       sum(m.recall_starts) AS recall_starts, sum(m.recall_town_arrivals) AS recall_town_arrivals,
       sum(m.recall_dungeon_arrivals) AS recall_dungeon_arrivals,
       sum(m.recall_cancellations) AS recall_cancellations,
       sum(m.recall_arrivals_unknown_depth) AS recall_arrivals_unknown_depth,
       sum(m.recall_unresolved) AS recall_unresolved,
       sum(m.observed_cure_potions) AS observed_cure_potions,
       sum(m.observed_phase_scrolls) AS observed_phase_scrolls,
       sum(m.observed_fires) AS observed_fires,
       round(1000.0 * sum(m.observed_fires) / nullif(sum(m.dungeon_turns), 0), 6) AS observed_fires_per_1000_turns,
       NULL AS predicate_true_total, NULL AS hook_reached_total,
       coalesce(sum(f.fights), 0) AS fights, coalesce(sum(f.won), 0) AS won,
       coalesce(sum(f.escaped), 0) AS escaped, coalesce(sum(f.dead_fights), 0) AS dead_fights,
       coalesce(sum(f.unresolved), 0) AS unresolved,
       coalesce(sum(f.recall_overlap_fights), 0) AS recall_overlap_fights,
       count(*) FILTER (WHERE f.recall_overlap_fights > 0) AS recall_overlap_lives
FROM zoo917_run_metrics m LEFT JOIN fights f USING (run_id)
GROUP BY m.cohort, m.arm
ORDER BY m.cohort, max(m.horde_wait) DESC;
