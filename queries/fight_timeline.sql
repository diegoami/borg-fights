WITH timeline AS (
    SELECT engine_turn, key_start_frame AS frame, think, 'decision' AS kind, 'borg' AS assertion,
           root_check, queued_keys, NULL AS text, resource_change,
           original_url, download_url, member, source_line
    FROM decision_sources WHERE fight_id = :fight
    UNION ALL
    SELECT engine_turn, frame, think, kind, assertion,
           NULL, NULL, text, NULL, original_url, download_url, member, source_line
    FROM event_sources WHERE fight_id = :fight
)
-- Preserve the fight outcome when the timeline is empty. The timeline columns are then NULL.
SELECT f.fight_id, f.outcome, f.outcome_turn, f.escape_method, t.*
FROM fight f LEFT JOIN timeline t ON true
WHERE f.fight_id = :fight
ORDER BY t.engine_turn, t.frame, t.kind <> 'decision', t.member, t.source_line;
