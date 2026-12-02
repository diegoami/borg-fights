WITH coverage AS (
    SELECT s.*, CASE WHEN ordinal <= 18 THEN '1–18'
                     WHEN ordinal <= 90 THEN '19–90'
                     ELSE '91–360' END AS tier,
           CASE WHEN s.run_id IS NULL THEN 'missing'
                WHEN r.trace_complete = 1 AND r.completeness IN ('birth_to_cap', 'birth_to_death') THEN 'complete'
                ELSE 'partial' END AS status
    FROM ordinary_start s LEFT JOIN run r USING (run_id)
)
SELECT tier, character_class, count(*) AS planned,
       count(*) FILTER (WHERE status = 'complete') AS complete,
       count(*) FILTER (WHERE status = 'partial') AS partial,
       count(*) FILTER (WHERE status = 'missing') AS missing
FROM coverage
GROUP BY tier, character_class
ORDER BY min(ordinal);
