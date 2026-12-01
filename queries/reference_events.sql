SELECT r.arm, e.engine_turn, e.frame, e.think, e.kind, e.assertion, e.text,
       e.original_url, e.download_url, e.member, e.source_line
FROM fight f JOIN run r USING (run_id) JOIN event_sources e USING (fight_id)
WHERE f.reference_case = :case
ORDER BY r.arm, e.engine_turn, e.frame, e.source_id, e.source_line;
