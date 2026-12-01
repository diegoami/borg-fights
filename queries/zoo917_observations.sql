SELECT o.run_id, o.engine_turn, o.frame, o.kind, o.source_line, o.related_line, o.text,
       a.original_url, a.url AS download_url, s.member, s.sha256,
       o.observed_state_line, CASE WHEN o.observed_state_line IS NOT NULL THEN state.member END AS state_member,
       CASE WHEN o.observed_state_line IS NOT NULL THEN state.sha256 END AS state_sha256
FROM zoo917_observation o JOIN source s USING (source_id) JOIN artifact a USING (artifact_id)
JOIN run_sources state ON state.run_id = o.run_id AND state.role = 'state'
ORDER BY o.run_id, o.source_line;
