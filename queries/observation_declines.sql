WITH selected AS (
    SELECT f.fight_id, r.character_class, f.depth, f.outcome
    FROM fight f JOIN run r USING (run_id)
    WHERE (:case IS NULL OR f.reference_case = :case) AND (:fight IS NULL OR f.fight_id = :fight)
), per_think AS (
    SELECT f.fight_id,
           CASE WHEN t.before_outcome THEN
               CASE WHEN EXISTS (
                   SELECT 1 FROM json_each(o.checks) c
                   WHERE json_extract(c.value, '$.result') = 'declined'
               ) THEN 1 WHEN o.checks_complete AND NOT EXISTS (
                   SELECT 1 FROM json_each(o.checks) c
                   WHERE json_extract(c.value, '$.result') IS NULL
               ) THEN 0 END
           END AS declined,
           CASE WHEN t.before_outcome THEN
               CASE WHEN EXISTS (
                   SELECT 1 FROM json_each(o.available_responses) a
                   WHERE json_extract(a.value, '$.kind') IN ('heal', 'cure', 'escape')
                     AND json_extract(a.value, '$.eligible') = 1
               ) THEN 1 WHEN o.availability_complete AND NOT EXISTS (
                   SELECT 1 FROM json_each(o.available_responses) a
                   WHERE json_extract(a.value, '$.kind') IN ('heal', 'cure', 'escape')
                     AND json_extract(a.value, '$.eligible') IS NULL
               ) THEN 0 END
           END AS available
    FROM selected f
    JOIN fight_decision_timing t USING (fight_id)
    LEFT JOIN fight_observation o USING (fight_id, think)
    WHERE t.before_outcome IS NOT 0
), per_fight AS (
    SELECT f.fight_id, f.character_class, f.depth, f.outcome,
           max(p.declined AND p.available) FILTER (
               WHERE p.declined IS NOT NULL AND p.available IS NOT NULL
           ) AS observed_match,
           max(p.declined IS NULL OR p.available IS NULL) AS has_unknown
    FROM selected f LEFT JOIN per_think p USING (fight_id)
    GROUP BY f.fight_id
)
SELECT character_class, depth, outcome, count(*) AS fights,
       count(observed_match) AS fights_with_evaluable_think,
       count(*) FILTER (WHERE observed_match = 1) AS fights_with_observed_cooccurrence,
       count(*) FILTER (WHERE observed_match IS NULL) AS fights_without_evaluable_think,
       sum(has_unknown) AS fights_with_unknown_coverage
FROM per_fight
GROUP BY character_class, depth, outcome
ORDER BY character_class, depth, outcome;
