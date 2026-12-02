SELECT s.ordinal, s.seed, s.race, s.character_class,
       CASE WHEN s.run_id IS NULL THEN 'missing' ELSE 'partial' END AS status,
       r.completeness, r.receipt_url
FROM ordinary_start s LEFT JOIN run r USING (run_id)
WHERE s.run_id IS NULL OR r.trace_complete <> 1 OR r.completeness IS NULL
      OR r.completeness NOT IN ('birth_to_cap', 'birth_to_death')
ORDER BY s.ordinal;
