SELECT r.character_class, r.seed, r.dungeon_turns, r.trace_rows, r.message_rows,
       count(f.fight_id) AS fights,
       count(*) FILTER (WHERE f.outcome = 'won') AS won,
       count(*) FILTER (WHERE f.outcome = 'escaped') AS escaped,
       count(*) FILTER (WHERE f.outcome = 'unresolved') AS unresolved,
       count(*) FILTER (WHERE f.fight_id IS NOT NULL AND f.first_think IS NULL) AS without_aligned_think
FROM run r LEFT JOIN fight f USING (run_id)
WHERE r.classification = 'ordinary_pilot' AND r.arm = 'ship'
GROUP BY r.run_id
ORDER BY r.character_class, r.seed;
