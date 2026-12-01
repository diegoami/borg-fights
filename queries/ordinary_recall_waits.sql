SELECT f.run_id, f.fight_id, f.depth, f.outcome,
       w.charged_turn, w.arrival_turn, w.charged_line, w.arrival_line,
       a.original_url, a.url AS download_url, s.member
FROM ordinary_recall_overlap w JOIN fight f USING (fight_id)
JOIN source s USING (source_id) JOIN artifact a USING (artifact_id)
ORDER BY f.run_id, w.charged_line, f.first_frame;
