WITH exposure AS (
    SELECT s.character_class, e.depth, count(*) AS independent_lives,
           sum(e.dungeon_turns) AS dungeon_turns
    FROM ordinary_start s JOIN ordinary_depth_exposure e USING (run_id)
    GROUP BY s.character_class, e.depth
),
observed AS (
    SELECT s.character_class, f.depth, count(*) AS fights,
           count(*) FILTER (WHERE f.outcome = 'won') AS won,
           count(*) FILTER (WHERE f.outcome = 'escaped') AS escaped,
           count(*) FILTER (WHERE f.outcome = 'dead') AS dead,
           count(*) FILTER (WHERE f.outcome = 'unresolved') AS unresolved,
           count(*) FILTER (WHERE EXISTS (
               SELECT 1 FROM ordinary_recall_overlap w WHERE w.fight_id = f.fight_id
           )) AS observed_recall_wait_fights
    FROM ordinary_start s JOIN fight f USING (run_id)
    GROUP BY s.character_class, f.depth
)
SELECT e.character_class, e.depth, e.independent_lives, e.dungeon_turns,
       coalesce(o.fights, 0) AS fights, coalesce(o.won, 0) AS won,
       coalesce(o.escaped, 0) AS escaped, coalesce(o.dead, 0) AS dead,
       coalesce(o.unresolved, 0) AS unresolved,
       NULL AS horde_fights, coalesce(o.observed_recall_wait_fights, 0) AS observed_recall_wait_fights,
       NULL AS recall_pending_fights
FROM exposure e LEFT JOIN observed o USING (character_class, depth)
ORDER BY e.character_class, e.depth;
